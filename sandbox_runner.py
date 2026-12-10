"""Disposable Render Sandbox runner for untrusted generated Python.

The caller needs RENDER_API_KEY, RENDER_WORKSPACE_ID and an explicitly selected RENDER_SANDBOX_GROUP_ID. The API key stays in the
caller environment and is never forwarded into the guest. Every sandbox is created
with deny-all egress, receives only one source file, has a bounded runtime, and is
terminated after the result is collected. Execution remains disabled by default.
"""
from __future__ import annotations

import asyncio
import importlib.util
from importlib import metadata
import os
import re
import sys
import tempfile
from pathlib import Path

MAX_SOURCE_BYTES = 100_000
MAX_OUTPUT_BYTES = 64_000
SANDBOX_RUNTIME_SECONDS = 60
GUEST_COMMAND_TIMEOUT_SECONDS = 15
MINIMUM_RENDER_SDK = (1, 10, 0)
MINIMUM_PYTHON = (3, 11)


class SandboxUnavailable(RuntimeError):
    pass


class SandboxExecutionError(RuntimeError):
    pass


def status() -> dict:
    try:
        sdk_installed = importlib.util.find_spec("render") is not None
    except (ImportError, ValueError):
        sdk_installed = False
    sdk_version = None
    sdk_version_tuple = None
    if sdk_installed:
        try:
            sdk_version = metadata.version("render")
            match = re.match(r"^(\d+)\.(\d+)\.(\d+)", sdk_version)
            if match:
                sdk_version_tuple = tuple(int(part) for part in match.groups())
        except metadata.PackageNotFoundError:
            sdk_installed = False
    python_version = ".".join(str(part) for part in sys.version_info[:3])
    python_compatible = tuple(sys.version_info[:2]) >= MINIMUM_PYTHON
    sdk_compatible = bool(sdk_version_tuple and sdk_version_tuple >= MINIMUM_RENDER_SDK)
    credentials = bool(os.environ.get("RENDER_API_KEY", "").strip()
                       and os.environ.get("RENDER_WORKSPACE_ID", "").strip())
    group_id = os.environ.get("RENDER_SANDBOX_GROUP_ID", "").strip()
    group_configured = bool(group_id)
    enabled = os.environ.get("PROGRAM_SANDBOX_ENABLED", "").strip().lower() == "true"
    external_approved = os.environ.get("GREENCO_RENDER_SANDBOX_EXTERNAL_APPROVED", "").strip().lower() == "true"
    ready = sdk_installed and sdk_compatible and python_compatible and credentials and group_configured
    return {
        "provider": "render_sandboxes",
        "sdk_installed": sdk_installed,
        "sdk_version": sdk_version,
        "minimum_sdk_version": "1.10.0",
        "sdk_compatible": sdk_compatible,
        "python_version": python_version,
        "minimum_python_version": "3.11",
        "python_compatible": python_compatible,
        "credentials_configured": credentials,
        "sandbox_group_configured": group_configured,
        "group_selection": "explicit_configured_group" if group_configured else "blocked_no_group_selected",
        "configured": ready,
        "enabled": enabled and ready and external_approved,
        "network_policy": "deny-all",
        "guest_receives_render_api_key": False,
        "execution_enabled": enabled and ready and external_approved,
        "external_provider_processing_approved_by_owner": external_approved,
        "requires_authenticated_owner_and_per_run_approval": True,
    }


async def _execute_async(source: str, on_created=None, should_cancel=None) -> dict:
    if os.environ.get("GREENCO_RENDER_SANDBOX_EXTERNAL_APPROVED", "").strip().lower() != "true":
        raise SandboxUnavailable("External Render sandbox processing has not been explicitly approved by the owner.")
    group_id = os.environ.get("RENDER_SANDBOX_GROUP_ID", "").strip()
    if not group_id:
        raise SandboxUnavailable("An explicit RENDER_SANDBOX_GROUP_ID is required; default-group execution is blocked.")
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
            "RENDER_WORKSPACE_ID, an explicit RENDER_SANDBOX_GROUP_ID and "
            "PROGRAM_SANDBOX_ENABLED=true and GREENCO_RENDER_SANDBOX_EXTERNAL_APPROVED=true first."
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
