import unittest
from unittest.mock import patch

import master_worker


class MasterWorkerTests(unittest.TestCase):
    def test_worker_processes_each_available_coordinator_stage(self):
        stages = [
            {"task_id": "task-1", "findings": {"request": "Build a safe app"}},
            {"task_id": "task-1", "findings": {"supplied_evidence": [{"summary": "x"}]}},
            {"task_id": "task-1", "findings": {}},
            {"task_id": "task-1", "findings": {}},
        ]
        with patch.object(master_worker.master_concierge, "claim_next_stage", side_effect=stages) as claim, \
             patch.object(master_worker.master_concierge, "complete_stage", return_value=True) as complete:
            self.assertTrue(master_worker.process_one("worker-test"))
        self.assertEqual(claim.call_count, 4)
        self.assertEqual(complete.call_count, 4)
        self.assertEqual([call.args[1] for call in complete.call_args_list],
                         list(master_worker.COORDINATOR_ORDER))


    def test_worker_releases_failed_stage_for_failover(self):
        stage = {"task_id": "task-failover", "findings": {}}
        with patch.object(master_worker.master_concierge, "claim_next_stage",
                          side_effect=[stage, None, None, None]), \
             patch.object(master_worker.master_concierge, "complete_stage", return_value=False), \
             patch.object(master_worker.master_concierge, "fail_stage", return_value="staged") as fail:
            self.assertFalse(master_worker.process_one("worker-test"))
        fail.assert_called_once_with(
            "task-failover", "intake", "worker-test",
            "Stage lease expired or could not be completed.",
        )

    def test_worker_reports_idle_when_no_stage_is_available(self):
        with patch.object(master_worker.master_concierge, "claim_next_stage", return_value=None):
            self.assertFalse(master_worker.process_one("worker-test"))

    def test_worker_never_authorizes_external_actions(self):
        result = master_worker._review_stage("safety", {})
        self.assertFalse(result["external_actions_authorized"])
        self.assertFalse(result["payment_or_purchase_authorized"])
        self.assertFalse(result["deployment_authorized"])

    def test_worker_research_does_not_claim_external_search(self):
        result = master_worker._review_stage("research", {"findings": {"supplied_evidence": []}})
        self.assertFalse(result["external_research_performed"])
        self.assertTrue(result["provider_required_for_fresh_research"])


if __name__ == "__main__":
    unittest.main()
