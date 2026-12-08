import shutil
import tempfile
import unittest
from pathlib import Path

from video_quality import compare_visual_quality, measure_visual_quality
from video_renderer import render_video


def write_ppm(path: Path, invert: bool = False) -> None:
    width, height = 160, 90
    with path.open("wb") as handle:
        handle.write(f"P6\n{width} {height}\n255\n".encode("ascii"))
        for y in range(height):
            for x in range(width):
                r = (x * 255 // width)
                g = (y * 255 // height)
                b = ((x + y) * 255 // (width + height))
                if invert:
                    r, g, b = 255-r, 255-g, 255-b
                handle.write(bytes((r, g, b)))


@unittest.skipUnless(shutil.which("ffmpeg") and shutil.which("ffprobe"), "FFmpeg/ffprobe unavailable")
class VideoQualityTests(unittest.TestCase):
    def test_visual_quality_metrics_are_returned_for_rendered_video(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            write_ppm(root / "frame.ppm")
            result = render_video(
                [{"image_path": "frame.ppm", "duration_seconds": 2, "usage_rights_confirmed": True}],
                asset_root=root, output_dir=root, profile="preview", output_name="quality.mp4",
            )
            metrics = measure_visual_quality(result["output_file"])
            self.assertGreaterEqual(metrics["sample_count"], 1)
            self.assertGreater(metrics["contrast_stddev"], 0)
            self.assertIn("edge_detail", metrics)

    def test_identical_video_reference_has_full_metric_alignment(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            write_ppm(root / "frame.ppm")
            result = render_video(
                [{"image_path": "frame.ppm", "duration_seconds": 2, "usage_rights_confirmed": True}],
                asset_root=root, output_dir=root, profile="preview", output_name="same.mp4",
            )
            comparison = compare_visual_quality(result["output_file"], result["output_file"])
            self.assertEqual(comparison["metric_alignment_percent"], 100.0)
            self.assertTrue(comparison["warning"])


if __name__ == "__main__":
    unittest.main()
