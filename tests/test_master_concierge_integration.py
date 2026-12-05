import unittest

import master_concierge


class MasterConciergeIntegrationTests(unittest.TestCase):
    def test_master_stages_real_request_and_existing_result(self):
        result = {"status": "navigate", "message": "Opening Program Studio.",
                  "actions": [{"type": "navigate", "path": "/programs"}]}
        package = master_concierge.orchestrate("Help me build an app", result)
        self.assertEqual(package["master"], "master-concierge")
        self.assertEqual(package["authority"], "master_only")
        self.assertEqual(package["status"], "staged_for_master_review")
        self.assertEqual(package["domain"], "engineering")
        self.assertEqual(len(package["coordinators"]), 4)
        self.assertEqual(package["master_package"]["concierge_result"], result)
        self.assertEqual(package["master_package"]["master_decision"],
                         "return_existing_concierge_result")

    def test_safety_coordinator_blocks_external_authority(self):
        package = master_concierge.orchestrate(
            "Research this investment opportunity", {"status": "clarification", "message": "Need details."}
        )
        safety = package["master_package"]["coordinator_findings"]["safety"]
        self.assertFalse(safety["external_actions_authorized"])
        self.assertFalse(safety["payment_or_purchase_authorized"])
        self.assertFalse(safety["deployment_authorized"])

    def test_task_id_is_idempotent_for_same_request_and_result(self):
        result = {"status": "clarification", "message": "Please clarify."}
        first = master_concierge.orchestrate("Help me", result)
        second = master_concierge.orchestrate("Help me", result)
        self.assertEqual(first["task_id"], second["task_id"])

    def test_rejects_invalid_or_oversized_request(self):
        for message in ("", "  ", "x" * 1201, None):
            with self.subTest(message=message):
                with self.assertRaises(master_concierge.MasterOrchestrationError):
                    master_concierge.orchestrate(message, {"status": "ok"})

    def test_coordinator_domain_boundary_is_enforced(self):
        with self.assertRaises(master_concierge.MasterOrchestrationError):
            master_concierge._stage("research", "task", "operations", {"x": 1})


if __name__ == "__main__":
    unittest.main()
