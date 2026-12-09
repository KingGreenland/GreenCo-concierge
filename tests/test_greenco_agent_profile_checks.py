import unittest

import greenco_agent_profile_checks as profiles
from greenco_agent_tester import SERVICE_TESTER_PROFILES


class CloneAgentProfileContractTests(unittest.TestCase):
    def test_every_registered_clone_agent_has_a_passing_domain_contract(self):
        report = profiles.run_all_profile_checks()
        self.assertEqual(report["agent_count"], 13)
        self.assertEqual(report["agent_count"], len(SERVICE_TESTER_PROFILES))
        self.assertEqual(report["status"], "passed", msg=report["results"])
        self.assertEqual(report["passed"], 13)
        self.assertEqual(report["failed"], 0)
        self.assertFalse(report["source_execution"])
        self.assertFalse(report["deployment_performed"])

    def test_unknown_agent_fails_closed(self):
        result = profiles.run_profile_check("greenco-master-control")
        self.assertFalse(result["passed"])
        self.assertIn("No profile contract", result["detail"])

    def test_every_profile_is_bound_to_an_executable_contract(self):
        self.assertEqual(set(profiles._PROFILE_CHECKS), set(SERVICE_TESTER_PROFILES))
        for ai_id in SERVICE_TESTER_PROFILES:
            result = profiles.run_profile_check(ai_id)
            self.assertIn("passed", result)
            self.assertIn("evidence", result)
            self.assertIn("detail", result)


if __name__ == "__main__":
    unittest.main()
