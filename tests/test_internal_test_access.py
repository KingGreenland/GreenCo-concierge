import unittest
from unittest.mock import patch
from pathlib import Path

import internal_test_access as access


class SharedAgentTestAccessTests(unittest.TestCase):
    def test_service_is_available_with_explicit_non_privileged_boundary(self):
        result = access.service_capabilities()
        self.assertTrue(result["available_to_active_agents"])
        self.assertTrue(result["agent_identity_is_attribution_not_authorization"])
        self.assertIn("protected_database_queries", result["unavailable_capabilities"])
        self.assertEqual(len(result["capabilities"]), len(set(result["capabilities"])))
        self.assertFalse(result["network_accessed"])
        self.assertFalse(result["database_accessed"])

    def test_any_valid_agent_can_read_shared_component_registry(self):
        result = access.list_components("greenco-network-monitor")
        self.assertEqual(result["access"], "read_only")
        self.assertGreaterEqual(len(result["components"]), 15)
        self.assertEqual(result["registry_errors"], [])
        result["components"][0]["safe_tests"].append("unsafe_profile")
        fresh = access.list_components("greenco-network-monitor")
        self.assertNotIn("unsafe_profile", fresh["components"][0]["safe_tests"])

    def test_agent_cannot_elevate_to_protected_or_execution_profiles(self):
        result = access.plan_agent_tests("greenco-evolver", "matrix_database")
        self.assertEqual(result["allowed_modes"], ["static", "synthetic"])
        self.assertFalse(result["execution_authorized"])
        self.assertFalse(result["elevation_possible_from_agent_api"])

    def test_unknown_component_is_blocked(self):
        result = access.plan_agent_tests("greenco-librarian", "not-a-component")
        self.assertEqual(result["status"], "blocked")
        self.assertEqual(result["allowed_modes"], [])

    def test_invalid_agent_identity_is_rejected(self):
        with self.assertRaises(access.AgentTestAccessError):
            access.list_components("../owner")

    def test_shared_offline_suite_reports_attribution_and_no_side_effects(self):
        root = Path(__file__).resolve().parents[1]
        with patch.dict("os.environ", {"DATABASE_URL": ""}):
            result = access.run_shared_offline_suite("greenco-program-creation-ai", root)
        self.assertIn("requested_by_agent", result)
        self.assertEqual(result["status"], "inconclusive", result["tests"])
        self.assertEqual(result["ledger_status"], "not_configured")
        self.assertEqual(result["summary"]["failed"], 0)
        self.assertFalse(result["safety"]["network_accessed"])
        self.assertFalse(result["safety"]["database_accessed"])
        self.assertFalse(result["safety"]["matrix_changed"])
        self.assertFalse(result["execution_authorized"])

    def test_agent_operating_log_uses_shared_durable_ledger(self):
        expected = {"id": 17, "event_id": "event-1"}
        with patch("internal_test_ledger.record_agent_operation", return_value=expected) as record:
            result = access.record_agent_operation(
                "greenco-librarian", "librarian_and_knowledge",
                "completed source review", details={"sources_reviewed": 3},
            )
        self.assertEqual(result, expected)
        self.assertEqual(record.call_args.kwargs["actor_id"], "greenco-librarian")

    def test_evolver_adapter_uses_shared_service_and_disclaims_live_verification(self):
        root = Path(__file__).resolve().parents[1]
        result = access.evolver_test_snapshot(root)
        self.assertEqual(result["service_version"], access.VERSION)
        self.assertFalse(result["deployment_verified"])
        self.assertFalse(result["protected_runtime_verified"])

    def test_agent_source_access_is_limited_to_repository_root(self):
        with self.assertRaises(access.AgentTestAccessError):
            access.run_shared_offline_suite("greenco-librarian", Path("/tmp"))

    def test_agent_can_read_inventory_and_safety_invariants(self):
        root = Path(__file__).resolve().parents[1]
        result = access.assess_source_inventory("greenco-network-monitor", root)
        self.assertEqual(result["access"], "read_only")
        invariants = access.read_safety_invariants("greenco-network-monitor", root)
        self.assertFalse(invariants["internet_egress_opened"])
        self.assertFalse(invariants["production_matrix_write_performed"])


if __name__ == "__main__":
    unittest.main()
