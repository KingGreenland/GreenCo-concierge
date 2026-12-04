import shutil
import tempfile
import unittest
from pathlib import Path

from wildlife_video import WildlifeVideoError, render_moose_stream_video


class WildlifeVideoTests(unittest.TestCase):
    def test_rejects_invalid_duration_and_profile(self):
        with tempfile.TemporaryDirectory() as folder:
            with self.assertRaises(WildlifeVideoError):
                render_moose_stream_video(Path(folder)/"bad.mp4", duration_seconds=2)
            with self.assertRaises(WildlifeVideoError):
                render_moose_stream_video(Path(folder)/"bad2.mp4", profile="cinema")

    def test_never_overwrites_existing_video(self):
        with tempfile.TemporaryDirectory() as folder:
            path=Path(folder)/"existing.mp4"
            path.write_bytes(b"keep")
            with self.assertRaises(FileExistsError):
                render_moose_stream_video(path)
            self.assertEqual(path.read_bytes(),b"keep")

    @unittest.skipUnless(shutil.which("ffmpeg"),"FFmpeg unavailable")
    def test_renders_animated_moose_stream_mp4(self):
        with tempfile.TemporaryDirectory() as folder:
            path=Path(folder)/"moose.mp4"
            result=render_moose_stream_video(path,duration_seconds=4)
            self.assertEqual(result["status"],"rendered")
            self.assertTrue(path.is_file())
            self.assertGreater(path.stat().st_size,1000)
            self.assertEqual(result["fps"],24)
            self.assertIn("wet_rock_slip",result["animation"])
            self.assertEqual(result["water_motion"],"animated_current_and_surface_ripples")
            self.assertFalse(result["photorealistic"])


if __name__ == "__main__":
    unittest.main()
