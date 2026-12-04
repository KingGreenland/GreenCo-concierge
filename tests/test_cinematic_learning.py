import json
import tempfile
import unittest
from pathlib import Path

from cinematic_learning import (
    CinematicEvaluation, ReferenceSource, dataset_summary,
    improvement_recommendations, record_evaluation, record_reference,
    stable_asset_fingerprint, training_eligibility,
)


class CinematicLearningTests(unittest.TestCase):
    def test_unverified_reference_is_not_training_eligible(self):
        source = ReferenceSource("ref-1", "Example film", "https://example.com/film",
                                 "film_reference", "unknown")
        self.assertEqual(training_eligibility(source)[0], False)

    def test_research_only_cannot_be_training_source(self):
        source = ReferenceSource("ref-2", "Research sample", "https://example.com/sample",
                                 "dataset", "research_only", True, False, False)
        self.assertFalse(training_eligibility(source)[0])

    def test_verified_explicit_training_license(self):
        source = ReferenceSource("ref-3", "Licensed footage", "https://example.com/licensed",
                                 "licensed_footage", "commercial_license", True, True, True)
        self.assertTrue(training_eligibility(source)[0])

    def test_training_flag_requires_verified_compatible_rights(self):
        source = ReferenceSource("ref-4", "Unverified", "https://example.com/x",
                                 "footage", "unknown", False, False, True)
        with self.assertRaises(ValueError):
            source.validate()

    def test_fast_action_recommendations_distinguish_subject_and_background(self):
        advice = improvement_recommendations("fast_action", {
            "motion_blur_naturalness": 2, "subject_clarity": 2, "temporal_coherence": 3
        })
        self.assertTrue(any("shutter" in item for item in advice))
        self.assertTrue(any("subject" in item for item in advice))
        self.assertTrue(any("optical-flow" in item for item in advice))

    def test_dusk_and_depth_recommendations(self):
        advice = improvement_recommendations("dusk", {
            "highlight_retention": 2, "shadow_detail": 3, "color_fidelity": 2,
            "depth_separation": 2
        })
        self.assertTrue(any("orange" in item for item in advice))
        self.assertTrue(any("depth estimation" in item for item in advice))

    def test_water_requires_specialized_review_advice(self):
        advice = improvement_recommendations("ocean", {"water_realism": 1})
        self.assertTrue(any("human review" in item for item in advice))

    def test_evaluation_validation_and_jsonl_recording(self):
        evaluation = CinematicEvaluation(
            "eval-1", "slow_detail", "ref-1", "render-1",
            {"fine_detail": 4.5, "depth_separation": 3.0}
        )
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "scores.jsonl"
            record_evaluation(path, evaluation)
            rows = [json.loads(line) for line in path.read_text().splitlines()]
            self.assertEqual(rows[0]["record_type"], "evaluation")
            summary = dataset_summary(rows)
            self.assertEqual(summary["record_counts"]["evaluation"], 1)
            self.assertEqual(summary["average_scores"]["fine_detail"], 4.5)

    def test_reference_recording(self):
        source = ReferenceSource("ref-5", "Benchmark paper", "https://example.com/paper",
                                 "research_paper")
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "references.jsonl"
            record_reference(path, source)
            self.assertEqual(json.loads(path.read_text())["record_type"], "reference")

    def test_score_range_is_enforced(self):
        bad = CinematicEvaluation("e", "night", "r", "v", {"shadow_detail": 6})
        with self.assertRaises(ValueError):
            bad.validate()

    def test_asset_fingerprint(self):
        with tempfile.TemporaryDirectory() as folder:
            asset = Path(folder) / "sample.bin"
            asset.write_bytes(b"greenco")
            self.assertEqual(len(stable_asset_fingerprint(asset)), 64)


if __name__ == "__main__":
    unittest.main()
