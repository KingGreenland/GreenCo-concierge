import unittest
from unittest.mock import patch

import coordinator_intake


class CoordinatorIntakeTests(unittest.TestCase):
    def valid_request(self):
        return {
            "source": "master_concierge",
            "domain": "video",
            "objective": "Prepare isolated video worker deployment plan",
            "priority": 80,
            "payload": {"project_id": "test-project"},
            "idempotency_key": "greenco-video-deploy-plan-v1",
        }

    @patch("coordinator_intake.coordinator_work_orders.enqueue_work_order")
    def test_defaults_to_approval_hold_and_uses_shared_queue(self, enqueue):
        enqueue.return_value = {"work_order_id": "job-1", "status": "blocked_approval"}
        result = coordinator_intake.submit_master_work_order(self.valid_request())
        self.assertEqual(result["status"], "blocked_approval")
        self.assertEqual(enqueue.call_args.kwargs["source"], "master_concierge")
        self.assertTrue(enqueue.call_args.kwargs["requires_approval"])
        self.assertEqual(enqueue.call_args.kwargs["idempotency_key"], "greenco-video-deploy-plan-v1")

    @patch("coordinator_intake.coordinator_work_orders.enqueue_work_order")
    def test_explicit_non_consequential_work_can_be_queued(self, enqueue):
        enqueue.return_value = {"work_order_id": "job-2", "status": "queued"}
        request = self.valid_request()
        request["requires_approval"] = False
        result = coordinator_intake.submit_master_work_order(request)
        self.assertEqual(result["status"], "queued")
        self.assertFalse(enqueue.call_args.kwargs["requires_approval"])

    def test_rejects_unknown_fields(self):
        request = self.valid_request()
        request["shell_command"] = "not-allowed"
        with self.assertRaises(coordinator_intake.WorkOrderIntakeError):
            coordinator_intake.submit_master_work_order(request)

    def test_requires_idempotency_key(self):
        request = self.valid_request()
        request.pop("idempotency_key")
        with self.assertRaises(coordinator_intake.WorkOrderIntakeError):
            coordinator_intake.submit_master_work_order(request)

    def test_rejects_invalid_domain_and_boolean_priority(self):
        request = self.valid_request()
        request["domain"] = "arbitrary"
        with self.assertRaises(coordinator_intake.WorkOrderIntakeError):
            coordinator_intake.submit_master_work_order(request)
        request = self.valid_request()
        request["priority"] = True
        with self.assertRaises(coordinator_intake.WorkOrderIntakeError):
            coordinator_intake.submit_master_work_order(request)

    def test_rejects_non_boolean_approval(self):
        request = self.valid_request()
        request["requires_approval"] = "false"
        with self.assertRaises(coordinator_intake.WorkOrderIntakeError):
            coordinator_intake.submit_master_work_order(request)


if __name__ == "__main__":
    unittest.main()
