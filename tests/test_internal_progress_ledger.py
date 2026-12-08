import json
import os
import tempfile
import unittest
from unittest.mock import patch

import greenco_internal_progress as progress


class InternalProgressLedgerTests(unittest.TestCase):
    def setUp(self):
        self.tempdir = tempfile.TemporaryDirectory()
        self.path = os.path.join(self.tempdir.name, "ops", "progress.jsonl")
        self.env = patch.dict(os.environ, {"GREENCO_INTERNAL_PROGRESS_LOG_PATH": self.path})
        self.env.start()

    def tearDown(self):
        self.env.stop()
        self.tempdir.cleanup()

    def test_append_read_verify_and_export(self):
        first = progress.record_event("greenco-librarian-clone", "task.started",
                                      metadata={"task": "language volume"})
        second = progress.record_event("greenco-librarian-clone", "task.completed",
                                       metadata={"result": "verified"})
        self.assertTrue(first["recorded"])
        self.assertTrue(second["recorded"])
        self.assertEqual(len(progress.read_events(component_id="greenco-librarian-clone")), 2)
        self.assertTrue(progress.verify_ledger()["verified"])
        self.assertEqual(len(progress.export_jsonl().splitlines()), 2)

    def test_master_bound_component_is_rejected_from_clone_ledger(self):
        with patch.dict(os.environ, {
            "RENDER_SERVICE_ID": "",
            "GREENCO_CLONE_INTERNAL_MODE": "true",
            "GREENCO_CLONE_ID": "greenco-concierge-evolution-test",
        }):
            with self.assertRaises(progress.InternalProgressError):
                progress.record_event("greenco-master-control", "agent.self_reported")

    def test_container_local_storage_is_not_reported_as_migration_durable(self):
        with patch.dict(os.environ, {
            "GREENCO_STORAGE_PERSISTENT": "false",
            "GREENCO_STORAGE_PERSISTENCE_VERIFIED": "false",
        }):
            result = progress.record_event("greenco-librarian-clone", "task.started")
        self.assertTrue(result["recorded"])
        self.assertFalse(result["durable"])
        self.assertEqual(result["storage_scope"], "container_local")

    def test_persistent_mount_declaration_alone_is_not_durable(self):
        with patch.dict(os.environ, {
            "GREENCO_STORAGE_PERSISTENT": "true",
            "GREENCO_STORAGE_PERSISTENCE_VERIFIED": "false",
        }):
            result = progress.record_event("greenco-librarian-clone", "task.started")
        self.assertTrue(result["recorded"])
        self.assertFalse(result["durable"])
        self.assertEqual(result["storage_scope"], "persistent_mount_declared")

    def test_persistent_mount_requires_restart_verification(self):
        with patch.dict(os.environ, {
            "GREENCO_STORAGE_PERSISTENT": "true",
            "GREENCO_STORAGE_PERSISTENCE_VERIFIED": "true",
        }):
            result = progress.record_event("greenco-librarian-clone", "task.started")
        self.assertTrue(result["recorded"])
        self.assertTrue(result["durable"])
        self.assertEqual(result["storage_scope"], "persistent_mount_verified")

    def test_secrets_are_redacted(self):
        progress.record_event("greenco-concierge-clone", "config.checked", metadata={
            "api_token": "do-not-store-this",
            "note": "Bearer abc123",
            "dsn": "postgres://user:password@host/db",
        })
        with open(self.path, encoding="utf-8") as handle:
            content = handle.read()
        self.assertNotIn("do-not-store-this", content)
        self.assertNotIn("abc123", content)
        self.assertNotIn("user:password", content)
        self.assertIn("[REDACTED]", content)

    def test_tamper_is_detected(self):
        progress.record_event("greenco-evolver-clone", "cycle.started", metadata={"cycle": 1})
        with open(self.path, encoding="utf-8") as handle:
            row = json.loads(handle.read())
        row["metadata"]["cycle"] = 2
        with open(self.path, "w", encoding="utf-8") as handle:
            handle.write(json.dumps(row) + "\n")
        self.assertFalse(progress.verify_ledger()["verified"])

    def test_invalid_event_is_rejected(self):
        with self.assertRaises(progress.InternalProgressError):
            progress.record_event("../outside", "task.started")


if __name__ == "__main__":
    unittest.main()
