import unittest
from unittest.mock import patch

import clone_gate_control_plane as plane
import concierge_gate_contract as contract
import librarian_connection_checker as librarian


class LibrarianThreeStateOverrideTests(unittest.TestCase):
    def test_real_librarian_adapter_is_registered_with_all_three_states(self):
        items = {item["gate_id"]: item for item in contract.gate_actuator_inventory()}
        self.assertIn("librarian_connection_checker_override", items)
        self.assertEqual(
            items["librarian_connection_checker_override"]["supported_states"],
            ["NORMAL_OPERATIONAL", "OPEN", "CLOSED"],
        )
        gates = {item["gate_id"]: item for item in plane.inventory()}
        self.assertEqual(
            gates["librarian_connection_checker_override"]["state_contract_status"],
            "registered",
        )

    def test_actuator_persists_and_reads_back_each_of_three_states(self):
        adapter = librarian._LibrarianAdministrativeGateActuator()
        expiry = "2030-01-01T00:00:00+00:00"
        for state in contract.GateState:
            purpose = "bounded test" if state == contract.GateState.OPEN else ""
            expires_at = expiry if state == contract.GateState.OPEN else None
            with self.subTest(state=state.value), \
                 patch.object(librarian, "verify_clone_database_isolation",
                              return_value={"isolation_attested": True}), \
                 patch.object(librarian.fetch, "require_malware_scanner"), \
                 patch.object(librarian.checker, "verify_schema"), \
                 patch.object(librarian.matrix, "verify_schema"), \
                 patch.object(librarian.gate_override_store, "set_state") as save, \
                 patch.object(librarian.gate_override_store, "get_state",
                              return_value=state.value):
                adapter.set_state(
                    state, actor="owner@example.test", purpose=purpose,
                    expires_at=expires_at, approval_ref="approval-1",
                )
                observed = adapter.get_state()
            save.assert_called_once_with(
                gate_id="librarian_connection_checker_override",
                state=state.value, actor="owner@example.test", purpose=purpose,
                expires_at=expires_at, approval_ref="approval-1",
            )
            self.assertEqual(observed, state)

    def test_contract_dispatches_owner_override_through_registered_subsystem(self):
        with patch("owner_auth.allowed_emails", return_value={"owner@example.test"}), \
             patch.object(librarian, "verify_clone_database_isolation", return_value={"isolation_attested": True}), \
             patch.object(librarian.gate_override_store, "get_state", side_effect=["NORMAL_OPERATIONAL", "CLOSED"]), \
             patch.object(librarian.gate_override_store, "set_state") as save, \
             patch.object(librarian.gate_override_store, "record_event"):
            result = contract.set_gate_state(
                gate_id="librarian_connection_checker_override",
                state="CLOSED", actor="owner@example.test",
                approval_ref="approval-2",
            )
        self.assertTrue(result["verified"])
        self.assertEqual(result["state"], "CLOSED")
        save.assert_called_once()

    def test_station_owner_route_can_dispatch_three_state_gate_action(self):
        from concierge_station_controller import dispatch
        with patch("owner_auth.allowed_emails", return_value={"owner@example.test"}), \
             patch.object(contract, "set_gate_state", return_value={
                 "gate_id": "librarian_connection_checker_override",
                 "state": "NORMAL_OPERATIONAL", "verified": True,
             }) as set_state:
            result = dispatch(
                actor="owner@example.test",
                payload={
                    "kind": "gate_state",
                    "gate_id": "librarian_connection_checker_override",
                    "state": "NORMAL_OPERATIONAL",
                    "approval_ref": "approval-3",
                },
            )
        self.assertEqual(result["kind"], "gate_state")
        set_state.assert_called_once()


if __name__ == "__main__":
    unittest.main()
