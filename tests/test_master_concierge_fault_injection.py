"""Fault-injection acceptance: Master must detect, repair once, and re-test a flawed program."""
import contextlib
import io
import traceback
import unittest

from greenco_core.contracts import TaskResult
from greenco_core.master_program_creation import MasterProgramCreation
from greenco_core.orchestrator import MasterOrchestrator
from greenco_core.policy import Policy
from greenco_core.registry import AgentRegistry
from greenco_core.render_sandbox_adapter import RenderSandboxAdapter


KNOWN_BUGGY_SOURCE = """def calculate_total(subtotal, tax):
    return subtotal + tax - 1  # injected defect: subtracts one

def main():
    total = calculate_total(3, 4)
    assert total == 7, f"expected 7, got {total}"
    print("FAULT_FIXTURE_PASS")

if __name__ == "__main__":
    main()
"""

REPAIRED_SOURCE = """def calculate_total(subtotal, tax):
    return subtotal + tax

def main():
    total = calculate_total(3, 4)
    assert total == 7, f"expected 7, got {total}"
    print("FAULT_FIXTURE_PASS")

if __name__ == "__main__":
    main()
"""


class DeterministicFaultFixtureRunner:
    """Runs only the test-owned fixture; it is not an isolated sandbox."""

    class SandboxUnavailable(RuntimeError):
        pass

    class SandboxExecutionError(RuntimeError):
        pass

    def __init__(self):
        self.sources = []
        self.exit_codes = []

    def execute_python(self, source, *, on_created=None, should_cancel=None):
        self.sources.append(source)
        sandbox_id = f"fixture-run-{len(self.sources)}"
        if on_created:
            on_created(sandbox_id)
        output = io.StringIO()
        try:
            compiled = compile(source, "<greenCo-fault-fixture>", "exec")
            with contextlib.redirect_stdout(output):
                exec(compiled, {"__name__": "__main__"})
            exit_code = 0
            text = output.getvalue()
            status = "passed"
        except Exception:
            exit_code = 1
            text = traceback.format_exc()
            status = "failed"
        self.exit_codes.append(exit_code)
        return {
            "status": status,
            "exit_code": exit_code,
            "output": text,
            "network_policy": "deny-all",
            "guest_received_render_api_key": False,
            "sandbox_id": sandbox_id,
            "deployment": "disabled",
        }


class MasterConciergeFaultInjectionTests(unittest.TestCase):
    def setUp(self):
        self.registry = AgentRegistry()
        self.master = MasterOrchestrator(registry=self.registry, policy=Policy())
        self.runner = DeterministicFaultFixtureRunner()
        self.adapter = RenderSandboxAdapter(self.runner)
        self.initial_generation_calls = []
        self.repair_calls = []

        def initial_generator(context):
            self.initial_generation_calls.append(context)
            return KNOWN_BUGGY_SOURCE

        def repair_generator(context):
            self.repair_calls.append(context)
            return REPAIRED_SOURCE

        self.pipeline = MasterProgramCreation(
            orchestrator=self.master,
            registry=self.registry,
            source_generator=initial_generator,
            repair_generator=repair_generator,
            sandbox_adapter=self.adapter,
        )
        self.pipeline.register_coder()

    def brief(self):
        return {
            "title": "Disposable arithmetic utility with injected defect",
            "description": (
                "Create a dependency-free Python utility that adds subtotal and tax. "
                "The expected result for 3 plus 4 is 7. Verify the result with an assertion."
            ),
            "category": "custom",
            "languages": ["Python"],
            "data_sensitivity": "public",
        }

    def test_master_detects_known_bug_repairs_once_and_retests(self):
        result = self.pipeline.create_and_test(self.brief())

        self.assertEqual(len(self.initial_generation_calls), 1)
        self.assertEqual(len(self.repair_calls), 1)
        self.assertEqual(result.repair_attempts, 1)
        self.assertEqual(len(self.runner.sources), 2)
        self.assertEqual(self.runner.exit_codes, [1, 0])
        self.assertIn("AssertionError", " ".join(result.initial_failure_details))
        self.assertIn("expected 7, got 6", " ".join(result.initial_failure_details))
        self.assertIn("return subtotal + tax\n", result.source)
        self.assertNotIn("return subtotal + tax - 1", result.source)
        self.assertTrue(result.coder_run.verification.tests_passed)
        self.assertTrue(result.coder_run.verification.security_scan_passed)
        self.assertTrue(result.coder_run.verification.dependency_review_passed)
        self.assertFalse(result.coder_run.verification.isolated_execution)
        self.assertEqual(result.task_result.status, "staged")
        self.assertIn("isolated sandbox execution is unverified", result.task_result.summary)
        self.assertEqual(self.repair_calls[0]["repair_limit"], 1)
        self.assertIn("AssertionError", " ".join(self.repair_calls[0]["verification_failures"]))

    def test_repair_is_bounded_and_failed_retest_stays_failed(self):
        self.pipeline.repair_generator = lambda context: KNOWN_BUGGY_SOURCE
        result = self.pipeline.create_and_test(self.brief())
        self.assertEqual(result.repair_attempts, 1)
        self.assertEqual(len(self.runner.sources), 2)
        self.assertEqual(self.runner.exit_codes, [1, 1])
        self.assertEqual(result.task_result.status, "failed")
        self.assertFalse(result.coder_run.verification.tests_passed)

    def test_security_scan_failure_is_not_sent_through_auto_repair(self):
        self.pipeline.source_generator = lambda context: "import subprocess\nprint('blocked')\n"
        self.pipeline.repair_generator = lambda context: self.fail(
            "Security failures must not be auto-repaired or bypassed"
        )
        result = self.pipeline.create_and_test(self.brief())
        self.assertEqual(result.repair_attempts, 0)
        self.assertEqual(self.runner.sources, [])
        self.assertEqual(result.task_result.status, "failed")
        self.assertFalse(result.coder_run.verification.security_scan_passed)

    def test_no_repair_generator_means_failure_is_reported_not_hidden(self):
        self.pipeline.repair_generator = None
        result = self.pipeline.create_and_test(self.brief())
        self.assertEqual(result.repair_attempts, 0)
        self.assertEqual(self.runner.exit_codes, [1])
        self.assertEqual(result.task_result.status, "failed")


if __name__ == "__main__":
    unittest.main()
