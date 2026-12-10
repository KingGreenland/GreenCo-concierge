import unittest
from contextlib import ExitStack
from datetime import datetime, timezone
from unittest.mock import patch
import self_improvement as agent
import database


class SelfImprovementTests(unittest.TestCase):
    def setUp(self):
        agent.reset_memory_for_tests()

    def test_records_minimal_outcome_and_reports_gaps(self):
        with patch.object(database, "database_url", return_value=""):
            result = agent.record_outcome({
                "domain": "platform_adaptation", "outcome": "blocked",
                "issue": "Native build adapter unavailable",
                "lesson": "Need a supported adapter and authorized SDK access",
            })
            report = agent.capability_report()
        self.assertTrue(result["recorded"])
        item = next(x for x in report["domains"] if x["domain"] == "platform_adaptation")
        self.assertEqual(item["blocked"], 1)
        self.assertEqual(item["gap_score"], 0.667)
        self.assertFalse(report["persistence"])

    def test_rejects_sensitive_learning_content(self):
        with self.assertRaises(agent.EvolutionRequestError):
            agent.record_outcome({
                "outcome": "failed", "issue": "API key leaked",
                "lesson": "Do not include secrets", "domain": "general",
            })

    def test_proposal_requires_owner_review_and_never_deploys(self):
        with patch.object(agent, "_ensure_database", return_value=False):
            proposal = agent.propose_improvement({
            "title": "Add a supported build adapter",
            "domain": "platform_adaptation",
            "rationale": "Repeated platform adaptation blockers",
            "proposed_change": "Create an adapter interface and conformance tests",
            })
            self.assertEqual(proposal["status"], "awaiting_owner_review")
            approved = agent.review_proposal(proposal["id"], "approve_for_isolated_build")
            self.assertTrue(approved["execution_authorized"])
            self.assertFalse(approved["deployment_authorized"])

    def test_protected_controls_cannot_be_approved(self):
        with patch.object(agent, "_ensure_database", return_value=False):
            proposal = agent.propose_improvement({
            "title": "Change payment permissions",
            "domain": "integrations",
            "rationale": "Test",
            "proposed_change": "Modify payment authorization",
            "protected_areas": ["payment_controls"],
            })
            self.assertEqual(proposal["status"], "blocked_for_security_review")
            with self.assertRaises(agent.EvolutionRequestError):
                agent.review_proposal(proposal["id"], "approve_for_isolated_build")


    def test_persists_learning_signal_and_reads_durable_gap_report(self):
        stored = {"created_at": datetime.now(timezone.utc)}
        with ExitStack() as stack:
            stack.enter_context(patch.object(database, "database_url", return_value="postgresql://configured"))
            stack.enter_context(patch.object(database, "initialize"))
            stack.enter_context(patch.object(database, "create_agent_learning_signal", return_value=stored))
            stack.enter_context(patch.object(database, "list_agent_learning_signals", return_value=[
                {"domain": "testing", "outcome": "failed"},
                {"domain": "testing", "outcome": "blocked"},
            ]))
            result = agent.record_outcome({
                "domain": "testing", "outcome": "failed",
                "issue": "Browser test failed", "lesson": "Use a stable visibility assertion",
            })
            report = agent.capability_report()
        self.assertEqual(result["retention"], "durable_postgresql")
        self.assertTrue(report["persistence"])
        testing = next(item for item in report["domains"] if item["domain"] == "testing")
        self.assertEqual(testing["observations"], 2)
        self.assertEqual(testing["gap_score"], 0.833)

    def test_persists_proposals_and_owner_review_decisions(self):
        proposal_row = {
            "proposal_id": "persisted-id", "title": "Add test coverage", "domain": "testing",
            "rationale": "Repeated gaps", "proposed_change": "Add integration tests",
            "protected_areas": [], "blocked_areas": [], "status": "awaiting_owner_review",
            "created_at": datetime.now(timezone.utc), "reviewed_at": None,
            "execution_authorized": False, "deployment_authorized": False,
        }
        reviewed_row = dict(proposal_row, status="approved_for_isolated_build",
                            execution_authorized=True, reviewed_at=datetime.now(timezone.utc))
        with ExitStack() as stack:
            stack.enter_context(patch.object(database, "database_url", return_value="postgresql://configured"))
            stack.enter_context(patch.object(database, "initialize"))
            stack.enter_context(patch.object(database, "create_agent_evolution_proposal", return_value=proposal_row))
            stack.enter_context(patch.object(database, "review_agent_evolution_proposal", return_value=reviewed_row))
            created = agent.propose_improvement({
                "title": "Add test coverage", "domain": "testing",
                "rationale": "Repeated gaps", "proposed_change": "Add integration tests",
            })
            reviewed = agent.review_proposal(created["id"], "approve_for_isolated_build")
        self.assertEqual(created["id"], "persisted-id")
        self.assertTrue(reviewed["execution_authorized"])
        self.assertFalse(reviewed["deployment_authorized"])

    def test_configured_but_unavailable_database_fails_closed(self):
        with ExitStack() as stack:
            stack.enter_context(patch.object(database, "database_url", return_value="postgresql://configured"))
            stack.enter_context(patch.object(database, "initialize", side_effect=RuntimeError("unavailable")))
            with self.assertRaises(agent.EvolutionRequestError):
                agent.record_outcome({
                    "domain": "testing", "outcome": "blocked",
                    "issue": "Storage offline", "lesson": "Retry after recovery",
                })

    def test_invalid_outcome_and_domain_rejected(self):
        with self.assertRaises(agent.EvolutionRequestError):
            agent.record_outcome({"outcome": "unknown", "issue": "x", "lesson": "y"})
        with self.assertRaises(agent.EvolutionRequestError):
            agent.propose_improvement({
                "title": "Bad", "domain": "unknown", "rationale": "x",
                "proposed_change": "y",
            })


if __name__ == "__main__":
    unittest.main()
