import hashlib
import json
import unittest
from unittest.mock import patch

import greenco_operational_log as logs


class FakeConnection:
    def __init__(self):
        self.statements = []
        self.insert_args = None

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc, tb):
        return False

    def execute(self, sql, params=None):
        self.statements.append((sql, params))
        if "INSERT INTO greenco_operational_events" in sql:
            self.insert_args = params
        return self

    def fetchone(self):
        return None

    def fetchall(self):
        return []


class OperationalLogTests(unittest.TestCase):
    def setUp(self):
        logs._SCHEMA_READY.clear()

    def test_secret_fields_are_redacted_recursively(self):
        safe = logs.sanitize_metadata({
            "task": "test run",
            "api_token": "do-not-store",
            "nested": {"password": "private", "result": "passed"},
        })
        self.assertEqual(safe["api_token"], "[REDACTED]")
        self.assertEqual(safe["nested"]["password"], "[REDACTED]")
        self.assertEqual(safe["nested"]["result"], "passed")

    def test_bearer_and_credentialed_urls_are_redacted_from_values(self):
        safe = logs.sanitize_metadata({
            "status": "Bearer super-secret-token",
            "reference": "postgresql://admin:private-password@db.example.invalid/app",
        })
        self.assertNotIn("super-secret-token", str(safe))
        self.assertNotIn("private-password", str(safe))
        self.assertIn("[REDACTED]", str(safe))

    def test_metadata_size_is_bounded(self):
        with self.assertRaises(logs.OperationalLogError):
            logs.sanitize_metadata({"payload": "x" * 17000})

    def test_invalid_system_identity_is_rejected(self):
        with self.assertRaises(logs.OperationalLogError):
            logs.record_event("../outside", "system.started")

    def test_event_is_written_to_durable_stream_with_redaction(self):
        fake = FakeConnection()
        with patch.object(logs, "require_log_writer"), \
             patch.object(logs, "ensure_schema"), \
             patch.object(logs.database, "clone_log_writer_connection", return_value=fake):
            result = logs.record_event(
                "greenco-test-agent", "agent_test.completed",
                metadata={"status": "passed", "api_token": "never-persist"},
            )
        self.assertTrue(result["recorded"])
        self.assertTrue(result["durable"])
        self.assertIsNotNone(fake.insert_args)
        persisted = json.loads(fake.insert_args[7])
        self.assertEqual(persisted["api_token"], "[REDACTED]")
        self.assertEqual(persisted["status"], "passed")
        sql = "\n".join(statement for statement, _ in fake.statements)
        self.assertIn("INSERT INTO greenco_operational_events", sql)
        self.assertNotIn("CREATE TABLE", sql)
        self.assertNotIn("CREATE TRIGGER", sql)
        self.assertNotIn("ALTER TABLE", sql)

    def test_hash_chain_verifies_and_detects_tampering(self):
        system_id = "greenco-librarian"
        event1 = {
            "event_id": "00000000-0000-0000-0000-000000000001",
            "system_id": system_id,
            "occurred_at": "2026-12-08T00:00:00+00:00",
            "event_type": "agent.started",
            "severity": "info",
            "actor_id": None,
            "correlation_id": None,
            "metadata": {"status": "ready"},
            "previous_hash": None,
        }
        event1["event_hash"] = hashlib.sha256(
            logs._canonical_event(
                event1["event_id"], event1["system_id"], event1["occurred_at"],
                event1["event_type"], event1["severity"], event1["actor_id"],
                event1["correlation_id"], event1["metadata"], None,
            ).encode("utf-8")
        ).hexdigest()
        event2 = {
            "event_id": "00000000-0000-0000-0000-000000000002",
            "system_id": system_id,
            "occurred_at": "2026-12-08T00:01:00+00:00",
            "event_type": "agent.completed",
            "severity": "info",
            "actor_id": None,
            "correlation_id": None,
            "metadata": {"status": "passed"},
            "previous_hash": event1["event_hash"],
        }
        event2["event_hash"] = hashlib.sha256(
            logs._canonical_event(
                event2["event_id"], event2["system_id"], event2["occurred_at"],
                event2["event_type"], event2["severity"], event2["actor_id"],
                event2["correlation_id"], event2["metadata"], event2["previous_hash"],
            ).encode("utf-8")
        ).hexdigest()
        with patch.object(logs, "read_events", return_value=[event2, event1]):
            verified = logs.verify_chain(system_id, limit=10)
        self.assertTrue(verified["verified"])
        self.assertEqual(verified["checked"], 2)
        tampered = dict(event2, metadata={"status": "tampered"})
        with patch.object(logs, "read_events", return_value=[tampered, event1]):
            failed = logs.verify_chain(system_id, limit=10)
        self.assertFalse(failed["verified"])
        self.assertEqual(failed["reason"], "event_hash_mismatch")

    def test_runtime_schema_check_is_read_only_and_fails_closed_when_missing(self):
        statements = []
        class Cursor:
            def fetchone(self):
                return {"events": None}
        class Connection:
            def execute(self, sql, args=None):
                statements.append(sql)
                return Cursor()
        from contextlib import contextmanager
        @contextmanager
        def connection():
            yield Connection()
        with (
            patch.object(logs, "require_log_reader"),
            patch.object(logs.database, "clone_log_reader_database_url", return_value="postgresql://reader"),
            patch.object(logs.database, "clone_log_reader_connection", side_effect=connection),
            patch.object(logs, "_SCHEMA_READY", set()),
        ):
            with self.assertRaisesRegex(logs.OperationalLogError, "runtime DDL is disabled"):
                logs.ensure_schema()
        self.assertTrue(all(sql.lstrip().upper().startswith("SELECT") for sql in statements))

    def test_database_unavailable_never_claims_durable_record(self):
        with patch.dict("os.environ", {
            "RENDER_SERVICE_ID": "srv-dc9j8jou01pc73a9sa10",
            "GREENCO_CLONE_OPERATIONAL_LOG_WRITES_ENABLED": "true",
        }), patch.object(logs.database, "clone_log_writer_database_url", return_value=""):
            result = logs.record_event("greenco-test-agent", "system.started")
        self.assertFalse(result["recorded"])
        self.assertFalse(result["durable"])
        self.assertEqual(result["error_code"], "OperationalLogError")


if __name__ == "__main__":
    unittest.main()
