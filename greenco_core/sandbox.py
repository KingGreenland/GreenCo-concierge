"""OCI/Docker sandbox runner. Never executes generated code on the host.

The configured image must be pre-approved and pinned by digest in deployment.
Container networking is disabled and resource/privilege limits are applied.
"""
from dataclasses import dataclass
from pathlib import Path, PurePosixPath
import os
import re
import shlex
import subprocess
import tempfile
from typing import Sequence
from .coder import validate_proposal_path

@dataclass(frozen=True)
class CommandResult:
    command: tuple[str, ...]
    exit_code: int
    output: str

@dataclass(frozen=True)
class SandboxReport:
    isolated: bool
    test_results: tuple[CommandResult, ...]
    security_result: CommandResult
    dependency_result: CommandResult
    @property
    def tests_passed(self): return bool(self.test_results) and all(x.exit_code == 0 for x in self.test_results)
    @property
    def security_passed(self): return self.security_result.exit_code == 0
    @property
    def dependencies_passed(self): return self.dependency_result.exit_code == 0

class DockerSandbox:
    def __init__(self, *, image: str | None = None, docker_binary: str = "docker",
                 timeout_seconds: int = 240, memory: str = "768m", cpus: str = "1.0"):
        self.image = image or os.getenv("GREENCO_CODER_SANDBOX_IMAGE", "")
        self.docker_binary = docker_binary
        self.timeout_seconds = timeout_seconds
        if not re.fullmatch(r"[1-9][0-9]*(?:m|g)", memory):
            raise ValueError("Memory limit must look like 768m or 2g")
        if not re.fullmatch(r"[0-9]+(?:\\.[0-9]+)?", cpus):
            raise ValueError("CPU limit must be numeric")
        self.memory = memory
        self.cpus = cpus
        if timeout_seconds < 1 or timeout_seconds > 900:
            raise ValueError("Sandbox timeout must be between 1 and 900 seconds")

    def _run(self, root: Path, command: Sequence[str]) -> CommandResult:
        if not command or any(not isinstance(x, str) or "\x00" in x for x in command):
            raise ValueError("Commands must be non-empty argument arrays")
        argv = [self.docker_binary, "run", "--rm", "--network=none", "--read-only",
                "--cap-drop=ALL", "--security-opt=no-new-privileges",
                "--pids-limit=128", "--memory=" + self.memory, "--cpus=" + self.cpus,
                "--user=65532:65532", "--tmpfs=/tmp:rw,noexec,nosuid,size=64m",
                "--mount", "type=bind,src=" + str(root) + ",dst=/workspace,rw",
                "--workdir=/workspace", self.image, *command]
        try:
            completed = subprocess.run(argv, capture_output=True, text=True,
                                       timeout=self.timeout_seconds, check=False)
            output = (completed.stdout + "\n" + completed.stderr)[-12000:]
            return CommandResult(tuple(command), completed.returncode, output)
        except subprocess.TimeoutExpired as exc:
            return CommandResult(tuple(command), 124, "Sandbox command timed out")
        except OSError as exc:
            return CommandResult(tuple(command), 127, "Sandbox unavailable: " + type(exc).__name__)

    def verify(self, files: dict[str, str], test_commands: Sequence[str],
               *, security_command: Sequence[str] = ("python", "-m", "compileall", "-q", "."),
               dependency_command: Sequence[str] = ("python", "-m", "pip", "check")) -> SandboxReport:
        if not self.image or "@sha256:" not in self.image:
            raise RuntimeError("Sandbox disabled: configure an approved container image pinned by SHA-256 digest")
        with tempfile.TemporaryDirectory(prefix="greenco-coder-") as temp:
            root = Path(temp).resolve()
            root.chmod(0o777)
            for relative, content in files.items():
                validate_proposal_path(relative)
                target = root.joinpath(*PurePosixPath(relative).parts)
                target.parent.mkdir(parents=True, exist_ok=True)
                parent = target.parent
                while parent != root.parent:
                    parent.chmod(0o777)
                    if parent == root:
                        break
                    parent = parent.parent
                if root not in target.resolve().parents:
                    raise ValueError("Proposal escaped sandbox workspace")
                target.write_text(content, encoding="utf-8")
            tests = tuple(self._run(root, tuple(shlex.split(command))) for command in test_commands)
            security = self._run(root, security_command)
            dependencies = self._run(root, dependency_command)
            return SandboxReport(True, tests, security, dependencies)
