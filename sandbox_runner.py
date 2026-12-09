"""Disposable Render Sandbox runner for untrusted generated Python.

The caller needs RENDER_API_KEY, RENDER_WORKSPACE_ID and an explicitly selected RENDER_SANDBOX_GROUP_ID. The API key stays in the
caller environment and is never forwarded into the guest. Every sandbox is created
with deny-all egress, receives only one source file, has a bounded runtime, and is
terminated after the result is collected. Execution remains disabled by default.
"""
from __future__ import annotations

import asyncio
import importlib.util
import os
import tempfile
from pathlib import Path

MAX_SOURCE_BYTES = 100_000
MAX_OUTPUT_BYTES = 64_000
SANDBOX_RUNTIME_SECONDS = 60
GUEST_COMMAND_TIMEOUT_SECONDS = 15


class SandboxUnavailable(RuntimeError):
    pass


class SandboxExecutionError(RuntimeError):
    pass


def status() -> dict:
    try:
        sdk_installed = importlib.util.find_spec("render") is not None
    except (ImportError, ValueError):
        sdk_installed = False
    credentials = bool(os.environ.get("RENDER_API_KEY", "").strip()
                       and os.environ.get("RENDER_WORKSPACE_ID", "").strip())
    enabled = os.environ.get("PROGRAM_SANDBOX_ENABLED", "").strip().lower() == "true"
    return {
        "provider": "render_sandboxes",
        "sdk_installed": sdk_installed,
        "credentials_configured": credentials,
        "sandbox_group_configured": bool(os.environ.get("RENDER_SANDBOX_GROUP_ID", "").strip()),
        "group_selection": "configured_group" if os.environ.get("RENDER_SANDBOX_GROUP_ID", "").strip() else "Render default group",
        "configured": sdk_installed and credentials,
        "enabled": enabled and sdk_installed and credentials,
        "network_policy": "deny-all",
        "guest_receives_render_api_key": False,
        "execution_enabled": enabled and sdk_installed and credentials,
        "requires_authenticated_owner_and_per_run_approval": True,
    }


async def _execute_async(source: str, on_created=None, should_cancel=None) -> dict:
    from render import RenderAsync
    from render.sandbox import NetworkPolicy, SandboxExecExit, SandboxExecOutput

    sandboxes = RenderAsync().sandboxes
    sandbox = None
    result = None
    cleanup_error = None

    async def cancellation_requested():
        if should_cancel is None:
            return False
        try:
            return bool(await asyncio.to_thread(should_cancel))
        except Exception:
            return True

    with tempfile.TemporaryDirectory(prefix="greenco-sandbox-input-") as tmp:
        local_source = Path(tmp) / "main.py"
        local_source.write_text(source, encoding="utf-8")
        try:
            create_options = {
                "timeout_seconds": SANDBOX_RUNTIME_SECONDS,
                "network_policy": NetworkPolicy(type="deny-all"),
            }
            # Render creates/uses its default sandbox group when no group is selected.
            group_id = os.environ.get("RENDER_SANDBOX_GROUP_ID", "").strip()
            if group_id:
                create_options["sandbox_group_id"] = group_id
            sandbox = await sandboxes.create(**create_options)
            if on_created is not None:
                on_created(sandbox.id)
            if await cancellation_requested():
                result = {"status": "cancelled", "exit_code": None, "output": "", "network_policy": "deny-all", "guest_received_render_api_key": False, "sandbox_id": sandbox.id, "deployment": "disabled"}
            if result is None:
                await sandboxes.wait_until_running(sandbox.id, timeout_seconds=20)
            if result is None and await cancellation_requested():
                result = {"status": "cancelled", "exit_code": None, "output": "", "network_policy": "deny-all", "guest_received_render_api_key": False, "sandbox_id": sandbox.id, "deployment": "disabled"}
            if result is None:
                await sandboxes.copy_to(sandbox.id, str(local_source), "/tmp/main.py")
            if result is None and await cancellation_requested():
                result = {"status": "cancelled", "exit_code": None, "output": "", "network_policy": "deny-all", "guest_received_render_api_key": False, "sandbox_id": sandbox.id, "deployment": "disabled"}
            command = (
                "set -o pipefail; timeout -k 2 "
                + str(GUEST_COMMAND_TIMEOUT_SECONDS)
                + " python -I -B /tmp/main.py 2>&1 | head -c "
                + str(MAX_OUTPUT_BYTES)
            )
            if result is None:
                async def collect_execution():
                    output = []
                    output_bytes = 0
                    exit_code = None
                    async for event in sandboxes.exec(sandbox.id, command):
                        if isinstance(event, SandboxExecOutput):
                            chunk = str(event.data).encode("utf-8", "replace")
                            remaining = MAX_OUTPUT_BYTES - output_bytes
                            if remaining > 0:
                                kept = chunk[:remaining]
                                output.append(kept)
                                output_bytes += len(kept)
                        elif isinstance(event, SandboxExecExit):
                            exit_code = event.exit_code
                    return exit_code, b"".join(output).decode("utf-8", "replace")

                execution_task = asyncio.create_task(collect_execution())
                while not execution_task.done():
                    if await cancellation_requested():
                        execution_task.cancel()
                        try:
                            await execution_task
                        except BaseException:
                            pass
                        result = {"status": "cancelled", "exit_code": None, "output": "", "network_policy": "deny-all", "guest_received_render_api_key": False, "sandbox_id": sandbox.id, "deployment": "disabled"}
                        break
                    await asyncio.sleep(0.25)
                if result is None:
                    exit_code, output_text = await execution_task
                    if exit_code is None:
                        raise SandboxExecutionError("Sandbox execution ended without a confirmed exit event.")
                    result = {
                        "status": "passed" if exit_code == 0 else "failed",
                        "exit_code": exit_code,
                        "output": output_text,
                        "network_policy": "deny-all",
                        "guest_received_render_api_key": False,
                        "sandbox_id": sandbox.id,
                        "deployment": "disabled",
                    }
        finally:
            if sandbox is not None:
                try:
                    await asyncio.wait_for(sandboxes.terminate(sandbox.id), timeout=15)
                except Exception:
                    cleanup_error = sandbox.id
    if cleanup_error:
        raise SandboxExecutionError(
            "Sandbox result was collected but termination could not be confirmed for resource " + cleanup_error
        )
    if result is None:
        raise SandboxExecutionError("Sandbox did not return a result.")
    return result


def execute_python(source: str, *, on_created=None, should_cancel=None) -> dict:
    """Run source in a disposable Render microVM with all network egress denied."""
    current = status()
    if not current["enabled"]:
        raise SandboxUnavailable(
            "Render Sandboxes are not enabled. Configure the SDK, RENDER_API_KEY, "
            "RENDER_WORKSPACE_ID, RENDER_SANDBOX_GROUP_ID and explicit PROGRAM_SANDBOX_ENABLED=true first."
        )
    if not isinstance(source, str) or not source.strip():
        raise SandboxExecutionError("Source code is required.")
    try:
        source_size = len(source.encode("utf-8"))
    except UnicodeEncodeError:
        raise SandboxExecutionError("Source code contains invalid Unicode text.") from None
    if source_size > MAX_SOURCE_BYTES:
        raise SandboxExecutionError("Source code exceeds the sandbox size limit.")
    try:
        return asyncio.run(_execute_async(source, on_created=on_created, should_cancel=should_cancel))
    except SandboxUnavailable:
        raise
    except SandboxExecutionError:
        raise
    except Exception:
        raise SandboxExecutionError("The isolated Render Sandbox operation failed; no deployment was performed.") from None


def _validate_project_files(files):
    """Validate a bounded Python project before creating a disposable sandbox."""
    import re
    from pathlib import PurePosixPath

    if not isinstance(files, dict) or not files or len(files) > 80:
        raise SandboxExecutionError("A project must contain between 1 and 80 files.")
    safe = {}
    total = 0
    for raw_path, source in files.items():
        if not isinstance(raw_path, str) or not isinstance(source, str) or not source.strip():
            raise SandboxExecutionError("Every project file needs a relative path and non-empty UTF-8 text.")
        if "\\" in raw_path or raw_path.startswith("/") or re.match(r"^[A-Za-z]:", raw_path):
            raise SandboxExecutionError("Project paths must be normalized relative POSIX paths.")
        path = PurePosixPath(raw_path)
        if any(part in {"", ".", ".."} for part in path.parts) or str(path) != raw_path:
            raise SandboxExecutionError("Project paths must not contain traversal or normalization segments.")
        if path.suffix.lower() not in {".py", ".json", ".toml", ".txt", ".md", ".csv", ".ini", ".cfg"}:
            raise SandboxExecutionError("Unsupported project file type: " + path.suffix.lower())
        try:
            encoded = source.encode("utf-8")
        except UnicodeEncodeError:
            raise SandboxExecutionError("Project source contains invalid Unicode text.") from None
        if len(encoded) > 1_000_000:
            raise SandboxExecutionError("A project file exceeds the 1 MB limit.")
        total += len(encoded)
        if total > 5_000_000:
            raise SandboxExecutionError("Project exceeds the 5 MB aggregate source limit.")
        safe[raw_path] = source
    if not any(path.endswith(".py") for path in safe):
        raise SandboxExecutionError("A Python project must include at least one Python source file.")
    if not any(path.startswith("tests/") and path.endswith(".py") and PurePosixPath(path).name.startswith("test_") for path in safe):
        raise SandboxExecutionError("A project must include at least one tests/test_*.py regression test.")
    return dict(sorted(safe.items()))


async def _execute_project_async(files, on_created=None, should_cancel=None):
    """Upload a validated project archive and run compileall plus unittest in a deny-all microVM."""
    from render import RenderAsync
    from render.sandbox import NetworkPolicy, SandboxExecExit, SandboxExecOutput
    import zipfile

    sandboxes = RenderAsync().sandboxes
    sandbox = None
    result = None
    cleanup_error = None

    async def cancellation_requested():
        if should_cancel is None:
            return False
        try:
            return bool(await asyncio.to_thread(should_cancel))
        except Exception:
            return True

    with tempfile.TemporaryDirectory(prefix="greenco-project-input-") as tmp:
        archive_path = Path(tmp) / "project.zip"
        with zipfile.ZipFile(archive_path, "w", compression=zipfile.ZIP_DEFLATED) as archive:
            for path, source in files.items():
                archive.writestr(path, source)
        try:
            create_options = {
                "timeout_seconds": SANDBOX_RUNTIME_SECONDS,
                "network_policy": NetworkPolicy(type="deny-all"),
            }
            group_id = os.environ.get("RENDER_SANDBOX_GROUP_ID", "").strip()
            if group_id:
                create_options["sandbox_group_id"] = group_id
            sandbox = await sandboxes.create(**create_options)
            if on_created is not None:
                on_created(sandbox.id)
            if await cancellation_requested():
                result = {"status": "cancelled", "exit_code": None, "output": "", "sandbox_id": sandbox.id}
            if result is None:
                await sandboxes.wait_until_running(sandbox.id, timeout_seconds=20)
            if result is None and await cancellation_requested():
                result = {"status": "cancelled", "exit_code": None, "output": "", "sandbox_id": sandbox.id}
            if result is None:
                await sandboxes.copy_to(sandbox.id, str(archive_path), "/tmp/greenco-project.zip")
            command = (
                "set -o pipefail; timeout -k 2 55 python -I -B -c "
                + "'import compileall,pathlib,sys,unittest,zipfile; "
                + "root=pathlib.Path(\"/tmp/greenco-project\"); "
                + "root.mkdir(parents=True,exist_ok=True); "
                + "zipfile.ZipFile(\"/tmp/greenco-project.zip\").extractall(root); "
                + "sys.path.insert(0,str(root)); "
                + "compiled=compileall.compile_dir(str(root),quiet=1,force=True); "
                + "suite=unittest.defaultTestLoader.discover(str(root / \"tests\")); "
                + "result=unittest.TextTestRunner(verbosity=2).run(suite); "
                + "sys.exit(0 if compiled and result.testsRun>0 and result.wasSuccessful() else 1)' "
                + "2>&1 | head -c " + str(MAX_OUTPUT_BYTES)
            )
            if result is None and await cancellation_requested():
                result = {"status": "cancelled", "exit_code": None, "output": "", "sandbox_id": sandbox.id}
            if result is None:
                async def collect_execution():
                    output = []
                    output_bytes = 0
                    exit_code = None
                    async for event in sandboxes.exec(sandbox.id, command):
                        if isinstance(event, SandboxExecOutput):
                            chunk = str(event.data).encode("utf-8", "replace")
                            remaining = MAX_OUTPUT_BYTES - output_bytes
                            if remaining > 0:
                                kept = chunk[:remaining]
                                output.append(kept)
                                output_bytes += len(kept)
                        elif isinstance(event, SandboxExecExit):
                            exit_code = event.exit_code
                    return exit_code, b"".join(output).decode("utf-8", "replace")

                execution_task = asyncio.create_task(collect_execution())
                while not execution_task.done():
                    if await cancellation_requested():
                        execution_task.cancel()
                        try:
                            await execution_task
                        except BaseException:
                            pass
                        result = {"status": "cancelled", "exit_code": None, "output": "", "sandbox_id": sandbox.id}
                        break
                    await asyncio.sleep(0.25)
                if result is None:
                    exit_code, output_text = await execution_task
                    if exit_code is None:
                        raise SandboxExecutionError("Project sandbox ended without a confirmed exit event.")
                    result = {
                        "status": "passed" if exit_code == 0 else "failed",
                        "exit_code": exit_code,
                        "output": output_text,
                        "sandbox_id": sandbox.id,
                    }
        finally:
            if sandbox is not None:
                try:
                    await asyncio.wait_for(sandboxes.terminate(sandbox.id), timeout=15)
                except Exception:
                    cleanup_error = sandbox.id
    if cleanup_error:
        raise SandboxExecutionError("Project sandbox termination could not be confirmed for resource " + cleanup_error)
    if result is None:
        raise SandboxExecutionError("Project sandbox did not return a result.")
    return result


def execute_project(files, *, owner_approved: bool, on_created=None, should_cancel=None) -> dict:
    """Run a complete Python project in a disposable deny-all Render microVM.

    This executes only after per-run owner approval and server-side sandbox enablement.
    It requires a project test suite, runs syntax compilation and unittest discovery,
    never installs dependencies, and never deploys or writes to a production system.
    """
    if owner_approved is not True:
        raise PermissionError("Explicit owner approval is required for project sandbox execution.")
    current = status()
    if not current["enabled"]:
        raise SandboxUnavailable(
            "Project sandbox execution is disabled. Configure the protected Render sandbox credentials "
            "and owner-controlled PROGRAM_SANDBOX_ENABLED=true first."
        )
    safe_files = _validate_project_files(files)
    try:
        return {
            **asyncio.run(_execute_project_async(safe_files, on_created=on_created, should_cancel=should_cancel)),
            "network_policy": "deny-all",
            "guest_received_render_api_key": False,
            "deployment": "disabled",
            "validation_scope": "python_compileall_and_unittest",
            "test_suite_required": True,
        }
    except (SandboxUnavailable, SandboxExecutionError, PermissionError):
        raise
    except Exception:
        raise SandboxExecutionError("The isolated project sandbox operation failed; no deployment was performed.") from None
