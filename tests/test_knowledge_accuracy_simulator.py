import unittest
import greenco_knowledge_accuracy_simulator as accuracy


class KnowledgeAccuracySimulatorTests(unittest.TestCase):
    def test_synthetic_suite_passes_without_claiming_truth(self):
        report = accuracy.run_scenario_suite()
        self.assertEqual(report["status"], "passed", report["cases"])
        self.assertEqual(report["summary"]["failed"], 0)
        self.assertTrue(all(value is False for value in report["safety"].values()))

    def test_missing_sources_flagged(self):
        result = accuracy.evaluate_claim({"statement": "A factual assertion",
            "claim_type": "observed_fact", "sources": []})
        self.assertEqual(result["status"], "needs_review")
        self.assertFalse(result["truth_established"])
        self.assertIsNone(result["confidence_score"])

    def test_high_impact_requires_human_review(self):
        result = accuracy.evaluate_claim({"statement": "Synthetic health claim",
            "claim_type": "unknown", "risk_tags": ["clinical"]})
        self.assertTrue(result["qualified_human_review_required"])

    def test_conflicts_must_be_explained(self):
        base = {"evidence_type": "primary", "publication_date": "2026-01-01",
                "review_status": "reviewed"}
        result = accuracy.evaluate_claim({"statement": "Two sources disagree",
            "claim_type": "source_reported", "sources": [
                dict(base, title="A", url="https://a.example", publisher="A"),
                dict(base, title="B", url="https://b.example", publisher="B")],
            "conflicting_evidence": True})
        self.assertIn("conflicting_evidence_not_explained", result["issues"])

    def test_option_comparison_does_not_auto_select(self):
        result = accuracy.compare_options([
            {"name": "A", "benefits": ["fast"], "risks": ["cost"], "assumptions": ["stable"]},
            {"name": "B", "benefits": ["simple"], "risks": ["limited"], "assumptions": ["small scale"]}])
        self.assertTrue(result["comparison_complete"])
        self.assertIsNone(result["recommended_option"])

    def test_pending_source_is_not_treated_as_reviewed(self):
        result = accuracy.evaluate_claim({"statement": "Pending evidence",
            "claim_type": "source_reported", "sources": [{
                "title": "Pending", "url": "https://example.org/pending",
                "publisher": "Example", "evidence_type": "primary",
                "publication_date": "2026-01-01", "review_status": "pending"}]})
        self.assertEqual(result["status"], "needs_review")
        self.assertIn("source_pending_review", result["issues"])

    def test_duplicate_option_names_rejected(self):
        with self.assertRaises(accuracy.EvaluationInputError):
            accuracy.compare_options([{"name": "A"}, {"name": "a"}])


if __name__ == "__main__":
    unittest.main()
