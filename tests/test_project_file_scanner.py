import unittest
from unittest.mock import patch

import file_scanner
import project_file_scanner


class ProjectFileScannerWorkerTests(unittest.TestCase):
    def test_worker_stays_disabled_without_private_scanner(self):
        with patch.object(file_scanner, "capability_status", return_value={"configured": False}):
            result = project_file_scanner.scan_pending_files()
        self.assertEqual(result["status"], "scanner_not_configured")
        self.assertEqual(result["claimed"], 0)

    def test_worker_marks_clean_file_clean(self):
        batch = [{"file_id": "11111111-1111-4111-8111-111111111111", "content": b"safe"}]
        with patch.object(file_scanner, "capability_status", return_value={"configured": True}), \
             patch.object(project_file_scanner.project_files, "claim_scan_batch", return_value=batch), \
             patch.object(file_scanner, "scan_bytes", return_value={"status": "clean"}), \
             patch.object(project_file_scanner.project_files, "record_scan_result") as record:
            result = project_file_scanner.scan_pending_files()
        self.assertEqual(result["clean"], 1)
        record.assert_called_once()
        self.assertEqual(record.call_args.args[1], "clean")

    def test_worker_rejects_detected_malware(self):
        batch = [{"file_id": "11111111-1111-4111-8111-111111111111", "content": b"bad"}]
        with patch.object(file_scanner, "capability_status", return_value={"configured": True}), \
             patch.object(project_file_scanner.project_files, "claim_scan_batch", return_value=batch), \
             patch.object(file_scanner, "scan_bytes", return_value={"status": "rejected"}), \
             patch.object(project_file_scanner.project_files, "record_scan_result") as record:
            result = project_file_scanner.scan_pending_files()
        self.assertEqual(result["rejected"], 1)
        self.assertEqual(record.call_args.args[1], "rejected")

    def test_worker_keeps_files_quarantined_if_scanner_fails(self):
        batch = [
            {"file_id": "11111111-1111-4111-8111-111111111111", "content": b"one"},
            {"file_id": "22222222-2222-4222-8222-222222222222", "content": b"two"},
        ]
        with patch.object(file_scanner, "capability_status", return_value={"configured": True}), \
             patch.object(project_file_scanner.project_files, "claim_scan_batch", return_value=batch), \
             patch.object(file_scanner, "scan_bytes", return_value={"status": "quarantined", "detail": "offline"}), \
             patch.object(project_file_scanner.project_files, "record_scan_result") as record:
            result = project_file_scanner.scan_pending_files()
        self.assertEqual(result["status"], "scanner_unavailable")
        self.assertEqual(result["deferred"], 2)
        self.assertEqual(record.call_count, 2)
        self.assertTrue(all(call.args[1] == "quarantined" for call in record.call_args_list))


class ProjectArtifactScannerWorkerTests(unittest.TestCase):
    def test_artifact_worker_stays_disabled_without_private_scanner(self):
        with patch.object(file_scanner, "capability_status", return_value={"configured": False}):
            result = project_file_scanner.scan_pending_artifacts()
        self.assertEqual(result["status"], "scanner_not_configured")
        self.assertEqual(result["claimed"], 0)

    def test_artifact_worker_marks_clean_version_clean(self):
        batch = [{"artifact_id": "11111111-1111-4111-8111-111111111111", "content": b"safe"}]
        with patch.object(file_scanner, "capability_status", return_value={"configured": True}), \\
             patch.object(project_file_scanner.project_artifacts, "claim_scan_batch", return_value=batch), \\
             patch.object(file_scanner, "scan_bytes", return_value={"status": "clean"}), \\
             patch.object(project_file_scanner.project_artifacts, "record_scan_result") as record:
            result = project_file_scanner.scan_pending_artifacts()
        self.assertEqual(result["clean"], 1)
        record.assert_called_once()
        self.assertEqual(record.call_args.args[1], "clean")

    def test_artifact_worker_rejects_detected_malware(self):
        batch = [{"artifact_id": "11111111-1111-4111-8111-111111111111", "content": b"bad"}]
        with patch.object(file_scanner, "capability_status", return_value={"configured": True}), \\
             patch.object(project_file_scanner.project_artifacts, "claim_scan_batch", return_value=batch), \\
             patch.object(file_scanner, "scan_bytes", return_value={"status": "rejected"}), \\
             patch.object(project_file_scanner.project_artifacts, "record_scan_result") as record:
            result = project_file_scanner.scan_pending_artifacts()
        self.assertEqual(result["rejected"], 1)
        self.assertEqual(record.call_args.args[1], "rejected")

    def test_artifact_worker_keeps_versions_unscanned_if_scanner_fails(self):
        batch = [
            {"artifact_id": "11111111-1111-4111-8111-111111111111", "content": b"one"},
            {"artifact_id": "22222222-2222-4222-8222-222222222222", "content": b"two"},
        ]
        with patch.object(file_scanner, "capability_status", return_value={"configured": True}), \\
             patch.object(project_file_scanner.project_artifacts, "claim_scan_batch", return_value=batch), \\
             patch.object(file_scanner, "scan_bytes", return_value={"status": "quarantined", "detail": "offline"}), \\
             patch.object(project_file_scanner.project_artifacts, "record_scan_result") as record:
            result = project_file_scanner.scan_pending_artifacts()
        self.assertEqual(result["status"], "scanner_unavailable")
        self.assertEqual(result["deferred"], 2)
        self.assertEqual(record.call_count, 2)
        self.assertTrue(all(call.args[1] == "unscanned" for call in record.call_args_list))


if __name__ == "__main__":
    unittest.main()
