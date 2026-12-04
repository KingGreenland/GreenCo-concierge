import shutil
import tempfile
import unittest
from pathlib import Path

from picture_quality import analyze_picture_quality, compare_picture_quality
from video_renderer import render_video


def write_ppm(path: Path, variant: int = 0) -> None:
    width, height = 160, 90
    with path.open("wb") as handle:
        handle.write(f"P6\n{width} {height}\n255\n".encode("ascii"))
        for y in range(height):
            for x in range(width):
                r = (x * 255 // width + variant) % 256
                g = (y * 255 // height + variant) % 256
                b = ((x + y) * 255 // (width + height) + variant) % 256
                handle.write(bytes((r, g, b)))


@unittest.skipUnless(shutil.which("ffmpeg") and shutil.which("ffprobe"), "FFmpeg/ffprobe unavailable")
class PictureQualityTests(unittest.TestCase):
    def _render(self, root: Path, source: str, output: str) -> str:
        result = render_video(
            [{"image_path": source, "duration_seconds": 2, "usage_rights_confirmed": True}],
            asset_root=root, output_dir=root, profile="preview", output_name=output,
        )
        return result["output_file"]

    def test_picture_report_contains_tone_color_texture_and_temporal_metrics(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            write_ppm(root / "scene.ppm")
            video = self._render(root, "scene.ppm", "scene.mp4")
            report = analyze_picture_quality(video, scene_type="sunlight")
            self.assertEqual(report["version"], "greenco.picture-quality.v1")
            self.assertIn("luma_p99", report["metrics"])
            self.assertIn("fine_detail_residual", report["metrics"])\n            self.assertIn("edge_contrast_p90", report["metrics"])\n            self.assertIn("edge_contrast_p99", report["metrics"])
            self.assertIn("mean_rgb_change", report["temporal"])
            self.assertIn("scope", report)

    def test_identical_reference_comparison_has_zero_metric_deltas(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            write_ppm(root / "scene.ppm")
            video = self._render(root, "scene.ppm", "scene.mp4")
            result = compare_picture_quality(video, video, scene_type="slow_detail")
            self.assertTrue(all(value == 0 for value in result["candidate_minus_reference"].values()))

    def test_all_benchmark_scene_types_are_supported(self):
        scene_types = (
            "fast_action", "slow_detail", "bright_sunlight", "dusk", "night",
            "rain", "ocean", "underwater", "mixed",
        )
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            write_ppm(root / "scene.ppm")
            video = self._render(root, "scene.ppm", "scene.mp4")
            for scene_type in scene_types:
                with self.subTest(scene_type=scene_type):
                    report = analyze_picture_quality(video, scene_type=scene_type)
                    self.assertEqual(report["scene_type"], scene_type)
                    self.assertIn("fine_detail_residual", report["metrics"])

    def test_rejects_unknown_scene_type(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            write_ppm(root / "scene.ppm")
            video = self._render(root, "scene.ppm", "scene.mp4")
            with self.assertRaises(ValueError):
                analyze_picture_quality(video, scene_type="magic_filter")


    def test_picture_quality_stage_requires_motion_review_first(self):
        from picture_quality import evaluate_scene_quality
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            write_ppm(root / "scene.ppm")
            video = self._render(root, "scene.ppm", "scene.mp4")
            with self.assertRaises(ValueError):
                evaluate_scene_quality(video, motion_naturalness_approved=False)
            result = evaluate_scene_quality(video, motion_naturalness_approved=True)
            self.assertEqual(result["stage"], "picture_quality_after_motion_review")
            self.assertEqual(result["final_acceptance"], "human_review_required")


if __name__ == "__main__":
    unittest.main()
