import hashlib
import unittest
from unittest.mock import patch

import connection_checker_store as cc


class _Result:
    def __init__(self, row=None, rows=None):
        self.row = row
        self.rows = rows or []

    def fetchone(self):
        return self.row

    def fetchall(self):
        return self.rows


class _Connection:
    def __init__(self):
        self.calls = []

    def __enter__(self):
        return self

    def __exit__(self, *args):
        return False

    def execute(self, query, args=()):
        self.calls.append((query, args))
        if "SELECT * FROM connection_checker_sessions" in query:
            return _Result({"status": "active", "sealed": False})
        if "SELECT * FROM connection_checker_transfers" in query:
            return _Result({"status": "transferring"})
        return _Result({})


class LibrarianRegistrationTransitionTests(unittest.TestCase):
    def test_intended_complete_transition_registers_bytes_and_durable_reference(self):
        fake = _Connection()
        content = b"approved librarian registration payload"
        with patch.object(cc.database, "connection", return_value=fake), \
             patch.object(cc, "_snapshot", return_value={"status": "registered"}) as snapshot, \
             patch.object(cc, "_auto_close") as auto_close:
            result = cc.update_transfer(
                "session-1", "transfer-1", "greenco-librarian", "complete",
                content=content, registration_ref="matrix:entry:123",
            )

        self.assertEqual(result["status"], "registered")
        update = next((q, a) for q, a in fake.calls if "SET status='registered'" in q)
        self.assertEqual(update[1][0], hashlib.sha256(content).hexdigest())
        self.assertEqual(update[1][1], len(content))
        self.assertEqual(update[1][2], "matrix:entry:123")
        events = [args for query, args in fake.calls if "INSERT INTO connection_checker_events" in query]
        self.assertTrue(any(args[2] == "download_registered" and args[3] == "greenco-librarian" for args in events))
        auto_close.assert_called_once()
        snapshot.assert_called_once()

    def test_complete_transition_fails_closed_without_bytes_or_durable_registration(self):
        for content, registration_ref in ((None, "matrix:entry:123"), (b"bytes", None), (b"bytes", "")):
            fake = _Connection()
            with self.subTest(content=content, registration_ref=registration_ref), \
                 patch.object(cc.database, "connection", return_value=fake), \
                 patch.object(cc, "_snapshot", return_value={"status": "registered"}), \
                 patch.object(cc, "_auto_close"):
                with self.assertRaisesRegex(cc.CheckerError, "durable Librarian registration reference"):
                    cc.update_transfer(
                        "session-1", "transfer-1", "greenco-librarian", "complete",
                        content=content, registration_ref=registration_ref,
                    )
            self.assertFalse(any("SET status='registered'" in query for query, _ in fake.calls))

    def test_complete_transition_is_not_removed_or_relabelled_as_quarantine(self):
        from pathlib import Path
        source = Path(cc.__file__).read_text(encoding="utf-8")
        self.assertIn('action=="complete" and t["status"]=="transferring"', source)
        self.assertIn('status=\'registered\'', source)
        self.assertIn('registration_ref=%s', source)


if __name__ == "__main__":
    unittest.main()
