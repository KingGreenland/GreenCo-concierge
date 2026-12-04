import shutil
import tempfile
import unittest
from pathlib import Path

from picture_studio import create_observation_clip, create_observation_picture
from picture_quality import analyze_still_picture


class PictureStudioTests(unittest.TestCase):
    def test_creates_original_repeatable_ppm_picture(self):
        with tempfile.TemporaryDirectory() as folder:
            first = Path(folder) / "first.ppm"
            second = Path(folder) / "second.ppm"
            result = create_observation_picture(first, width=320, height=180, seed=9)
            create_observation_picture(second, width=320, height=180, seed=9)
            self.assertEqual(result["status"], "picture_created")
            self.assertTrue(result["original_asset"])
            self.assertFalse(result["photorealistic"])\n            self.assertEqual(result["texture_model"], "multi_scale_smooth_value_noise")
            self.assertEqual(first.read_bytes(), second.read_bytes())
            self.assertTrue(first.read_bytes().startswith(b"P6\n320 180\n255\n"))

    @unittest.skipUnless(shutil.which("ffmpeg"), "FFmpeg unavailable")
    def test_original_picture_can_be_measured_before_video_rendering(self):
        with tempfile.TemporaryDirectory() as folder:
            picture = Path(folder) / "observation.ppm"
            create_observation_picture(picture, width=320, height=180, seed=31)
            report = analyze_still_picture(picture, scene_type="dusk")
            self.assertEqual(report["version"], "greenco.still-picture-quality.v1")
            self.assertEqual(report["analysis_resolution"], "320x180")
            self.assertIn("fine_detail_residual", report["metrics"])
            self.assertIn("scope", report)

    def test_different_seed_changes_picture(self):
        with tempfile.TemporaryDirectory() as folder:
            first = Path(folder) / "first.ppm"
            second = Path(folder) / "second.ppm"
            create_observation_picture(first, width=320, height=180, seed=1)
            create_observation_picture(second, width=320, height=180, seed=2)
            self.assertNotEqual(first.read_bytes(), second.read_bytes())

    @unittest.skipUnless(shutil.which("ffmpeg") and shutil.which("ffprobe"), "FFmpeg/ffprobe unavailable")
    def test_creates_and_inspects_a_real_short_mp4(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            picture = root / "observation.ppm"
            create_observation_picture(picture, width=320, height=180, seed=27)
            result = create_observation_clip(
                picture, root / "renders", output_name="observation.mp4",
                duration_seconds=2, profile="preview",
            )
            self.assertEqual(result["status"], "rendered")
            self.assertEqual(result["metadata"]["video_codec"], "h264")
            self.assertEqual(result["metadata"]["width"], 1280)
            self.assertGreaterEqual(result["metadata"]["duration_seconds"], 1.9)
            self.assertTrue(result["quality_report"]["passed"])
            self.assertFalse(result["generative_video"])
            self.assertFalse(result["published"])

    def test_never_overwrites_an_existing_picture(self):
        with tempfile.TemporaryDirectory() as folder:
            picture = Path(folder) / "keep.ppm"
            picture.write_bytes(b"preserve-this")
            with self.assertRaisesRegex(FileExistsError, "never overwritten"):
                create_observation_picture(picture, width=320, height=180)
            self.assertEqual(picture.read_bytes(), b"preserve-this")

    def test_rejects_unsafe_dimensions_and_seed(self):
        with tempfile.TemporaryDirectory() as folder:
            with self.assertRaises(ValueError):
                create_observation_picture(Path(folder) / "bad.ppm", width=100, height=100)
            with self.assertRaises(ValueError):
                create_observation_picture(Path(folder) / "bad-seed.ppm", seed=True)


if __name__ == "__main__":
    unittest.main()
