import contextlib
import io
import unittest
from types import SimpleNamespace

from greenco_core.coder_service import AICoder
from greenco_core.contracts import TaskResult
from greenco_core.creator_coder_service import ProgramCreatorCoderService
from greenco_core.orchestrator import MasterOrchestrator
from greenco_core.policy import Policy
from greenco_core.registry import AgentRegistry
from greenco_core.sandbox import CommandResult, SandboxReport, DockerSandbox


class FixtureProvider:
    capabilities = SimpleNamespace(paid=False)

    def __init__(self):
        self.calls = 0

    def generate(self, **kwargs):
        self.calls += 1
        return {
            "objective": "Create a deterministic disposable Python smoke test",
            "files": {
                "main.py": (
                    "def main():\n"
                    "    print('GreenCo Creator-to-Coder program: PASS')\n"
                    "if __name__ == '__main__':\n"
                    "    main()\n"
                )
            },
            "test_commands": ["python main.py"],
            "dependency_changes": [],
            "risk": "low",
            "rationale": "Controlled, standard-library-only acceptance fixture",
        }


class FixtureSandbox:
    """Executes only the fixed test fixture and never claims isolation."""
    def __init__(self, fail=False):
        self.fail = fail
        self.executed_source = None
        self.output = ""

    def verify(self, files, test_commands, *, dependency_changes=()):
        self.executed_source = files["main.py"]
        security = DockerSandbox._static_security_scan(dict(files))
        if security.exit_code != 0:
            return SandboxReport(
                False,
                (CommandResult(("python", "main.py"), 126, "blocked by static scan", False),),
                security,
                CommandResult(("dependency-review",), 0, "no dependency changes"),
            )
        output = io.StringIO()
        compiled = compile(self.executed_source, "<greenco-fixture>", "exec")
        with contextlib.redirect_stdout(output):
            exec(compiled, {"__name__": "__main__"})
        self.output = output.getvalue()
        exit_code = 1 if self.fail else 0
        return SandboxReport(
            False,
            (CommandResult(("python", "main.py"), exit_code,
                           "fixture failure" if self.fail else self.output),),
            security,
            CommandResult(("dependency-review",), 0, "no dependency changes"),
        )


class ProgramCreatorCoderServiceTests(unittest.TestCase):
    def setUp(self):
        self.registry = AgentRegistry()
        self.master = MasterOrchestrator(registry=self.registry, policy=Policy())
        self.provider = FixtureProvider()
        self.sandbox = FixtureSandbox()
        self.coder = AICoder(provider=self.provider, sandbox=self.sandbox, policy=Policy())
        self.service = ProgramCreatorCoderService(
            coder=self.coder, orchestrator=self.master, registry=self.registry)
        self.service.register()

    def payload(self):
        return {
            "title": "Disposable Creator Coder Acceptance",
            "description": "Create a small Python program that prints a success message and exits cleanly.",
            "objectives": "Verify generated code, run it, and report test evidence.",
            "data_sensitivity": "public",
            "provider_processing_approved": True,
            "model_usage_cost_approved": False,
        }

    def test_creator_master_coder_generate_execute_and_report(self):
        result = self.service.create_and_test(self.payload())
        self.assertEqual(result.creator_plan.mode, "from_scratch")
        self.assertEqual(result.program_plan.request["category"], "custom")
        self.assertEqual(result.task_result.status, "staged")
        self.assertIn("isolated sandbox execution is unverified", result.task_result.summary)
        self.assertEqual(self.provider.calls, 1)
        self.assertIn("GreenCo Creator-to-Coder program: PASS", self.sandbox.executed_source)
        self.assertIn("GreenCo Creator-to-Coder program: PASS", self.sandbox.output)
        self.assertTrue(result.coder_run.verification.tests_passed)
        self.assertTrue(result.coder_run.verification.security_scan_passed)
        self.assertTrue(result.coder_run.verification.dependency_review_passed)
        self.assertFalse(result.coder_run.verification.isolated_execution)

    def test_failed_generated_program_is_not_marked_complete(self):
        self.sandbox.fail = True
        result = self.service.create_and_test(self.payload())
        self.assertEqual(result.task_result.status, "failed")
        self.assertFalse(result.coder_run.verification.tests_passed)

    def test_high_risk_creator_task_is_staged_before_model_generation(self):
        payload = self.payload()
        payload["description"] = "A high-risk production integration task."
        result = self.service.create_and_test(payload)
        self.assertEqual(result.task_result.status, "staged")
        self.assertIn("high-risk task requires explicit human approval", result.task_result.summary.lower())
        self.assertEqual(self.provider.calls, 0)
        self.assertIsNone(result.coder_run)

    def test_external_model_processing_requires_explicit_approval(self):
        payload = self.payload()
        payload["provider_processing_approved"] = False
        with self.assertRaises(PermissionError):
            self.service.create_and_test(payload)
        self.assertEqual(self.provider.calls, 0)

    def test_non_public_data_is_blocked_before_model_call(self):
        payload = self.payload()
        payload["data_sensitivity"] = "confidential"
        with self.assertRaises(PermissionError):
            self.service.create_and_test(payload)
        self.assertEqual(self.provider.calls, 0)


if __name__ == "__main__":
    unittest.main()
