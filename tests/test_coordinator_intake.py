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

    @patch("librarian_orchestrator.submit_request")
    def test_knowledge_requests_route_through_librarian_auto_intake(self, submit):
        submit.return_value = {"work_order_id": "librarian-1", "status": "queued"}
        request = {
            "source": "master_concierge",
            "domain": "knowledge",
            "objective": "Prepare language and conversation knowledge",
            "priority": 70,
            "payload": {
                "operation": "orchestrate_request",
                "subjects": ["language programming", "conversation systems"],
            },
            "idempotency_key": "language-conversation-v1",
        }
        result = coordinator_intake.submit_master_work_order(request)
        self.assertEqual(result["status"], "queued")
        self.assertEqual(submit.call_args.kwargs["subjects"], request["payload"]["subjects"])
        self.assertFalse(submit.call_args.kwargs["requires_approval"])

    def test_knowledge_requests_reject_arbitrary_operations(self):
        request = {
            "source": "master_concierge",
            "domain": "knowledge",
            "objective": "Attempt unsafe operation",
            "priority": 50,
            "payload": {"operation": "fetch_arbitrary_url", "url": "http://127.0.0.1"},
            "idempotency_key": "unsafe-librarian-request",
        }
        with self.assertRaises(coordinator_intake.WorkOrderIntakeError):
            coordinator_intake.submit_master_work_order(request)


if __name__ == "__main__":
    unittest.main()
