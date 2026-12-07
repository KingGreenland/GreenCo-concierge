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

    def test_rejection_does_not_require_scanner(self):
        fake = _FakeDatabase()
        with patch.object(fetch.database, "connection", return_value=fake):
            result = fetch.quarantine_review("q-123", "rejected", "owner@example.org")
        self.assertEqual(result["review_status"], "rejected")


if __name__ == "__main__":
    unittest.main()
