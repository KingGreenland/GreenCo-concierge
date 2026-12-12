import unittest
from datetime import datetime, timedelta, timezone
from unittest.mock import patch

from gate_control_protocol import (
    BASELINE_GATE_IDS, OUTSIDE_ACCESS_GATE_ID, GateControlError, GateControlProtocol,
)


class MemoryGateStateStore:
    def __init__(self, states=None, fail_writes=False):
        self.states = states or {}
        self.events = []
        self.fail_writes = fail_writes

    def load_gate_states(self):
        from copy import deepcopy
        return deepcopy(self.states)

    def persist_event(self, event, gate_state=None):
        if self.fail_writes and gate_state is not None:
            raise RuntimeError("fixture_store_unavailable")
        from copy import deepcopy
        if gate_state is not None:
            self.states[gate_state["gate_id"]] = deepcopy(gate_state)
        self.events.append(deepcopy(event))


class GateControlProtocolTests(unittest.TestCase):
    def setUp(self):
        self.g = GateControlProtocol()

    def prepare_outside_closed(self):
        command = self.g.request_override(
            gate_id=OUTSIDE_ACCESS_GATE_ID, action="CLOSED", actor="owner",
            authorized=True, reason="verify default closed state in simulator")
        self.g.record_simulated_feedback(
            gate_id=OUTSIDE_ACCESS_GATE_ID, command_id=command["command_id"],
            observed_state="CLOSED", interlocks_verified=True,
            controller_id="SIMULATOR:test")

    def test_simulation_adapter_uses_station_canonical_gate_ids(self):
        import clone_gate_control_plane
        self.assertIs(BASELINE_GATE_IDS, clone_gate_control_plane.PHYSICAL_BASELINE_GATE_IDS)
        self.assertEqual(OUTSIDE_ACCESS_GATE_ID, clone_gate_control_plane.OUTSIDE_ACCESS_GATE_ID)

    def test_baseline_inventory_and_outside_boundary_are_distinct(self):
        snap = self.g.snapshot()
        self.assertEqual(len(BASELINE_GATE_IDS), 37)
        self.assertEqual(snap["gate_count"], 38)
        self.assertNotIn(OUTSIDE_ACCESS_GATE_ID, BASELINE_GATE_IDS)
        self.assertEqual(snap["outside_gate_observed_state"], "UNKNOWN")
        self.assertEqual(snap["outside_gate_default_state"], "CLOSED")
        self.assertFalse(snap["physical_actuation_enabled"])
        self.assertFalse(snap["audit_persistence"])
        self.assertFalse(snap["state_persistence"])

    def test_unauthorized_override_rejected(self):
        with self.assertRaisesRegex(GateControlError, "owner_authorization_required"):
            self.g.request_override(gate_id=OUTSIDE_ACCESS_GATE_ID, action="OPEN",
                                    actor="intruder", authorized=False, reason="access")

    def test_outside_gate_open_denied_for_non_access_purpose_without_window(self):
        with self.assertRaisesRegex(GateControlError, "outside_gate_open_requires"):
            self.g.request_override(gate_id=OUTSIDE_ACCESS_GATE_ID, action="OPEN",
                actor="owner", authorized=True, reason="routine test", function_id="routine_test")

    def test_authorized_access_can_request_open_but_does_not_actuate(self):
        self.prepare_outside_closed()
        result = self.g.request_override(gate_id=OUTSIDE_ACCESS_GATE_ID, action="OPEN",
            actor="owner", authorized=True, reason="approved visitor access", function_id="access")
        self.assertFalse(result["physical_actuator_commanded"])
        self.assertEqual(result["gate"]["observed_state"], "CLOSED")
        self.assertEqual(result["gate"]["desired_state"], "OPEN")

    def test_final_test_window_is_authorized_and_time_limited(self):
        with self.assertRaises(GateControlError):
            self.g.open_final_test_window(actor="owner", authorized=False, reason="final test")
        with self.assertRaisesRegex(GateControlError, "outside_gate_closed_state_and_interlocks"):
            self.g.open_final_test_window(actor="owner", authorized=True,
                reason="scheduled full system route mapping", duration_seconds=60)
        self.prepare_outside_closed()
        window = self.g.open_final_test_window(actor="owner", authorized=True,
            reason="scheduled full system route mapping", duration_seconds=60)
        self.assertEqual(window["status"], "ACTIVE")
        self.assertTrue(self.g.snapshot()["test_window_active"])

    def test_wrong_or_stale_feedback_fails_closed(self):
        self.prepare_outside_closed()
        result = self.g.request_override(gate_id=OUTSIDE_ACCESS_GATE_ID, action="OPEN",
            actor="owner", authorized=True, reason="approved access")
        with self.assertRaisesRegex(GateControlError, "stale_or_conflicting"):
            self.g.record_simulated_feedback(gate_id=OUTSIDE_ACCESS_GATE_ID,
                command_id="wrong", observed_state="OPEN", interlocks_verified=True,
                controller_id="SIMULATOR:test")
        failed = self.g.record_simulated_feedback(gate_id=OUTSIDE_ACCESS_GATE_ID,
            command_id=result["command_id"], observed_state="CLOSED",
            interlocks_verified=False, controller_id="SIMULATOR:test")
        self.assertEqual(failed["status"], "HOLD_FAIL_CLOSED")
        self.assertFalse(failed["physical_actuator_commanded"])

    def test_expired_final_window_leaves_gate_override_unchanged(self):
        start = datetime(2026, 12, 11, 12, 0, tzinfo=timezone.utc)
        self.prepare_outside_closed()
        with patch("gate_control_protocol._now", return_value=start):
            self.g.open_final_test_window(actor="owner", authorized=True,
                reason="scheduled final exploration", duration_seconds=60)
            self.g.request_override(gate_id=OUTSIDE_ACCESS_GATE_ID, action="OPEN",
                actor="owner", authorized=True, reason="final exploration",
                function_id="final_full_system_exploration")
        with patch("gate_control_protocol._now", return_value=start + timedelta(seconds=61)):
            snap = self.g.snapshot()
        self.assertEqual(snap["test_window"]["status"], "EXPIRED")
        outside = next(row for row in snap["gates"] if row["gate_id"] == OUTSIDE_ACCESS_GATE_ID)
        self.assertEqual(outside["desired_state"], "OPEN")
        self.assertEqual(outside["control_status"], "COMMAND_PENDING_SIMULATION_ONLY")
        self.assertIsNotNone(outside["pending_command_id"])
        self.assertTrue(outside["override_active"])
        self.assertFalse(snap["physical_actuation_enabled"])

    def test_open_request_rejected_when_closed_state_has_unverified_interlocks(self):
        command = self.g.request_override(gate_id=OUTSIDE_ACCESS_GATE_ID, action="CLOSED",
            actor="owner", authorized=True, reason="close for interlock test")
        self.g.record_simulated_feedback(gate_id=OUTSIDE_ACCESS_GATE_ID,
            command_id=command["command_id"], observed_state="CLOSED",
            interlocks_verified=False, controller_id="SIMULATOR:test")
        with self.assertRaisesRegex(GateControlError, "interlocks_must_be_verified"):
            self.g.request_override(gate_id=OUTSIDE_ACCESS_GATE_ID, action="OPEN",
                actor="owner", authorized=True, reason="do not open with unverified interlocks")

    def test_expired_window_requires_explicit_gate_close_and_release_before_reopen(self):
        self.prepare_outside_closed()
        start = datetime(2026, 12, 11, 12, 0, tzinfo=timezone.utc)
        self.g._gates[OUTSIDE_ACCESS_GATE_ID]["program_id"] = "TEST-OUTSIDE-ACCESS-PROGRAM"
        with patch("gate_control_protocol._now", return_value=start):
            self.g.open_final_test_window(actor="owner", authorized=True,
                reason="scheduled final exploration", duration_seconds=60)
            opened = self.g.request_override(gate_id=OUTSIDE_ACCESS_GATE_ID, action="OPEN",
                actor="owner", authorized=True, reason="final exploration",
                function_id="final_full_system_exploration")
            self.g.record_simulated_feedback(
                gate_id=OUTSIDE_ACCESS_GATE_ID, command_id=opened["command_id"],
                observed_state="OPEN", interlocks_verified=True,
                controller_id="SIMULATOR:test")
        with patch("gate_control_protocol._now", return_value=start + timedelta(seconds=61)):
            snap = self.g.snapshot()
            self.assertEqual(snap["test_window"]["status"], "EXPIRED")
            with self.assertRaisesRegex(GateControlError, "outside_gate_closed_state_and_interlocks"):
                self.g.open_final_test_window(actor="owner", authorized=True,
                    reason="second final exploration", duration_seconds=60)
        outside = next(row for row in snap["gates"] if row["gate_id"] == OUTSIDE_ACCESS_GATE_ID)
        self.assertEqual(outside["observed_state"], "OPEN")
        self.assertEqual(outside["desired_state"], "OPEN")
        self.assertTrue(outside["override_active"])
        self.assertIsNone(outside["pending_command_id"])

        # Only an explicit switch command may change the latched gate state.
        closed = self.g.request_override(gate_id=OUTSIDE_ACCESS_GATE_ID, action="CLOSED",
            actor="owner", authorized=True, reason="owner switch close")
        self.g.record_simulated_feedback(
            gate_id=OUTSIDE_ACCESS_GATE_ID, command_id=closed["command_id"],
            observed_state="CLOSED", interlocks_verified=True,
            controller_id="SIMULATOR:test")
        handed = self.g.release_override(
            gate_id=OUTSIDE_ACCESS_GATE_ID, actor="owner", authorized=True)
        self.assertEqual(handed["status"], "RETURNED_TO_ASSOCIATED_PROGRAM")
        with patch("gate_control_protocol._now", return_value=start + timedelta(seconds=62)):
            reopened = self.g.open_final_test_window(actor="owner", authorized=True,
                reason="verified second final exploration", duration_seconds=60)
        self.assertEqual(reopened["status"], "ACTIVE")

    def test_legacy_close_alias_is_normalized_to_closed_state(self):
        result = self.g.request_override(gate_id=OUTSIDE_ACCESS_GATE_ID, action="CLOSE",
            actor="owner", authorized=True, reason="legacy close alias")
        self.assertEqual(result["gate"]["desired_state"], "CLOSED")

    def test_malformed_action_rejected_as_validation_error(self):
        with self.assertRaisesRegex(GateControlError, "action_must_be"):
            self.g.request_override(gate_id=OUTSIDE_ACCESS_GATE_ID, action=[],
                actor="owner", authorized=True, reason="invalid action")

    def test_conflicting_command_rejected_while_feedback_pending(self):
        self.prepare_outside_closed()
        self.g.request_override(gate_id=OUTSIDE_ACCESS_GATE_ID, action="OPEN",
            actor="owner", authorized=True, reason="approved access")
        with self.assertRaisesRegex(GateControlError, "pending_command_blocks"):
            self.g.request_override(gate_id=OUTSIDE_ACCESS_GATE_ID, action="CLOSED",
                actor="owner", authorized=True, reason="conflicting close")

    def test_non_simulator_feedback_rejected(self):
        with self.assertRaisesRegex(GateControlError, "only_explicit_simulator"):
            self.g.record_simulated_feedback(gate_id=OUTSIDE_ACCESS_GATE_ID,
                command_id="x", observed_state="CLOSED", interlocks_verified=True,
                controller_id="PLC-1")

    def test_program_handoff_requires_verified_state_and_interlocks(self):
        with self.assertRaises(GateControlError):
            self.g.release_override(gate_id=OUTSIDE_ACCESS_GATE_ID, actor="owner", authorized=True)
        self.g._gates[OUTSIDE_ACCESS_GATE_ID]["program_id"] = "TEST-OUTSIDE-ACCESS-PROGRAM"
        result = self.g.request_override(gate_id=OUTSIDE_ACCESS_GATE_ID, action="CLOSED",
            actor="owner", authorized=True, reason="close after access")
        self.g.record_simulated_feedback(gate_id=OUTSIDE_ACCESS_GATE_ID,
            command_id=result["command_id"], observed_state="CLOSED", interlocks_verified=True,
            controller_id="SIMULATOR:test")
        handed = self.g.release_override(gate_id=OUTSIDE_ACCESS_GATE_ID, actor="owner", authorized=True)
        self.assertEqual(handed["status"], "RETURNED_TO_ASSOCIATED_PROGRAM")

    def test_handoff_rejects_conflicting_desired_and_observed_states(self):
        self.g._gates[OUTSIDE_ACCESS_GATE_ID].update({
            "program_id": "access-program", "observed_state": "OPEN",
            "desired_state": "CLOSED", "interlocks_verified": True,
            "override_active": True, "pending_command_id": None,
        })
        with self.assertRaisesRegex(
            GateControlError, "desired_and_observed_state_must_match_before_handoff"
        ):
            self.g.release_override(
                gate_id=OUTSIDE_ACCESS_GATE_ID, actor="owner", authorized=True,
            )
        snapshot = self.g.snapshot()
        gate = snapshot["gates"][-1]
        self.assertEqual(gate["control_status"], "HOLD_STATE_CONFLICT")
        self.assertTrue(gate["override_active"])
        self.assertEqual(
            snapshot["recent_events"][-1]["event"],
            "override_handoff_blocked_state_conflict",
        )
        self.assertEqual(
            snapshot["recent_events"][-1]["details"]["decision"], "hold",
        )

    def test_handoff_requires_verified_associated_program_identity(self):
        result = self.g.request_override(gate_id=OUTSIDE_ACCESS_GATE_ID, action="CLOSED",
            actor="owner", authorized=True, reason="close after access")
        self.g.record_simulated_feedback(gate_id=OUTSIDE_ACCESS_GATE_ID,
            command_id=result["command_id"], observed_state="CLOSED", interlocks_verified=True,
            controller_id="SIMULATOR:test")
        with self.assertRaisesRegex(GateControlError, "associated_program_identity_required"):
            self.g.release_override(gate_id=OUTSIDE_ACCESS_GATE_ID, actor="owner", authorized=True)

    def test_closing_test_window_does_not_change_pending_gate_command(self):
        self.prepare_outside_closed()
        start = datetime(2026, 12, 11, 12, 0, tzinfo=timezone.utc)
        with patch("gate_control_protocol._now", return_value=start):
            self.g.open_final_test_window(actor="owner", authorized=True,
                reason="scheduled final exploration", duration_seconds=60)
            self.g.request_override(gate_id=OUTSIDE_ACCESS_GATE_ID, action="OPEN",
                actor="owner", authorized=True, reason="final exploration",
                function_id="final_full_system_exploration")
        with patch("gate_control_protocol._now", return_value=start + timedelta(seconds=61)):
            self.g.snapshot()
            before = self.g._gates[OUTSIDE_ACCESS_GATE_ID]["pending_command_id"]
            self.g.close_final_test_window(actor="owner", authorized=True,
                reason="close expired test window")
            after = self.g._gates[OUTSIDE_ACCESS_GATE_ID]["pending_command_id"]
        self.assertEqual(before, after)

    def test_window_expiry_leaves_already_closed_gate_unchanged(self):
        start = datetime(2026, 12, 11, 12, 0, tzinfo=timezone.utc)
        self.prepare_outside_closed()
        with patch("gate_control_protocol._now", return_value=start):
            self.g.open_final_test_window(actor="owner", authorized=True,
                reason="scheduled full system exploration", duration_seconds=60)
        with patch("gate_control_protocol._now", return_value=start + timedelta(seconds=61)):
            snap = self.g.snapshot()
        outside = next(row for row in snap["gates"] if row["gate_id"] == OUTSIDE_ACCESS_GATE_ID)
        self.assertEqual(outside["observed_state"], "CLOSED")
        self.assertEqual(outside["desired_state"], "CLOSED")
        self.assertIsNone(outside["pending_command_id"])

    def test_durable_operational_audit_result_is_reported(self):
        import greenco_operational_log
        with patch.object(greenco_operational_log, "record_event", return_value={
            "recorded": True, "durable": True, "event_id": "durable-test-event"
        }):
            durable_controller = GateControlProtocol()
            durable_controller._append_event("owner", "test_durable_audit", {"gate_id": OUTSIDE_ACCESS_GATE_ID})
        snap = durable_controller.snapshot()
        self.assertTrue(snap["audit_persistence"])
        self.assertGreaterEqual(snap["audit_durable_event_count"], 2)
        self.assertTrue(snap["recent_events"][-1]["audit"]["durable"])

    def test_internal_unknown_gate_fails_closed_for_open(self):
        with self.assertRaisesRegex(GateControlError, "unknown_observed_state"):
            self.g.request_override(gate_id="GATE-0001", action="OPEN",
                actor="owner", authorized=True, reason="approved test")

    def test_final_test_open_requires_active_window_and_explicit_function(self):
        with self.assertRaisesRegex(GateControlError, "outside_gate_open_requires"):
            self.g.request_override(gate_id=OUTSIDE_ACCESS_GATE_ID, action="OPEN",
                actor="owner", authorized=True, reason="test exploration",
                function_id="final_full_system_exploration")
        with self.assertRaisesRegex(GateControlError, "outside_gate_closed_state_and_interlocks"):
            self.g.open_final_test_window(actor="owner", authorized=True,
                reason="scheduled integrated exploration", duration_seconds=60)
        self.prepare_outside_closed()
        self.g.open_final_test_window(actor="owner", authorized=True,
            reason="scheduled integrated exploration", duration_seconds=60)
        result = self.g.request_override(gate_id=OUTSIDE_ACCESS_GATE_ID, action="OPEN",
            actor="owner", authorized=True, reason="scheduled final exploration",
            function_id="final_full_system_exploration")
        self.assertFalse(result["physical_actuator_commanded"])

    def test_clone_http_api_is_owner_gated_and_child_listener_is_loopback(self):
        from pathlib import Path
        app_path = Path(__file__).resolve().parents[1] / "app.py"
        if not app_path.is_file():
            self.skipTest("app.py is not present in the focused temporary test fixture")
        source = app_path.read_text(encoding="utf-8")
        self.assertIn('_CloneStartupHTTPServer(("127.0.0.1", _clone_child_port)', source)
        self.assertIn('_CloneHTTPServer(("0.0.0.0", _clone_public_port)', source)
        self.assertIn('path == "/api/clone-interface/gates"', source)
        self.assertIn('path == "/gate-control"', source)
        get_handler = source[source.index("def do_GET"):source.index("def do_PUT")]
        post_handler = source[source.index("def do_POST"):]
        get_route = get_handler[get_handler.index('path == "/api/clone-interface/gates"'):]
        post_route = post_handler[post_handler.index('path == "/api/clone-interface/gates"'):]
        self.assertNotIn('self.command != "POST"', get_route)
        self.assertIn('self.clone_interface_token_authorized()', get_route)
        self.assertIn('self.authorized()', get_route)
        self.assertIn('self.command != "POST"', post_route)
        self.assertIn('self.same_origin_request()', post_route)
        self.assertIn('self.authorized()', post_route)
        self.assertIn('rate_limited(self.authenticated_email() or "owner-admin"', post_route)
        self.assertIn('action == "record_simulated_feedback"', post_route)

    def test_operator_panel_is_explicitly_simulation_only_and_uses_clone_api(self):
        from pathlib import Path
        panel = Path(__file__).resolve().parents[1] / "gate-control-panel.html"
        if not panel.is_file():
            self.skipTest("gate-control-panel.html is not present in the focused temporary test fixture")
        source = panel.read_text(encoding="utf-8")
        self.assertIn("SIMULATION ONLY", source)
        self.assertIn("/api/clone-interface/gates", source)
        self.assertIn("credentials", source)
        self.assertIn("same-origin", source)
        self.assertIn("SIMULATOR FEEDBACK ONLY", source)
        self.assertIn("record_simulated_feedback", source)
        self.assertIn("selectedGate", source)
        self.assertNotIn("PLC", source.upper().replace("NO PHYSICAL", ""))

    def test_main_owner_console_links_to_gate_control(self):
        from pathlib import Path
        page = Path(__file__).resolve().parents[1] / "owner-console.html"
        if not page.is_file():
            self.skipTest("owner-console.html is not present in the focused temporary test fixture")
        self.assertIn('href="/gate-control"', page.read_text(encoding="utf-8"))

    def test_events_are_audited_and_never_claim_hardware_actuation(self):
        self.prepare_outside_closed()
        result = self.g.request_override(gate_id=OUTSIDE_ACCESS_GATE_ID, action="OPEN",
            actor="owner", authorized=True, reason="approved access")
        self.assertFalse(result["physical_actuator_commanded"])
        event = self.g.snapshot()["recent_events"][-1]
        self.assertEqual(event["event"], "override_requested")
        self.assertFalse(event["details"]["physical_actuator_commanded"])


    def test_program_bypass_holds_while_override_is_active(self):
        gate_id = "GATE-0001"
        self.g._gates[gate_id].update({
            "program_id": "access-program", "affected_functions": ["visitor-entry"],
            "observed_state": "CLOSED", "desired_state": "CLOSED", "interlocks_verified": True,
        })
        command = self.g.request_override(
            gate_id=gate_id, action="OPEN", actor="owner", authorized=True,
            reason="approved visitor access", function_id="visitor-entry",
        )
        self.g.record_simulated_feedback(
            gate_id=gate_id, command_id=command["command_id"],
            observed_state="OPEN", interlocks_verified=True,
            controller_id="SIMULATOR:test",
        )
        result = self.g.program_bypass_check(
            gate_id=gate_id, program_id="access-program", function_id="visitor-entry",
        )
        self.assertEqual(result["decision"], "HOLD")
        self.assertEqual(result["hold_reason"], "administrative_override_active")
        self.assertFalse(result["operational_authorization"])

    def test_program_bypass_resumes_only_after_verified_handback(self):
        gate_id = "GATE-0001"
        self.g._gates[gate_id].update({
            "program_id": "access-program", "affected_functions": ["visitor-entry"],
            "observed_state": "CLOSED", "desired_state": "CLOSED", "interlocks_verified": True,
        })
        command = self.g.request_override(
            gate_id=gate_id, action="OPEN", actor="owner", authorized=True,
            reason="approved visitor access", function_id="visitor-entry",
        )
        self.g.record_simulated_feedback(
            gate_id=gate_id, command_id=command["command_id"],
            observed_state="OPEN", interlocks_verified=True,
            controller_id="SIMULATOR:test",
        )
        self.g.release_override(gate_id=gate_id, actor="owner", authorized=True)
        result = self.g.program_bypass_check(
            gate_id=gate_id, program_id="access-program", function_id="visitor-entry",
        )
        self.assertEqual(result["decision"], "ALLOW_SIMULATED_FUNCTION")
        self.assertTrue(result["allowed_in_simulation"])
        self.assertFalse(result["operational_authorization"])
        self.assertFalse(result["physical_actuation_performed"])

    def test_program_bypass_is_bound_to_the_function_named_in_the_override(self):
        gate_id = "GATE-0001"
        self.g._gates[gate_id].update({
            "program_id": "access-program", "affected_functions": ["visitor-entry", "maintenance-mode"],
            "observed_state": "CLOSED", "desired_state": "CLOSED", "interlocks_verified": True,
        })
        command = self.g.request_override(
            gate_id=gate_id, action="OPEN", actor="owner", authorized=True,
            reason="approved visitor access", function_id="visitor-entry",
        )
        self.g.record_simulated_feedback(
            gate_id=gate_id, command_id=command["command_id"],
            observed_state="OPEN", interlocks_verified=True,
            controller_id="SIMULATOR:test",
        )
        self.g.release_override(gate_id=gate_id, actor="owner", authorized=True)
        wrong_function = self.g.program_bypass_check(
            gate_id=gate_id, program_id="access-program", function_id="maintenance-mode",
        )
        self.assertEqual(wrong_function["decision"], "HOLD")
        self.assertEqual(wrong_function["hold_reason"], "override_function_mismatch")
        self.assertFalse(wrong_function["operational_authorization"])
        approved_function = self.g.program_bypass_check(
            gate_id=gate_id, program_id="access-program", function_id="visitor-entry",
        )
        self.assertEqual(approved_function["decision"], "ALLOW_SIMULATED_FUNCTION")
        self.assertTrue(approved_function["allowed_in_simulation"])
        self.assertFalse(approved_function["operational_authorization"])

    def test_program_bypass_holds_closed_or_unknown_gate(self):
        result = self.g.program_bypass_check(gate_id=OUTSIDE_ACCESS_GATE_ID,
            program_id="access-program", function_id="access")
        self.assertEqual(result["decision"], "HOLD")
        self.assertEqual(result["hold_reason"], "associated_program_identity_mismatch")
        self.g._gates[OUTSIDE_ACCESS_GATE_ID]["program_id"] = "access-program"
        self.g._gates[OUTSIDE_ACCESS_GATE_ID]["affected_functions"] = ["visitor-entry"]
        self.g._gates[OUTSIDE_ACCESS_GATE_ID]["last_override_function"] = "access"
        result = self.g.program_bypass_check(gate_id=OUTSIDE_ACCESS_GATE_ID,
            program_id="access-program", function_id="access")
        self.assertEqual(result["decision"], "HOLD")
        self.assertEqual(result["hold_reason"], "gate_not_verified_open")

    def test_program_bypass_requires_exact_associated_program(self):
        self.g._gates[OUTSIDE_ACCESS_GATE_ID].update({
            "program_id": "access-program", "observed_state": "OPEN",
            "interlocks_verified": True,
        })
        result = self.g.program_bypass_check(gate_id=OUTSIDE_ACCESS_GATE_ID,
            program_id="different-program", function_id="visitor-entry")
        self.assertEqual(result["decision"], "HOLD")
        self.assertEqual(result["hold_reason"], "associated_program_identity_mismatch")


    def test_durable_store_restart_invalidates_stale_feedback_and_commands(self):
        persisted = {
            "gate_id": OUTSIDE_ACCESS_GATE_ID, "kind": "outside_access_boundary",
            "observed_state": "OPEN", "desired_state": "OPEN",
            "program_id": "access-program", "switch_id": "switch-1",
            "actuator_id": "actuator-1", "commissioning_status": "OPEN",
            "override_active": True, "interlocks_verified": True,
            "last_feedback_at": "2026-12-11T20:00:00+00:00",
            "pending_command_id": "stale-command",
            "control_status": "SIMULATED_STATE_CONFIRMED",
            "last_override_actor": "owner", "last_override_reason": "fixture",
            "last_override_function": "access",
        }
        store = MemoryGateStateStore({OUTSIDE_ACCESS_GATE_ID: persisted})
        restored = GateControlProtocol(state_store=store)
        gate = next(row for row in restored.snapshot()["gates"]
                    if row["gate_id"] == OUTSIDE_ACCESS_GATE_ID)
        self.assertTrue(restored.snapshot()["state_persistence"])
        self.assertEqual(gate["observed_state"], "UNKNOWN")
        self.assertFalse(gate["interlocks_verified"])
        self.assertTrue(gate["override_active"])
        self.assertIsNone(gate["pending_command_id"])
        self.assertEqual(gate["control_status"], "HOLD_RESTART_RECONCILIATION_REQUIRED")
        self.assertEqual(store.states[OUTSIDE_ACCESS_GATE_ID]["observed_state"], "UNKNOWN")

    def test_durable_write_failure_rolls_back_in_memory_override(self):
        store = MemoryGateStateStore(fail_writes=True)
        controller = GateControlProtocol(state_store=store)
        controller._gates[OUTSIDE_ACCESS_GATE_ID].update({
            "observed_state": "CLOSED", "desired_state": "CLOSED",
            "interlocks_verified": True,
        })
        with self.assertRaisesRegex(GateControlError, "durable_gate_state_write_failed"):
            controller.request_override(gate_id=OUTSIDE_ACCESS_GATE_ID, action="OPEN",
                actor="owner", authorized=True, reason="approved visitor access", function_id="access")
        gate = controller._gates[OUTSIDE_ACCESS_GATE_ID]
        self.assertEqual(gate["observed_state"], "CLOSED")
        self.assertEqual(gate["desired_state"], "CLOSED")
        self.assertFalse(gate["override_active"])
        self.assertIsNone(gate["pending_command_id"])

    def test_durable_transition_persists_state_and_restart_fails_closed(self):
        store = MemoryGateStateStore()
        controller = GateControlProtocol(state_store=store)
        controller._gates[OUTSIDE_ACCESS_GATE_ID]["program_id"] = "access-program"
        command = controller.request_override(gate_id=OUTSIDE_ACCESS_GATE_ID, action="CLOSED",
            actor="owner", authorized=True, reason="close for persistence test")
        controller.record_simulated_feedback(gate_id=OUTSIDE_ACCESS_GATE_ID,
            command_id=command["command_id"], observed_state="CLOSED",
            interlocks_verified=True, controller_id="SIMULATOR:test")
        controller.release_override(gate_id=OUTSIDE_ACCESS_GATE_ID, actor="owner", authorized=True)
        self.assertEqual(store.states[OUTSIDE_ACCESS_GATE_ID]["control_status"],
                         "RETURNED_TO_ASSOCIATED_PROGRAM")
        self.assertGreaterEqual(len(store.events), 4)
        restarted = GateControlProtocol(state_store=store)
        gate = next(row for row in restarted.snapshot()["gates"]
                    if row["gate_id"] == OUTSIDE_ACCESS_GATE_ID)
        self.assertEqual(gate["observed_state"], "UNKNOWN")
        self.assertTrue(gate["override_active"])
        self.assertFalse(gate["interlocks_verified"])


if __name__ == "__main__":
    unittest.main()
