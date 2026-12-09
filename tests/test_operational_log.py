import hashlib
import json
import os
import tempfile
import unittest
from pathlib import Path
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

    def test_metadata_strings_are_bounded_before_serialization(self):
        safe = logs.sanitize_metadata({"payload": "x" * 17000})
        self.assertLessEqual(len(safe["payload"]), 1000)

    def test_invalid_system_identity_is_rejected(self):
        with self.assertRaises(logs.OperationalLogError):
            logs.record_event("../outside", "system.started")

    def test_event_is_written_to_durable_stream_with_redaction(self):
        fake = FakeConnection()
        with patch.dict(os.environ, {
            "RENDER_SERVICE_ID": logs.CLONE_SERVICE_ID,
            "GREENCO_CLONE_DB_ISOLATED": "true",
            "GREENCO_CLONE_DATABASE_NAME": "greenco_clone_matrix",
            "GREENCO_CLONE_DATABASE_HOST": "test",
            "DATABASE_URL": "postgresql://user:pass@test/greenco_clone_matrix",
        }, clear=True), patch.object(logs.database, "database_url", return_value="postgresql://user:pass@test/greenco_clone_matrix"), \
             patch.object(logs.database, "connection", return_value=fake):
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
        self.assertIn("greenco_operational_events_immutable", sql)
        self.assertIn("BEFORE UPDATE OR DELETE", sql)
        self.assertIn("greenco_operational_events_no_truncate", sql)
        self.assertIn("BEFORE TRUNCATE", sql)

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

    def test_database_unavailable_falls_back_to_local_without_claiming_durability(self):
        with tempfile.TemporaryDirectory() as directory, patch.object(
            logs, "_LOCAL_LOG_ROOT", Path(directory)
        ), patch.dict(os.environ, {
            "RENDER_SERVICE_ID": logs.CLONE_SERVICE_ID,
            "GREENCO_CLONE_DB_ISOLATED": "true",
            "GREENCO_CLONE_DATABASE_NAME": "greenco_clone_matrix",
            "GREENCO_CLONE_DATABASE_HOST": "test",
            "DATABASE_URL": "postgresql://user:pass@test/greenco_clone_matrix",
        }, clear=True), patch.object(logs.database, "database_url", return_value="postgresql://user:pass@test/greenco_clone_matrix"), patch.object(logs.database, "connection", side_effect=RuntimeError("synthetic unavailable")):
            result = logs.record_event("greenco-test-agent", "system.started")
        self.assertTrue(result["recorded"])
        self.assertFalse(result["durable"])
        self.assertEqual(result["sink"], "local_file")
        self.assertEqual(result["fallback_reason"], "RuntimeError")

    def test_default_log_is_local_hash_chained_and_does_not_open_database(self):
        with tempfile.TemporaryDirectory() as directory, patch.object(
            logs, "_LOCAL_LOG_ROOT", Path(directory)
        ), patch.dict(os.environ, {
            "RENDER_SERVICE_ID": "srv-not-clone",
            "GREENCO_CLONE_DB_ISOLATED": "true",
        }, clear=True), patch.object(logs.database, "connection") as database_connection:
            first = logs.record_event("greenco-librarian", "agent.started", metadata={"status": "ready"})
            second = logs.record_event("greenco-librarian", "agent.completed", metadata={"status": "passed"})
            events = logs.read_events("greenco-librarian", limit=10)
            chain = logs.verify_chain("greenco-librarian", limit=10)
        self.assertTrue(first["recorded"])
        self.assertFalse(first["durable"])
        self.assertEqual(first["sink"], "local_file")
        self.assertTrue(second["recorded"])
        self.assertEqual([row["event_type"] for row in events], ["agent.completed", "agent.started"])
        self.assertTrue(chain["verified"])
        self.assertEqual(chain["checked"], 2)
        database_connection.assert_not_called()

    def test_ensure_schema_is_noop_until_clone_database_isolation_is_verified(self):
        with patch.dict(os.environ, {
            "RENDER_SERVICE_ID": "srv-not-clone",
            "GREENCO_CLONE_DB_ISOLATED": "true",
        }, clear=True), patch.object(logs.database, "connection") as database_connection:
            self.assertFalse(logs.ensure_schema())
        database_connection.assert_not_called()

    def test_database_logging_requires_exact_clone_service_and_explicit_flag(self):
        with patch.dict(os.environ, {
            "RENDER_SERVICE_ID": "srv-not-clone",
            "GREENCO_CLONE_DB_ISOLATED": "true",
        }, clear=True):
            self.assertFalse(logs.database_logging_enabled())
        with patch.dict(os.environ, {
            "RENDER_SERVICE_ID": logs.CLONE_SERVICE_ID,
            "GREENCO_CLONE_DB_ISOLATED": "true",
            "GREENCO_CLONE_DATABASE_NAME": "greenco_clone_matrix",
            "GREENCO_CLONE_DATABASE_HOST": "test",
            "DATABASE_URL": "postgresql://user:pass@test/greenco_clone_matrix",
        }, clear=True):
            self.assertTrue(logs.database_logging_enabled())
        with patch.dict(os.environ, {
            "RENDER_SERVICE_ID": logs.CLONE_SERVICE_ID,
            "GREENCO_CLONE_DB_ISOLATED": "false",
        }, clear=True):
            self.assertFalse(logs.database_logging_enabled())


if __name__ == "__main__":
    unittest.main()
