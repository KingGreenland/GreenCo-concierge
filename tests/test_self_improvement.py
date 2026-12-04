import unittest
import self_improvement as agent


class SelfImprovementTests(unittest.TestCase):
    def setUp(self):
        agent.reset_memory_for_tests()

    def test_records_minimal_outcome_and_reports_gaps(self):
        result = agent.record_outcome({
            "domain": "platform_adaptation", "outcome": "blocked",
            "issue": "Native build adapter unavailable",
            "lesson": "Need a supported adapter and authorized SDK access",
        })
        self.assertTrue(result["recorded"])
        report = agent.capability_report()
        item = next(x for x in report["domains"] if x["domain"] == "platform_adaptation")
        self.assertEqual(item["blocked"], 1)
        self.assertEqual(item["gap_score"], 0.667)
        self.assertEqual(report["persistence"], "process_memory_only")
        self.assertFalse(report["durable_learning"])

    def test_persists_only_aggregate_counts_when_store_is_available(self):
        class Store:
            def __init__(self):
                self.counts = {}
            def record(self, domain, outcome):
                self.counts[(domain, outcome)] = self.counts.get((domain, outcome), 0) + 1
            def list_counts(self):
                return dict(self.counts)

        store = Store()
        result = agent.record_outcome({
            "domain": "platform_adaptation", "outcome": "blocked",
            "issue": "Native build adapter unavailable",
            "lesson": "Use an approved adapter",
        }, store=store)
        report = agent.capability_report(store=store)
        item = next(x for x in report["domains"] if x["domain"] == "platform_adaptation")
        self.assertTrue(result["durable"])
        self.assertEqual(result["retention"], "postgresql_aggregate_only")
        self.assertEqual(item["blocked"], 1)
        self.assertEqual(report["persistence"], "postgresql_aggregate_only")
        self.assertFalse(report["raw_learning_text_persisted"])
        self.assertFalse(report["model_training"])

    def test_storage_failure_does_not_claim_signal_was_recorded(self):
        class BrokenStore:
            def record(self, domain, outcome):
                raise RuntimeError("database unavailable")

        with self.assertRaisesRegex(agent.EvolutionRequestError, "event was not recorded"):
            agent.record_outcome({
                "domain": "general", "outcome": "failed",
                "issue": "Build failed", "lesson": "Review dependency",
            }, store=BrokenStore())
        self.assertEqual(agent.capability_report()["signals_in_memory"], 0)

    def test_rejects_sensitive_learning_content(self):
        with self.assertRaises(agent.EvolutionRequestError):
            agent.record_outcome({
                "outcome": "failed", "issue": "API key leaked",
                "lesson": "Do not include secrets", "domain": "general",
            })

    def test_proposal_requires_owner_review_and_never_deploys(self):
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
