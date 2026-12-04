import unittest
import self_improvement as agent


def valid_proposal(**overrides):
    data = {
        "title": "Add a supported build adapter",
        "domain": "platform_adaptation",
        "rationale": "Repeated platform adaptation blockers were observed in test projects.",
        "proposed_change": "Create an adapter interface and conformance tests.",
        "evidence": ["Test run CI-101: adapter unavailable", "Project issue REF-12"],
        "affected_areas": ["platform_adaptation"],
        "risk_level": "medium",
        "reversible": True,
        "tests_required": ["unit tests", "security tests", "integration tests"],
        "rollback_plan": "Revert the isolated branch and restore the previous adapter registry.",
    }
    data.update(overrides)
    return data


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
        self.assertFalse(report["persistence"])
        self.assertTrue(report["governance"])
        self.assertFalse(report["automatic_canary_release"])

    def test_rejects_sensitive_learning_content(self):
        with self.assertRaises(agent.EvolutionRequestError):
            agent.record_outcome({
                "outcome": "failed", "issue": "API key leaked",
                "lesson": "Do not include secrets", "domain": "general",
            })

    def test_proposal_requires_owner_review_tests_and_never_deploys(self):
        proposal = agent.propose_improvement(valid_proposal())
        self.assertEqual(proposal["status"], "awaiting_owner_review")
        self.assertFalse(proposal["execution_authorized"])
        approved = agent.review_proposal(
            proposal["id"], "approve_for_isolated_build",
            actor="owner@greenco.example", tests_passed=True,
            rationale="Required unit, security and integration tests passed."
        )
        self.assertEqual(approved["status"], "approved_for_isolated_build")
        self.assertTrue(approved["execution_authorized"])
        self.assertTrue(approved["governance_decision"]["human_approval_recorded"])
        self.assertFalse(approved["deployment_authorized"])

    def test_proposal_requires_evidence_tests_and_rollback(self):
        for changes in (
            {"evidence": []},
            {"tests_required": []},
            {"rollback_plan": ""},
        ):
            with self.subTest(changes=changes), self.assertRaises(agent.EvolutionRequestError):
                agent.propose_improvement(valid_proposal(**changes))

    def test_approval_requires_tests_passed(self):
        proposal = agent.propose_improvement(valid_proposal())
        with self.assertRaisesRegex(agent.EvolutionRequestError, "tests pass"):
            agent.review_proposal(
                proposal["id"], "approve_for_isolated_build",
                actor="owner@greenco.example", tests_passed=False,
                rationale="Approval requested before tests."
            )

    def test_proposal_author_cannot_approve_own_change(self):
        proposal = agent.propose_improvement(valid_proposal())
        with self.assertRaisesRegex(agent.EvolutionRequestError, "cannot approve"):
            agent.review_proposal(
                proposal["id"], "approve_for_isolated_build",
                actor="agent:self-improvement", tests_passed=True,
                rationale="Self approval must be blocked."
            )

    def test_protected_controls_cannot_be_approved(self):
        proposal = agent.propose_improvement(valid_proposal(
            title="Change payment permissions",
            protected_areas=["payment_controls"],
            affected_areas=["payments"],
        ))
        self.assertEqual(proposal["status"], "blocked_for_security_review")
        with self.assertRaises(agent.EvolutionRequestError):
            agent.review_proposal(
                proposal["id"], "approve_for_isolated_build",
                actor="owner@greenco.example", tests_passed=True,
                rationale="Protected-area changes require a separate security process."
            )

    def test_canary_eligibility_is_report_only_and_requires_owner_pre_authorization(self):
        proposal = agent.propose_improvement(valid_proposal(
            risk_level="low", reversible=True, affected_areas=["documentation"]
        ))
        agent.review_proposal(
            proposal["id"], "approve_for_isolated_build",
            actor="owner@greenco.example", tests_passed=True,
            rationale="Low-risk isolated build approved after tests."
        )
        blocked = agent.canary_eligibility(
            proposal["id"], tests_passed=True, monitoring_ready=True,
            rollback_verified=True, owner_pre_authorized=False
        )
        self.assertFalse(blocked["eligible"])
        allowed = agent.canary_eligibility(
            proposal["id"], tests_passed=True, monitoring_ready=True,
            rollback_verified=True, owner_pre_authorized=True
        )
        self.assertTrue(allowed["eligible"])
        self.assertFalse(allowed["release_executed"])
        self.assertFalse(allowed["deployment_authorized"])

    def test_invalid_outcome_and_domain_rejected(self):
        with self.assertRaises(agent.EvolutionRequestError):
            agent.record_outcome({"outcome": "unknown", "issue": "x", "lesson": "y"})
        with self.assertRaises(agent.EvolutionRequestError):
            agent.propose_improvement(valid_proposal(domain="unknown"))


if __name__ == "__main__":
    unittest.main()
