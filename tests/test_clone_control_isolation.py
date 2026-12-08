import os
import unittest
from unittest.mock import patch

import greenco_clone_control


class CloneControlIsolationTests(unittest.TestCase):
    def clone_environment(self):
        return patch.dict(os.environ, {
            "RENDER_SERVICE_ID": "",
            "GREENCO_CLONE_INTERNAL_MODE": "true",
            "GREENCO_CLONE_ID": "greenco-concierge-evolution-test",
            "GREENCO_CLONE_MATRIX_ISOLATED": "false",
        })

    def test_clone_control_routes_advisory_request_and_records_locally(self):
        payload = {
            "objective": "Prepare the English language volume for Matrix indexing",
            "domain": "writing",
            "items": [{
                "id": "ENG-1",
                "class": "missing_requirement",
                "stage": "identified",
                "title": "English volume indexing",
                "detail": "Matrix ingestion has not yet been verified",
            }],
        }
        with self.clone_environment(), \
             patch("greenco_internal_progress.record_event", return_value={
                 "recorded": True, "durable": False, "storage_scope": "container_local",
             }) as local_write, \
             patch("coordinator_work_orders.enqueue_work_order") as enqueue:
            result = greenco_clone_control.coordinate_request(payload, persist=True)
        self.assertEqual(result["status"], "local_only")
        self.assertFalse(result["persisted"])
        self.assertFalse(result["authority_granted"])
        self.assertFalse(result["execution_performed"])
        self.assertTrue(result["database_writes_deferred"])
        self.assertEqual(result["storage_scope"], "container_local")
        self.assertEqual(result["package"]["advisory_route"]["dispatch_status"], "not_dispatched")
        self.assertFalse(result["package"]["advisory_route"]["runtime_verified"])
        local_write.assert_called_once()
        enqueue.assert_not_called()

    def test_work_order_submission_is_blocked_before_database_capability_probe(self):
        with self.clone_environment(), \
             patch("coordinator_work_orders.capability_report") as capability_report:
            result = greenco_clone_control.submit_work_order({
                "domain": "writing",
                "objective": "Index English volume",
                "payload": {},
            })
        self.assertEqual(result["status"], "blocked")
        self.assertEqual(result["reason"], "clone_database_isolation_not_verified")
        self.assertFalse(result["database_queries_performed"])
        capability_report.assert_not_called()


if __name__ == "__main__":
    unittest.main()
