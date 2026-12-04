"""Disposable PostgreSQL integration tests for scanned complaint evidence."""
import base64
import hashlib
import os
import unittest
from unittest.mock import patch

import complaint_reporting as cr
import artifact_security


@unittest.skipUnless(os.environ.get("DATABASE_URL"), "DATABASE_URL is required for evidence persistence tests")
class ComplaintEvidencePostgresTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cr.initialize()

    def setUp(self):
        with cr._db() as conn:
            conn.execute("DELETE FROM complaint_audit_events")
            conn.execute("DELETE FROM complaint_evidence")
            conn.execute("DELETE FROM complaint_reports")

    def report_payload(self, evidence):
        return {
            "reporter_name": "Synthetic Reporter",
            "reporter_email": "synthetic-reporter@example.test",
            "incident_type": "phishing",
            "description": "Synthetic report for isolated evidence persistence testing.",
            "evidence": evidence,
            "authority_disclosure_consent": False,
            "immediate_risk": False,
        }

    def evidence_item(self, raw, filename="evidence.txt", media_type="text/plain"):
        return {
            "filename": filename,
            "media_type": media_type,
            "content_base64": base64.b64encode(raw).decode("ascii"),
        }

    def test_scanned_evidence_persists_with_hash_and_audited_access(self):
        raw = b"synthetic evidence; no customer information"
        with patch("complaint_reporting.artifact_security.scan_with_clamd", return_value="clean"):
            report = cr.create_report(self.report_payload([self.evidence_item(raw)]))
        evidence = cr.list_evidence(report["id"])
        self.assertEqual(len(evidence), 1)
        item = cr.get_evidence(report["id"], evidence[0]["id"])
        self.assertEqual(item["content"], raw)
        self.assertEqual(item["byte_length"], len(raw))
        self.assertEqual(item["sha256"], hashlib.sha256(raw).hexdigest())
        self.assertTrue(cr.record_evidence_access(report["id"], evidence[0]["id"], "synthetic-admin@example.test"))
        with cr._db() as conn:
            event = conn.execute(
                "SELECT event_type, details FROM complaint_audit_events WHERE report_id=%s ORDER BY id DESC LIMIT 1",
                (report["id"],),
            ).fetchone()
        self.assertEqual(event["event_type"], "evidence_accessed")
        self.assertEqual(event["details"]["actor"], "synthetic-admin@example.test")

    def test_unavailable_scanner_prevents_report_and_evidence_persistence(self):
        raw = b"scanner must fail closed"
        with patch(
            "complaint_reporting.artifact_security.scan_with_clamd",
            side_effect=artifact_security.ScannerUnavailable("synthetic scanner offline"),
        ):
            with self.assertRaisesRegex(cr.ComplaintValidationError, "malware scanning is configured"):
                cr.create_report(self.report_payload([self.evidence_item(raw)]))
        with cr._db() as conn:
            count = conn.execute("SELECT COUNT(*) AS count FROM complaint_reports").fetchone()["count"]
        self.assertEqual(count, 0)

    def test_malware_detection_prevents_report_and_evidence_persistence(self):
        raw = b"synthetic malware test fixture"
        with patch(
            "complaint_reporting.artifact_security.scan_with_clamd",
            side_effect=artifact_security.MalwareDetected("Malware was detected; the artifact was rejected."),
        ):
            with self.assertRaisesRegex(cr.ComplaintValidationError, "Malware was detected"):
                cr.create_report(self.report_payload([self.evidence_item(raw)]))
        with cr._db() as conn:
            count = conn.execute("SELECT COUNT(*) AS count FROM complaint_reports").fetchone()["count"]
        self.assertEqual(count, 0)


if __name__ == "__main__":
    unittest.main()
