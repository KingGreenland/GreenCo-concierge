import hashlib
import os
import unittest
from unittest.mock import patch

import artifact_security as guard


class ArtifactSecurityTests(unittest.TestCase):
    def test_upload_requires_configured_scanner(self):
        with patch.dict(os.environ, {"CLAMD_HOST": ""}, clear=False):
            with self.assertRaises(guard.ScannerUnavailable):
                guard.scan_with_clamd(b"hello")

    def test_clean_upload_returns_integrity_manifest(self):
        raw = b"customer evidence"
        with patch("artifact_security.scan_with_clamd", return_value="clean"):
            result = guard.inspect_upload("receipt.txt", "text/plain", raw)
        self.assertEqual(result["filename"], "receipt.txt")
        self.assertEqual(result["byte_length"], len(raw))
        self.assertEqual(result["sha256"], hashlib.sha256(raw).hexdigest())
        self.assertEqual(result["scan_status"], "clean")

    def test_malware_result_rejects_upload(self):
        with patch("artifact_security.scan_with_clamd", side_effect=guard.MalwareDetected("infected")):
            with self.assertRaises(guard.MalwareDetected):
                guard.inspect_upload("receipt.txt", "text/plain", b"evidence")

    def test_scanner_error_does_not_fail_open(self):
        with patch("artifact_security.scan_with_clamd", side_effect=guard.ScannerUnavailable("offline")):
            with self.assertRaises(guard.ScannerUnavailable):
                guard.inspect_upload("receipt.txt", "text/plain", b"evidence")

    def test_rejects_path_traversal_and_active_content_names(self):
        for name in ("../receipt.txt", "folder\\receipt.txt", "invoice.html", "payload.exe"):
            with self.subTest(name=name):
                with self.assertRaises(guard.ArtifactSecurityError):
                    guard.safe_filename(name)

    def test_rejects_declared_image_with_wrong_magic_bytes(self):
        with patch("artifact_security.scan_with_clamd", return_value="clean"):
            with self.assertRaisesRegex(guard.ArtifactSecurityError, "does not match"):
                guard.inspect_upload("photo.png", "image/png", b"not a png")

    def test_scanner_status_reports_fail_closed_when_unconfigured(self):
        with patch.dict(os.environ, {"CLAMD_HOST": ""}, clear=False):
            status = guard.scanner_status()
        self.assertFalse(status["configured"])
        self.assertTrue(status["fail_closed"])
        self.assertFalse(status["uploads_allowed_without_scan"])


if __name__ == "__main__":
    unittest.main()
