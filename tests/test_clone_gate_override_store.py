import unittest
from contextlib import contextmanager
from datetime import datetime, timedelta, timezone
from unittest.mock import patch

import clone_gate_override_store as store


class Cursor:
    def __init__(self, row=None):
        self.row = row

    def fetchone(self):
        return self.row


class FakeConnection:
    def __init__(self, rows=None, persisted_row=None):
        self.rows = list(rows or [])
        self.persisted_row = persisted_row or {"state": "CLOSED", "revision": 4}
        self.calls = []

    def execute(self, sql, params=None):
        self.calls.append((sql, params))
        if "to_regclass" in sql:
            return Cursor({"overrides": "clone_gate_overrides",
                           "events": "clone_gate_override_events"})
        if "SELECT * FROM clone_gate_overrides" in sql:
            return Cursor(self.rows.pop(0) if self.rows else None)
        if "SELECT state, revision" in sql:
            return Cursor(self.persisted_row)
        return Cursor()


class GateOverrideStoreTests(unittest.TestCase):
    def test_open_expiry_is_bounded_even_when_store_called_directly(self):
        expiry = (datetime.now(timezone.utc) + timedelta(minutes=31)).isoformat()
        with patch.object(store, "verify_schema") as schema:
            with self.assertRaisesRegex(store.GateOverrideStoreError,
                                        "open_expiry_exceeds_gate_limit"):
                store.set_state(
                    gate_id="test", state="OPEN", actor="owner@example.test",
                    purpose="bounded test", expires_at=expiry, approval_ref="approval",
                )
        schema.assert_not_called()

    def test_non_open_state_rejects_expiry(self):
        with patch.object(store, "verify_schema") as schema:
            with self.assertRaisesRegex(store.GateOverrideStoreError,
                                        "expiry_only_allowed_for_open"):
                store.set_state(
                    gate_id="test", state="CLOSED", actor="owner@example.test",
                    purpose="", expires_at="2030-01-01T00:00:00+00:00",
                    approval_ref="approval",
                )
        schema.assert_not_called()

    def test_expired_open_override_returns_to_normal_and_is_audited(self):
        expired = datetime.now(timezone.utc) - timedelta(seconds=1)
        conn = FakeConnection([{
            "state": "OPEN", "expires_at": expired,
            "approval_ref": "approval-1",
        }, {
            "state": "NORMAL_OPERATIONAL", "expires_at": None,
            "approval_ref": "approval-1", "purpose": "", "revision": 5,
        }])

        @contextmanager
        def connection():
            yield conn

        with patch.object(store.database, "connection", connection):
            self.assertEqual(store.get_state("librarian_connection_checker_override"),
                             "NORMAL_OPERATIONAL")
        sql = " ".join(call[0] for call in conn.calls)
        self.assertIn("UPDATE clone_gate_overrides", sql)
        self.assertIn("INSERT INTO clone_gate_override_events", sql)

    def test_set_state_rejects_readback_that_differs_from_requested_state(self):
        schema_conn = FakeConnection()
        write_conn = FakeConnection(
            [None], persisted_row={"state": "NORMAL_OPERATIONAL", "revision": 4}
        )
        conns = iter([schema_conn, write_conn])

        @contextmanager
        def connection():
            yield next(conns)

        expiry = (datetime.now(timezone.utc) + timedelta(minutes=5)).isoformat()
        with patch.object(store.database, "connection", connection):
            with self.assertRaisesRegex(
                store.GateOverrideStoreError, "gate_override_readback_mismatch"
            ):
                store.set_state(
                    gate_id="librarian_connection_checker_override",
                    state="OPEN", actor="owner@example.test",
                    purpose="bounded internal test", expires_at=expiry,
                    approval_ref="approval-readback-mismatch",
                )

    def test_expired_open_override_rejects_failed_reset_readback(self):
        expired = datetime.now(timezone.utc) - timedelta(seconds=1)
        conn = FakeConnection([{
            "state": "OPEN", "expires_at": expired,
            "approval_ref": "approval-expiry-readback",
        }, {
            "state": "OPEN", "expires_at": expired,
            "approval_ref": "approval-expiry-readback",
        }])

        @contextmanager
        def connection():
            yield conn

        with patch.object(store.database, "connection", connection):
            with self.assertRaisesRegex(
                store.GateOverrideStoreError,
                "expired_override_reset_readback_mismatch",
            ):
                store.get_state("librarian_connection_checker_override")

    def test_open_state_without_expiry_fails_closed(self):
        conn = FakeConnection([{
            "state": "OPEN", "expires_at": None,
            "approval_ref": "approval-no-expiry",
        }])

        @contextmanager
        def connection():
            yield conn

        with patch.object(store.database, "connection", connection):
            with self.assertRaisesRegex(
                store.GateOverrideStoreError, "open_override_expiry_missing"
            ):
                store.get_state("librarian_connection_checker_override")

    def test_status_reads_state_and_metadata_from_one_locked_row(self):
        row = {
            "gate_id": "librarian_connection_checker_override",
            "state": "CLOSED", "actor": "owner@example.test",
            "purpose": "", "approval_ref": "approval-status",
            "expires_at": None, "revision": 9, "updated_at": datetime.now(timezone.utc),
        }
        conn = FakeConnection([row])

        @contextmanager
        def connection():
            yield conn

        with patch.object(store, "verify_schema"), \
             patch.object(store.database, "connection", connection), \
             patch.object(store, "get_state", side_effect=AssertionError("separate state read")):
            result = store.status("librarian_connection_checker_override")

        self.assertEqual(result["state"], "CLOSED")
        self.assertEqual(result["actor"], "owner@example.test")
        self.assertEqual(result["approval_ref"], "approval-status")
        self.assertEqual(result["revision"], 9)
        reads = [sql for sql, _ in conn.calls if "SELECT * FROM clone_gate_overrides" in sql]
        self.assertEqual(len(reads), 1)
        self.assertIn("FOR UPDATE", reads[0])

    def test_status_rejects_open_row_without_expiry(self):
        conn = FakeConnection([{
            "gate_id": "librarian_connection_checker_override",
            "state": "OPEN", "expires_at": None,
            "approval_ref": "approval-status-open",
        }])

        @contextmanager
        def connection():
            yield conn

        with patch.object(store, "verify_schema"), \
             patch.object(store.database, "connection", connection):
            with self.assertRaisesRegex(
                store.GateOverrideStoreError, "open_override_expiry_missing"
            ):
                store.status("librarian_connection_checker_override")

    def test_contract_verified_event_uses_resulting_state_as_observed_state(self):
        conn = FakeConnection()

        @contextmanager
        def connection():
            yield conn

        details = {
            "gate_id": "librarian_connection_checker_override",
            "previous_state": "OPEN",
            "resulting_state": "CLOSED",
            "approval_ref": "approval-3",
        }
        with patch.object(store, "verify_schema"), \
             patch.object(store.database, "connection", connection):
            store.record_event(
                "gate_state_verified", details, "owner@example.test", "corr-3"
            )
        insert_call = next(call for call in conn.calls
                           if "INSERT INTO clone_gate_override_events" in call[0])
        self.assertEqual(insert_call[1][4], "CLOSED")

    def test_set_state_uses_transaction_lock_and_persists_readback(self):
        schema_conn = FakeConnection()
        write_conn = FakeConnection([None], persisted_row={"state": "OPEN", "revision": 4})
        conns = iter([schema_conn, write_conn])

        @contextmanager
        def connection():
            yield next(conns)

        expiry = (datetime.now(timezone.utc) + timedelta(minutes=5)).isoformat()
        with patch.object(store.database, "connection", connection):
            result = store.set_state(
                gate_id="librarian_connection_checker_override",
                state="OPEN", actor="owner@example.test",
                purpose="bounded internal test", expires_at=expiry,
                approval_ref="approval-2",
            )
        self.assertTrue(result["verified"])
        self.assertEqual(result["state"], "OPEN")
        self.assertEqual(result["revision"], 4)
        sql = " ".join(call[0] for call in write_conn.calls)
        self.assertIn("pg_advisory_xact_lock", sql)
        self.assertIn("INSERT INTO clone_gate_overrides", sql)
        self.assertIn("INSERT INTO clone_gate_override_events", sql)


if __name__ == "__main__":
    unittest.main()
