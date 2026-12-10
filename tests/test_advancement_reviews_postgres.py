import unittest
import uuid

import database
import greenco_ai_registry
import advancement_reviews
from advancement_classification import ADVANCEMENT_EVIDENCE_CRITERIA


@unittest.skipUnless(database.database_url(), "requires disposable PostgreSQL")
class AdvancementReviewsPostgresTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        # This suite owns a disposable PostgreSQL instance; explicitly provision
        # the registry schema before creating its isolated fixture agent.
        greenco_ai_registry.ensure_schema()

    def setUp(self):
        self.ai_id = "advancement-test-" + uuid.uuid4().hex[:20]
        greenco_ai_registry.register_ai({
            "ai_id": self.ai_id,
            "name": "Advancement test agent",
            "role": "Investment agent test fixture",
            "working_as": "Isolated test fixture only",
            "domain": "investment",
            "capabilities": ["research"],
        })

    def evidence(self):
        return [
            {"criterion": key, "evidence_ref": "test:" + key, "summary": "Disposable database acceptance evidence"}
            for key in ADVANCEMENT_EVIDENCE_CRITERIA
        ]

    def test_proposal_requires_owner_decision_and_approval_advances_only_one_rank(self):
        review = advancement_reviews.propose_advancement(
            ai_id=self.ai_id,
            proposed_rank="Analyst",
            evidence=self.evidence(),
            period_start="2026-01-01",
            period_end="2026-04-01",
            proposed_by="test-owner",
        )
        self.assertEqual(review["status"], "pending")
        self.assertEqual(review["current_rank"], "Observer")
        pending = advancement_reviews.list_reviews(status="pending")
        self.assertTrue(any(item["review_id"] == review["review_id"] for item in pending))
        decision = advancement_reviews.decide_review(
            review_id=review["review_id"], decision="approved",
            reviewed_by="test-owner", note="Acceptance test approval",
        )
        self.assertEqual(decision["current_rank"], "Analyst")
        self.assertFalse(decision["authority_changed"])
        self.assertFalse(decision["permissions_changed"])
        self.assertEqual(advancement_reviews.advancement_status(self.ai_id)["state"]["current_rank"], "Analyst")

    def test_rejection_preserves_rank_and_decided_review_cannot_be_reused(self):
        review = advancement_reviews.propose_advancement(
            ai_id=self.ai_id,
            proposed_rank="Analyst",
            evidence=self.evidence(),
            period_start="2026-01-01",
            period_end="2026-04-01",
            proposed_by="test-owner",
        )
        decision = advancement_reviews.decide_review(
            review_id=review["review_id"], decision="rejected",
            reviewed_by="test-owner", note="Insufficient evidence",
        )
        self.assertEqual(decision["current_rank"], "Observer")
        with self.assertRaises(advancement_reviews.AdvancementReviewError):
            advancement_reviews.decide_review(
                review_id=review["review_id"], decision="approved", reviewed_by="test-owner"
            )

    def test_approval_without_owner_evidence_attestation_is_rejected(self):
        review = advancement_reviews.propose_advancement(
            ai_id=self.ai_id,
            proposed_rank="Analyst",
            evidence=self.evidence(),
            period_start="2026-01-01",
            period_end="2026-04-01",
            proposed_by="test-owner",
        )
        with self.assertRaises(advancement_reviews.AdvancementReviewError):
            advancement_reviews.decide_review(
                review_id=review["review_id"], decision="approved",
                reviewed_by="test-owner", note=None,
            )

    def test_tampered_evidence_snapshot_cannot_be_approved(self):
        review = advancement_reviews.propose_advancement(
            ai_id=self.ai_id,
            proposed_rank="Analyst",
            evidence=self.evidence(),
            period_start="2026-01-01",
            period_end="2026-04-01",
            proposed_by="test-owner",
        )
        with database.connection() as conn:
            conn.execute(
                "UPDATE ai_advancement_reviews SET evidence=jsonb_set(evidence,'{0,summary}',to_jsonb('tampered'::text)) WHERE review_id=%s::uuid",
                (review["review_id"],),
            )
        with self.assertRaises(advancement_reviews.AdvancementReviewError):
            advancement_reviews.decide_review(
                review_id=review["review_id"], decision="approved",
                reviewed_by="test-owner", note="Attempted tampered approval",
            )

    def test_nonsequential_rank_is_rejected(self):
        with self.assertRaises(advancement_reviews.AdvancementReviewError):
            advancement_reviews.propose_advancement(
                ai_id=self.ai_id,
                proposed_rank="Strategist",
                evidence=self.evidence(),
                period_start="2026-01-01",
                period_end="2026-04-01",
                proposed_by="test-owner",
            )


if __name__ == "__main__":
    unittest.main()
