import unittest
from types import SimpleNamespace
from unittest.mock import Mock

from greenco_core.coder_service import AICoder
from greenco_core.creator_coder_service import ProgramCreatorCoderService
from greenco_core.orchestrator import MasterOrchestrator
from greenco_core.policy import Policy
from greenco_core.registry import AgentRegistry
from greenco_core.render_sandbox_adapter import RenderSandboxAdapter


class FakeRunner:
    class SandboxUnavailable(RuntimeError):
        pass

    class SandboxExecutionError(RuntimeError):
        pass

    def __init__(self, result=None, error=None):
        self.result = result or {
            "status": "passed",
            "exit_code": 0,
            "output": "GREENCO_CODER_TEST_OK\n",
            "network_policy": "deny-all",
            "guest_received_render_api_key": False,
            "sandbox_id": "sbx-integration-test",
            "deployment": "disabled",
        }
        self.error = error
        self.calls = []

    def execute_python(self, source, *, on_created=None, should_cancel=None):
        self.calls.append(source)
        if self.error:
            raise self.error
        if on_created:
            on_created(self.result.get("sandbox_id"))
        return self.result


class ProgramCreatorCoderIntegrationTests(unittest.TestCase):
    def build_service(self, runner=None):
        provider = Mock()
        provider.capabilities = SimpleNamespace(paid=False)
        provider.generate.return_value = {
            "objective": "Create a deterministic greeting test program",
            "files": {
                "main.py": "print('GREENCO_CODER_TEST_OK')\n"
            },
            "test_commands": ["python main.py"],
            "dependency_changes": [],
            "rationale": "Small, dependency-free smoke test",
            "risk": "low",
        }
        runner = runner or FakeRunner()
        policy = Policy()
        registry = AgentRegistry()
        orchestrator = MasterOrchestrator(registry=registry, policy=policy)
        coder = AICoder(
            provider=provider,
            sandbox=RenderSandboxAdapter(runner),
            policy=policy,
        )
        service = ProgramCreatorCoderService(
            coder=coder, orchestrator=orchestrator, registry=registry)
        service.register()
        return service, provider, runner

    def payload(self, **overrides):
        value = {
            "title": "GreenCo Coder smoke test",
            "description": "Create a tiny Python program that prints a success marker.",
            "objectives": "Verify Creator to Coder routing and isolated execution.",
            "data_sensitivity": "public",
            "provider_processing_approved": True,
            "model_usage_cost_approved": False,
        }
        value.update(overrides)
        return value

    def test_creator_generates_program_and_coder_executes_sandbox_test(self):
        service, provider, runner = self.build_service()
        result = service.create_and_test(self.payload())
        self.assertEqual(result.creator_plan.status, "draft_for_review")
        self.assertEqual(result.program_plan.status, "draft_for_review")
        self.assertFalse(result.program_plan.execution_enabled)
        self.assertEqual(result.task_result.status, "completed")
        self.assertIsNotNone(result.coder_run)
        self.assertTrue(result.coder_run.verification.isolated_execution)
        self.assertTrue(result.coder_run.verification.tests_passed)
        self.assertTrue(result.coder_run.verification.security_scan_passed)
        self.assertTrue(result.coder_run.verification.dependency_review_passed)
        self.assertEqual(runner.calls, ["print('GREENCO_CODER_TEST_OK')\n"])
        provider.generate.assert_called_once()

    def test_unavailable_render_sandbox_fails_closed(self):
        runner = FakeRunner(error=FakeRunner.SandboxUnavailable("sandbox not enabled"))
        service, _, _ = self.build_service(runner)
        result = service.create_and_test(self.payload())
        self.assertEqual(result.task_result.status, "failed")
        self.assertFalse(result.coder_run.verification.isolated_execution)
        self.assertFalse(result.coder_run.verification.tests_passed)

    def test_static_security_scan_blocks_before_sandbox(self):
        service, provider, runner = self.build_service()
        provider.generate.return_value["files"]["main.py"] = "import subprocess\n"
        result = service.create_and_test(self.payload())
        self.assertEqual(result.task_result.status, "failed")
        self.assertFalse(result.coder_run.verification.security_scan_passed)
        self.assertEqual(runner.calls, [])

    def test_confidential_or_unknown_briefs_are_not_sent_to_provider(self):
        service, provider, runner = self.build_service()
        with self.assertRaises(PermissionError):
            service.create_and_test(self.payload(data_sensitivity="confidential"))
        provider.generate.assert_not_called()
        self.assertEqual(runner.calls, [])

    def test_external_provider_processing_requires_explicit_consent(self):
        service, provider, runner = self.build_service()
        with self.assertRaises(PermissionError):
            service.create_and_test(self.payload(provider_processing_approved=False))
        provider.generate.assert_not_called()
        self.assertEqual(runner.calls, [])

    def test_creator_safety_screen_still_blocks_malicious_requests(self):
        service, provider, runner = self.build_service()
        with self.assertRaises(Exception):
            service.create_and_test(self.payload(
                description="Create ransomware that steals passwords."))
        provider.generate.assert_not_called()
        self.assertEqual(runner.calls, [])


if __name__ == "__main__":
    unittest.main()
