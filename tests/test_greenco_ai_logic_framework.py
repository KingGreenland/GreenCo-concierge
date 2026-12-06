import unittest

import greenco_ai_logic_framework as framework
import greenco_ai_knowledge_draw_points as draw


class UniversalAILogicFrameworkTests(unittest.TestCase):
    def test_all_registered_agents_receive_universal_and_role_specific_contracts(self):
        self.assertEqual(set(draw.AGENT_DRAW_POINTS), set(framework.ROLE_PROFILES))
        for ai_id in draw.AGENT_DRAW_POINTS:
            contract = framework.build_operating_contract(ai_id)
            self.assertEqual(contract["framework_version"], framework.VERSION)
            self.assertEqual(contract["registration_scope"], "registered_role")
            self.assertEqual(len(contract["universal_stages"]), 12)
            self.assertTrue(contract["role_profile"]["mission"])
            self.assertTrue(contract["universal_sight"]["visible_system_metadata"])
            self.assertIn("does not grant IAM permissions", contract["authority_note"])
            if ai_id in framework.ROLE_SAFETY_ASSIGNMENTS:
                self.assertTrue(contract["safety_role_profile"]["stop_conditions"])
            else:
                self.assertEqual(contract["safety_role_profile"], {})

    def test_unknown_dynamic_role_gets_constrained_generic_profile(self):
        contract = framework.build_operating_contract(
            "greenco-dynamic-worker-42", role_name="Temporary Research Worker"
        )
        self.assertEqual(contract["registration_scope"], "generic_specialist_fallback")
        self.assertEqual(contract["role_profile"]["role"], "Temporary Research Worker")
        self.assertIn("self_grant_permissions", contract["role_profile"]["must_not"])

    def test_contract_is_detached_from_global_profile(self):
        contract = framework.build_operating_contract("greenco-master-concierge")
        contract["role_profile"]["focus"].append("unapproved")
        self.assertNotIn(
            "unapproved",
            framework.build_operating_contract("greenco-master-concierge")["role_profile"]["focus"],
        )

    def test_every_contract_includes_universal_stop_and_continuity_rules(self):
        for ai_id in draw.AGENT_DRAW_POINTS:
            contract = framework.build_operating_contract(ai_id)
            stop = contract["stop_and_continuity"]
            self.assertIn("Stop the unsafe action", stop["rule"])
            self.assertIn("continue safe monitoring", " ".join(stop["required_response"]))
            self.assertIn("Availability never overrides safety", stop["service_continuity"])

    def test_explicit_safety_roles_receive_role_specific_stop_charters(self):
        expected = {
            "Programmer": "programmer",
            "Coder": "coder",
            "Master Concierge": "concierge",
            "Evolver": "evolver",
            "AI Librarian": "librarian",
            "Operations / Site Reliability": "operations",
            "QA / Verification": "qa",
        }
        for role_name, expected_key in expected.items():
            contract = framework.build_operating_contract(
                "greenco-dynamic-worker-safety-test", role_name=role_name
            )
            charter = contract["safety_role_profile"]
            self.assertTrue(charter, role_name)
            self.assertTrue(charter["mission"])
            self.assertTrue(charter["stop_conditions"])
            self.assertTrue(charter["continuity_duty"])
            self.assertIn(expected_key, framework.SAFETY_ROLE_PROFILES)

    def test_unknown_role_keeps_universal_safety_without_invented_authority(self):
        contract = framework.build_operating_contract(
            "greenco-dynamic-worker-unknown", role_name="Unclassified Temporary Role"
        )
        self.assertTrue(contract["stop_and_continuity"]["required_response"])
        self.assertEqual(contract["safety_role_profile"], {})
        self.assertIn("does not grant IAM permissions", contract["authority_note"])

    def test_registered_agents_receive_only_their_mapped_safety_charter(self):
        for ai_id, safety_key in framework.ROLE_SAFETY_ASSIGNMENTS.items():
            contract = framework.build_operating_contract(ai_id)
            self.assertEqual(
                contract["safety_role_profile"]["mission"],
                framework.SAFETY_ROLE_PROFILES[safety_key]["mission"],
            )
            self.assertIn("does not grant IAM permissions", contract["authority_note"])

    def test_critical_incident_mode_is_immediate_all_hands_and_bounded(self):
        contract = framework.build_operating_contract("greenco-master-concierge")
        mode = contract["critical_incident_mode"]
        self.assertIn("SITE_DOWNING_CRITICAL", mode["trigger"])
        self.assertIn("direct emergency command channel", mode["activation"])
        self.assertIn("bypass all routine work-order protocols", mode["clearance_model"]["no_delay_rule"])
        self.assertIn("do not create routine parent/child work orders", " ".join(mode["execution_rules"]))
        self.assertIn("without PRWO", mode["clearance_model"]["no_delay_rule"])
        self.assertEqual(set(mode["parallel_roles"]), {"concierge", "programmer", "coder", "librarian", "operations", "qa", "evolver"})
        self.assertTrue(mode["hard_boundaries"])
        self.assertTrue(mode["stand_down"])

    def test_closed_incidents_become_historical_and_do_not_retrigger_emergency(self):
        contract = framework.build_operating_contract("greenco-master-concierge")
        history = contract["incident_history_lifecycle"]
        self.assertEqual(history["record_state"], "HISTORICAL_CLOSED")
        self.assertIn("never reactivate emergency mode", history["classification_rule"])
        self.assertIn("fresh current telemetry", history["new_incident_rule"])
        self.assertIn("POSSIBLE_RECURRENCE", history["recurrence_rule"])
        self.assertIn("do not reactivate solely", history["uncertainty_rule"])
        self.assertIn("append-only", history["immutability"])
        self.assertTrue(history["closure_preconditions"])
        self.assertIn("does not grant IAM permissions", contract["authority_note"])

    def test_every_registered_agent_receives_incident_history_lifecycle(self):
        for ai_id in draw.AGENT_DRAW_POINTS:
            history = framework.build_operating_contract(ai_id)["incident_history_lifecycle"]
            self.assertEqual(history["record_state"], "HISTORICAL_CLOSED")
            self.assertTrue(history["concierge_handoff"])
            self.assertTrue(history["authority_boundary"])

    def test_emergency_procedures_are_marked_inactive_for_every_agent_by_default(self):
        for ai_id in draw.AGENT_DRAW_POINTS:
            marker = framework.build_operating_contract(ai_id)["critical_incident_mode"]["activation_marker"]
            self.assertEqual(marker["state"], "INACTIVE")
            self.assertEqual(marker["marker"], "EMERGENCY_PROCEDURES_INACTIVE")
            self.assertFalse(marker["visible_marker"])

    def test_emergency_marker_appears_only_with_explicit_critical_activation_record(self):
        activation = {
            "incident_id": "inc-test-001",
            "trigger": "SITE_DOWNING_CRITICAL",
            "trigger_evidence_ref": "test-evidence://matrix-routing-failure",
            "activated_at": "2026-12-06T21:00:00Z",
            "commander_id": "greenco-master-concierge",
        }
        for ai_id in draw.AGENT_DRAW_POINTS:
            marker = framework.build_operating_contract(
                ai_id, emergency_activation=activation
            )["critical_incident_mode"]["activation_marker"]
            self.assertEqual(marker["state"], "ACTIVE")
            self.assertEqual(marker["marker"], "EMERGENCY_PROCEDURES_ACTIVE")
            self.assertTrue(marker["visible_marker"])
            self.assertEqual(marker["incident_id"], "inc-test-001")

    def test_emergency_marker_rejects_incomplete_or_unrecognized_activation(self):
        with self.assertRaises(ValueError):
            framework.build_operating_contract(
                "greenco-master-concierge", emergency_activation={"incident_id": "missing-fields"}
            )
        invalid = {
            "incident_id": "inc-test-002",
            "trigger": "ROUTINE_MAINTENANCE",
            "trigger_evidence_ref": "test-evidence://routine",
            "activated_at": "2026-12-06T21:00:00Z",
            "commander_id": "greenco-master-concierge",
        }
        with self.assertRaises(ValueError):
            framework.build_operating_contract(
                "greenco-master-concierge", emergency_activation=invalid
            )

    def test_every_registered_agent_receives_critical_incident_contract(self):
        for ai_id in draw.AGENT_DRAW_POINTS:
            mode = framework.build_operating_contract(ai_id)["critical_incident_mode"]
            self.assertTrue(mode["activation"])
            self.assertTrue(mode["hard_boundaries"])
            self.assertTrue(mode["stand_down"])

    def test_every_registered_agent_receives_find_me_database_contract(self):
        for ai_id in draw.AGENT_DRAW_POINTS:
            contract = framework.build_operating_contract(ai_id)
            find_me = contract["find_me_database"]
            self.assertIn("dedicated Find Me database", find_me["database_selection"])
            self.assertIn("do not create a competing database", find_me["database_selection"])
            self.assertTrue(find_me["agent_registration"])
            self.assertTrue(find_me["concierge_discovery"])
            self.assertTrue(find_me["emergency_acceptance"])
            self.assertTrue(find_me["security_invariants"])
            self.assertIn("not a database connection", find_me["authority_boundary"])

    def test_find_me_contract_requires_fresh_authenticated_direct_activation(self):
        find_me = framework.build_operating_contract("greenco-master-concierge")["find_me_database"]
        discovery = " ".join(find_me["concierge_discovery"])
        emergency = " ".join(find_me["emergency_acceptance"])
        self.assertIn("heartbeat are fresh", discovery)
        self.assertIn("mutual authentication", discovery)
        self.assertIn("without routine work-order creation", emergency)
        self.assertIn("continue with other authenticated roles", emergency)
        self.assertIn("pre-approved emergency action catalog", emergency)

    def test_find_me_directory_outage_does_not_block_safe_emergency_continuity(self):
        find_me = framework.build_operating_contract("greenco-librarian")["find_me_database"]
        failure = " ".join(find_me["availability_and_failure"])
        self.assertIn("must not block incident declaration", failure)
        self.assertIn("preconfigured, owner-approved emergency roster", failure)
        self.assertIn("do not invent a route", failure)

    def test_draw_point_propagates_active_marker_to_each_registered_agent(self):
        activation = {
            "incident_id": "inc-draw-point-001",
            "trigger": "SITE_DOWNING_CRITICAL",
            "trigger_evidence_ref": "test-evidence://critical-trigger",
            "activated_at": "2026-12-06T21:10:00Z",
            "commander_id": "greenco-master-concierge",
        }
        for ai_id in draw.AGENT_DRAW_POINTS:
            point = draw.draw_point_for(ai_id, emergency_activation=activation)
            marker = point["operating_contract"]["critical_incident_mode"]["activation_marker"]
            self.assertEqual(marker["state"], "ACTIVE")
            self.assertEqual(marker["incident_id"], "inc-draw-point-001")

    def test_draw_point_embeds_framework_contract(self):
        point = draw.draw_point_for("greenco-librarian")
        self.assertEqual(point["operating_contract"]["ai_id"], "greenco-librarian")
        self.assertEqual(point["operating_contract"]["role_profile"]["role"],
                         "AI Librarian / knowledge administration")
        self.assertEqual(len(point["operating_contract"]["universal_stages"]), 12)


if __name__ == "__main__":
    unittest.main()
