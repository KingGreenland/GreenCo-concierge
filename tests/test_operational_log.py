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
        with patch.object(logs.database, "database_url", return_value="postgresql://test"), \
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

    def test_database_unavailable_never_claims_durable_record(self):
        with patch.object(logs.database, "database_url", return_value=""):
            result = logs.record_event("greenco-test-agent", "system.started")
        self.assertFalse(result["recorded"])
        self.assertFalse(result["durable"])
        self.assertEqual(result["error_code"], "RuntimeError")


if __name__ == "__main__":
    unittest.main()
