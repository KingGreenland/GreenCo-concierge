import unittest
from datetime import datetime, timezone

import greenco_ai_logic_framework as framework
import greenco_ai_knowledge_draw_points as draw


class UniversalAILogicFrameworkTests(unittest.TestCase):
    def test_all_registered_agents_receive_universal_and_role_specific_contracts(self):
        self.assertTrue(set(draw.AGENT_DRAW_POINTS).issubset(set(framework.ROLE_PROFILES)))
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

    def test_created_specialist_packages_have_dedicated_role_profiles(self):
        expected = {
            "greenco-business-operations-ai", "greenco-game-creation-ai",
            "greenco-language-ai", "greenco-video-worker",
            "greenco-programmer", "greenco-coder",
        }
        self.assertTrue(expected.issubset(set(framework.ROLE_PROFILES)))
        for ai_id in expected:
            contract = framework.build_operating_contract(ai_id)
            self.assertEqual(contract["registration_scope"], "registered_role")
            self.assertTrue(contract["role_profile"]["mission"])
            self.assertTrue(contract["role_profile"]["must_not"])

    def test_unknown_dynamic_role_gets_constrained_generic_profile(self):
        contract = framework.build_operating_contract(
            "greenco-dynamic-worker-42", role_name="Temporary Research Worker"
        )
        self.assertEqual(contract["registration_scope"], "generic_specialist_fallback")
        self.assertEqual(contract["role_profile"]["role"], "Temporary Research Worker")
        self.assertIn("self_grant_permissions", contract["role_profile"]["must_not"])

    def test_every_creator_specialist_role_has_an_individualized_profile(self):
        self.assertGreaterEqual(len(framework.SPECIALIST_PACKAGE_PROFILES), 18)
        for role_name, profile in framework.SPECIALIST_PACKAGE_PROFILES.items():
            contract = framework.build_operating_contract(
                "greenco-dynamic-package-" + role_name.replace(" ", "-"),
                role_name=role_name,
            )
            self.assertEqual(contract["registration_scope"], "generic_specialist_fallback")
            self.assertEqual(contract["role_profile"]["role"], profile["role"])
            self.assertEqual(contract["role_profile"]["mission"], profile["mission"])
            self.assertTrue(contract["role_profile"]["focus"])
            self.assertIn("self_grant_permissions", contract["role_profile"]["must_not"])
            self.assertIn("grant_permissions", contract["role_profile"]["must_not"])

    def test_new_dynamic_packages_get_role_specific_profiles_without_registry_identity(self):
        coder = framework.build_operating_contract(
            "greenco-dynamic-coder-42", role_name="Coder"
        )
        self.assertEqual(coder["registration_scope"], "generic_specialist_fallback")
        self.assertIn("implementation specialist", coder["role_profile"]["role"])
        self.assertIn("unit_tests", coder["role_profile"]["focus"])
        self.assertIn("change_protected_branch_without_approval", coder["role_profile"]["must_not"])

        program_creator = framework.build_operating_contract(
            "greenco-dynamic-program-creator-42", role_name="Program Creation AI"
        )
        self.assertEqual(program_creator["registration_scope"], "generic_specialist_fallback")
        self.assertIn("application design", program_creator["role_profile"]["role"])
        self.assertIn("architecture", program_creator["role_profile"]["focus"])

        unknown = framework.build_operating_contract(
            "greenco-dynamic-research-42", role_name="Temporary Research Worker"
        )
        self.assertEqual(unknown["role_profile"]["role"], "Temporary Research Worker")
        self.assertIn("self_grant_permissions", unknown["role_profile"]["must_not"])

    def test_entry_point_decorator_attaches_contract_to_structured_results(self):
        @framework.with_operating_contract("greenco-reasoning-core", attach_to_result=True)
        def sample():
            return {"status": "planned"}

        result = sample()
        self.assertEqual(result["status"], "planned")
        self.assertEqual(result["operating_contract"]["ai_id"], "greenco-reasoning-core")
        self.assertEqual(len(result["operating_contract"]["universal_stages"]), 12)

    def test_worker_can_read_its_specialist_contract_during_execution(self):
        @framework.with_operating_contract("greenco-reasoning-core")
        def sample():
            active = framework.current_operating_contract()
            self.assertEqual(active["ai_id"], "greenco-reasoning-core")
            self.assertEqual(len(active["universal_stages"]), 12)
            return {"status": "planned"}

        result = sample()
        self.assertEqual(result["status"], "planned")
        self.assertNotIn("operating_contract", result)
        self.assertIsNone(framework.current_operating_contract())

    def test_entry_point_decorator_preserves_non_mapping_results(self):
        @framework.with_operating_contract("greenco-librarian")
        def sample():
            return "unchanged"

        self.assertEqual(sample(), "unchanged")

    def test_emergency_procedure_marker_is_inactive_for_every_registered_ai(self):
        for ai_id in draw.AGENT_DRAW_POINTS:
            marker = framework.build_operating_contract(ai_id)["emergency_procedure_marker"]
            self.assertEqual(marker["state"], "INACTIVE")
            self.assertEqual(marker["marker"], "EMERGENCY_PROCEDURES_INACTIVE")
            self.assertFalse(marker["visible_marker"])

    def test_emergency_marker_activates_only_with_complete_fresh_evidence(self):
        now = datetime.now(timezone.utc).isoformat()
        record = {
            "incident_id": "incident-test-001",
            "trigger_code": "SITE_DOWNING_CRITICAL",
            "evidence_reference": "test-telemetry:matrix-routing-down",
            "activation_timestamp": now,
            "evidence_observed_at": now,
            "incident_commander": "greenco-master-concierge",
        }
        for ai_id in draw.AGENT_DRAW_POINTS:
            contract = framework.activate_critical_incident(ai_id, record)
            marker = contract["emergency_procedure_marker"]
            self.assertEqual(marker["state"], "ACTIVE")
            self.assertEqual(marker["marker"], "EMERGENCY_PROCEDURES_ACTIVE")
            self.assertTrue(marker["visible_marker"])
            self.assertEqual(contract["activation_record"]["incident_id"], "incident-test-001")

    def test_emergency_activation_rejects_incomplete_wrong_or_stale_records(self):
        now = datetime.now(timezone.utc).isoformat()
        complete = {
            "incident_id": "incident-test-002",
            "trigger_code": "SITE_DOWNING_CRITICAL",
            "evidence_reference": "test-telemetry",
            "activation_timestamp": now,
            "evidence_observed_at": now,
            "incident_commander": "greenco-master-concierge",
        }
        incomplete = dict(complete)
        incomplete.pop("incident_commander")
        with self.assertRaisesRegex(ValueError, "incomplete"):
            framework.activate_critical_incident("greenco-master-concierge", incomplete)
        wrong_trigger = dict(complete, trigger_code="ROUTINE_MAINTENANCE")
        with self.assertRaisesRegex(ValueError, "recognized critical trigger"):
            framework.activate_critical_incident("greenco-master-concierge", wrong_trigger)
        stale = dict(complete, evidence_observed_at="2020-01-01T00:00:00+00:00")
        with self.assertRaisesRegex(ValueError, "stale or future-dated"):
            framework.activate_critical_incident("greenco-master-concierge", stale)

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

    def test_every_registered_agent_receives_critical_incident_contract(self):
        for ai_id in draw.AGENT_DRAW_POINTS:
            mode = framework.build_operating_contract(ai_id)["critical_incident_mode"]
            self.assertTrue(mode["activation"])
            self.assertTrue(mode["hard_boundaries"])
            self.assertTrue(mode["stand_down"])

    def test_draw_point_omits_large_contract_from_normal_retrieval_metadata(self):
        point = draw.draw_point_for("greenco-librarian")
        self.assertNotIn("operating_contract", point)
        self.assertEqual(point["ai_id"], "greenco-librarian")

    def test_draw_point_embeds_framework_contract(self):
        point = draw.draw_point_for("greenco-librarian", include_operating_contract=True)
        self.assertEqual(point["operating_contract"]["ai_id"], "greenco-librarian")
        self.assertEqual(point["operating_contract"]["role_profile"]["role"],
                         "AI Librarian / knowledge administration")
        self.assertEqual(len(point["operating_contract"]["universal_stages"]), 12)


if __name__ == "__main__":
    unittest.main()
