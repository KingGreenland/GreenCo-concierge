import unittest
from datetime import datetime, timezone
from unittest.mock import patch

import clone_supervisor_store as store


class Result:
    def __init__(self, row=None, rows=None):
        self.row = row
        self.rows = rows or []
    def fetchone(self):
        return self.row
    def fetchall(self):
        return self.rows


class Connection:
    def __init__(self, responses):
        self.responses = list(responses)
        self.queries = []
    def __enter__(self):
        return self
    def __exit__(self, *args):
        return False
    def execute(self, query, args=()):
        self.queries.append((query, args))
        return self.responses.pop(0) if self.responses else Result({})


class SupervisorStoreTests(unittest.TestCase):
    def test_schema_requires_tables_and_atomic_single_window_index(self):
        good = Connection([Result({
            "windows": "clone_supervisor_windows",
            "events": "clone_supervisor_events",
            "active_window_index": "clone_supervisor_one_active_window_idx",
        })])
        with patch.object(store.database, "connection", return_value=good):
            result = store.verify_schema()
        self.assertTrue(result["ready"])
        self.assertIn("clone_supervisor_one_active_window_idx", result["indexes"])

    def test_schema_fails_closed_when_atomic_index_is_missing(self):
        bad = Connection([Result({
            "windows": "clone_supervisor_windows",
            "events": "clone_supervisor_events",
            "active_window_index": None,
        })])
        with patch.object(store.database, "connection", return_value=bad):
            with self.assertRaisesRegex(store.SupervisorStoreError, "atomic_index"):
                store.verify_schema()

    def test_reserve_window_uses_conflict_safe_insert_and_audit(self):
        conn = Connection([
            Result({"windows":"clone_supervisor_windows","events":"clone_supervisor_events",
                    "active_window_index":"clone_supervisor_one_active_window_idx"}),
            Result({"window_id":"w1"}),
            Result({}),
        ])
        window = {
            "window_id": "w1", "actor": "owner@example.test",
            "started_at": "2026-12-11T12:00:00+00:00",
            "expires_at": "2026-12-11T12:15:00+00:00",
            "regular_mode_snapshot": {"mode": "normal"},
        }
        with patch.object(store.database, "connection", return_value=conn):
            result = store.reserve_window(window)
        self.assertTrue(result)
        self.assertIn("ON CONFLICT DO NOTHING RETURNING window_id", conn.queries[1][0])
        self.assertIn("INSERT INTO clone_supervisor_events", conn.queries[2][0])

    def test_reservation_conflict_returns_false(self):
        conn = Connection([
            Result({"windows":"clone_supervisor_windows","events":"clone_supervisor_events",
                    "active_window_index":"clone_supervisor_one_active_window_idx"}),
            Result(None),
        ])
        window = {"window_id":"w1","actor":"owner","started_at":"now","expires_at":"later"}
        with patch.object(store.database, "connection", return_value=conn):
            self.assertFalse(store.reserve_window(window))

    def test_save_window_preserves_open_state_on_incomplete_rollback(self):
        conn = Connection([
            Result({"windows":"clone_supervisor_windows","events":"clone_supervisor_events",
                    "active_window_index":"clone_supervisor_one_active_window_idx"}),
            Result({"window_id":"w1"}),
            Result({}),
        ])
        window = {"window_id":"w1","actor":"owner","status":"rollback_incomplete",
                  "regular_mode_snapshot":{},"rollback_errors":["close_failed"]}
        with patch.object(store.database, "connection", return_value=conn):
            store.save_window(window)
        update = conn.queries[1][0]
        self.assertIn("ELSE internal_open", update)
        self.assertNotIn("internal_open=%s", update)

    def test_close_retry_accepts_already_closing_window(self):
        conn = Connection([
            Result({"windows":"clone_supervisor_windows","events":"clone_supervisor_events",
                    "active_window_index":"clone_supervisor_one_active_window_idx"}),
            Result({"window_id":"w1"}),
            Result({}),
        ])
        with patch.object(store.database, "connection", return_value=conn):
            store.mark_internal_closed("w1", "owner", "retry")
        self.assertIn("'closing'", conn.queries[1][0])

    def test_finish_window_preserves_internal_open_on_restore_failure(self):
        conn = Connection([
            Result({"windows":"clone_supervisor_windows","events":"clone_supervisor_events",
                    "active_window_index":"clone_supervisor_one_active_window_idx"}),
            Result({"window_id":"w1"}),
            Result({}),
        ])
        with patch.object(store.database, "connection", return_value=conn):
            store.finish_window(
                "w1", status="restore_failed",
                finished_at="2026-12-11T12:30:00+00:00",
                actor="owner@example.test", reason="restore_failed",
            )
        update = conn.queries[1][0]
        self.assertIn("CASE", update)
        self.assertIn("ELSE internal_open", update)
        self.assertNotIn("internal_open=FALSE", update)

    def test_finish_window_clears_internal_open_only_for_verified_closed_states(self):
        conn = Connection([
            Result({"windows":"clone_supervisor_windows","events":"clone_supervisor_events",
                    "active_window_index":"clone_supervisor_one_active_window_idx"}),
            Result({"window_id":"w1"}),
            Result({}),
        ])
        with patch.object(store.database, "connection", return_value=conn):
            store.finish_window(
                "w1", status="closed_and_restored",
                finished_at="2026-12-11T12:30:00+00:00",
                actor="owner@example.test", reason="verified",
            )
        self.assertIn("CASE", conn.queries[1][0])
        self.assertEqual(conn.queries[1][1][1], "closed_and_restored")

    def test_database_timestamps_are_normalized_for_expiry_recovery(self):
        stamp = datetime(2026, 12, 11, 12, 0, tzinfo=timezone.utc)
        row = {
            "window_id": "w1", "started_at": stamp, "expires_at": stamp,
            "finished_at": None, "regular_mode_snapshot": "{}", "rollback_errors": "[]",
        }
        normalized = store._row(row)
        self.assertEqual(normalized["expires_at"], stamp.isoformat())
        self.assertEqual(normalized["regular_mode_snapshot"], {})
        self.assertEqual(normalized["rollback_errors"], [])


if __name__ == "__main__":
    unittest.main()
