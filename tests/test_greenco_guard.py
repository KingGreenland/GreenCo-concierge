import hashlib
import json
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

import greenco_guard


class GreenCoGuardTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name) / "app"
        self.recovery = Path(self.temp.name) / "recovery"
        self.root.mkdir()
        self.target = self.root / "module.py"
        self.target.write_bytes(b"print('safe')\n")
        self.env = patch.dict(os.environ, {"GREENCO_GUARD_KEY": "test-key-" + "x" * 40})
        self.env.start()
        self.addCleanup(self.env.stop)
        self.addCleanup(self.temp.cleanup)

    def test_clean_file_is_snapshotted_and_authenticated(self):
        with patch.object(greenco_guard.file_scanner, "scan_bytes",
                          return_value={"status": "clean", "engine": "ClamAV"}):
            result = greenco_guard.scan_and_snapshot(self.target, self.root, self.recovery)
        self.assertEqual(result["status"], "protected")
        manifest, data = greenco_guard.verify_snapshot(result["snapshot_id"], self.recovery)
        self.assertEqual(data, b"print('safe')\n")
        self.assertEqual(manifest["sha256"], hashlib.sha256(data).hexdigest())

    def test_malware_or_unavailable_scanner_quarantines_without_snapshot(self):
        for verdict in ("rejected", "quarantined"):
            with patch.object(greenco_guard.file_scanner, "scan_bytes",
                              return_value={"status": verdict, "engine": "ClamAV"}):
                result = greenco_guard.scan_and_snapshot(self.target, self.root, self.recovery)
            self.assertIn(result["status"], ("rejected", "quarantined"))
        self.assertEqual(list((self.recovery / "manifests").glob("*.json")), [])

    def test_tampered_blob_is_not_restored(self):
        with patch.object(greenco_guard.file_scanner, "scan_bytes",
                          return_value={"status": "clean", "engine": "ClamAV"}):
            result = greenco_guard.scan_and_snapshot(self.target, self.root, self.recovery)
        blob = self.recovery / "blobs" / (result["sha256"] + ".bin")
        blob.write_bytes(b"tampered")
        with self.assertRaises(greenco_guard.GuardError):
            greenco_guard.verify_snapshot(result["snapshot_id"], self.recovery)

    def test_tampered_manifest_is_not_restored(self):
        with patch.object(greenco_guard.file_scanner, "scan_bytes",
                          return_value={"status": "clean", "engine": "ClamAV"}):
            result = greenco_guard.scan_and_snapshot(self.target, self.root, self.recovery)
        manifest_path = self.recovery / "manifests" / (result["snapshot_id"] + ".json")
        payload = json.loads(manifest_path.read_text())
        payload["relative_path"] = "../../secrets"
        manifest_path.write_text(json.dumps(payload))
        with self.assertRaises(greenco_guard.GuardError):
            greenco_guard.verify_snapshot(result["snapshot_id"], self.recovery)

    def test_restore_requires_current_clean_scan_and_restores_atomic_content(self):
        with patch.object(greenco_guard.file_scanner, "scan_bytes",
                          return_value={"status": "clean", "engine": "ClamAV"}):
            result = greenco_guard.scan_and_snapshot(self.target, self.root, self.recovery)
        self.target.write_bytes(b"corrupted")
        with patch.object(greenco_guard.file_scanner, "scan_bytes",
                          return_value={"status": "clean", "engine": "ClamAV"}):
            restored = greenco_guard.restore_snapshot(result["snapshot_id"], self.root, self.recovery)
        self.assertEqual(restored["status"], "restored")
        self.assertEqual(self.target.read_bytes(), b"print('safe')\n")

    def test_restore_refuses_when_scanner_is_not_clean(self):
        with patch.object(greenco_guard.file_scanner, "scan_bytes",
                          return_value={"status": "clean", "engine": "ClamAV"}):
            result = greenco_guard.scan_and_snapshot(self.target, self.root, self.recovery)
        with patch.object(greenco_guard.file_scanner, "scan_bytes",
                          return_value={"status": "quarantined", "engine": "ClamAV"}):
            with self.assertRaises(greenco_guard.GuardError):
                greenco_guard.restore_snapshot(result["snapshot_id"], self.root, self.recovery)

    def test_rejects_paths_outside_root_and_symlinks(self):
        outside = Path(self.temp.name) / "outside.txt"
        outside.write_text("no")
        with self.assertRaises(greenco_guard.GuardError):
            greenco_guard.check_integrity(outside, self.root, "0" * 64)
        link = self.root / "link.py"
        link.symlink_to(self.target)
        with self.assertRaises(greenco_guard.GuardError):
            greenco_guard.check_integrity(link, self.root, "0" * 64)

    def test_integrity_check_detects_change(self):
        expected = hashlib.sha256(self.target.read_bytes()).hexdigest()
        self.assertEqual(greenco_guard.check_integrity(self.target, self.root, expected)["status"], "intact")
        self.target.write_bytes(b"modified")
        self.assertEqual(greenco_guard.check_integrity(self.target, self.root, expected)["status"], "changed")

    def test_manifest_requires_configured_secret(self):
        with patch.dict(os.environ, {"GREENCO_GUARD_KEY": "short"}):
            with patch.object(greenco_guard.file_scanner, "scan_bytes",
                              return_value={"status": "clean", "engine": "ClamAV"}):
                with self.assertRaises(greenco_guard.GuardError):
                    greenco_guard.scan_and_snapshot(self.target, self.root, self.recovery)


if __name__ == "__main__":
    unittest.main()
