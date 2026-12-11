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
        with patch.dict("os.environ", {"GREENCO_CLONE_RECOVERY_TOKEN": "x" * 32}), \
             patch.object(runtime, "_RECOVERY_WORKER_STARTED", True), \
             patch.object(runtime.store, "verify_schema", return_value={"ready": True}), \
             patch.object(runtime.store, "get_active_windows", return_value=[window]):
            result = runtime.status()
        self.assertTrue(result["ready"])
        self.assertEqual(result["state"], "open")
        self.assertEqual(result["active_window_count"], 1)

    def test_status_keeps_failed_close_visible_and_unready(self):
        window = {"window_id": "window-2", "status": "restore_failed", "internal_open": True}
        with patch.dict("os.environ", {"GREENCO_CLONE_RECOVERY_TOKEN": "x" * 32}), \
             patch.object(runtime, "_RECOVERY_WORKER_STARTED", True), \
             patch.object(runtime.store, "verify_schema", return_value={"ready": True}), \
             patch.object(runtime.store, "get_active_windows", return_value=[window]):
            result = runtime.status()
        self.assertEqual(result["state"], "open")
        self.assertFalse(result["ready"])
        self.assertIn("supervisor_window_close_or_restore_unresolved", result["blockers"])

    def test_status_is_unready_without_expiry_recovery_worker(self):
        with patch.dict("os.environ", {"GREENCO_CLONE_RECOVERY_TOKEN": "x" * 32}), \
             patch.object(runtime, "_RECOVERY_WORKER_STARTED", False), \
             patch.object(runtime.store, "verify_schema", return_value={"ready": True}), \
             patch.object(runtime.store, "get_active_windows", return_value=[]):
            result = runtime.status()
        self.assertFalse(result["ready"])
        self.assertIn("expiry_recovery_worker_not_started", result["blockers"])

    def test_recovery_principal_requires_dedicated_secret(self):
        backend = runtime.PostgresCloneGateBackend()
        with patch.dict("os.environ", {}, clear=True):
            self.assertFalse(backend.authorize_recovery("clone-supervisor-recovery"))
        with patch.dict("os.environ", {"GREENCO_CLONE_RECOVERY_TOKEN": "x" * 32}, clear=True):
            self.assertTrue(backend.authorize_recovery("clone-supervisor-recovery"))

    def test_all_real_preflights_must_pass_before_window_activation(self):
        import access_boundary
        import connection_checker_fetch
        import connection_checker_store
        import greenco_clone_control
        import greenco_knowledge_matrix
        import greenco_operational_log
        import internal_recovery_controller
        import librarian_connection_checker
        import sandbox_runner
        owner = "owner@example.test"
        with patch.dict("os.environ", {"GREENCO_CLONE_RECOVERY_TOKEN": "x" * 32}), \
             patch.object(runtime, "_RECOVERY_WORKER_STARTED", True), \
             patch("owner_auth.allowed_emails", return_value={owner}), \
             patch.object(librarian_connection_checker, "verify_clone_database_isolation", return_value={"ok": True}), \
             patch.object(connection_checker_store, "verify_schema", return_value={"ready": True}), \
             patch.object(greenco_knowledge_matrix, "verify_schema", return_value={"ready": True}), \
             patch.object(access_boundary, "capability_report", return_value={
                 "default": "deny", "member_scoped": True, "resource_and_action_bound": True,
                 "external_connectors_enforced": True,
             }), \
             patch.object(greenco_clone_control, "coordination_route_allowed", side_effect=[True, False]), \
             patch.object(connection_checker_fetch, "malware_scanner_readiness", return_value={"ready": True}), \
             patch.object(sandbox_runner, "status", return_value={
                 "network_policy": "deny-all", "guest_receives_render_api_key": False,
             }), \
             patch.object(runtime.database, "protected_diagnostics_enabled", return_value=True), \
             patch.object(greenco_operational_log, "operational_log_status", return_value={"sink": "postgres"}), \
             patch.object(internal_recovery_controller, "recovery_manifest", return_value={
                 "operational_log_store": {"backup_restore_verified": True},
             }), \
             patch.object(runtime.store, "verify_schema", return_value={"ready": True}):
            checks = runtime.PostgresCloneGateBackend().preflight_test_window(owner)
        self.assertTrue(all(checks.values()), checks)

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
