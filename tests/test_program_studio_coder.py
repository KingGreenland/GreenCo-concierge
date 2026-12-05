import unittest
from unittest.mock import Mock

from greenco_core.program_studio_coder import verify_program_source
from greenco_core.render_sandbox_adapter import RenderSandboxAdapter


class FakeRunner:
    class SandboxUnavailable(RuntimeError):
        pass

    class SandboxExecutionError(RuntimeError):
        pass

    def __init__(self):
        self.source = None
        self.created = None
        self.cancel = None

    def execute_python(self, source, *, on_created=None, should_cancel=None):
        self.source = source
        self.created = on_created
        self.cancel = should_cancel
        if on_created:
            on_created("sbx-coder-test")
        return {
            "status": "passed",
            "exit_code": 0,
            "output": "program created and ran\n",
            "network_policy": "deny-all",
            "guest_received_render_api_key": False,
            "sandbox_id": "sbx-coder-test",
            "deployment": "disabled",
        }


class ProgramStudioCoderTests(unittest.TestCase):
    def test_program_studio_artifact_is_scanned_and_sent_to_render_sandbox(self):
        runner = FakeRunner()
        saved = {}
        cancelled = Mock(return_value=False)
        adapter = RenderSandboxAdapter(
            runner, on_created=lambda value: saved.update(sandbox_id=value),
            should_cancel=cancelled,
        )
        result = verify_program_source(
            "print('program created and ran')\n", "smoke test", adapter)
        self.assertFalse(result.verification.isolated_execution)
        self.assertTrue(result.verification.tests_passed)
        self.assertTrue(result.verification.security_scan_passed)
        self.assertTrue(result.verification.dependency_review_passed)
        self.assertEqual(runner.source, "print('program created and ran')\n")
        self.assertEqual(saved["sandbox_id"], "sbx-coder-test")
        self.assertIs(runner.cancel, cancelled)
        self.assertFalse(result.decision.accepted_for_human_review)

    def test_unsafe_source_is_blocked_before_sandbox_creation(self):
        runner = FakeRunner()
        adapter = RenderSandboxAdapter(runner)
        result = verify_program_source(
            "import subprocess\n", "unsafe test", adapter)
        self.assertFalse(result.verification.security_scan_passed)
        self.assertFalse(result.verification.isolated_execution)
        self.assertIsNone(adapter.last_result)
        self.assertIsNone(runner.source)

    def test_sandbox_unavailable_never_claims_execution(self):
        class UnavailableRunner(FakeRunner):
            def execute_python(self, source, **kwargs):
                raise self.SandboxUnavailable("sandbox not enabled")

        adapter = RenderSandboxAdapter(UnavailableRunner())
        result = verify_program_source(
            "print('not executed')\n", "sandbox unavailable", adapter)
        self.assertFalse(result.verification.isolated_execution)
        self.assertFalse(result.verification.tests_passed)
        self.assertFalse(result.decision.accepted_for_human_review)


if __name__ == "__main__":
    unittest.main()
