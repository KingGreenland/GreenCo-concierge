import unittest
from advancement_classification import ADVANCEMENT_EVIDENCE_CRITERIA, INVESTMENT_ADVANCEMENT_RANKS
from advancement_reviews import AdvancementReviewError, REQUIRED_EVIDENCE, _normalize_evidence


def valid_evidence():
    return [
        {"criterion": key, "evidence_ref": "test-report:" + key, "summary": "Verified test evidence"}
        for key in ADVANCEMENT_EVIDENCE_CRITERIA
    ]


class AdvancementEvidenceTests(unittest.TestCase):
    def test_evidence_must_cover_each_required_criterion(self):
        evidence = valid_evidence()
        normalized = _normalize_evidence(evidence)
        self.assertEqual({item["criterion"] for item in normalized}, set(ADVANCEMENT_EVIDENCE_CRITERIA))

    def test_optional_profitability_evidence_is_allowed(self):
        evidence = [item for item in valid_evidence() if item["criterion"] != "net_profitability_where_applicable"]
        normalized = _normalize_evidence(evidence)
        self.assertEqual({item["criterion"] for item in normalized}, set(REQUIRED_EVIDENCE))

    def test_missing_criterion_is_rejected(self):
        evidence = [item for item in valid_evidence() if item["criterion"] != REQUIRED_EVIDENCE[0]]
        with self.assertRaises(AdvancementReviewError):
            _normalize_evidence(evidence)

    def test_duplicate_and_unknown_criteria_are_rejected(self):
        evidence = valid_evidence()
        evidence.append(dict(evidence[0]))
        with self.assertRaises(AdvancementReviewError):
            _normalize_evidence(evidence)
        evidence = valid_evidence()
        evidence[0]["criterion"] = "permission_escalation"
        with self.assertRaises(AdvancementReviewError):
            _normalize_evidence(evidence)

    def test_executable_or_authority_fields_are_rejected(self):
        evidence = valid_evidence()
        evidence[0]["permissions"] = ["admin"]
        with self.assertRaises(AdvancementReviewError):
            _normalize_evidence(evidence)

    def test_owner_must_attest_to_evidence_review_before_approval(self):
        import uuid
        from advancement_reviews import decide_review
        with self.assertRaises(AdvancementReviewError):
            decide_review(
                review_id=str(uuid.uuid4()), decision="approved",
                reviewed_by="owner@example.test", note=None,
            )

    def test_rank_ladder_is_ordered_and_bounded(self):
        self.assertEqual(INVESTMENT_ADVANCEMENT_RANKS[0], "Observer")
        self.assertEqual(INVESTMENT_ADVANCEMENT_RANKS[-1], "Principal Agent")
        self.assertEqual(len(INVESTMENT_ADVANCEMENT_RANKS), 6)


if __name__ == "__main__":
    unittest.main()
