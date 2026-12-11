import unittest
from unittest.mock import MagicMock, patch

import clone_gate_state_store as store


class GateStateStoreTests(unittest.TestCase):
    def test_schema_verification_is_read_only_and_requires_tables_and_index(self):
        conn = MagicMock()
        conn.execute.return_value.fetchone.return_value = {
            "states": "clone_gate_states",
            "protocol_states": "clone_gate_protocol_states",
            "events": "clone_gate_events",
            "gate_index": "clone_gate_events_gate_idx",
        }
        manager = MagicMock()
        manager.__enter__.return_value = conn
        with patch.object(store.database, "application_read_only_connection", return_value=manager):
            result = store.verify_schema()
        self.assertTrue(result["ready"])
        self.assertEqual(result["schema_creation"], "not_performed")
        sql = conn.execute.call_args.args[0]
        self.assertIn("to_regclass", sql)
        self.assertNotRegex(sql.upper(), r"CREATE|ALTER|DROP|DELETE|INSERT|UPDATE")

    def test_schema_verification_fails_closed_when_migration_is_missing(self):
        conn = MagicMock()
        conn.execute.return_value.fetchone.return_value = {
            "states": None, "protocol_states": None,
            "events": "clone_gate_events", "gate_index": None,
        }
        manager = MagicMock()
        manager.__enter__.return_value = conn
        with patch.object(store.database, "application_read_only_connection", return_value=manager):
            with self.assertRaisesRegex(store.GateStateStoreError, "schema_unavailable"):
                store.verify_schema()

    def test_load_gate_states_decodes_json_and_uses_read_only_connection(self):
        conn = MagicMock()
        conn.execute.return_value.fetchall.return_value = [
            {"gate_id": "GATE-0001", "state": '{"state":"CLOSED"}'},
            {"gate_id": "GATE-0002", "state": {"state": "OPEN"}},
        ]
        manager = MagicMock()
        manager.__enter__.return_value = conn
        with patch.object(store, "verify_schema"), \
             patch.object(store.database, "application_read_only_connection", return_value=manager):
            result = store.load_gate_states()
        self.assertEqual(result["GATE-0001"]["state"], "CLOSED")
        self.assertEqual(result["GATE-0002"]["state"], "OPEN")

    def test_persist_event_writes_state_and_audit_in_one_clone_transaction(self):
        conn = MagicMock()
        manager = MagicMock()
        manager.__enter__.return_value = conn
        event = {
            "event_id": "11111111-1111-4111-8111-111111111111",
            "event": "gate_state_verified", "actor": "owner@example.test",
            "timestamp": "2026-12-11T21:00:00+00:00", "details": {"correlation_id": "gate-1"},
        }
        state = {"gate_id": "GATE-0001", "state": "CLOSED"}
        with patch.object(store, "verify_schema"), \
             patch.object(store.database, "connection", return_value=manager):
            store.persist_event(event, state)
        self.assertEqual(conn.execute.call_count, 2)
        self.assertIn("INSERT INTO clone_gate_states", conn.execute.call_args_list[0].args[0])
        self.assertIn("INSERT INTO clone_gate_events", conn.execute.call_args_list[1].args[0])

    def test_protocol_state_is_written_to_separate_table_from_actuator_state(self):
        conn = MagicMock()
        manager = MagicMock()
        manager.__enter__.return_value = conn
        event = {
            "event_id": "22222222-2222-4222-8222-222222222222",
            "event": "simulated_actuator_feedback", "actor": "SIMULATOR:test",
            "timestamp": "2026-12-11T21:00:00+00:00", "details": {},
        }
        state = {
            "gate_id": "GATE-0001", "observed_state": "CLOSED",
            "override_active": False, "interlocks_verified": True,
        }
        with patch.object(store, "verify_protocol_schema"), \
             patch.object(store.database, "connection", return_value=manager):
            store.persist_protocol_event(event, state)
        self.assertIn("INSERT INTO clone_gate_protocol_states", conn.execute.call_args_list[0].args[0])
        self.assertIn("INSERT INTO clone_gate_events", conn.execute.call_args_list[1].args[0])

    def test_protocol_state_loader_uses_its_own_table(self):
        conn = MagicMock()
        conn.execute.return_value.fetchall.return_value = [
            {"gate_id": "GATE-0001", "state": '{"observed_state":"UNKNOWN"}'},
        ]
        manager = MagicMock()
        manager.__enter__.return_value = conn
        with patch.object(store, "verify_protocol_schema"), \
             patch.object(store.database, "application_read_only_connection", return_value=manager):
            result = store.load_protocol_gate_states()
        self.assertEqual(result["GATE-0001"]["observed_state"], "UNKNOWN")
        self.assertIn("clone_gate_protocol_states", conn.execute.call_args.args[0])

    def test_invalid_event_uuid_is_rejected_before_schema_or_database_access(self):
        with patch.object(store, "verify_schema") as verify:
            with self.assertRaisesRegex(store.GateStateStoreError, "invalid_gate_event_id"):
                store.persist_event({
                    "event_id": "not-a-uuid", "event": "gate_state_verified",
                    "actor": "owner", "timestamp": "2026-12-11T21:00:00Z",
                })
        verify.assert_not_called()

    def test_invalid_gate_state_is_rejected_before_schema_or_database_access(self):
        with patch.object(store, "verify_schema") as verify:
            with self.assertRaisesRegex(store.GateStateStoreError, "invalid_gate_state"):
                store.persist_event({
                    "event_id": "11111111-1111-4111-8111-111111111111",
                    "event": "gate_state_verified", "actor": "owner",
                    "timestamp": "2026-12-11T21:00:00Z",
                }, {"gate_id": "GATE-0001", "state": "FORCE_OPEN"})
        verify.assert_not_called()

    def test_invalid_event_is_rejected_before_schema_or_database_access(self):
        with patch.object(store, "verify_schema") as verify:
            with self.assertRaisesRegex(store.GateStateStoreError, "invalid_gate_event"):
                store.persist_event({"event": "missing-id"})
        verify.assert_not_called()


if __name__ == "__main__":
    unittest.main()
