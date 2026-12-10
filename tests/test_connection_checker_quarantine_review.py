import unittest
from unittest.mock import patch

import connection_checker_fetch as fetch


class _Result:
    def __init__(self, row):
        self.row = row

    def fetchone(self):
        return self.row


class _FakeDatabase:
    def __init__(self, *, clean=True):
        self.clean = clean
        self.calls = []

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc, tb):
        return False

    def execute(self, query, args=()):
        self.calls.append((query, args))
        if query.startswith("SELECT"):
            return _Result({
                "quarantine_id": "q-123",
                "content": b"quarantined bytes",
                "review_status": "pending",
            })
        if query.startswith("UPDATE"):
            return _Result({
                "quarantine_id": "q-123",
                "review_status": args[0],
            })
        return _Result(None)


class QuarantineReviewTests(unittest.TestCase):
    def test_approval_fails_closed_without_scanner(self):
        with patch.object(fetch.database, "connection") as connection:
            with self.assertRaisesRegex(fetch.FetchError, "malware_scanner_unavailable"):
                fetch.quarantine_review("q-123", "approved", "owner@example.org")
            connection.assert_not_called()

    def test_approval_fails_closed_when_scanner_does_not_return_true(self):
        fake = _FakeDatabase()
        with patch.object(fetch.database, "connection", return_value=fake):
            with self.assertRaisesRegex(fetch.FetchError, "malware_not_cleared"):
                fetch.quarantine_review(
                    "q-123", "approved", "owner@example.org", scanner=lambda content: False
                )
        self.assertFalse(any(query.startswith("UPDATE") for query, _ in fake.calls))

    def test_approval_requires_scanner_to_return_exact_true(self):
        fake = _FakeDatabase()
        with patch.object(fetch.database, "connection", return_value=fake):
            result = fetch.quarantine_review(
                "q-123", "approved", "owner@example.org", scanner=lambda content: True
            )
        self.assertEqual(result["review_status"], "approved")
        self.assertTrue(any(query.startswith("UPDATE") for query, _ in fake.calls))


    def test_clamd_adapter_approves_only_an_explicit_clean_result(self):
        with patch("artifact_security.scan_with_clamd", return_value="clean") as scan:
            self.assertIs(fetch.clamd_scanner(b"safe bytes"), True)
            scan.assert_called_once_with(b"safe bytes")
        with patch("artifact_security.scan_with_clamd", return_value="malware"):
            self.assertIs(fetch.clamd_scanner(b"unsafe bytes"), False)

    def test_clamd_adapter_fails_closed_when_scanner_is_unavailable(self):
        from artifact_security import ScannerUnavailable
        with patch("artifact_security.scan_with_clamd", side_effect=ScannerUnavailable("not configured")):
            with self.assertRaises(ScannerUnavailable):
                fetch.clamd_scanner(b"sample")

    def test_approval_route_adapter_connects_clamd_to_quarantine_review(self):
        fake = _FakeDatabase()
        with patch.object(fetch.database, "connection", return_value=fake), patch(
            "artifact_security.scan_with_clamd", return_value="clean"
        ):
            result = fetch.quarantine_review(
                "q-123", "approved", "owner@example.org", scanner=fetch.clamd_scanner
            )
        self.assertEqual(result["review_status"], "approved")


    def test_gate_readiness_requires_healthy_clamav_self_test(self):
        with patch("artifact_security.scanner_self_test", return_value={"ready": True, "reason": "eicar_signature_detected"}):
            result = fetch.require_malware_scanner()
        self.assertTrue(result["ready"])
        with patch("artifact_security.scanner_self_test", return_value={"ready": False, "reason": "scanner_unavailable"}):
            with self.assertRaisesRegex(fetch.FetchError, "malware_scanner_unavailable"):
                fetch.require_malware_scanner()

    def test_rejection_does_not_require_scanner(self):
        fake = _FakeDatabase()
        with patch.object(fetch.database, "connection", return_value=fake):
            result = fetch.quarantine_review("q-123", "rejected", "owner@example.org")
        self.assertEqual(result["review_status"], "rejected")


if __name__ == "__main__":
    unittest.main()
