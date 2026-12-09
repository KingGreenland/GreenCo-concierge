import unittest
from unittest.mock import patch
from pathlib import Path

import internal_test_access as access
import greenco_ai_knowledge_draw_points as draw


class SharedAgentTestAccessTests(unittest.TestCase):
    def test_service_exposes_only_non_privileged_capabilities(self):
        result = access.service_capabilities()
        self.assertTrue(result["available_to_active_agents"])
        self.assertTrue(result["agent_identity_is_attribution_not_authorization"])
        self.assertIn("protected_database_queries", result["unavailable_capabilities"])
        self.assertFalse(result["network_accessed"])
        self.assertFalse(result["database_accessed"])

    def test_any_valid_agent_can_read_registry_without_mutating_it(self):
        result = access.list_components("greenco-network-monitor")
        self.assertEqual(result["access"], "read_only")
        self.assertGreaterEqual(len(result["components"]), 15)
        self.assertEqual(result["registry_errors"], [])
        result["components"][0]["safe_tests"].append("unsafe")
        self.assertNotIn("unsafe", access.list_components("greenco-network-monitor")["components"][0]["safe_tests"])

    def test_agent_cannot_elevate_to_protected_profiles(self):
        result = access.plan_agent_tests("greenco-evolver", "matrix_database")
        self.assertEqual(result["allowed_modes"], ["static", "synthetic"])
        self.assertFalse(result["execution_authorized"])
        self.assertFalse(result["elevation_possible_from_agent_api"])

    def test_unknown_component_and_invalid_identity_are_blocked(self):
        result = access.plan_agent_tests("greenco-librarian", "not-a-component")
        self.assertEqual(result["status"], "blocked")
        with self.assertRaises(access.AgentTestAccessError):
            access.list_components("../owner")

    def test_inventory_and_safety_are_read_only_and_root_scoped(self):
        root = Path(__file__).resolve().parents[1]
        report = access.assess_source_inventory("greenco-librarian", root)
        self.assertEqual(report["access"], "read_only")
        safety = access.read_safety_invariants("greenco-librarian", root)
        self.assertFalse(safety["internet_egress_opened"])
        self.assertFalse(safety["production_matrix_write_performed"])
        with self.assertRaises(access.AgentTestAccessError):
            access.assess_source_inventory("greenco-librarian", "/tmp")

    def test_every_registered_agent_has_an_ast_checked_source_and_test_target(self):
        root = Path(__file__).resolve().parents[1]
        self.assertEqual(len(access.AGENT_TEST_TARGETS), 14)
        self.assertEqual(set(access.AGENT_TEST_TARGETS), set(draw.AGENT_DRAW_POINTS))
        for agent_id in access.AGENT_TEST_TARGETS:
            profile = access.agent_test_profile(agent_id, root)
            self.assertEqual(profile["coverage_status"], "source_and_test_ast_ready", profile)
            self.assertFalse(profile["execution_authorized"])
            self.assertFalse(profile["project_code_executed"])

    def test_agent_operation_log_preserves_agent_attribution(self):
        from unittest.mock import patch
        with patch("internal_test_ledger.record_agent_operation", return_value={"id": 7}) as record:
            result = access.record_agent_operation(
                "greenco-librarian", "librarian", "indexed reviewed English volume"
            )
        self.assertEqual(result["id"], 7)
        self.assertEqual(record.call_args.kwargs["actor_id"], "greenco-librarian")
        self.assertEqual(record.call_args.kwargs["component_id"], "librarian")

    def test_agent_suite_never_claims_durable_pass_without_ledger(self):
        root = Path(__file__).resolve().parents[1]
        with patch.dict("os.environ", {"DATABASE_URL": ""}):
            result = access.run_shared_offline_suite("greenco-program-creation-ai", root)
        self.assertEqual(result["requested_by_agent"], "greenco-program-creation-ai")
        self.assertEqual(result["ledger_status"], "unavailable")
        self.assertEqual(result["status"], "inconclusive")
        self.assertFalse(result["execution_authorized"])
        self.assertFalse(result["safety"]["network_accessed"])
        self.assertFalse(result["safety"]["database_accessed"])
        self.assertFalse(result["safety"]["matrix_changed"])


if __name__ == "__main__":
    unittest.main()
