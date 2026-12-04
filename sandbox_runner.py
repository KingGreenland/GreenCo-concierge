"""Fail-closed Docker execution adapter for disposable program tests.

The web application must not execute generated code in-process. This adapter runs
only when an operator has provisioned Docker, a locally cached digest-pinned image,
and explicitly enabled the isolated worker. The container receives no network,
no host filesystem, no Linux capabilities, a read-only root, and strict limits.
"""
from __future__ import annotations

import hashlib
import os
import re
import shutil
import subprocess
import tempfile
from pathlib import Path

MAX_SOURCE_BYTES = 100_000
MAX_OUTPUT_BYTES = 64_000
MAX_RUNTIME_SECONDS = 20
PINNED_IMAGE = re.compile(r"^[A-Za-z0-9._/-]+@sha256:[a-f0-9]{64}$")


class SandboxUnavailable(RuntimeError):
    pass


class SandboxExecutionError(RuntimeError):
    pass


def status() -> dict:
    image = os.environ.get("SANDBOX_DOCKER_IMAGE", "").strip()
    docker_ready = bool(shutil.which("docker") and PINNED_IMAGE.fullmatch(image))
    enabled = os.environ.get("PROGRAM_SANDBOX_ENABLED", "").strip().lower() == "true"
    return {
        "configured": docker_ready,
        "enabled": enabled and docker_ready,
        "runtime": "docker",
        "network_access": False,
        "host_filesystem_access": False,
        "requires_digest_pinned_image": True,
        "execution_enabled": enabled and docker_ready,
    }


def execute_python(source: str, *, timeout: int = MAX_RUNTIME_SECONDS) -> dict:
    """Execute one Python file in a disposable, no-network, resource-limited container."""
    current = status()
    if not current["enabled"]:
        raise SandboxUnavailable("Isolated execution is disabled or its digest-pinned Docker runtime is unavailable.")
    if not isinstance(source, str) or not source.strip():
        raise SandboxExecutionError("Source code is required.")
    encoded = source.encode("utf-8")
    if len(encoded) > MAX_SOURCE_BYTES:
        raise SandboxExecutionError("Source code exceeds the sandbox size limit.")
    if not isinstance(timeout, int) or timeout < 1 or timeout > MAX_RUNTIME_SECONDS:
        raise SandboxExecutionError("Execution timeout is outside the permitted range.")
    image = os.environ["SANDBOX_DOCKER_IMAGE"].strip()
    docker = shutil.which("docker")
    with tempfile.TemporaryDirectory(prefix="greenco-sandbox-") as tmp:
        workspace = Path(tmp)
        (workspace / "main.py").write_bytes(encoded)
        command = [
            docker, "run", "--rm", "--pull=never", "--network=none",
            "--read-only", "--user=65534:65534", "--memory=192m",
            "--cpus=0.5", "--pids-limit=32", "--cap-drop=ALL",
            "--security-opt=no-new-privileges", "--tmpfs", "/tmp:rw,noexec,nosuid,size=8m",
            "--mount", f"type=bind,src={workspace},dst=/workspace,readonly",
            "--workdir", "/workspace", image, "python", "-I", "-B", "/workspace/main.py",
        ]
        try:
            completed = subprocess.run(
                command, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE,
                stderr=subprocess.PIPE, timeout=timeout, check=False, shell=False,
            )
        except subprocess.TimeoutExpired:
            raise SandboxExecutionError("Program exceeded the sandbox time limit.") from None
        except OSError:
            raise SandboxUnavailable("The isolated Docker runtime could not be started.") from None
        stdout = completed.stdout[:MAX_OUTPUT_BYTES].decode("utf-8", "replace")
        stderr = completed.stderr[:MAX_OUTPUT_BYTES].decode("utf-8", "replace")
        return {
            "status": "passed" if completed.returncode == 0 else "failed",
            "exit_code": completed.returncode,
            "stdout": stdout,
            "stderr": stderr,
            "source_sha256": hashlib.sha256(encoded).hexdigest(),
            "network_access": False,
            "host_filesystem_access": False,
            "container_removed_after_run": True,
        }
