"""Disabled-by-default isolated code validation using Render Sandboxes.

No customer code is executed in the web process. Commands are selected from a
fixed allowlist, outbound network access is denied, and no application secrets
are passed into the sandbox.
"""
from __future__ import annotations

import os
import re
import tempfile
import time
from dataclasses import dataclass
from pathlib import Path, PurePosixPath


ALLOWED_PLANS = frozenset(("1c-2g", "2c-4g", "4c-8g", "8c-16g"))
ALLOWED_JOB_TYPES = frozenset(("python_syntax", "python_unittest", "node_syntax", "node_tests"))
ALLOWED_EXTENSIONS = frozenset((".py", ".js", ".json", ".txt", ".md", ".html", ".css", ".toml", ".yaml", ".yml"))
MAX_FILES = 30
MAX_FILE_BYTES = 256 * 1024
MAX_TOTAL_INPUT_BYTES = 1024 * 1024
DEFAULT_MAX_OUTPUT_BYTES = 256 * 1024
MAX_OUTPUT_BYTES = 1024 * 1024


class SandboxDisabled(RuntimeError):
    code = "sandbox_disabled"


class SandboxInputError(ValueError):
    code = "sandbox_input_invalid"


class SandboxExecutionError(RuntimeError):
    def __init__(self, code, message="The isolated code test could not be completed.", sandbox_id=""):
        super().__init__(message)
        self.code = code
        self.sandbox_id = sandbox_id


@dataclass(frozen=True)
class SandboxConfig:
    enabled: bool
    provider_approved: bool
    spend_approved: bool
    worker_enabled: bool
    api_key: str
    workspace_id: str
    group_id: str
    image_id: str
    plan: str
    runtime_timeout_seconds: int
    command_timeout_seconds: int
    max_output_bytes: int
    max_concurrent_sandboxes: int


def _flag(name):
    return os.environ.get(name, "").strip().lower() in ("1", "true", "yes", "on")


def _bounded_int(name, default, minimum, maximum):
    raw = os.environ.get(name, str(default)).strip()
    try:
        value = int(raw)
    except ValueError as exc:
        raise SandboxDisabled("Sandbox resource limits are invalid.") from exc
    if not minimum <= value <= maximum:
        raise SandboxDisabled("Sandbox resource limits are outside the approved range.")
    return value


def load_config():
    return SandboxConfig(
        enabled=_flag("CODE_SANDBOX_ENABLED"),
        provider_approved=_flag("CODE_SANDBOX_PROVIDER_APPROVED"),
        spend_approved=_flag("CODE_SANDBOX_SPEND_APPROVED"),
        worker_enabled=_flag("CODE_SANDBOX_WORKER_ENABLED"),
        api_key=os.environ.get("RENDER_API_KEY", "").strip(),
        workspace_id=os.environ.get("RENDER_WORKSPACE_ID", "").strip(),
        group_id=os.environ.get("RENDER_SANDBOX_GROUP_ID", "").strip(),
        image_id=os.environ.get("RENDER_SANDBOX_IMAGE_ID", "").strip(),
        plan=os.environ.get("RENDER_SANDBOX_PLAN", "").strip(),
        runtime_timeout_seconds=_bounded_int("CODE_SANDBOX_RUNTIME_TIMEOUT_SECONDS", 300, 60, 600),
        command_timeout_seconds=_bounded_int("CODE_SANDBOX_COMMAND_TIMEOUT_SECONDS", 120, 1, 300),
        max_output_bytes=_bounded_int("CODE_SANDBOX_MAX_OUTPUT_BYTES", DEFAULT_MAX_OUTPUT_BYTES, 1024, MAX_OUTPUT_BYTES),
        max_concurrent_sandboxes=_bounded_int("CODE_SANDBOX_MAX_CONCURRENT", 1, 1, 3),
    )


def validate_config(config, require_api_key=True):
    if not (config.enabled and config.provider_approved and config.spend_approved and config.worker_enabled):
        raise SandboxDisabled("Isolated code execution is disabled until GreenCo approves spending and enables the dedicated worker.")
    if not all((config.workspace_id, config.group_id, config.image_id)):
        raise SandboxDisabled("The approved Render workspace, sandbox group and image must be configured.")
    if require_api_key and not config.api_key:
        raise SandboxDisabled("The Render API key must be configured on the private worker.")
    if config.plan not in ALLOWED_PLANS:
        raise SandboxDisabled("Choose an explicitly approved Render sandbox compute plan.")
    if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_-]{7,127}", config.workspace_id):
        raise SandboxDisabled("The configured Render workspace ID is invalid.")
    if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_-]{7,127}", config.group_id):
        raise SandboxDisabled("The configured Render sandbox group ID is invalid.")
    if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_.-]{1,127}", config.image_id):
        raise SandboxDisabled("The configured Render sandbox image ID or name is invalid.")
    return config


def capability_status():
    try:
        config = load_config()
        validate_config(config, require_api_key=False)
        enabled = True
        reason = "owner_approved_and_configured"
    except SandboxDisabled:
        config = None
        enabled = False
        reason = "disabled_or_incomplete_configuration"
    return {
        "enabled": enabled,
        "provider": "render_sandboxes",
        "reason": reason,
        "job_types": sorted(ALLOWED_JOB_TYPES),
        "network_policy": "deny-all",
        "max_files": MAX_FILES,
        "max_file_bytes": MAX_FILE_BYTES,
        "max_total_input_bytes": MAX_TOTAL_INPUT_BYTES,
        "max_output_bytes": config.max_output_bytes if config else DEFAULT_MAX_OUTPUT_BYTES,
        "max_concurrent_sandboxes": config.max_concurrent_sandboxes if config else 1,
        "runtime_timeout_seconds": config.runtime_timeout_seconds if config else 300,
        "command_timeout_seconds": config.command_timeout_seconds if config else 120,
        "secrets_passed_into_sandbox": False,
        "render_api_key_required_on_worker_only": True,
        "worker_heartbeat_required": True,
        "user_commands_allowed": False,
        "automatic_deployment": False,
        "worker_enabled": bool(config.worker_enabled) if config else _flag("CODE_SANDBOX_WORKER_ENABLED"),
        "spend_requires_explicit_approval": True,
    }


def validate_manifest(job_type, files):
    if job_type not in ALLOWED_JOB_TYPES:
        raise SandboxInputError("Choose a supported Python or JavaScript validation task.")
    if not isinstance(files, list) or not files or len(files) > MAX_FILES:
        raise SandboxInputError("Provide between 1 and 30 source files.")
    seen = set()
    normalized = []
    total = 0
    for item in files:
        if not isinstance(item, dict) or set(item) != {"path", "content"}:
            raise SandboxInputError("Each source file must contain only a path and text content.")
        path_value = item["path"]
        content = item["content"]
        if not isinstance(path_value, str) or not isinstance(content, str):
            raise SandboxInputError("Source file paths and contents must be text.")
        if len(path_value) > 240 or "\\" in path_value or "\x00" in path_value:
            raise SandboxInputError("A source file path is invalid.")
        path = PurePosixPath(path_value)
        if path.is_absolute() or not path.parts or any(part in ("", ".", "..") or part.startswith(".") for part in path.parts):
            raise SandboxInputError("Source files must use safe relative paths without hidden or parent directories.")
        if path.as_posix() != path_value or path.suffix.lower() not in ALLOWED_EXTENSIONS:
            raise SandboxInputError("A source file path or extension is not supported.")
        if path_value in seen:
            raise SandboxInputError("Source file paths must be unique.")
        seen.add(path_value)
        encoded = content.encode("utf-8")
        if not encoded or len(encoded) > MAX_FILE_BYTES or "\x00" in content:
            raise SandboxInputError("Each source file must contain 1 to 256 KB of UTF-8 text.")
        total += len(encoded)
        if total > MAX_TOTAL_INPUT_BYTES:
            raise SandboxInputError("The complete source bundle exceeds the 1 MB limit.")
        normalized.append({"path": path_value, "content": content})
    names = set(seen)
    if job_type == "python_syntax" and "main.py" not in names:
        raise SandboxInputError("Python syntax checks require a main.py file.")
    if job_type == "python_unittest" and not any(name.startswith("tests/") and name.endswith(".py") for name in names):
        raise SandboxInputError("Python test runs require at least one Python test file under tests/.")
    if job_type == "node_syntax" and "main.js" not in names:
        raise SandboxInputError("JavaScript syntax checks require a main.js file.")
    if job_type == "node_tests" and not any(name.startswith("tests/") and name.endswith(".test.js") for name in names):
        raise SandboxInputError("JavaScript test runs require a .test.js file under tests/.")
    return normalized


def _command(job_type, timeout_seconds):
    commands = {
        "python_syntax": "cd /workspace && timeout -k 2 " + str(timeout_seconds) + "s python -I -m py_compile main.py",
        "python_unittest": "cd /workspace && timeout -k 2 " + str(timeout_seconds) + "s python -m unittest discover -s tests -v",
        "node_syntax": "cd /workspace && timeout -k 2 " + str(timeout_seconds) + "s node --check main.js",
        "node_tests": "cd /workspace && timeout -k 2 " + str(timeout_seconds) + "s node --test tests/*.test.js",
    }
    try:
        return commands[job_type]
    except KeyError as exc:
        raise SandboxInputError("The requested validation command is not supported.") from exc


def run_code_job(job):
    config = validate_config(load_config(), require_api_key=True)
    if not isinstance(job, dict):
        raise SandboxInputError("A valid code validation job is required.")
    job_type = job.get("job_type")
    files = validate_manifest(job_type, job.get("files"))
    command = _command(job_type, config.command_timeout_seconds)

    try:
        from render import Render
        from render.sandbox import NetworkPolicy
    except ImportError as exc:
        raise SandboxExecutionError("sandbox_sdk_missing") from exc

    try:
        client = Render(token=config.api_key, owner_id=config.workspace_id)
    except Exception as exc:
        raise SandboxExecutionError("sandbox_client_error") from exc
    sandbox_id = None
    started = time.monotonic()
    stdout = []
    stderr = []
    output_bytes = 0
    exit_code = None
    overflow = False
    result = None
    execution_error = None
    with tempfile.TemporaryDirectory(prefix="greenco-sandbox-input-") as temporary:
        local_root = Path(temporary)
        for item in files:
            target = local_root.joinpath(*PurePosixPath(item["path"]).parts)
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_text(item["content"], encoding="utf-8", newline="\n")
        try:
            sandbox = client.sandboxes.create(
                owner_id=config.workspace_id,
                name="greenco-" + str(job.get("job_id", "code-test"))[:48],
                plan=config.plan,
                timeout_seconds=config.runtime_timeout_seconds,
                idle_timeout_seconds=300,
                network_policy=NetworkPolicy(type="deny-all"),
                image=config.image_id,
                sandbox_group_id=config.group_id,
                wait=True,
            )
            sandbox_id = sandbox.id
            if getattr(sandbox, "status", None) != "running":
                raise SandboxExecutionError("sandbox_not_running")
            client.sandboxes.copy_to(sandbox_id, str(local_root), "/workspace", owner_id=config.workspace_id)
            for event in client.sandboxes.exec(sandbox_id, command, owner_id=config.workspace_id):
                if hasattr(event, "exit_code"):
                    exit_code = int(event.exit_code)
                    continue
                data = getattr(event, "data", "")
                stream = getattr(event, "stream", "stdout")
                if not isinstance(data, str):
                    continue
                output_bytes += len(data.encode("utf-8", errors="replace"))
                if output_bytes > config.max_output_bytes:
                    overflow = True
                    break
                if stream == "stderr":
                    stderr.append(data)
                else:
                    stdout.append(data)
            if overflow:
                raise SandboxExecutionError("sandbox_output_limit", "The sandbox produced more output than the configured limit.")
            if exit_code is None:
                raise SandboxExecutionError("sandbox_missing_exit_code")
            result = {
                "sandbox_id": sandbox_id,
                "job_type": job_type,
                "exit_code": exit_code,
                "passed": exit_code == 0,
                "stdout": "".join(stdout),
                "stderr": "".join(stderr),
                "duration_ms": int((time.monotonic() - started) * 1000),
                "network_policy": "deny-all",
                "secrets_passed": False,
            }
        except SandboxExecutionError as exc:
            if not exc.sandbox_id:
                exc.sandbox_id = sandbox_id or ""
            execution_error = exc
        except Exception as exc:
            sandbox_id = sandbox_id or getattr(exc, "sandbox_id", None)
            execution_error = SandboxExecutionError("sandbox_provider_error", sandbox_id=sandbox_id or "")
        finally:
            cleanup_failed = False
            if sandbox_id:
                try:
                    client.sandboxes.terminate(sandbox_id, owner_id=config.workspace_id)
                except Exception:
                    cleanup_failed = True
    if execution_error:
        if cleanup_failed:
            raise SandboxExecutionError("sandbox_cleanup_failed_after_error", sandbox_id=sandbox_id or "") from execution_error
        raise execution_error
    if cleanup_failed:
        raise SandboxExecutionError("sandbox_cleanup_failed", sandbox_id=sandbox_id or "")
    return result

