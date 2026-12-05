import unittest
from types import SimpleNamespace
from unittest.mock import Mock

from greenco_core.contracts import Task
from greenco_core.creator_coder_link import ProgramCreatorCoderLink, CODER_AGENT_ID
from greenco_core.orchestrator import MasterOrchestrator
from greenco_core.policy import Policy
from greenco_core.registry import AgentRegistry
from greenco_core.coder_service import AICoder
from greenco_core.sandbox import SandboxReport, CommandResult


class ProgramCreatorCoderLinkTests(unittest.TestCase):
    def make_link(self):
        provider = Mock()
        provider.capabilities = SimpleNamespace(paid=False)
        provider.generate.return_value = {
            "objective": "Create a tiny hello module",
            "files": {"hello.py": "def hello():\n    return 'hello'\n"},
            "test_commands": ["python -m unittest"],
            "risk": "low",
            "rationale": "Minimal deterministic smoke-test program",
        }
        sandbox = Mock()
        sandbox.verify.return_value = SandboxReport(
            True,
            (CommandResult(("python", "-m", "unittest"), 0, "Ran 1 test: OK"),),
            CommandResult(("security",), 0, "clean"),
            CommandResult(("dependency-review",), 0, "no dependency changes"),
        )
        policy = Policy()
        registry = AgentRegistry()
        orchestrator = MasterOrchestrator(registry=registry, policy=policy)
        coder = AICoder(provider=provider, sandbox=sandbox, policy=policy)
        link = ProgramCreatorCoderLink(
            orchestrator=orchestrator, registry=registry, coder=coder)
        link.register()
        return link, provider, sandbox, registry

    def test_creator_handoff_generates_and_verifies_test_program(self):
        link, provider, sandbox, registry = self.make_link()
        task = Task(
            task_id="creator-smoke-001",
            domain="software-development",
            objective="Create a tiny hello module",
            required_scope="code.propose",
            risk="low",
            budget_limit_usd=0.0,
        )
        result = link.execute(task, repository_context={"project": "isolated test fixture"})
        self.assertEqual(result.task_result.status, "completed")
        self.assertIn("independent human review", result.task_result.summary)
        self.assertIsNotNone(result.coder_run)
        self.assertTrue(result.coder_run.verification.tests_passed)
        self.assertTrue(result.coder_run.verification.isolated_execution)
        provider.generate.assert_called_once()
        sandbox.verify.assert_called_once()
        self.assertEqual(registry.eligible("software-development", "code.propose")[0].agent_id,
                         CODER_AGENT_ID)

    def test_creator_handoff_rejects_wrong_domain_or_scope(self):
        link, _, sandbox, _ = self.make_link()
        task = Task(
            task_id="creator-smoke-002",
            domain="finance",
            objective="Do unrelated work",
            required_scope="read",
            risk="low",
            budget_limit_usd=0.0,
        )
        result = link.execute(task)
        self.assertEqual(result.task_result.status, "blocked")
        sandbox.verify.assert_not_called()

    def test_creator_handoff_is_blocked_by_master_policy(self):
        provider = Mock()
        provider.capabilities = SimpleNamespace(paid=False)
        provider.generate.return_value = {
            "objective": "Create module",
            "files": {"hello.py": "VALUE = 1"},
            "test_commands": ["python -m unittest"],
            "risk": "low",
        }
        sandbox = Mock()
        policy = Policy()
        registry = AgentRegistry()
        orchestrator = MasterOrchestrator(registry=registry, policy=policy)
        coder = AICoder(provider=provider, sandbox=sandbox, policy=policy)
        link = ProgramCreatorCoderLink(orchestrator=orchestrator, registry=registry, coder=coder)
        link.register()
        task = Task(
            task_id="creator-smoke-003",
            domain="software-development",
            objective="Create module",
            required_scope="code.propose",
            risk="high",
            budget_limit_usd=0.0,
        )
        result = link.execute(task)
        self.assertEqual(result.task_result.status, "staged")
        provider.generate.assert_not_called()
        sandbox.verify.assert_not_called()


if __name__ == "__main__":
    unittest.main()
