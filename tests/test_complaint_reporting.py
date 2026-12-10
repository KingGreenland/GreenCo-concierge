import base64
import unittest
from unittest.mock import patch

import artifact_security
import complaint_reporting as cr


class ComplaintValidationTests(unittest.TestCase):
    def test_evidence_hash_is_calculated_from_original_bytes(self):
        raw = b"original evidence"
        with patch("complaint_reporting.artifact_security.scan_with_clamd", return_value="clean"):
            parsed = cr._evidence_items([{
                "filename": "receipt.txt",
                "media_type": "text/plain",
                "content_base64": base64.b64encode(raw).decode("ascii"),
            }])
        self.assertEqual(parsed[0][2], raw)
        self.assertEqual(parsed[0][3], __import__("hashlib").sha256(raw).hexdigest())

    def test_evidence_upload_fails_closed_when_scanner_is_unavailable(self):
        raw = b"evidence"
        with patch(
            "complaint_reporting.artifact_security.scan_with_clamd",
            side_effect=artifact_security.ScannerUnavailable("offline"),
        ):
            with self.assertRaisesRegex(cr.ComplaintValidationError, "malware scanning is configured"):
                cr._evidence_items([{
                    "filename": "receipt.txt",
                    "media_type": "text/plain",
                    "content_base64": base64.b64encode(raw).decode("ascii"),
                }])

    def test_rejects_too_many_files(self):
        with self.assertRaises(cr.ComplaintValidationError):
            cr._evidence_items([{}] * 5)

    def test_rejects_unsafe_media_type(self):
        with self.assertRaisesRegex(cr.ComplaintValidationError, "file type"):
            cr._evidence_items([{
                "filename": "evidence.txt",
                "media_type": "text/plain\\r\\nX-Injected: yes",
                "content_base64": base64.b64encode(b"evidence").decode("ascii"),
            }])

    def test_report_text_rejects_hidden_controls_and_accepts_multiline_description(self):
        self.assertEqual(
            cr._text({"description": "First line\nSecond line"}, "description", 100, True),
            "First line\nSecond line",
        )
        with self.assertRaises(cr.ComplaintValidationError):
            cr._text({"description": "Hidden\x00control"}, "description", 100, True)

    def test_incident_type_and_currency_are_strictly_validated(self):
        with self.assertRaises(cr.ComplaintValidationError):
            cr.create_report({
                "reporter_name": "Reporter", "reporter_email": "reporter@example.com",
                "incident_type": [], "description": "A synthetic report.",
            })
        with self.assertRaises(cr.ComplaintValidationError):
            cr.create_report({
                "reporter_name": "Reporter", "reporter_email": "reporter@example.com",
                "incident_type": "scam", "description": "A synthetic report.",
                "claimed_loss_minor": 100, "currency": "US Dollars",
            })

    def test_evidence_encoded_size_is_rejected_before_base64_decode(self):
        with self.assertRaises(cr.ComplaintValidationError):
            cr._evidence_items([{
                "filename": "too-large.txt", "media_type": "text/plain",
                "content_base64": "A" * (((cr.MAX_EVIDENCE_BYTES + 2) // 3) * 4 + 4),
            }])

    def test_rejects_invalid_base64(self):
        with self.assertRaises(cr.ComplaintValidationError):
            cr._evidence_items([{"filename": "x", "media_type": "text/plain", "content_base64": "%%%"}])

    def test_rejects_oversized_file(self):
        encoded = base64.b64encode(b"x" * (cr.MAX_EVIDENCE_BYTES + 1)).decode("ascii")
        with self.assertRaises(cr.ComplaintValidationError):
            cr._evidence_items([{"filename": "large.bin", "media_type": "application/octet-stream", "content_base64": encoded}])

    def test_valid_report_fails_closed_without_encryption_key(self):
        payload = {
            "reporter_name": "Reporter",
            "reporter_email": "reporter@example.com",
            "incident_type": "scam",
            "description": "A synthetic report.",
        }
        with patch.dict("os.environ", {"COMPLAINT_DATA_ENCRYPTION_KEY": ""}):
            with self.assertRaises(cr.ComplaintEncryptionUnavailable):
                cr.create_report(payload)

    def test_financial_loss_requires_currency(self):
        with self.assertRaisesRegex(cr.ComplaintValidationError, "Currency is required"):
            cr.create_report({
                "reporter_name": "Reporter", "reporter_email": "reporter@example.com",
                "incident_type": "payment_fraud", "description": "A payment was diverted.",
                "claimed_loss_minor": 1000, "currency": "",
            })

    def test_admin_audit_inputs_require_typed_clean_values(self):
        with self.assertRaises(cr.ComplaintValidationError):
            cr.update_report(1, [], "note")
        with self.assertRaises(cr.ComplaintValidationError):
            cr.record_disclosure(1, [], "legal basis", "admin@example.com")
        with self.assertRaises(cr.ComplaintValidationError):
            cr.record_evidence_access(1, 1, [])

    def test_consent_must_be_boolean(self):
        with self.assertRaisesRegex(cr.ComplaintValidationError, "consent"):
            cr.create_report({
                "reporter_name": "Reporter", "reporter_email": "reporter@example.com",
                "incident_type": "scam", "description": "A suspicious offer.",
                "authority_disclosure_consent": "yes",
            })


    def test_database_access_uses_clone_write_gate_and_never_direct_connects(self):
        with patch("database.database_writes_enabled", return_value=False):
            with patch("database.connection") as connection:
                with self.assertRaisesRegex(RuntimeError, "disabled until Clone database isolation"):
                    cr._db()
                connection.assert_not_called()


if __name__ == "__main__":
    unittest.main()
