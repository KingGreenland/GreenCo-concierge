import unittest
from datetime import datetime, timezone

from evolution_governance import (
    EvolutionProposalError, approval_decision, build_proposal, canary_eligibility,
)


def valid_payload(**overrides):
    data = {
        "title": "Improve feed loading",
        "problem": "The feed preview loads slowly for some visitors.",
        "proposed_change": "Reduce redundant rendering in the feed preview.",
        "evidence": ["Support feedback reference FEED-12"],
        "affected_areas": ["tier1_feed"],
        "risk_level": "low",
        "author": "agent:quality-monitor",
        "reversible": True,
        "tests_required": ["unit tests", "accessibility checks", "regression tests"],
        "rollback_plan": "Revert the isolated commit and restore the prior deployment.",
    }
    data.update(overrides)
    return data


class EvolutionProposalTests(unittest.TestCase):
    def test_builds_low_risk_reversible_proposal_without_sensitive_approval_flag(self):
        proposal = build_proposal(
            valid_payload(),
            now=datetime(2026, 12, 3, tzinfo=timezone.utc),
        )
        self.assertFalse(proposal.human_approval_required)
        self.assertEqual(proposal.status, "proposed")
        self.assertEqual(proposal.created_at, "2026-12-03T00:00:00+00:00")

    def test_sensitive_change_always_requires_human_approval(self):
        proposal = build_proposal(valid_payload(affected_areas=["privacy"]))
        self.assertTrue(proposal.human_approval_required)

    def test_non_low_risk_and_irreversible_change_require_human_approval(self):
        self.assertTrue(build_proposal(valid_payload(risk_level="medium")).human_approval_required)
        self.assertTrue(build_proposal(valid_payload(reversible=False)).human_approval_required)

    def test_rejects_missing_evidence(self):
        with self.assertRaisesRegex(EvolutionProposalError, "evidence"):
            build_proposal(valid_payload(evidence=[]))

    def test_author_cannot_approve_own_proposal(self):
        proposal = build_proposal(valid_payload())
        with self.assertRaisesRegex(EvolutionProposalError, "cannot approve"):
            approval_decision(proposal, "agent:quality-monitor", True, True, "Looks good.")

    def test_approval_requires_passing_tests(self):
        proposal = build_proposal(valid_payload())
        with self.assertRaisesRegex(EvolutionProposalError, "tests pass"):
            approval_decision(proposal, "owner", True, False, "Approve")

    def test_approval_requires_distinct_actor_and_records_rationale(self):
        proposal = build_proposal(valid_payload())
        decision = approval_decision(proposal, "owner", True, True, "All tests passed.")
        self.assertEqual(decision["status"], "approved")
        self.assertTrue(decision["human_approval_recorded"])

    def test_canary_requires_all_release_conditions(self):
        proposal = build_proposal(valid_payload())
        proposal = proposal.__class__(**{**proposal.__dict__, "status": "approved"})
        result = canary_eligibility(
            proposal, tests_passed=True, monitoring_ready=True,
            rollback_verified=True, owner_pre_authorized=True,
        )
        self.assertTrue(result["eligible"])

    def test_sensitive_changes_never_auto_release(self):
        proposal = build_proposal(valid_payload(affected_areas=["authentication"]))
        proposal = proposal.__class__(**{**proposal.__dict__, "status": "approved"})
        result = canary_eligibility(
            proposal, tests_passed=True, monitoring_ready=True,
            rollback_verified=True, owner_pre_authorized=True,
        )
        self.assertFalse(result["eligible"])
        self.assertTrue(any("explicit human approval" in reason for reason in result["reasons"]))

    def test_canary_blocks_when_monitoring_or_rollback_missing(self):
        proposal = build_proposal(valid_payload())
        proposal = proposal.__class__(**{**proposal.__dict__, "status": "approved"})
        result = canary_eligibility(
            proposal, tests_passed=True, monitoring_ready=False,
            rollback_verified=False, owner_pre_authorized=True,
        )
        self.assertFalse(result["eligible"])
        self.assertEqual(len(result["reasons"]), 2)


    def test_unhashable_risk_value_is_rejected_as_proposal_error(self):
        with self.assertRaises(EvolutionProposalError):
            build_proposal(valid_payload(risk_level=["low"]))

    def test_naive_proposal_timestamp_is_rejected(self):
        with self.assertRaises(EvolutionProposalError):
            build_proposal(
                valid_payload(),
                now=datetime(2026, 12, 3),
            )

    def test_credentials_in_evidence_are_rejected(self):
        with self.assertRaisesRegex(EvolutionProposalError, "credential"):
            build_proposal(valid_payload(evidence=["API_KEY=do-not-store-this"]))

    def test_canary_controls_must_be_boolean(self):
        proposal = build_proposal(valid_payload())
        proposal = proposal.__class__(**{**proposal.__dict__, "status": "approved"})
        for field in ("tests_passed", "monitoring_ready", "rollback_verified", "owner_pre_authorized"):
            flags = {
                "tests_passed": True,
                "monitoring_ready": True,
                "rollback_verified": True,
                "owner_pre_authorized": True,
            }
            flags[field] = "yes"
            with self.subTest(field=field):
                with self.assertRaises(EvolutionProposalError):
                    canary_eligibility(proposal, **flags)

    def test_governance_functions_reject_unvalidated_proposal_objects(self):
        with self.assertRaises(EvolutionProposalError):
            approval_decision({}, "owner", True, True, "Reviewed.")
        with self.assertRaises(EvolutionProposalError):
            canary_eligibility(
                {}, tests_passed=True, monitoring_ready=True,
                rollback_verified=True, owner_pre_authorized=True,
            )


if __name__ == "__main__":
    unittest.main()
