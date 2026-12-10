import unittest
from unittest.mock import patch

import greenco_system_maintenance as maintenance
from greenco_agent_tester import SERVICE_TESTER_PROFILES, create_agent_tester
from greenco_system_maintenance import (
    OVERLAY_VERSION, install_tester_overlay, build_monthly_maintenance_report,
    synchronize_registered_testers,
)


class SystemMaintenanceOverlayTests(unittest.TestCase):
    def test_overlay_is_installed_independently_for_each_tester(self):
        first = create_agent_tester("greenco-program-evolution-ai")
        second = create_agent_tester("greenco-fix-coding-ai")
        first_report = install_tester_overlay(first)
        second_report = install_tester_overlay(second)
        self.assertEqual(first_report["overlay_version"], OVERLAY_VERSION)
        self.assertEqual(second_report["overlay_version"], OVERLAY_VERSION)
        self.assertIsNot(first._checks, second._checks)
        versioned_check = "system_overlay_compatibility_" + OVERLAY_VERSION.replace(".", "_")
        self.assertIn(versioned_check, first._checks)
        self.assertIn(versioned_check, second._checks)

    def test_batch_registration_synchronizes_independent_testers_once(self):
        first = create_agent_tester("greenco-program-evolution-ai")
        second = create_agent_tester("greenco-fix-coding-ai")
        reports = maintenance.register_testers([first, second])
        self.assertEqual({row["ai_id"] for row in reports}, {first.ai_id, second.ai_id})
        self.assertTrue(all(row["overlay_version"] == OVERLAY_VERSION for row in reports))
        self.assertIsNot(first._checks, second._checks)

    def test_overlay_install_is_idempotent(self):
        tester = create_agent_tester("greenco-filing-system-clone")
        install_tester_overlay(tester)
        install_tester_overlay(tester)
        self.assertEqual(tester.status()["check_count"], 2)

    def test_concierge_overlay_upgrade_synchronizes_stale_testers(self):
        first = create_agent_tester("test-overlay-evolver", "evolution_integrity")
        second = create_agent_tester("test-overlay-concierge", "conversation_coordination")
        install_tester_overlay(first)
        install_tester_overlay(second)
        previous = maintenance.OVERLAY_VERSION
        try:
            maintenance.OVERLAY_VERSION = "1.2.0"
            install_tester_overlay(second)
            self.assertEqual(first.overlay_version, "1.2.0")
            self.assertEqual(second.overlay_version, "1.2.0")
            self.assertIn("system_overlay_compatibility_1_2_0", first._checks)
            self.assertIn("system_overlay_compatibility_1_2_0", second._checks)
        finally:
            maintenance.OVERLAY_VERSION = previous
            synchronize_registered_testers()

    def test_all_active_service_agents_have_profiles(self):
        active_ids = {
            "greenco-concierge-evolution-test",
            "greenco-program-evolution-ai",
            "greenco-fix-coding-ai",
            "greenco-program-creation-ai",
            "greenco-filing-system-clone",
            "greenco-conversation-ai",
            "greenco-reasoning-core",
            "greenco-conversation-blend",
            "greenco-clone-control",
            "greenco-knowledge-research-worker",
            "greenco-creator-agent",
            "greenco-video-evolution-ai",
            "greenco-integration-deployment-ai",
        }
        self.assertTrue(active_ids.issubset(SERVICE_TESTER_PROFILES))

    def test_overlay_failure_degrades_only_the_affected_tester_run(self):
        first = create_agent_tester("test-overlay-sync-failure", "knowledge_integrity")
        second = create_agent_tester("test-overlay-sync-healthy", "knowledge_integrity")
        install_tester_overlay(first)
        install_tester_overlay(second)
        original = maintenance._apply_overlay

        def fail_one(tester):
            if tester.ai_id == first.ai_id:
                raise RuntimeError("synthetic overlay failure")
            return original(tester)

        try:
            with patch.object(maintenance, "_apply_overlay", side_effect=fail_one):
                first_report = first.run()
                second_report = second.run()
            self.assertEqual(first_report["state"], "degraded")
            self.assertIn(
                "system_overlay_synchronization",
                [item["check"] for item in first_report["results"]],
            )
            self.assertEqual(second_report["state"], "ready")
        finally:
            maintenance._REGISTERED_TESTERS.pop(first.ai_id, None)
            maintenance._REGISTERED_TESTERS.pop(second.ai_id, None)

    def test_broken_tester_overlay_does_not_block_healthy_peers(self):
        class BrokenTester:
            ai_id = "test-broken-overlay-agent"
            overlay_version = None
            state = "degraded"

        broken = BrokenTester()
        maintenance._REGISTERED_TESTERS[broken.ai_id] = broken
        healthy = create_agent_tester("test-healthy-overlay-agent", "knowledge_integrity")
        try:
            report = install_tester_overlay(healthy)
            self.assertEqual(report["overlay_version"], OVERLAY_VERSION)
            reports = synchronize_registered_testers()
            bad = next(row for row in reports if row["ai_id"] == broken.ai_id)
            good = next(row for row in reports if row["ai_id"] == healthy.ai_id)
            self.assertTrue(bad["upgrade_pending"])
            self.assertEqual(bad["error_code"], "tester_overlay_sync_failed")
            self.assertFalse(good["upgrade_pending"])
            self.assertEqual(good["overlay_version"], OVERLAY_VERSION)
            status_rows = maintenance.registered_tester_status()
            bad_status = next(row for row in status_rows if row["ai_id"] == broken.ai_id)
            self.assertEqual(bad_status["state"], "degraded")
            self.assertEqual(bad_status["error_code"], "tester_status_unavailable")
        finally:
            maintenance._REGISTERED_TESTERS.pop(broken.ai_id, None)
            maintenance._REGISTERED_TESTERS.pop(healthy.ai_id, None)

    def test_monthly_report_includes_all_testers_and_no_deploy_authority(self):
        testers = [
            create_agent_tester("test-monthly-evolver", "evolution_integrity"),
            create_agent_tester("test-monthly-concierge", "conversation_coordination"),
        ]
        report = build_monthly_maintenance_report(testers)
        self.assertGreaterEqual(report["tester_count"], 2)
        self.assertTrue(report["tester_parity"])
        self.assertFalse(report["production_deploy_authorized"])
        self.assertFalse(report["paid_services_authorized"])


    def test_batch_registration_survives_audit_sink_failure_and_reports_it(self):
        first = create_agent_tester("greenco-program-evolution-ai")
        second = create_agent_tester("greenco-fix-coding-ai")
        with patch("greenco_agent_tester.operational_log.record_event", side_effect=OSError("audit sink unavailable")):
            reports = maintenance.register_testers([first, second], synchronize=False)
        self.assertTrue(all(row["overlay_version"] == OVERLAY_VERSION for row in reports))
        self.assertTrue(all(row["upgrade_pending"] is False for row in reports))
        self.assertTrue(all(row["audit_log_state"] == "unavailable" for row in (
            first.status(), second.status()
        )))

    def test_batch_registration_can_remain_in_memory_when_clone_database_is_gated(self):
        first = create_agent_tester("greenco-program-evolution-ai")
        second = create_agent_tester("greenco-fix-coding-ai")
        with patch.object(maintenance, "synchronize_registered_testers") as synchronize:
            reports = maintenance.register_testers([first, second], synchronize=False)
        synchronize.assert_not_called()
        self.assertEqual({row["ai_id"] for row in reports}, {first.ai_id, second.ai_id})
        self.assertTrue(all(row["synchronization_skipped"] for row in reports))
        self.assertTrue(all(row["overlay_version"] == OVERLAY_VERSION for row in reports))


if __name__ == "__main__":
    unittest.main()
