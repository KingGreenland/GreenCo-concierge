import unittest
from unittest.mock import patch
from datetime import datetime, timezone
import uuid

import internal_test_ledger as ledger


class InternalTestLedgerTests(unittest.TestCase):
    def test_sensitive_detail_keys_are_redacted_before_persistence(self):
        safe = ledger._clean({
            "api_key": "do-not-store",
            "nested": {"password": "also-secret", "status": "ok"},
        })
        self.assertEqual(safe["api_key"], "[REDACTED]")
        self.assertEqual(safe["nested"]["password"], "[REDACTED]")
        self.assertEqual(safe["nested"]["status"], "ok")

    def test_free_text_redacts_credentials_and_personal_identifiers(self):
        scrubbed = ledger._scrub_text(
            "token=do-not-store Authorization: Bearer bearer-secret contact person@example.test phone 555-123-4567"
        )
        self.assertNotIn("do-not-store", scrubbed)
        self.assertNotIn("bearer-secret", scrubbed)
        self.assertNotIn("person@example.test", scrubbed)
        self.assertNotIn("555-123-4567", scrubbed)
        self.assertIn("[REDACTED_EMAIL]", scrubbed)
        self.assertIn("[REDACTED_PHONE]", scrubbed)

    def test_invalid_actor_and_event_type_are_rejected(self):
        with self.assertRaises(ledger.LedgerError):
            ledger.record_event(event_type="agent_operation", actor_id="../owner", summary="x")
        with self.assertRaises(ledger.LedgerError):
            ledger.record_event(event_type="secret_export", actor_id="agent-1", summary="x")

    def test_invalid_revision_and_status_are_rejected(self):
        with self.assertRaises(ledger.LedgerError):
            ledger.record_event(event_type="test_event", actor_id="agent-1",
                                summary="x", code_revision="not-a-sha")
        with self.assertRaises(ledger.LedgerError):
            ledger.record_event(event_type="test_event", actor_id="agent-1",
                                summary="x", status="maybe")

    def test_details_are_bounded(self):
        with self.assertRaises(ledger.LedgerError):
            ledger.record_event(event_type="agent_operation", actor_id="agent-1",
                                summary="x", details={"large": ["x" * 1000 for _ in range(10)]})

    def test_run_id_is_uuid(self):
        with self.assertRaises(ledger.LedgerError):
            ledger.record_event(event_type="test_event", actor_id="agent-1",
                                summary="x", run_id="not-a-uuid")

    def test_database_initialization_registers_the_durable_ledger_table(self):
        import database
        self.assertTrue(any(
            "CREATE TABLE IF NOT EXISTS greenco_internal_test_events" in statement
            for statement in database.INTERNAL_TEST_LEDGER_SCHEMA
        ))

    def test_system_startup_creates_one_log_record_per_loaded_module(self):
        class Cursor:
            def __init__(self, row): self.row = row
            def fetchone(self): return self.row
        class Connection:
            def __init__(self): self.calls = []
            def __enter__(self): return self
            def __exit__(self, *args): return False
            def execute(self, query, params):
                self.calls.append((query, params))
                return Cursor({"id": len(self.calls), "event_id": uuid.UUID(params[0]),
                               "created_at": datetime(2026, 12, 7, tzinfo=timezone.utc)})
        connection = Connection()
        with (
            patch("database.initialize_internal_test_ledger", return_value=None, create=True),
            patch("database.ledger_connection", return_value=connection, create=True),
        ):
            result = ledger.record_system_startup_events(
                ["app", "program_creation_ai"], service_id="srv-test", code_revision="a" * 40,
            )
        self.assertEqual(result["recorded"], 2)
        self.assertEqual({event["actor_id"] for event in result["events"]}, {
            "greenco-system-app", "greenco-system-program_creation_ai",
        })
        self.assertTrue(all("'system_event'" in call[0] for call in connection.calls))
        self.assertTrue(all(call[1][3] == "a" * 40 for call in connection.calls))

    def test_record_event_persists_redacted_json_and_returns_digest(self):
        class Cursor:
            def execute(self, query, params):
                self.query, self.params = query, params
                return self
            def fetchone(self):
                return {"id": 7, "event_id": uuid.UUID(self.params[0]),
                        "run_id": None, "created_at": datetime(2026, 12, 7, tzinfo=timezone.utc)}
        class Connection:
            def __enter__(self): return self
            def __exit__(self, *args): return False
            def execute(self, query, params): return cursor.execute(query, params)
        cursor = Cursor()
        with (
            patch("database.initialize_internal_test_ledger", return_value=None, create=True),
            patch("database.ledger_connection", return_value=Connection(), create=True),
        ):
            result = ledger.record_event(
                event_type="agent_operation", actor_id="greenco-evolver",
                component_id="evolver", summary="completed offline check",
                details={"api_token": "secret", "tests": 4},
            )
        self.assertEqual(result["id"], 7)
        self.assertEqual(len(result["evidence_sha256"]), 64)
        self.assertIn("[REDACTED]", cursor.params[-1])
        self.assertNotIn("secret", cursor.params[-1])

    def test_test_run_forwards_no_schema_initialization_for_protected_diagnostics(self):
        with patch.object(ledger, "record_event", return_value={"id": 1}) as record:
            ledger.record_test_run(
                actor_id="greenco-admin", status="passed", summary="read-only check",
                profile="database_read_only", initialize_schema=False,
            )
        self.assertFalse(record.call_args.kwargs["initialize_schema"])

    def test_list_events_returns_redacted_details_through_read_only_connection(self):
        class Cursor:
            def fetchall(self):
                return [{"id": 1, "actor_id": "greenco-agent-1",
                         "details": {"api_key": "[REDACTED]"}}]
        class Connection:
            def __enter__(self): return self
            def __exit__(self, *args): return False
            def execute(self, query, params):
                self.query, self.params = query, params
                return Cursor()
        connection = Connection()
        with patch("database.read_only_connection", return_value=connection, create=True):
            events = ledger.list_events(actor_id="greenco-agent-1", limit=10)
        self.assertEqual(events[0]["details"]["api_key"], "[REDACTED]")
        self.assertIn("details", connection.query)
        self.assertEqual(connection.params[-1], 10)

    def test_agent_log_is_attributed_to_its_actor(self):
        with patch.object(ledger, "record_event", return_value={"id": 1}) as record:
            ledger.record_agent_operation(actor_id="greenco-librarian",
                component_id="librarian", summary="retrieval review")
        self.assertEqual(record.call_args.kwargs["actor_id"], "greenco-librarian")
        self.assertEqual(record.call_args.kwargs["event_type"], "agent_operation")


if __name__ == "__main__":
    unittest.main()
