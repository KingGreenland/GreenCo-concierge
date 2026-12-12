import unittest
from unittest.mock import patch

import clone_gate_control_plane as plane
import concierge_gate_contract as contract
import clone_supervisor_runtime as supervisor


class CloneSupervisorThreeStateOverrideTests(unittest.TestCase):
    def test_real_supervisor_adapter_is_registered_with_three_states(self):
        items = {item["gate_id"]: item for item in contract.gate_actuator_inventory()}
        self.assertIn("clone_internal_test_window_override", items)
        self.assertEqual(
            items["clone_internal_test_window_override"]["supported_states"],
            ["NORMAL_OPERATIONAL", "OPEN", "CLOSED"],
        )
        gates = {item["gate_id"]: item for item in plane.inventory()}
        self.assertEqual(
            gates["clone_internal_test_window_override"]["state_contract_status"],
            "registered",
        )

    def test_closed_override_persists_and_requires_no_window_close_when_none_active(self):
        adapter = supervisor._CloneSupervisorAdministrativeGateActuator()
        with patch("librarian_connection_checker.verify_clone_database_isolation",
                   return_value={"isolation_attested": True}), \
             patch("clone_gate_override_store.set_state") as save, \
             patch.object(supervisor.store, "verify_schema"), \
             patch.object(supervisor.store, "get_active_windows", return_value=[]):
            adapter.set_state(
                contract.GateState.CLOSED, actor="owner@example.test",
                purpose="", expires_at=None, approval_ref="approval-1",
            )
        save.assert_called_once_with(
            gate_id="clone_internal_test_window_override",
            state="CLOSED", actor="owner@example.test", purpose="",
            expires_at=None, approval_ref="approval-1",
        )

    def test_closed_override_does_not_end_window_until_librarian_gate_is_closed(self):
        adapter = supervisor._CloneSupervisorAdministrativeGateActuator()
        with patch("librarian_connection_checker.verify_clone_database_isolation"), \
             patch("clone_gate_override_store.set_state"), \
             patch.object(supervisor.store, "verify_schema"), \
             patch.object(supervisor.store, "get_active_windows",
                          return_value=[{"window_id": "window-1"}]), \
             patch.object(supervisor.PostgresCloneGateBackend,
                          "librarian_gate_is_closed", return_value=False), \
             patch.object(supervisor, "actuate") as end_window:
            with self.assertRaisesRegex(
                supervisor.GateControllerError,
                "librarian_gate_must_be_closed_before_supervisor_override_close",
            ):
                adapter.set_state(
                    contract.GateState.CLOSED, actor="owner@example.test",
                    purpose="", expires_at=None, approval_ref="approval-2",
                )
        end_window.assert_not_called()

    def test_closed_override_ends_active_windows_after_librarian_close(self):
        adapter = supervisor._CloneSupervisorAdministrativeGateActuator()
        with patch("librarian_connection_checker.verify_clone_database_isolation"), \
             patch("clone_gate_override_store.set_state"), \
             patch.object(supervisor.store, "verify_schema"), \
             patch.object(supervisor.store, "get_active_windows",
                          return_value=[{"window_id": "window-1"}]), \
             patch.object(supervisor.PostgresCloneGateBackend,
                          "librarian_gate_is_closed", return_value=True), \
             patch.object(supervisor, "actuate", return_value={
                 "status": "closed_and_restored",
             }) as end_window:
            adapter.set_state(
                contract.GateState.CLOSED, actor="owner@example.test",
                purpose="", expires_at=None, approval_ref="approval-3",
            )
        end_window.assert_called_once_with(
            action="end", actor="owner@example.test", window_id="window-1",
            reason="owner_supervisor_gate_override_closed",
        )

    def test_open_override_requires_supervisor_recovery_and_preflight_readiness(self):
        adapter = supervisor._CloneSupervisorAdministrativeGateActuator()
        with patch("librarian_connection_checker.verify_clone_database_isolation"), \
             patch.object(supervisor, "status", return_value={
                 "ready": True, "blockers": [],
             }), \
             patch("internal_recovery_controller.recovery_manifest", return_value={
                 "operational_log_store": {"backup_restore_verified": True},
             }), \
             patch.object(supervisor.PostgresCloneGateBackend,
                          "librarian_gate_is_open", return_value=True), \
             patch("clone_gate_override_store.set_state") as save:
            adapter.set_state(
                contract.GateState.OPEN, actor="owner@example.test",
                purpose="bounded supervisor test", expires_at="2030-01-01T00:10:00+00:00",
                approval_ref="approval-open",
            )
        save.assert_called_once()

        with patch("librarian_connection_checker.verify_clone_database_isolation"), \
             patch.object(supervisor, "status", return_value={
                 "ready": True, "blockers": ["separate_recovery_principal_not_ready"],
             }), \
             patch("internal_recovery_controller.recovery_manifest", return_value={
                 "operational_log_store": {"backup_restore_verified": True},
             }), \
             patch.object(supervisor.PostgresCloneGateBackend,
                          "librarian_gate_is_open", return_value=True), \
             patch("clone_gate_override_store.set_state") as save:
            with self.assertRaisesRegex(
                supervisor.GateControllerError,
                "supervisor_open_preflight_not_ready",
            ):
                adapter.set_state(
                    contract.GateState.OPEN, actor="owner@example.test",
                    purpose="blocked supervisor test",
                    expires_at="2030-01-01T00:10:00+00:00",
                    approval_ref="approval-open-blocked",
                )
        save.assert_not_called()

        with patch("librarian_connection_checker.verify_clone_database_isolation"), \
             patch.object(supervisor, "status", return_value={
                 "ready": True, "blockers": [],
             }), \
             patch("internal_recovery_controller.recovery_manifest", return_value={
                 "operational_log_store": {"backup_restore_verified": True},
             }), \
             patch.object(supervisor.PostgresCloneGateBackend,
                          "librarian_gate_is_open", return_value=False), \
             patch("clone_gate_override_store.set_state") as save:
            with self.assertRaisesRegex(
                supervisor.GateControllerError,
                "librarian_gate_must_be_open_before_supervisor_override_open",
            ):
                adapter.set_state(
                    contract.GateState.OPEN, actor="owner@example.test",
                    purpose="blocked until Librarian is open",
                    expires_at="2030-01-01T00:10:00+00:00",
                    approval_ref="approval-librarian-closed",
                )
        save.assert_not_called()

    def test_supervisor_start_acknowledges_open_override_and_blocks_closed(self):
        with patch("librarian_connection_checker.verify_clone_database_isolation"), \
             patch("clone_gate_override_store.get_state", return_value="OPEN"), \
             patch.object(supervisor.store, "verify_schema"), \
             patch.object(supervisor, "CloneSupervisorGateController") as controller:
            controller.return_value.start_test_window.return_value = {
                "status": "active", "window_id": "window-2",
            }
            result = supervisor.actuate(action="start", actor="owner@example.test")
        self.assertEqual(result["gate_override_state"], "OPEN")
        self.assertTrue(result["gate_override_acknowledged"])
        controller.return_value.start_test_window.assert_called_once()

        with patch("librarian_connection_checker.verify_clone_database_isolation"), \
             patch("clone_gate_override_store.get_state", return_value="CLOSED"), \
             patch.object(supervisor.store, "verify_schema") as schema, \
             patch.object(supervisor, "CloneSupervisorGateController") as controller:
            with self.assertRaisesRegex(
                supervisor.GateControllerError,
                "supervisor_gate_closed_by_owner_override",
            ):
                supervisor.actuate(action="start", actor="owner@example.test")
        schema.assert_not_called()
        controller.assert_not_called()


if __name__ == "__main__":
    unittest.main()
