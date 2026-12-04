"""Disposable, network-isolated execution for generated Python code.

The adapter is disabled unless the owner separately approves execution, the
Render provider, and billing. The public web process never executes submitted
code. Guest code receives no credentials and no outbound network access.
"""
from __future__ import annotations

import asyncio
import os
import tempfile
from pathlib import Path

MAX_SOURCE_BYTES = 48 * 1024
MAX_OUTPUT_CHARS = 12_000
SANDBOX_PLAN = "1c-2g"
SANDBOX_RUNTIME_SECONDS = 180
SANDBOX_IDLE_SECONDS = 300
READINESS_TIMEOUT_SECONDS = 60
COMMAND_TIMEOUT_SECONDS = 50
CLEANUP_TIMEOUT_SECONDS = 15
REMOTE_SOURCE_PATH = "/tmp/greenco-job.py"

COMMAND = (
    "python -I -S -c 'import resource,runpy; "
    "resource.setrlimit(resource.RLIMIT_CPU, (45, 45)); "
    "resource.setrlimit(resource.RLIMIT_AS, (536870912, 536870912)); "
    "resource.setrlimit(resource.RLIMIT_FSIZE, (4194304, 4194304)); "
    "resource.setrlimit(resource.RLIMIT_NPROC, (32, 32)); "
    "resource.setrlimit(resource.RLIMIT_NOFILE, (64, 64)); "
    "resource.setrlimit(resource.RLIMIT_CORE, (0, 0)); "
    "runpy.run_path(\\\"/tmp/greenco-job.py\\\", run_name=\\\"__main__\\\")'"
)


class SandboxExecutionError(RuntimeError):
    code = "sandbox_execution_error"


def _flag(name: str) -> bool:
    return os.environ.get(name, "").strip().lower() in {"1", "true", "yes", "on"}


def capability_status() -> dict:
    credentials_configured = bool(
        os.environ.get("RENDER_API_KEY", "").strip()
        and os.environ.get("RENDER_WORKSPACE_ID", "").strip()
    )
    approvals = {
        "execution": _flag("CODE_EXECUTION_ENABLED"),
        "provider": _flag("CODE_EXECUTION_PROVIDER_APPROVED"),
        "billing": _flag("CODE_EXECUTION_BILLING_APPROVED"),
    }
    return {
        "provider": "render_sandbox",
        "available": all(approvals.values()) and credentials_configured,
        "enabled": approvals["execution"] and approvals["provider"] and approvals["billing"],
        "approvals": approvals,
        "credentials_configured": credentials_configured,
        "network_policy": "deny-all",
        "plan": SANDBOX_PLAN,
        "runtime_timeout_seconds": SANDBOX_RUNTIME_SECONDS,
        "command_timeout_seconds": COMMAND_TIMEOUT_SECONDS,
        "max_source_bytes": MAX_SOURCE_BYTES,
        "max_output_chars": MAX_OUTPUT_CHARS,
        "public_web_process_executes_code": False,
        "guest_receives_provider_credentials": False,
        "live_execution_tested": False,
    }


def validate_source(source: str) -> str:
    if not isinstance(source, str) or not source.strip():
        raise ValueError("Provide Python source code to test.")
    try:
        encoded = source.encode("utf-8")
    except UnicodeEncodeError as exc:
        raise ValueError("Python source must be valid UTF-8.") from exc
    if len(encoded) > MAX_SOURCE_BYTES:
        raise ValueError("Python source exceeds the 48 KiB execution limit.")
    if "\x00" in source:
        raise ValueError("Python source contains a null byte.")
    return source


def _load_sdk():
    from render import RenderAsync
    from render.sandbox import NetworkPolicy, SandboxExecExit, SandboxExecOutput

    return RenderAsync, NetworkPolicy, SandboxExecOutput, SandboxExecExit


async def _collect_events(stream, output_type, exit_type):
    stdout = []
    stderr = []
    stdout_size = 0
    stderr_size = 0
    truncated = False
    exit_code = None

    async for event in stream:
        if isinstance(event, output_type):
            if event.stream == "stdout":
                target = stdout
                current = stdout_size
            else:
                target = stderr
                current = stderr_size
            remaining = max(0, MAX_OUTPUT_CHARS - current)
            chunk = str(event.data)
            if len(chunk) > remaining:
                truncated = True
                chunk = chunk[:remaining]
            target.append(chunk)
            if event.stream == "stdout":
                stdout_size += len(chunk)
            else:
                stderr_size += len(chunk)
        elif isinstance(event, exit_type):
            exit_code = event.exit_code

    return {
        "stdout": "".join(stdout),
        "stderr": "".join(stderr),
        "output_truncated": truncated,
        "exit_code": exit_code,
    }



async def execute_python(source: str) -> dict:
    """Run a bounded Python script in a disposable Render Sandbox.

    This method never falls back to local execution. A missing provider,
    credential, approval, or SDK returns a disabled/blocked result.
    """
    try:
        source = validate_source(source)
    except ValueError as exc:
        return {"status": "rejected", "error": str(exc)}

    status = capability_status()
    if not status["enabled"]:
        return {
            "status": "disabled",
            "reason": "Owner approval for execution, provider and billing plus Render credentials are required.",
            "capability": status,
        }
    if not status["credentials_configured"]:
        return {"status": "disabled", "reason": "Render sandbox credentials are not configured."}

    try:
        render_async, network_policy_type, output_type, exit_type = _load_sdk()
    except ImportError:
        return {"status": "unavailable", "reason": "The Render Sandbox SDK is not installed."}

    global _EVENT_OUTPUT, _EVENT_EXIT
    _EVENT_OUTPUT, _EVENT_EXIT = output_type, exit_type

    sandbox = None
    sandbox_id = None
    result = {
        "status": "failed",
        "sandbox_id": None,
        "stdout": "",
        "stderr": "",
        "exit_code": None,
        "output_truncated": False,
        "cleanup_confirmed": False,
    }
    sandboxes = None

    try:
        client = render_async()
        sandboxes = client.sandboxes
        sandbox = await sandboxes.create(
            plan=SANDBOX_PLAN,
            timeout_seconds=SANDBOX_RUNTIME_SECONDS,
            idle_timeout_seconds=SANDBOX_IDLE_SECONDS,
            network_policy=network_policy_type(type="deny-all"),
            env={},
            wait=False,
        )
        sandbox_id = getattr(sandbox, "id", None)
        result["sandbox_id"] = sandbox_id
        if not isinstance(sandbox_id, str) or not sandbox_id:
            raise SandboxExecutionError("The sandbox provider did not return a resource ID.")

        await sandboxes.wait_until_running(
            sandbox_id, timeout_seconds=READINESS_TIMEOUT_SECONDS,
        )
        with tempfile.TemporaryDirectory(prefix="greenco-sandbox-") as temp_dir:
            local_script = Path(temp_dir) / "job.py"
            local_script.write_text(source, encoding="utf-8")
            await sandboxes.copy_to(sandbox_id, str(local_script), REMOTE_SOURCE_PATH)
        events = await asyncio.wait_for(
            _collect_events(sandboxes.exec(sandbox_id, COMMAND), output_type, exit_type),
            timeout=COMMAND_TIMEOUT_SECONDS,
        )
        result.update(events)
        if events["exit_code"] is None:
            result["status"] = "unknown"
            result["error"] = "The sandbox stream ended without a final exit event."
        elif events["exit_code"] == 0:
            result["status"] = "completed"
        else:
            result["status"] = "failed"
    except asyncio.TimeoutError:
        result["status"] = "timeout"
        result["error"] = "The sandbox command exceeded its client-side deadline."
    except Exception as exc:
        result["status"] = "failed"
        result["error"] = "Sandbox execution failed (" + type(exc).__name__ + ")."
    finally:
        if sandbox_id:
            try:
                await asyncio.wait_for(
                    sandboxes.terminate(sandbox_id),
                    timeout=CLEANUP_TIMEOUT_SECONDS,
                )
                result["cleanup_confirmed"] = True
            except Exception as exc:
                result["cleanup_confirmed"] = False
                result["cleanup_error"] = type(exc).__name__
                result["status"] = "cleanup_unconfirmed"

    return result
