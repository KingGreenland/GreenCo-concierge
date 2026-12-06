"""Regression tests for the operations worker's Evolution advisory intake."""
import unittest
from unittest.mock import patch

import coordinator_work_orders


class EvolutionAdvisoryDispatchTests(unittest.TestCase):
    def test_operations_adapter_validates_packet_and_returns_advisory_only_context(self):
        adapters = coordinator_work_orders.build_default_adapters()
        handler = adapters["operations"]
        expected = {
            "kind": "evolution_advisory_context",
            "packet_id": "packet-123",
            "authority_granted": False,
            "actions": [],
        }
        job = {
            "work_order_id": "work-123",
            "payload": {
                "operation": "evolution_cycle_advisory_handoff",
                "packet": {"schema_version": "test"},
            },
        }
        management = {
            "status": "directives_issued", "directives_issued": 1,
            "authority_granted": False, "execution_performed": False,
        }
        with patch("greenco_evolution_handoff.concierge_context", return_value=expected), \
             patch("greenco_master_control.review_evolution_handoff", return_value=management) as review:
            result = handler(job)
        self.assertTrue(result["verified"])
        self.assertEqual(result["completion_kind"], "master_directed_evolution_specialist_routing")
        self.assertEqual(result["concierge_context"], expected)
        self.assertEqual(result["master_directives"], management)
        review.assert_called_once_with(job["payload"]["packet"])
        self.assertFalse(result["authority_granted"])
        self.assertFalse(result["execution_performed"])

    def test_operations_adapter_rejects_unrecognized_operation(self):
        handler = coordinator_work_orders.build_default_adapters()["operations"]
        with self.assertRaises(coordinator_work_orders.WorkOrderError):
            handler({"work_order_id": "work-123", "payload": {"operation": "arbitrary_instruction"}})


if __name__ == "__main__":
    unittest.main()
