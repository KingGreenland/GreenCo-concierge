import json
import tempfile
import unittest
from pathlib import Path

from picture_benchmark import (
    ShotBenchmark, build_benchmark_record, append_benchmark_record,
    compare_metric_deltas,
)


class PictureBenchmarkTests(unittest.TestCase):
    def _benchmark(self, root: Path, scores=None):
        reference = root / "reference.bin"
        candidate = root / "candidate.bin"
        reference.write_bytes(b"licensed-reference")
        candidate.write_bytes(b"greenco-candidate")
        return ShotBenchmark(
            benchmark_id="bench-001", shot_id="night-closeup-01", scene_type="night",
            reference_path=str(reference), candidate_path=str(candidate),
            reference_rights_confirmed=True, candidate_rights_confirmed=True,
            lighting_match=True, framing_match=True, action_match=True,
            reviewer_id="reviewer-a", review_scores=scores,
        )

    def test_builds_traceable_side_by_side_record_without_single_score(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            record = build_benchmark_record(self._benchmark(root), {"shadow": 12.0}, {"shadow": 14.0})
            self.assertEqual(record["schema_version"], "greenco.picture-benchmark.v1")
            self.assertEqual(record["acceptance"]["status"], "awaiting_human_review")
            self.assertFalse(record["acceptance"]["automatic_pass"])
            self.assertIsNone(record["objective_measurements"].get("single_quality_score"))

    def test_rights_and_match_gates_are_mandatory(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            benchmark = self._benchmark(root)
            from dataclasses import replace
            with self.assertRaises(ValueError):
                build_benchmark_record(replace(benchmark, candidate_rights_confirmed=False), {}, {})
            with self.assertRaises(ValueError):
                build_benchmark_record(replace(benchmark, framing_match=False), {}, {})

    def test_reviewer_scores_are_bounded_and_known(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            benchmark = self._benchmark(root, {"overall_picture_acceptability": 5})
            record = build_benchmark_record(benchmark, {"detail": 4}, {"detail": 4})
            self.assertEqual(record["acceptance"]["status"], "review_recorded_not_certified")
            from dataclasses import replace
            with self.assertRaises(ValueError):
                build_benchmark_record(replace(benchmark, review_scores={"made_up": 5}), {}, {})

    def test_append_jsonl_and_raw_metric_deltas(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            record = build_benchmark_record(self._benchmark(root), {"luma": 10}, {"luma": 12})
            output = root / "benchmarks.jsonl"
            append_benchmark_record(output, record)
            loaded = json.loads(output.read_text().strip())
            self.assertEqual(loaded["benchmark"]["shot_id"], "night-closeup-01")
            comparison = compare_metric_deltas({"luma": 10}, {"luma": 12})
            self.assertEqual(comparison["candidate_minus_reference"]["luma"], 2.0)
            self.assertIsNone(comparison["single_quality_score"])

    def test_metric_schema_must_match(self):
        with self.assertRaises(ValueError):
            compare_metric_deltas({"a": 1}, {"b": 2})


if __name__ == "__main__":
    unittest.main()
