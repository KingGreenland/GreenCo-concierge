import unittest
from unittest.mock import patch
from pathlib import Path

import internal_recovery_controller as recovery
import internal_test_access as access


class InternalRecoveryControllerTests(unittest.TestCase):
    def setUp(self):
        self.root = Path(__file__).resolve().parents[1]

    def test_recovery_snapshot_is_local_and_fail_closed(self):
        result = recovery.build_recovery_snapshot(self.root, requester="greenco-test-agent")
        self.assertIn(result["state"], {"ready", "degraded", "not_initialized"})
        self.assertEqual(result["agent_testers"]["expected_count"], 13)
        self.assertFalse(result["safety"]["network_accessed"])
        self.assertFalse(result["safety"]["database_accessed"])
        self.assertFalse(result["safety"]["secrets_read"])
        self.assertFalse(result["runtime_recovery_verified"])
        self.assertFalse(result["live_matrix_access_verified"])
        self.assertIn("operational_logs", result)
        self.assertIn(result["operational_logs"]["index_status"], {"available", "unavailable"})
        self.assertEqual(result["operational_logs"]["durability_source"], "PostgreSQL")

    def test_recovery_requests_are_written_to_controller_and_requester_streams(self):
        with patch.object(recovery, "_record_operational_event", return_value=True) as record:
            recovery.build_recovery_snapshot(self.root, requester="greenco-librarian")
            recovery.plan_recovery(
                "agent_tester_degraded", self.root, requester="greenco-librarian"
            )
        self.assertEqual(record.call_args_list[0].args[:2], (
            "greenco-librarian", "recovery.snapshot_requested"
        ))
        self.assertEqual(record.call_args_list[1].args[:2], (
            "greenco-librarian", "recovery.plan_requested"
        ))

    def test_recovery_plan_is_deterministic_and_non_mutating(self):
        plan = recovery.plan_recovery(
            "agent_tester_degraded", self.root, requester="greenco-librarian"
        )
        self.assertEqual(plan["status"], "plan_ready")
        self.assertEqual(plan["requester"], "greenco-librarian")
        self.assertFalse(plan["automatic_mutation_performed"])
        self.assertTrue(plan["steps"])
        with self.assertRaises(recovery.InternalRecoveryError):
            recovery.plan_recovery("arbitrary_shell", self.root)
        with self.assertRaises(recovery.InternalRecoveryError):
            recovery.plan_recovery(["database_unavailable"], self.root)

    def test_synthetic_failure_isolation_drill(self):
        result = recovery.run_synthetic_recovery_drill(
            self.root, requester="greenco-program-evolution-ai"
        )
        self.assertEqual(result["status"], "passed", result)
        self.assertEqual(result["evidence"]["injected_tester_state"], "degraded")
        self.assertEqual(result["evidence"]["independent_tester_state"], "ready")
        self.assertFalse(result["safety"]["network_accessed"])
        self.assertFalse(result["safety"]["database_accessed"])
        self.assertFalse(result["safety"]["registered_agent_pool_changed"])

    def test_recovery_manifest_contains_no_secret_material(self):
        manifest = recovery.recovery_manifest(self.root)
        self.assertEqual(manifest["repository"], "KingGreenland/GreenCo-concierge")
        self.assertNotIn("BREAK_GLASS_RECOVERY_SECRET", str(manifest))
        self.assertIn("production_deployment", manifest["blocked"])
        self.assertEqual(manifest["operational_log_store"]["table"], "greenco_operational_events")
        self.assertFalse(manifest["operational_log_store"]["backup_restore_verified"])

    def test_agent_facade_exposes_recovery_with_its_own_attribution(self):
        librarian = access.create_agent_access("greenco-librarian")
        result = librarian.recovery_snapshot(self.root)
        self.assertEqual(result["requester"], "greenco-librarian")
        plan = librarian.plan_recovery("network_unavailable", self.root)
        self.assertEqual(plan["requester"], "greenco-librarian")
        drill = librarian.run_recovery_drill(self.root)
        self.assertEqual(drill["requester"], "greenco-librarian")
        self.assertEqual(drill["status"], "passed")

    def test_recovery_rejects_non_repository_paths(self):
        with self.assertRaises(recovery.InternalRecoveryError):
            recovery.build_recovery_snapshot("/tmp")


if __name__ == "__main__":
    unittest.main()
