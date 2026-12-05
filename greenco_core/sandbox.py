"""OCI/Docker sandbox runner. Generated code is never executed on the host."""
from dataclasses import dataclass
from pathlib import Path, PurePosixPath
import ast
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
    launched: bool = True

@dataclass(frozen=True)
class SandboxReport:
    isolated: bool
    test_results: tuple[CommandResult, ...]
    security_result: CommandResult
    dependency_result: CommandResult
    @property
    def tests_passed(self):
        return bool(self.test_results) and all(x.exit_code == 0 for x in self.test_results)
    @property
    def security_passed(self):
        return self.security_result.exit_code == 0
    @property
    def dependencies_passed(self):
        return self.dependency_result.exit_code == 0

class DockerSandbox:
    def __init__(self, *, image: str | None = None, docker_binary: str = "docker",
                 timeout_seconds: int = 240, memory: str = "768m", cpus: str = "1.0"):
        self.image = image or os.getenv("GREENCO_CODER_SANDBOX_IMAGE", "")
        self.docker_binary = docker_binary
        self.timeout_seconds = timeout_seconds
        if not re.fullmatch(r"[1-9][0-9]*(?:m|g)", memory):
            raise ValueError("Memory limit must look like 768m or 2g")
        if not re.fullmatch(r"[0-9]+(?:\.[0-9]+)?", cpus):
            raise ValueError("CPU limit must be numeric")
        self.memory, self.cpus = memory, cpus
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
            return CommandResult(tuple(command), completed.returncode, output, completed.returncode not in {125, 126, 127})
        except subprocess.TimeoutExpired:
            return CommandResult(tuple(command), 124, "Sandbox command timed out")
        except OSError as exc:
            return CommandResult(tuple(command), 127, "Sandbox unavailable: " + type(exc).__name__, False)

    @staticmethod
    def _static_security_scan(files: dict[str, str]) -> CommandResult:
        findings = []
        dangerous_imports = {"subprocess", "socket", "ctypes", "pickle", "marshal", "pty"}
        dangerous_calls = {"eval", "exec", "system", "popen"}
        for relative, source in files.items():
            if not relative.endswith(".py"):
                continue
            try:
                tree = ast.parse(source, filename=relative)
            except SyntaxError as exc:
                findings.append(f"{relative}: syntax error at line {exc.lineno}")
                continue
            for node in ast.walk(tree):
                if isinstance(node, ast.Import):
                    for alias in node.names:
                        if alias.name.split(".")[0] in dangerous_imports:
                            findings.append(f"{relative}: restricted import {alias.name}")
                elif isinstance(node, ast.ImportFrom) and node.module:
                    if node.module.split(".")[0] in dangerous_imports:
                        findings.append(f"{relative}: restricted import {node.module}")
                elif isinstance(node, ast.Call):
                    name = node.func.id if isinstance(node.func, ast.Name) else (
                        node.func.attr if isinstance(node.func, ast.Attribute) else "")
                    if name in dangerous_calls:
                        findings.append(f"{relative}: restricted call {name}")
        return CommandResult(("greenco-static-security-scan",), 1 if findings else 0,
                             "\n".join(findings) if findings else "Static Python security scan passed")

    def verify(self, files: dict[str, str], test_commands: Sequence[str],
               *, dependency_changes: Sequence[str] = ()) -> SandboxReport:
        if not self.image or "@sha256:" not in self.image:
            raise RuntimeError("Sandbox disabled: configure an approved container image pinned by SHA-256 digest")
        with tempfile.TemporaryDirectory(prefix="greenco-coder-") as temp:
            root = Path(temp).resolve()
            root.chmod(0o777)
            for relative, source in files.items():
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
                target.write_text(source, encoding="utf-8")
            tests = tuple(self._run(root, tuple(shlex.split(command))) for command in test_commands)
            security = self._static_security_scan(files)
            if dependency_changes:
                dependencies = CommandResult(("dependency-review",), 1,
                    "Dependency changes require independent version, license, and lockfile review")
            else:
                dependencies = CommandResult(("dependency-review",), 0,
                    "No dependency changes proposed; no package installation performed")
            isolated = bool(tests) and all(result.launched for result in tests)
            return SandboxReport(isolated, tests, security, dependencies)
