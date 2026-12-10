import unittest

from greenco_agent_tester import SERVICE_TESTER_PROFILES
from internal_test_access import create_agent_access


class AgentWorkbenchContractTests(unittest.TestCase):
    def test_all_clone_agents_have_bounded_workbench_and_bundle_capabilities(self):
        required_workbench = {
            "bounded_source_inventory",
            "allowlisted_source_read",
            "static_project_review",
            "hash_pinned_change_proposals",
            "unified_diff_generation",
        }
        required_service = {"portable_bundle_integrity_verification"}

        for ai_id in SERVICE_TESTER_PROFILES:
            with self.subTest(ai_id=ai_id):
                facade = create_agent_access(ai_id)
                workbench = facade.program_workbench_capabilities()
                service = facade.service_capabilities()

                self.assertTrue(required_workbench.issubset(set(workbench["available"])))
                self.assertIn("repository_write", workbench["not_available"])
                self.assertTrue(required_service.issubset(set(service["capabilities"])))
                self.assertFalse(workbench["repository_mutated"])
                self.assertFalse(workbench["execution_performed"])
                self.assertFalse(workbench["deployment_performed"])


if __name__ == "__main__":
    unittest.main()
