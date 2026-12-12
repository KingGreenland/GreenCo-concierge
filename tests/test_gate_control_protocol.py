import unittest
from datetime import datetime, timedelta, timezone
from unittest.mock import patch

from gate_control_protocol import (
    BASELINE_GATE_IDS, OUTSIDE_ACCESS_GATE_ID, GateControlError, GateControlProtocol,
)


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

    def test_expired_final_window_requests_close_and_never_claims_physical_close(self):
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
        self.assertEqual(outside["desired_state"], "CLOSED")
        self.assertEqual(outside["control_status"], "CLOSE_REQUIRED_FEEDBACK_UNVERIFIED")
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

    def test_expired_window_cannot_be_reopened_until_close_feedback_is_verified(self):
        self.prepare_outside_closed()
        start = datetime(2026, 12, 11, 12, 0, tzinfo=timezone.utc)
        with patch("gate_control_protocol._now", return_value=start):
            self.g.open_final_test_window(actor="owner", authorized=True,
                reason="scheduled final exploration", duration_seconds=60)
            opened = self.g.request_override(gate_id=OUTSIDE_ACCESS_GATE_ID, action="OPEN",
                actor="owner", authorized=True, reason="final exploration",
                function_id="final_full_system_exploration")
        with patch("gate_control_protocol._now", return_value=start + timedelta(seconds=61)):
            snap = self.g.snapshot()
            with self.assertRaisesRegex(GateControlError, "outside_gate_closed_state_and_interlocks"):
                self.g.open_final_test_window(actor="owner", authorized=True,
                    reason="second final exploration", duration_seconds=60)
        outside = next(row for row in snap["gates"] if row["gate_id"] == OUTSIDE_ACCESS_GATE_ID)
        close_command_id = outside["pending_command_id"]
        self.assertNotEqual(close_command_id, opened["command_id"])
        self.g.record_simulated_feedback(gate_id=OUTSIDE_ACCESS_GATE_ID,
            command_id=close_command_id, observed_state="CLOSED",
            interlocks_verified=True, controller_id="SIMULATOR:test")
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
        with self.assertRaisesRegex(GateControlError, "associated_program_override_acknowledgement_required"):
            self.g.release_override(gate_id=OUTSIDE_ACCESS_GATE_ID, actor="owner", authorized=True)
        ack = self.g.acknowledge_program_override(
            gate_id=OUTSIDE_ACCESS_GATE_ID, command_id=result["command_id"],
            program_id="TEST-OUTSIDE-ACCESS-PROGRAM",
            decision="BYPASS_CHECK_PASSED", bypass_checks_passed=True)
        self.assertEqual(ack["status"], "ACKNOWLEDGED")
        self.g.register_program_handler(program_id="TEST-OUTSIDE-ACCESS-PROGRAM",
            handler=lambda event: {
                "authority_returned": event.get("action") == "NORMAL_OPERATION_HAND_BACK",
                "program_id": event.get("program_id"),
                "command_id": event.get("command_id"),
            })
        handed = self.g.release_override(gate_id=OUTSIDE_ACCESS_GATE_ID, actor="owner", authorized=True)
        self.assertEqual(handed["status"], "RETURNED_TO_ASSOCIATED_PROGRAM")
        self.assertEqual(handed["controller_mode"], "NORMAL_OPERATION")

    def test_handoff_requires_verified_associated_program_identity(self):
        result = self.g.request_override(gate_id=OUTSIDE_ACCESS_GATE_ID, action="CLOSED",
            actor="owner", authorized=True, reason="close after access")
        self.g.record_simulated_feedback(gate_id=OUTSIDE_ACCESS_GATE_ID,
            command_id=result["command_id"], observed_state="CLOSED", interlocks_verified=True,
            controller_id="SIMULATOR:test")
        with self.assertRaisesRegex(GateControlError, "associated_program_identity_required"):
            self.g.release_override(gate_id=OUTSIDE_ACCESS_GATE_ID, actor="owner", authorized=True)

    def test_repeated_window_close_preserves_existing_pending_close_command(self):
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

    def test_window_expiry_does_not_create_redundant_close_command_when_already_closed(self):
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


    def test_all_owner_authorization_guards_require_literal_true(self):
        with self.assertRaisesRegex(GateControlError, "owner_authorization_required"):
            self.g.open_final_test_window(actor="owner", authorized="false",
                reason="malformed authorization value")
        with self.assertRaisesRegex(GateControlError, "owner_authorization_required"):
            self.g.close_final_test_window(actor="owner", authorized=1)
        with self.assertRaisesRegex(GateControlError, "owner_authorization_required"):
            self.g.request_override(gate_id=OUTSIDE_ACCESS_GATE_ID, action="CLOSED",
                actor="owner", authorized="yes", reason="malformed authorization value")
        with self.assertRaisesRegex(GateControlError, "owner_authorization_required"):
            self.g.release_override(gate_id=OUTSIDE_ACCESS_GATE_ID, actor="owner", authorized=[])
    
    def test_simulator_feedback_rejects_untyped_state_without_crashing(self):
        command = self.g.request_override(gate_id=OUTSIDE_ACCESS_GATE_ID, action="CLOSED",
            actor="owner", authorized=True, reason="validate malformed simulator state")
        with self.assertRaisesRegex(GateControlError, "feedback_state_invalid"):
            self.g.record_simulated_feedback(gate_id=OUTSIDE_ACCESS_GATE_ID,
                command_id=command["command_id"], observed_state=[],
                interlocks_verified=True, controller_id="SIMULATOR:test")
    
    def test_simulator_feedback_requires_named_simulator_identity(self):
        command = self.g.request_override(gate_id=OUTSIDE_ACCESS_GATE_ID, action="CLOSED",
            actor="owner", authorized=True, reason="validate simulator identity")
        with self.assertRaisesRegex(GateControlError, "only_explicit_simulator"):
            self.g.record_simulated_feedback(gate_id=OUTSIDE_ACCESS_GATE_ID,
                command_id=command["command_id"], observed_state="CLOSED",
                interlocks_verified=True, controller_id="SIMULATOR:")


    def test_every_gate_has_explicit_unverified_inventory_and_open_defect_checklist(self):
        snap = self.g.snapshot()
        self.assertEqual(len(snap["gates"]), 38)
        for gate in snap["gates"]:
            self.assertEqual(gate["inventory_status"], "NOT_VISITED")
            self.assertEqual(gate["installation_status"], "NOT_VERIFIED")
            self.assertIsNone(gate["site_location"])
            self.assertIsNone(gate["site_zone"])
            self.assertIsNone(gate["physical_label"])
            self.assertIsNone(gate["controller_id"])
            self.assertIsNone(gate["program_override_event"])
            self.assertIn("associated_program_identity_and_ownership", gate["open_acceptance_items"])
            self.assertIn("interlock_and_function_specific_bypass_validation", gate["open_acceptance_items"])
            self.assertIn("independent_commissioning_and_retest", gate["open_acceptance_items"])


    def test_diagnostic_first_audit_lists_all_unverified_gate_defects(self):
        diagnostics = self.g.diagnose_all()
        self.assertEqual(len(diagnostics), 38)
        for result in diagnostics:
            self.assertEqual(result["status"], "BLOCKED")
            self.assertEqual(result["diagnostic_type"], "source_record_completeness_only")
            self.assertFalse(result["physical_inspection_performed"])
            self.assertFalse(result["physical_actuation_performed"])
            self.assertIn("associated_program_identity", result["missing_or_unverified"])
            self.assertIn("controller_authority_state", result["required_dependencies"])
            self.assertIn("owning_program_override_handler_registered", result["missing_or_unverified"])
            self.assertIn("switch_mapping", result["missing_or_unverified"])
            self.assertIn("actuator_mapping", result["missing_or_unverified"])
            self.assertIn("durable_gate_state_and_restart_recovery", result["missing_or_unverified"])
            self.assertTrue(result["recommended_work_order_id"].endswith("-GATE-REMEDIATION"))


    def test_override_creates_program_specific_bypass_or_hold_notification(self):
        gate_id = OUTSIDE_ACCESS_GATE_ID
        self.g._gates[gate_id]["program_id"] = "OUTSIDE-PROGRAM"
        result = self.g.request_override(gate_id=gate_id, action="CLOSED",
            actor="owner", authorized=True, reason="maintenance override",
            function_id="vehicle_access")
        event = result["gate"]["program_override_event"]
        self.assertEqual(event["program_id"], "OUTSIDE-PROGRAM")
        self.assertEqual(event["affected_function_id"], "vehicle_access")
        self.assertEqual(event["status"], "PENDING_PROGRAM_ACKNOWLEDGEMENT")
        self.assertEqual(event["required_program_action"],
            "RUN_FUNCTION_SPECIFIC_BYPASS_CHECK_OR_HOLD_FUNCTION")
        self.assertFalse(result["bypass_authorized"])
        self.assertFalse(result["physical_actuator_commanded"])

    def test_program_ack_requires_exact_program_and_current_command(self):
        gate_id = OUTSIDE_ACCESS_GATE_ID
        self.g._gates[gate_id]["program_id"] = "OUTSIDE-PROGRAM"
        result = self.g.request_override(gate_id=gate_id, action="CLOSED",
            actor="owner", authorized=True, reason="maintenance override")
        args = dict(gate_id=gate_id, command_id=result["command_id"],
            decision="BYPASS_CHECK_PASSED", bypass_checks_passed=True)
        with self.assertRaisesRegex(GateControlError, "pending_program_acknowledgement_blocks"):
            self.g.request_override(gate_id=gate_id, action="CLOSED",
                actor="owner", authorized=True, reason="conflicting command")
        with self.assertRaisesRegex(GateControlError, "program_identity_mismatch"):
            self.g.acknowledge_program_override(program_id="OTHER-PROGRAM", **args)
        with self.assertRaisesRegex(GateControlError, "stale_or_conflicting"):
            self.g.acknowledge_program_override(program_id="OUTSIDE-PROGRAM",
                **{**args, "command_id":"stale"})
        with self.assertRaisesRegex(GateControlError, "positive_check"):
            self.g.acknowledge_program_override(program_id="OUTSIDE-PROGRAM",
                **{**args, "bypass_checks_passed":False})

    def test_program_can_acknowledge_safe_function_hold_without_bypass(self):
        gate_id = OUTSIDE_ACCESS_GATE_ID
        self.g._gates[gate_id]["program_id"] = "OUTSIDE-PROGRAM"
        result = self.g.request_override(gate_id=gate_id, action="CLOSED",
            actor="owner", authorized=True, reason="unsafe route held",
            function_id="loading_bay")
        ack = self.g.acknowledge_program_override(
            gate_id=gate_id, command_id=result["command_id"],
            program_id="OUTSIDE-PROGRAM", decision="FUNCTION_HELD",
            bypass_checks_passed=False)
        self.assertEqual(ack["status"], "ACKNOWLEDGED")
        self.assertEqual(ack["program_override_event"]["program_decision"], "FUNCTION_HELD")


    def test_override_dispatches_only_to_registered_associated_program(self):
        gate_id = OUTSIDE_ACCESS_GATE_ID
        program_id = "OUTSIDE-PROGRAM"
        self.g._gates[gate_id]["program_id"] = program_id
        result = self.g.request_override(gate_id=gate_id, action="CLOSED",
            actor="owner", authorized=True, reason="maintenance override",
            function_id="vehicle_access")
        blocked = self.g.dispatch_pending_program_override(gate_id=gate_id)
        self.assertEqual(blocked["status"], "BLOCKED_PROGRAM_HANDLER_NOT_REGISTERED")
        self.assertEqual(self.g._gates[gate_id]["program_override_event"]["status"],
            "PENDING_PROGRAM_ACKNOWLEDGEMENT")
        received = []
        self.g.register_program_handler(program_id=program_id, handler=lambda event: (
            received.append(event) or (
                {
                    "authority_returned": True,
                    "program_id": event.get("program_id"),
                    "command_id": event.get("command_id"),
                } if event.get("action") == "NORMAL_OPERATION_HAND_BACK" else {
                    "decision": "FUNCTION_HELD", "bypass_checks_passed": False
                }
            )
        ))
        dispatched = self.g.dispatch_pending_program_override(gate_id=gate_id)
        self.assertEqual(dispatched["status"], "PROGRAM_ACKNOWLEDGED")
        self.assertEqual(received[0]["command_id"], result["command_id"])
        self.assertEqual(received[0]["affected_function_id"], "vehicle_access")
        feedback = self.g.record_simulated_feedback(gate_id=gate_id,
            command_id=result["command_id"], observed_state="CLOSED",
            interlocks_verified=True, controller_id="SIMULATOR:test")
        self.assertEqual(feedback["status"], "SIMULATED_STATE_CONFIRMED")
        handoff = self.g.release_override(gate_id=gate_id, actor="owner", authorized=True)
        self.assertEqual(handoff["status"], "RETURNED_TO_ASSOCIATED_PROGRAM")

    def test_program_handler_failure_keeps_gate_in_acknowledgement_hold(self):
        gate_id = OUTSIDE_ACCESS_GATE_ID
        program_id = "OUTSIDE-PROGRAM"
        self.g._gates[gate_id]["program_id"] = program_id
        self.g.register_program_handler(program_id=program_id,
            handler=lambda event: (_ for _ in ()).throw(RuntimeError("program unavailable")))
        self.g.request_override(gate_id=gate_id, action="CLOSED",
            actor="owner", authorized=True, reason="maintenance override")
        result = self.g.dispatch_pending_program_override(gate_id=gate_id)
        self.assertEqual(result["status"], "PROGRAM_HANDLER_FAILED_HOLD")
        self.assertEqual(self.g._gates[gate_id]["control_status"],
            "HOLD_PROGRAM_ACKNOWLEDGEMENT_REQUIRED")


    def test_controller_override_blocks_assigned_program_command_for_that_gate(self):
        gate_id = OUTSIDE_ACCESS_GATE_ID
        program_id = "OUTSIDE-PROGRAM"
        self.g._gates[gate_id]["program_id"] = program_id
        result = self.g.request_override(gate_id=gate_id, action="CLOSED",
            actor="owner", authorized=True, reason="controller takes gate authority")
        self.assertEqual(result["controller_mode"], "CONTROLLER_OVERRIDE")
        with self.assertRaisesRegex(GateControlError, "controller_authority_active_program_command_blocked"):
            self.g.authorize_program_gate_command(gate_id=gate_id, program_id=program_id,
                command_id="program-command-1", requested_state="OPEN")

    def test_controller_open_override_also_blocks_owning_program_commands(self):
        gate_id = OUTSIDE_ACCESS_GATE_ID
        program_id = "OUTSIDE-PROGRAM"
        self.g._gates[gate_id]["program_id"] = program_id
        self.g._gates[gate_id]["observed_state"] = "CLOSED"
        self.g._gates[gate_id]["interlocks_verified"] = True
        result = self.g.request_override(gate_id=gate_id, action="OPEN",
            actor="owner", authorized=True, reason="controller takes open authority")
        self.assertEqual(result["controller_mode"], "CONTROLLER_OVERRIDE")
        with self.assertRaisesRegex(GateControlError, "controller_authority_active_program_command_blocked"):
            self.g.authorize_program_gate_command(gate_id=gate_id, program_id=program_id,
                command_id="program-open-command", requested_state="CLOSED")

    def test_controller_override_does_not_lock_unrelated_gate_program(self):
        gate_id = OUTSIDE_ACCESS_GATE_ID
        other_gate = "GATE-0001"
        self.g._gates[gate_id]["program_id"] = "OUTSIDE-PROGRAM"
        self.g._gates[other_gate]["program_id"] = "INTERNAL-PROGRAM"
        self.g.request_override(gate_id=gate_id, action="CLOSED",
            actor="owner", authorized=True, reason="only this gate is overridden")
        allowed = self.g.authorize_program_gate_command(gate_id=other_gate,
            program_id="INTERNAL-PROGRAM", command_id="other-gate-command",
            requested_state="OPEN")
        self.assertTrue(allowed["authorized"])

    def test_foreign_program_cannot_command_gate_even_in_normal_operation(self):
        self.g._gates[OUTSIDE_ACCESS_GATE_ID]["program_id"] = "OUTSIDE-PROGRAM"
        with self.assertRaisesRegex(GateControlError, "program_identity_mismatch"):
            self.g.authorize_program_gate_command(gate_id=OUTSIDE_ACCESS_GATE_ID,
                program_id="FOREIGN-PROGRAM", command_id="foreign-command",
                requested_state="CLOSED")

    def test_normal_operation_handback_requires_registered_program_acknowledgement(self):
        gate_id = OUTSIDE_ACCESS_GATE_ID
        program_id = "OUTSIDE-PROGRAM"
        self.g._gates[gate_id]["program_id"] = program_id
        result = self.g.request_override(gate_id=gate_id, action="CLOSED",
            actor="owner", authorized=True, reason="prepare handback check")
        self.g.record_simulated_feedback(gate_id=gate_id, command_id=result["command_id"],
            observed_state="CLOSED", interlocks_verified=True, controller_id="SIMULATOR:test")
        self.g.acknowledge_program_override(gate_id=gate_id, command_id=result["command_id"],
            program_id=program_id, decision="FUNCTION_HELD", bypass_checks_passed=False)
        with self.assertRaisesRegex(GateControlError, "owning_program_handoff_handler_not_registered"):
            self.g.release_override(gate_id=gate_id, actor="owner", authorized=True)
        self.assertEqual(self.g._gates[gate_id]["controller_mode"], "CONTROLLER_OVERRIDE")
        self.assertTrue(self.g._gates[gate_id]["override_active"])

    def test_normal_operation_handback_handler_failure_keeps_controller_authority(self):
        gate_id = OUTSIDE_ACCESS_GATE_ID
        program_id = "OUTSIDE-PROGRAM"
        self.g._gates[gate_id]["program_id"] = program_id
        result = self.g.request_override(gate_id=gate_id, action="CLOSED",
            actor="owner", authorized=True, reason="prepare failed handback")
        self.g.record_simulated_feedback(gate_id=gate_id, command_id=result["command_id"],
            observed_state="CLOSED", interlocks_verified=True, controller_id="SIMULATOR:test")
        self.g.acknowledge_program_override(gate_id=gate_id, command_id=result["command_id"],
            program_id=program_id, decision="FUNCTION_HELD", bypass_checks_passed=False)
        self.g.register_program_handler(program_id=program_id,
            handler=lambda event: {"authority_returned": False,
                "program_id": program_id, "command_id": result["command_id"]})
        with self.assertRaisesRegex(GateControlError, "owning_program_handoff_acknowledgement_required"):
            self.g.release_override(gate_id=gate_id, actor="owner", authorized=True)
        self.assertEqual(self.g._gates[gate_id]["controller_mode"], "CONTROLLER_OVERRIDE")
        self.assertTrue(self.g._gates[gate_id]["override_active"])

    def test_normal_operation_handback_reopens_gate_commands_only_after_exact_ack(self):
        gate_id = OUTSIDE_ACCESS_GATE_ID
        program_id = "OUTSIDE-PROGRAM"
        self.g._gates[gate_id]["program_id"] = program_id
        result = self.g.request_override(gate_id=gate_id, action="CLOSED",
            actor="owner", authorized=True, reason="prepare successful handback")
        self.g.record_simulated_feedback(gate_id=gate_id, command_id=result["command_id"],
            observed_state="CLOSED", interlocks_verified=True, controller_id="SIMULATOR:test")
        self.g.acknowledge_program_override(gate_id=gate_id, command_id=result["command_id"],
            program_id=program_id, decision="FUNCTION_HELD", bypass_checks_passed=False)
        self.g.register_program_handler(program_id=program_id,
            handler=lambda event: {"authority_returned": True,
                "program_id": program_id, "command_id": result["command_id"]})
        handed = self.g.release_override(gate_id=gate_id, actor="owner", authorized=True)
        self.assertEqual(handed["controller_mode"], "NORMAL_OPERATION")
        self.assertTrue(self.g.authorize_program_gate_command(gate_id=gate_id,
            program_id=program_id, command_id="resumed-program-command",
            requested_state="CLOSED")["authorized"])

if __name__ == "__main__":
    unittest.main()
