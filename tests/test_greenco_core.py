import unittest

from greenco_core.contracts import AgentProfile, Task, TaskResult
from greenco_core.orchestrator import MasterOrchestrator
from greenco_core.policy import Policy
from greenco_core.registry import AgentRegistry
from greenco_core.coder import CodeProposal, VerificationReport, evaluate_code_proposal

class GreenCoCoreTests(unittest.TestCase):
    def setUp(self):
        self.registry = AgentRegistry()
        self.registry.register(AgentProfile(
            agent_id="software-coordinator", name="Software Coordinator",
            domains=frozenset({"software"}), scopes=frozenset({"read", "code.propose"}),
            max_concurrency=1,
        ))
        self.master = MasterOrchestrator(self.registry, Policy())

    def test_safe_task_is_staged_for_eligible_agent(self):
        result = self.master.stage(Task("task-1", "software", "Review module", "read"))
        self.assertEqual(result.status, "staged")
        self.assertIn("software-coordinator", result.summary)

    def test_paid_provider_denied_by_default(self):
        task = Task("task-2", "research", "Search current market", "read", budget_limit_usd=1)
        result = self.master.stage(task, estimated_cost_usd=0.25)
        self.assertEqual(result.status, "blocked")
        self.assertIn("disabled", result.summary)

    def test_high_risk_requires_human_approval(self):
        task = Task("task-3", "software", "Review sensitive release plan", "read", "high")
        result = self.master.stage(task)
        self.assertEqual(result.status, "staged")
        self.assertIn("approval", result.summary)

    def test_worker_runs_only_after_policy_and_registry_checks(self):
        task = Task("task-4", "software", "Inspect code", "read", budget_limit_usd=0)
        result = self.master.run_with(
            task, "software-coordinator",
            lambda current: TaskResult(current.task_id, "completed", "Inspection complete"),
        )
        self.assertEqual(result.status, "completed")

    def test_worker_rejects_cost_overrun(self):
        task = Task("task-5", "software", "Inspect code", "read", budget_limit_usd=0)
        result = self.master.run_with(
            task, "software-coordinator",
            lambda current: TaskResult(current.task_id, "completed", "done", cost_usd=0.01),
        )
        self.assertEqual(result.status, "blocked")

    def test_unknown_or_out_of_scope_agent_is_blocked(self):
        task = Task("task-6", "finance", "Analyze ledger", "finance.read")
        result = self.master.run_with(task, "software-coordinator", lambda _: None)
        self.assertEqual(result.status, "blocked")

    def test_coder_requires_isolated_tests_security_and_dependency_review(self):
        proposal = CodeProposal("change-1", "Add a module", {"module.py": "VALUE = 1"}, ("python -m unittest",))
        report = VerificationReport(True, True, True, False)
        decision = evaluate_code_proposal(proposal, report, human_review_approved=True)
        self.assertFalse(decision.accepted_for_human_review)
        self.assertIn("isolated", " ".join(decision.reasons))

    def test_coder_never_self_approves(self):
        proposal = CodeProposal("change-2", "Add a module", {"module.py": "VALUE = 1"}, ("python -m unittest",))
        report = VerificationReport(True, True, True, True)
        decision = evaluate_code_proposal(proposal, report)
        self.assertFalse(decision.accepted_for_human_review)
        self.assertIn("human code review", " ".join(decision.reasons))

    def test_coder_proposal_path_traversal_rejected(self):
        with self.assertRaises(ValueError):
            CodeProposal("change-3", "Bad path", {"../outside.py": "x"}, ("python -m unittest",))

if __name__ == "__main__":
    unittest.main()
