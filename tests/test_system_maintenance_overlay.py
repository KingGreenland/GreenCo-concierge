import unittest

from greenco_agent_tester import create_agent_tester
from greenco_system_maintenance import (
    OVERLAY_VERSION, install_tester_overlay, build_monthly_maintenance_report,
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
        self.assertIn("system_overlay_compatibility", first._checks)
        self.assertIn("system_overlay_compatibility", second._checks)

    def test_overlay_install_is_idempotent(self):
        tester = create_agent_tester("greenco-librarian")
        install_tester_overlay(tester)
        install_tester_overlay(tester)
        self.assertEqual(tester.status()["check_count"], 2)

    def test_monthly_report_includes_all_testers_and_no_deploy_authority(self):
        testers = [
            create_agent_tester("greenco-program-evolution-ai"),
            create_agent_tester("greenco-master-concierge"),
        ]
        report = build_monthly_maintenance_report(testers)
        self.assertEqual(report["tester_count"], 2)
        self.assertTrue(report["tester_parity"])
        self.assertFalse(report["production_deploy_authorized"])
        self.assertFalse(report["paid_services_authorized"])


if __name__ == "__main__":
    unittest.main()
