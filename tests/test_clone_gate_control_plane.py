import ast
import unittest
from pathlib import Path
from unittest.mock import patch

import clone_gate_control_plane as plane
import concierge_station_controller as station


class GateControlPlaneTests(unittest.TestCase):
    def test_inventory_classifies_actuators_separately_from_preflights(self):
        gates = {item["gate_id"]: item for item in plane.inventory()}
        self.assertEqual(gates["librarian_connection_checker"]["control_class"], "owner_actuator")
        self.assertEqual(gates["librarian_connection_checker"]["actions"], ("open", "close"))
        self.assertEqual(gates["malware_scanner"]["control_class"], "readiness_preflight")
        self.assertEqual(gates["malware_scanner"]["actions"], ())
        self.assertEqual(gates["network_egress_enforcement"]["control_class"], "enforcement")
        self.assertEqual(gates["network_egress_enforcement"]["actions"], ())
        self.assertEqual(gates["supervisor_recovery_principal"]["control_class"], "readiness_preflight")
        self.assertEqual(gates["supervisor_recovery_principal"]["actions"], ())
        self.assertEqual(gates["member_evolution_consent"]["control_class"], "permission_boundary")
        self.assertEqual(gates["external_model_processing_consent"]["actions"], ())
        self.assertEqual(gates["speech_voice_identity_consent"]["control_class"], "evidence_admission")

    def test_librarian_actuation_delegates_to_authoritative_module(self):
        expected = {"state": "open", "verified": True}
        with patch("librarian_connection_checker.owner_actuate_connection_checker",
                   return_value=expected) as actuator:
            result = plane.actuate(
                gate_id="librarian_connection_checker", action="open",
                actor="owner@example.test", purpose="bounded test",
            )
        self.assertEqual(result, expected)
        actuator.assert_called_once_with(
            action="open", actor="owner@example.test",
            purpose="bounded test", session_id=None,
        )

    def test_gate_state_audit_store_is_a_readiness_preflight_not_a_physical_gate(self):
        gates = {item["gate_id"]: item for item in plane.inventory()}
        store = gates["gate_state_audit_store"]
        self.assertEqual(store["control_class"], "readiness_preflight")
        self.assertEqual(store["actions"], ())
        protocol_store = gates["gate_protocol_state_store"]
        self.assertEqual(protocol_store["control_class"], "readiness_preflight")
        self.assertEqual(protocol_store["actions"], ())
        proxy_gate = gates["trusted_proxy_header_boundary"]
        self.assertEqual(proxy_gate["control_class"], "readiness_preflight")
        self.assertEqual(proxy_gate["actions"], ())
        self.assertIn("OUTSIDE-ACCESS-CONTROL", gates)
        self.assertNotIn("gate_state_audit_store", [f"GATE-{n:04d}" for n in range(1, 38)])

    def test_preflight_cannot_be_operated_as_a_gate(self):
        with self.assertRaisesRegex(plane.GateControlPlaneError, "no_operator_actuator"):
            plane.actuate(
                gate_id="malware_scanner", action="disable",
                actor="owner@example.test",
            )

    def test_supervisor_actuator_delegates_to_durable_runtime(self):
        expected = {"status": "active", "window_id": "window-1"}
        with patch("clone_supervisor_runtime.actuate", return_value=expected) as actuator:
            result = plane.actuate(
                gate_id="clone_internal_test_window", action="start",
                actor="owner@example.test", duration_minutes=5,
            )
        self.assertEqual(result, expected)
        actuator.assert_called_once_with(
            action="start", actor="owner@example.test", window_id=None,
            duration_minutes=5, reason="testing_window_complete",
        )

    def test_owner_actuator_routes_are_in_post_handler_and_protected_probe_is_window_gated(self):
        root = Path(__file__).resolve().parents[1]
        tree = ast.parse((root / "app.py").read_text(encoding="utf-8"))
        methods = [node for node in ast.walk(tree) if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef))]
        get_method = max((node for node in methods if node.name == "do_GET"), key=lambda node: node.lineno)
        post_method = max((node for node in methods if node.name == "do_POST"), key=lambda node: node.lineno)
        get_strings = {node.value for node in ast.walk(get_method) if isinstance(node, ast.Constant) and isinstance(node.value, str)}
        post_strings = {node.value for node in ast.walk(post_method) if isinstance(node, ast.Constant) and isinstance(node.value, str)}
        self.assertIn("/api/admin/gate-control-plane", get_strings)
        self.assertNotIn("/api/admin/gate-control-plane/actuate", get_strings)
        self.assertIn("/api/admin/gate-control-plane/actuate", post_strings)
        self.assertNotIn("/api/admin/connection-checker/actuate", post_strings)
        self.assertIn("owner_supervisor_test_window_not_open", post_strings)
        post_attributes = {node.attr for node in ast.walk(post_method) if isinstance(node, ast.Attribute)}
        self.assertIn("internal_window_is_open", post_attributes)

    def test_actuators_reject_missing_or_cross_gate_arguments(self):
        with self.assertRaisesRegex(plane.GateControlPlaneError, "bounded_gate_purpose_required"):
            plane.actuate(gate_id="librarian_connection_checker", action="open", actor="owner")
        with self.assertRaisesRegex(plane.GateControlPlaneError, "librarian_session_id_required"):
            plane.actuate(gate_id="librarian_connection_checker", action="close", actor="owner")
        with self.assertRaisesRegex(plane.GateControlPlaneError, "supervisor_window_id_required"):
            plane.actuate(gate_id="clone_internal_test_window", action="end", actor="owner")

    def test_owner_console_exposes_ordered_librarian_and_supervisor_controls(self):
        root = Path(__file__).resolve().parents[1]
        html = (root / "owner-console.html").read_text(encoding="utf-8")
        for control in ("openLibrarianGate", "closeLibrarianGate",
                        "startInternalWindow", "endInternalWindow",
                        "refreshGates", "gateInventory", "gateStatusRows"):
            self.assertIn('id="' + control + '"', html)
        self.assertIn("/api/admin/concierge-station?member_id=", html)
        self.assertIn("/api/admin/concierge-station/action", html)
        self.assertIn('kind:"license_grant"', html)
        self.assertIn('kind:"license_status"', html)
        self.assertIn('gate_id:"librarian_connection_checker",action:"open"', html)
        self.assertIn('gate_id:"clone_internal_test_window",action:"start"', html)
        self.assertIn('gate_id:"clone_internal_test_window",action:"end"', html)

    def test_concierge_station_exposes_existing_license_and_permission_workflows(self):
        root = Path(__file__).resolve().parents[1]
        html = (root / "owner-console.html").read_text(encoding="utf-8")
        for control in ("licensing", "commercialMemberId", "loadMemberCommercial",
                        "stationLicenseCode", "stationPermissions", "stationTermsVersion",
                        "stationAgreementRef", "stationApprovalRef", "issueStationLicense",
                        "stationLicenseId", "stationLicenseStatus", "changeStationLicenseStatus"):
            self.assertIn('id="' + control + '"', html)
        self.assertIn("/api/admin/concierge-station?member_id=", html)
        self.assertIn("/api/admin/concierge-station/action", html)
        self.assertIn('kind:"license_grant"', html)
        self.assertIn('kind:"license_status"', html)
        self.assertIn("approval_ref", html)
        self.assertIn("permissions", html)
        self.assertIn("payments", html.lower())

    def test_station_controller_requires_configured_owner(self):
        with patch("owner_auth.allowed_emails", return_value={"owner@example.test"}):
            with self.assertRaisesRegex(PermissionError, "configured_owner_required"):
                station.status(actor="agent@example.test")

    def test_station_license_grant_uses_commercial_authority_and_verifies_readback(self):
        target = "00000000-0000-4000-8000-000000000001"
        license_id = "00000000-0000-4000-8000-000000000002"
        record = {"license_id": license_id, "status": "active", "permissions": ["concierge.basic"]}
        payload = {
            "kind": "license_grant", "member_id": target,
            "license_code": "greenco.concierge.pro",
            "permissions": ["concierge.basic"], "approval_ref": "approval-1",
            "terms_version": "v1", "agreement_ref": "agreement-1",
        }
        with patch("owner_auth.allowed_emails", return_value={"owner@example.test"}), \
             patch.object(station, "_member", return_value=target), \
             patch("member_commercial.initialize", side_effect=AssertionError("GET/POST must not run DDL")), \
             patch("member_commercial.grant_license", return_value=license_id) as grant, \
             patch("member_commercial.list_licenses", return_value=[record]):
            result = station.dispatch(actor="owner@example.test", payload=payload)
        self.assertTrue(result["assigned"] if "assigned" in result else result["result"]["assigned"])
        grant.assert_called_once()

    def test_station_gate_dispatch_delegates_and_requires_readback(self):
        expected = {"state": "open", "verified": True}
        with patch("owner_auth.allowed_emails", return_value={"owner@example.test"}), \
             patch.object(plane, "actuate", return_value=expected) as actuator:
            result = station.dispatch(actor="owner@example.test", payload={
                "kind": "gate", "gate_id": "librarian_connection_checker",
                "action": "open", "purpose": "approved test",
            })
        self.assertEqual(result["result"], expected)
        actuator.assert_called_once()

    def test_station_routes_are_clone_get_and_post_endpoints(self):
        root = Path(__file__).resolve().parents[1]
        tree = ast.parse((root / "app.py").read_text(encoding="utf-8"))
        methods = [node for node in ast.walk(tree) if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef))]
        get_method = max((node for node in methods if node.name == "do_GET"), key=lambda node: node.lineno)
        post_method = max((node for node in methods if node.name == "do_POST"), key=lambda node: node.lineno)
        get_strings = {node.value for node in ast.walk(get_method) if isinstance(node, ast.Constant) and isinstance(node.value, str)}
        post_strings = {node.value for node in ast.walk(post_method) if isinstance(node, ast.Constant) and isinstance(node.value, str)}
        self.assertIn("/api/admin/concierge-station", get_strings)
        self.assertIn("/api/admin/concierge-station/action", post_strings)

    def test_owner_console_uses_station_facade_for_gates_and_licensing(self):
        root = Path(__file__).resolve().parents[1]
        html = (root / "owner-console.html").read_text(encoding="utf-8")
        self.assertIn('id="licensing"', html)
        self.assertIn('id="issueStationLicense"', html)
        self.assertIn('id="changeStationLicenseStatus"', html)
        self.assertIn("/api/admin/concierge-station", html)
        self.assertIn("/api/admin/concierge-station/action", html)
        self.assertIn("State contract:", html)
        self.assertIn("Capability class:", html)
        self.assertIn('id="standardGateNormal"', html)
        self.assertIn('id="standardGateOpen"', html)
        self.assertIn('id="standardGateClosed"', html)
        self.assertIn('id="standardGateApproval"', html)
        self.assertIn('href="/gate-control"', html)
        self.assertIn('kind:"gate_state"', html)
        self.assertIn('$("standardGateId").disabled=true', html)
        self.assertNotIn("/api/admin/gate-control-plane/actuate", html)

    def test_gate_inventory_exposes_three_state_contract_without_claiming_adapters(self):
        gates = {item["gate_id"]: item for item in plane.inventory()}
        for gate_id in ("librarian_connection_checker", "clone_internal_test_window"):
            self.assertEqual(
                gates[gate_id]["required_states"],
                ["NORMAL_OPERATIONAL", "OPEN", "CLOSED"],
            )
            self.assertEqual(gates[gate_id]["state_contract_status"], "adapter_pending")
        self.assertEqual(gates["malware_scanner"]["required_states"], [])
        self.assertEqual(gates["malware_scanner"]["state_contract_status"], "not_an_operator_actuator")
        self.assertEqual(gates["librarian_connection_checker"]["capability_class"], "UNCLASSIFIED")

    def test_station_dispatches_standardized_three_state_request(self):
        expected = {
            "gate_id": "fixture_gate", "state": "CLOSED",
            "previous_state": "OPEN", "verified": True,
            "correlation_id": "gate-test",
        }
        payload = {
            "kind": "gate_state", "gate_id": "fixture_gate",
            "state": "CLOSED", "approval_ref": "approval-1",
        }
        with patch("owner_auth.allowed_emails", return_value={"owner@example.test"}), \
             patch("concierge_gate_contract.set_gate_state", return_value=expected) as setter:
            result = station.dispatch(actor="owner@example.test", payload=payload)
        self.assertEqual(result["result"], expected)
        setter.assert_called_once_with(
            gate_id="fixture_gate", state="CLOSED", actor="owner@example.test",
            purpose="", expires_at=None, approval_ref="approval-1",
        )

    def test_station_rejects_unverified_three_state_result(self):
        payload = {
            "kind": "gate_state", "gate_id": "fixture_gate",
            "state": "OPEN", "purpose": "test",
            "expires_at": "2030-01-01T00:00:00+00:00",
            "approval_ref": "approval-1",
        }
        with patch("owner_auth.allowed_emails", return_value={"owner@example.test"}), \
             patch("concierge_gate_contract.set_gate_state", return_value={"verified": False}):
            with self.assertRaisesRegex(station.ConciergeStationError, "gate_state_readback_not_verified"):
                station.dispatch(actor="owner@example.test", payload=payload)

    def test_physical_gate_inventory_keeps_37_baseline_and_outside_gate_separate(self):
        gates = {item["gate_id"]: item for item in plane.inventory()}
        self.assertEqual(len(plane.PHYSICAL_BASELINE_GATE_IDS), 37)
        self.assertEqual(len([gate_id for gate_id in gates if gate_id.startswith("GATE-")]), 37)
        self.assertNotIn(plane.OUTSIDE_ACCESS_GATE_ID, plane.PHYSICAL_BASELINE_GATE_IDS)
        outside = gates[plane.OUTSIDE_ACCESS_GATE_ID]
        self.assertEqual(outside["control_class"], "owner_actuator")
        self.assertEqual(outside["state_contract_status"], "adapter_pending")
        self.assertIn("actual state is UNKNOWN", outside["description"])
        self.assertIn("Desired/default is CLOSED", outside["description"])
        for gate_id in plane.PHYSICAL_BASELINE_GATE_IDS:
            self.assertEqual(gates[gate_id]["state_contract_status"], "adapter_pending")
        with self.assertRaisesRegex(plane.GateControlPlaneError, "gate_has_no_operator_actuator"):
            plane.actuate(gate_id=plane.OUTSIDE_ACCESS_GATE_ID, action="open",
                          actor="owner@example.test")

    def test_unknown_gate_is_not_operable(self):
        with self.assertRaisesRegex(plane.GateControlPlaneError, "no_operator_actuator"):
            plane.actuate(gate_id="invented", action="open", actor="owner@example.test")


if __name__ == "__main__":
    unittest.main()
