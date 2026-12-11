import unittest
from unittest.mock import patch

import clone_supervisor_runtime as runtime


class SupervisorRuntimeTests(unittest.TestCase):
    def test_status_fails_closed_when_migration_is_missing(self):
        with patch.object(runtime.store, "verify_schema", side_effect=RuntimeError("missing")):
            result = runtime.status()
        self.assertFalse(result["ready"])
        self.assertEqual(result["state"], "not_operational")
        self.assertTrue(result["blockers"])

    def test_status_reports_durable_active_window(self):
        window = {"window_id": "window-1", "status": "active", "internal_open": True}
        with patch.object(runtime.store, "verify_schema", return_value={"ready": True}), \
             patch.object(runtime.store, "get_active_windows", return_value=[window]):
            result = runtime.status()
        self.assertTrue(result["ready"])
        self.assertEqual(result["state"], "open")
        self.assertEqual(result["active_window_count"], 1)

    def test_recovery_principal_is_not_enabled_by_default(self):
        backend = runtime.PostgresCloneGateBackend()
        self.assertFalse(backend.authorize_recovery("clone-supervisor-recovery"))

    def test_regular_mode_restore_refuses_open_internal_window(self):
        backend = runtime.PostgresCloneGateBackend()
        snapshot = {"mode": "normal", "clone_service_id": "srv-dc9j8jou01pc73a9sa10"}
        with patch.object(runtime.store, "internal_window_is_open", return_value=True):
            with self.assertRaisesRegex(runtime.GateControllerError, "still_open"):
                backend.restore_regular_mode(snapshot=snapshot, actor="owner@example.test", window_id="window-1")

    def test_regular_mode_restore_requires_clone_snapshot(self):
        backend = runtime.PostgresCloneGateBackend()
        with patch.object(runtime.store, "internal_window_is_open", return_value=False), \
             patch.object(runtime.store, "audit") as audit:
            with self.assertRaisesRegex(runtime.GateControllerError, "snapshot_invalid"):
                backend.restore_regular_mode(snapshot={"mode": "normal", "clone_service_id": "master"}, actor="owner", window_id="window-1")
        audit.assert_not_called()


if __name__ == "__main__":
    unittest.main()
