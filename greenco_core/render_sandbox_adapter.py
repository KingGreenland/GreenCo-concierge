"""Render Sandbox adapter for the unified Concierge AI Coder.

Uses the Concierge's existing disposable Render microVM runner rather than
introducing a second sandbox product. Only a single main.py smoke-test artifact
is accepted in this initial integration.
"""
from __future__ import annotations

from .sandbox import CommandResult, DockerSandbox, SandboxReport


class RenderSandboxAdapter:
    def __init__(self, runner_module=None, *, on_created=None, should_cancel=None):
        self.trusted_runtime = runner_module is None
        if runner_module is None:
            import sandbox_runner as runner_module
        self.runner = runner_module
        self.on_created = on_created
        self.should_cancel = should_cancel
        self.last_result = None

    def verify(self, files, test_commands, *, dependency_changes=()):
        self.last_result = None
        if set(files) != {"main.py"}:
            raise ValueError("Initial Concierge Coder integration accepts exactly one main.py file")
        if tuple(test_commands) != ("python main.py",):
            raise ValueError("Initial Concierge Coder integration uses the fixed python main.py test")
        security = DockerSandbox._static_security_scan(dict(files))
        if security.exit_code != 0:
            return SandboxReport(
                False,
                (CommandResult(("python", "main.py"), 126, "Blocked by static security scan", False),),
                security,
                CommandResult(("dependency-review",), 0, "No dependency changes proposed"),
            )
        if dependency_changes:
            return SandboxReport(
                False,
                (CommandResult(("python", "main.py"), 126, "Dependency changes require separate review", False),),
                security,
                CommandResult(("dependency-review",), 1,
                              "Dependency changes require independent version, license and lockfile review"),
            )
        try:
            result = self.runner.execute_python(
                files["main.py"], on_created=self.on_created,
                should_cancel=self.should_cancel,
            )
        except (self.runner.SandboxUnavailable, self.runner.SandboxExecutionError) as exc:
            message = type(exc).__name__ + ": " + str(exc)
            return SandboxReport(
                False,
                (CommandResult(("python", "main.py"), 127, message, False),),
                security,
                CommandResult(("dependency-review",), 0, "No dependency changes proposed"),
            )
        if not isinstance(result, dict):
            raise TypeError("Render sandbox runner returned an invalid result")
        self.last_result = result
        exit_code = result.get("exit_code")
        if not isinstance(exit_code, int) or isinstance(exit_code, bool):
            exit_code = 127
        output = str(result.get("output", ""))[:12_000]
        launched = bool(result.get("sandbox_id"))
        isolated = (
            self.trusted_runtime
            and launched
            and result.get("network_policy") == "deny-all"
            and result.get("guest_received_render_api_key") is False
            and result.get("deployment") == "disabled"
            and result.get("status") in {"passed", "failed"}
        )
        test = CommandResult(("python", "main.py"), exit_code, output, launched)
        return SandboxReport(
            isolated,
            (test,),
            security,
            CommandResult(("dependency-review",), 0, "No dependency changes proposed"),
        )
