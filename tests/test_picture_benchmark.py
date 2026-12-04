import json
import tempfile
import unittest
from pathlib import Path

from picture_benchmark import (
    ShotBenchmark, build_benchmark_record, append_benchmark_record,
    compare_metric_deltas, write_comparison_html,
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
            self.assertEqual(record["objective_measurements"]["comparison"]["candidate_minus_reference"]["shadow"], 2.0)
            self.assertEqual(record["progress_tracking"]["iteration"], 1)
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
            with self.assertRaises(ValueError):
                build_benchmark_record(replace(benchmark, iteration=0), {}, {})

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

    def test_writes_local_side_by_side_html_report(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            benchmark = self._benchmark(root, {"overall_picture_acceptability": 4})
            record = build_benchmark_record(benchmark, {"detail": 4.0}, {"detail": 5.0})
            reference_video = root / "reference.mp4"
            candidate_video = root / "candidate.mp4"
            reference_video.write_bytes(b"reference-video")
            candidate_video.write_bytes(b"candidate-video")
            report_path = root / "comparison.html"
            written = write_comparison_html(record, report_path, reference_video, candidate_video)
            self.assertEqual(written, str(report_path.resolve()))
            report = report_path.read_text(encoding="utf-8")
            self.assertIn("<video controls", report)
            self.assertIn("Candidate − reference", report)
            self.assertIn("1.0", report)
            self.assertIn("Reference", report)
            self.assertIn("GreenCo candidate", report)

    def test_metric_schema_must_match(self):
        with self.assertRaises(ValueError):
            compare_metric_deltas({"a": 1}, {"b": 2})


    def test_end_to_end_pair_analyzer_runs_same_scene_profile(self):
        import shutil
        from picture_benchmark import benchmark_video_pair
        from video_renderer import render_video
        if not shutil.which("ffmpeg") or not shutil.which("ffprobe"):
            self.skipTest("FFmpeg/ffprobe unavailable")
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            reference_image = root / "reference.ppm"
            candidate_image = root / "candidate.ppm"
            for path, shift in ((reference_image, 0), (candidate_image, 8)):
                width, height = 160, 90
                with path.open("wb") as handle:
                    handle.write(f"P6\\n{width} {height}\\n255\\n".encode("ascii"))
                    for y in range(height):
                        for x in range(width):
                            handle.write(bytes(((x + shift) % 256, y % 256, (x + y) % 256)))
            ref_video = render_video(
                [{"image_path": reference_image.name, "duration_seconds": 2, "usage_rights_confirmed": True}],
                asset_root=root, output_dir=root, profile="preview", output_name="reference.mp4",
            )["output_file"]
            cand_video = render_video(
                [{"image_path": candidate_image.name, "duration_seconds": 2, "usage_rights_confirmed": True}],
                asset_root=root, output_dir=root, profile="preview", output_name="candidate.mp4",
            )["output_file"]
            benchmark = ShotBenchmark(
                benchmark_id="bench-002", shot_id="sunlight-test-01", scene_type="bright_sunlight",
                reference_path=ref_video, candidate_path=cand_video,
                reference_rights_confirmed=True, candidate_rights_confirmed=True,
                lighting_match=True, framing_match=True, action_match=True,
            )
            result = benchmark_video_pair(benchmark)
            self.assertEqual(result["schema_version"], "greenco.picture-benchmark.v1")
            self.assertIn("fine_detail_residual", result["objective_measurements"]["candidate"]["metrics"])


if __name__ == "__main__":
    unittest.main()
