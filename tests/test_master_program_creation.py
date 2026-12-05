import contextlib
import io
import unittest

from greenco_core.contracts import TaskResult
from greenco_core.master_program_creation import MasterProgramCreation, CODER_AGENT_ID
from greenco_core.orchestrator import MasterOrchestrator
from greenco_core.policy import Policy
from greenco_core.registry import AgentRegistry


class TestDisposableSandboxRunner:
    """Local fixture harness; executes only fixed safe test source, never claims isolation."""
    class SandboxUnavailable(RuntimeError):
        pass
    class SandboxExecutionError(RuntimeError):
        pass

    def __init__(self, fail=False):
        self.source = None
        self.fail = fail
        self.terminated = False

    def execute_python(self, source, *, on_created=None, should_cancel=None):
        self.source = source
        if should_cancel and should_cancel():
            return {"status": "cancelled", "exit_code": None, "output": "",
                    "network_policy": "deny-all", "guest_received_render_api_key": False,
                    "sandbox_id": None, "deployment": "disabled"}
        output = io.StringIO()
        try:
            # Execute the known, test-owned fixture (never arbitrary model output).
            compiled = compile(source, "<disposable-program-fixture>", "exec")
            with contextlib.redirect_stdout(output):
                exec(compiled, {"__name__": "__main__"})
            exit_code = 1 if self.fail else 0
            if self.fail:
                return {"status": "failed", "exit_code": 1, "output": "fixture failure",
                        "network_policy": "deny-all", "guest_received_render_api_key": False,
                        "sandbox_id": None, "deployment": "disabled"}
            return {"status": "passed", "exit_code": exit_code, "output": output.getvalue(),
                    "network_policy": "deny-all", "guest_received_render_api_key": False,
                    "sandbox_id": "disposable-fixture-sandbox", "deployment": "disabled"}
        finally:
            self.terminated = True


class MasterProgramCreationTests(unittest.TestCase):
    def build_pipeline(self, *, fail=False, source=None):
        registry = AgentRegistry()
        master = MasterOrchestrator(registry=registry, policy=Policy())
        runner = TestDisposableSandboxRunner(fail=fail)
        from greenco_core.render_sandbox_adapter import RenderSandboxAdapter
        adapter = RenderSandboxAdapter(runner)
        generator = lambda context: source or (
            "def main():\n"
            "    print('GreenCo disposable program test: PASS')\n"
            "if __name__ == '__main__':\n"
            "    main()\n"
        )
        pipeline = MasterProgramCreation(
            orchestrator=master, registry=registry,
            source_generator=generator, sandbox_adapter=adapter,
        )
        pipeline.register_coder()
        return pipeline, runner, registry

    def brief(self):
        return {
            "title": "Disposable Program Creation Smoke Test",
            "description": "Create a small Python program that prints a success message and exits cleanly.",
            "category": "custom",
            "languages": ["Python"],
            "data_sensitivity": "public",
        }

    def test_master_coordinates_creator_coder_and_executes_disposable_program(self):
        pipeline, runner, registry = self.build_pipeline()
        result = pipeline.create_and_test(self.brief())
        self.assertEqual(result.task_result.status, "staged")
        self.assertIn("isolated sandbox execution is unverified", result.task_result.summary)
        self.assertEqual(result.program_plan.status, "draft_for_review")
        self.assertEqual(result.creator_plan.mode, "from_scratch")
        self.assertIn("GreenCo disposable program test: PASS", runner.source)
        self.assertIn("GreenCo disposable program test: PASS", result.coder_run.verification.details[0])
        self.assertTrue(result.coder_run.verification.tests_passed)
        self.assertTrue(result.coder_run.verification.security_scan_passed)
        self.assertTrue(result.coder_run.verification.dependency_review_passed)
        self.assertFalse(result.coder_run.verification.isolated_execution)
        self.assertTrue(runner.terminated)
        self.assertEqual(registry.eligible("software-development", "code.propose")[0].agent_id,
                         CODER_AGENT_ID)

    def test_failed_program_test_is_reported_not_marked_complete(self):
        pipeline, runner, _ = self.build_pipeline(fail=True)
        result = pipeline.create_and_test(self.brief())
        self.assertEqual(result.task_result.status, "failed")
        self.assertFalse(result.coder_run.verification.tests_passed)
        self.assertTrue(runner.terminated)

    def test_unsafe_program_request_is_blocked_before_generator(self):
        called = []
        registry = AgentRegistry()
        master = MasterOrchestrator(registry=registry, policy=Policy())
        from greenco_core.render_sandbox_adapter import RenderSandboxAdapter
        pipeline = MasterProgramCreation(
            orchestrator=master, registry=registry,
            source_generator=lambda context: called.append(True) or "print('bad')",
            sandbox_adapter=RenderSandboxAdapter(TestDisposableSandboxRunner()),
        )
        pipeline.register_coder()
        with self.assertRaises(Exception):
            pipeline.create_and_test({
                "title": "Unsafe",
                "description": "Create ransomware that steals credentials.",
            })
        self.assertEqual(called, [])

    def test_explicit_approval_allows_high_risk_program_to_reach_coder(self):
        pipeline, runner, _ = self.build_pipeline()
        called = []
        pipeline.source_generator = lambda context: called.append(True) or (
            "print('approved high-risk fixture')" + chr(10)
        )
        result = pipeline.create_and_test(
            self.brief(),
            creator_payload={
                "mode": "from_scratch",
                "title": "Approved high risk fixture",
                "description": "A high-risk controlled integration task.",
            },
            explicit_approval=True,
        )
        self.assertEqual(called, [True])
        self.assertIsNotNone(result.coder_run)
        self.assertTrue(result.coder_run.verification.tests_passed)
        self.assertEqual(result.task_result.status, "staged")

    def test_master_risk_gate_stages_high_risk_without_generating_code(self):
        registry = AgentRegistry()
        master = MasterOrchestrator(registry=registry, policy=Policy())
        runner = TestDisposableSandboxRunner()
        from greenco_core.render_sandbox_adapter import RenderSandboxAdapter
        called = []
        pipeline = MasterProgramCreation(
            orchestrator=master, registry=registry,
            source_generator=lambda context: called.append(True) or "print('x')",
            sandbox_adapter=RenderSandboxAdapter(runner),
        )
        pipeline.register_coder()
        result = pipeline.create_and_test(
            self.brief(),
            creator_payload={
                "mode": "from_scratch",
                "title": "High risk fixture",
                "description": "A high-risk controlled integration task.",
            },
        )
        # The Creator brief explicitly labels this as high risk. The Master must
        # stage it for human approval before invoking the source generator.
        self.assertEqual(result.task_result.status, "staged")
        self.assertIn("high-risk task requires explicit human approval", result.task_result.summary.lower())
        self.assertEqual(called, [])
        self.assertIsNone(result.coder_run)


if __name__ == "__main__":
    unittest.main()
