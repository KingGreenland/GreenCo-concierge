import shutil
import tempfile
import unittest
from pathlib import Path

from video_renderer import (
    RenderError, RendererUnavailable, evaluate_quality, render_video,
)


def write_ppm(path: Path, width: int = 160, height: int = 90) -> None:
    with path.open("wb") as handle:
        handle.write(f"P6\n{width} {height}\n255\n".encode("ascii"))
        for y in range(height):
            for x in range(width):
                handle.write(bytes((x % 256, y % 256, (x + y) % 256)))


class VideoRendererTests(unittest.TestCase):
    def test_quality_report_checks_real_encoded_properties(self):
        report = evaluate_quality({
            "width": 1280, "height": 720, "frame_rate": "24/1",
            "video_codec": "h264", "pixel_format": "yuv420p",
            "duration_seconds": 2.0, "file_size_bytes": 5000,
        }, "preview", 2.0)
        self.assertTrue(report["passed"])
        self.assertEqual(report["technical_score_percent"], 100)

    def test_quality_report_rejects_resolution_mismatch(self):
        report = evaluate_quality({
            "width": 640, "height": 360, "frame_rate": "24/1",
            "video_codec": "h264", "pixel_format": "yuv420p",
            "duration_seconds": 2.0, "file_size_bytes": 5000,
        }, "preview", 2.0)
        self.assertFalse(report["passed"])
        self.assertFalse(report["checks"]["resolution"])

    def test_render_requires_rights_confirmation(self):
        with tempfile.TemporaryDirectory() as folder:
            image = Path(folder) / "scene.ppm"
            write_ppm(image)
            with self.assertRaisesRegex(RenderError, "usage rights"):
                render_video([{"image_path": "scene.ppm", "duration_seconds": 1, "usage_rights_confirmed": False}],
                             asset_root=folder, output_dir=folder)

    def test_render_rejects_path_traversal(self):
        with tempfile.TemporaryDirectory() as folder:
            with self.assertRaisesRegex(RenderError, "inside"):
                render_video([{"image_path": "../outside.png", "duration_seconds": 1, "usage_rights_confirmed": True}],
                             asset_root=folder, output_dir=folder)

    def test_render_rejects_incompatible_water_scene_style(self):
        with tempfile.TemporaryDirectory() as folder:
            image = Path(folder) / "scene.ppm"
            write_ppm(image)
            with self.assertRaisesRegex(ValueError, "require"):
                render_video([{"image_path": "scene.ppm", "duration_seconds": 1,
                               "usage_rights_confirmed": True,
                               "cinematic_style": {"environment": "desert", "water_motion": "breaking_wave"}}],
                             asset_root=folder, output_dir=folder)

    def test_render_rejects_existing_output(self):
        with tempfile.TemporaryDirectory() as folder:
            image = Path(folder) / "scene.ppm"
            write_ppm(image)
            output = Path(folder) / "already.mp4"
            output.write_bytes(b"reserved")
            with self.assertRaisesRegex(RenderError, "already exists"):
                render_video([{"image_path": "scene.ppm", "duration_seconds": 1, "usage_rights_confirmed": True}],
                             asset_root=folder, output_dir=folder, output_name="already.mp4")

    @unittest.skipUnless(shutil.which("ffmpeg") and shutil.which("ffprobe"), "FFmpeg/ffprobe unavailable")
    def test_render_creates_and_inspects_a_playable_mp4(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            write_ppm(root / "scene-a.ppm")
            write_ppm(root / "scene-b.ppm", 160, 90)
            result = render_video([
                {"image_path": "scene-a.ppm", "duration_seconds": 1, "usage_rights_confirmed": True},
                {"image_path": "scene-b.ppm", "duration_seconds": 1, "usage_rights_confirmed": True},
            ], asset_root=root, output_dir=root, profile="preview", output_name="proof.mp4", timeout_seconds=120)
            self.assertEqual(result["status"], "rendered")
            self.assertTrue((root / "proof.mp4").is_file())
            self.assertEqual(result["metadata"]["video_codec"], "h264")
            self.assertEqual(result["metadata"]["width"], 1280)
            self.assertTrue(result["quality_report"]["passed"])
            self.assertFalse(result["published"])
            self.assertEqual(result["cinematic_scene_styles"][0]["lighting"], "studio")
            self.assertIn("digital reframing", result["camera_motion_note"])


if __name__ == "__main__":
    unittest.main()
