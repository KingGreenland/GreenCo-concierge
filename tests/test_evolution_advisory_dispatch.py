"""Regression tests for clone-owned Evolution advisory intake."""
import unittest
from unittest.mock import patch

import coordinator_work_orders


class EvolutionAdvisoryDispatchTests(unittest.TestCase):
    def test_operations_adapter_routes_evolution_advisory_to_clone_coordinator(self):
        handler = coordinator_work_orders.build_default_adapters()["operations"]
        expected_context = {
            "kind": "evolution_advisory_context",
            "packet_id": "packet-123",
            "recipient_ai_id": "greenco-concierge-evolution-test",
            "observations": [{
                "severity": "high", "category": "runtime",
                "title": "Worker heartbeat stale",
                "detail": "Inspect worker before assigning work.",
            }],
            "authority_granted": False,
            "actions": [],
        }
        expected_assessment = {
            "kind": "concierge_discrepancy_assessment",
            "status": "advisory_plan_only",
            "work_packages": [],
            "controls": {"source_changes": False, "deployment": False,
                         "spending": False, "permission_changes": False,
                         "human_approval_required": True},
        }
        job = {"work_order_id": "work-123", "payload": {
            "operation": "evolution_cycle_advisory_handoff",
            "packet": {"schema_version": "test"},
        }}
        with patch("greenco_evolution_handoff.concierge_context", return_value=expected_context):
            with patch("concierge_evolution_coordinator.assess_discrepancies",
                       return_value=expected_assessment) as assess:
                result = handler(job)
        self.assertTrue(result["verified"])
        self.assertEqual(result["completion_kind"], "clone_owned_evolution_triage")
        self.assertEqual(result["concierge_context"], expected_context)
        self.assertEqual(result["clone_assessment"], expected_assessment)
        self.assertEqual(result["owner_identity"], "greenco-concierge-evolution-test")
        assess.assert_called_once()
        self.assertFalse(result["authority_granted"])
        self.assertFalse(result["execution_performed"])

    def test_clone_owner_review_operation_remains_human_approval_gated(self):
        handler = coordinator_work_orders.build_default_adapters()["operations"]
        result = handler({"work_order_id": "work-review-1",
                          "payload": {"operation": "clone_owner_review_required"}})
        self.assertEqual(result["completion_kind"], "clone_owner_review_required")
        self.assertTrue(result["approval_required"])
        self.assertFalse(result["authority_granted"])
        self.assertFalse(result["execution_performed"])

    def test_clone_discrepancy_assessment_operation_is_advisory_only(self):
        handler = coordinator_work_orders.build_default_adapters()["operations"]
        expected = {
            "kind": "concierge_discrepancy_assessment",
            "status": "advisory_plan_only",
            "work_packages": [],
            "controls": {"source_changes": False, "deployment": False,
                         "spending": False, "permission_changes": False,
                         "human_approval_required": True},
        }
        job = {
            "work_order_id": "work-assessment-1",
            "payload": {
                "operation": "clone_discrepancy_assessment",
                "items": [{"id": "gap-1"}],
            },
        }
        with patch("concierge_evolution_coordinator.assess_discrepancies",
                   return_value=expected) as assess:
            result = handler(job)
        self.assertTrue(result["verified"])
        self.assertEqual(result["completion_kind"], "clone_owned_discrepancy_assessment")
        self.assertEqual(result["clone_assessment"], expected)
        self.assertFalse(result["authority_granted"])
        self.assertFalse(result["execution_performed"])
        assess.assert_called_once_with({"items": [{"id": "gap-1"}]})

    def test_operations_adapter_rejects_unrecognized_operation(self):
        handler = coordinator_work_orders.build_default_adapters()["operations"]
        with self.assertRaises(coordinator_work_orders.WorkOrderError):
            handler({"work_order_id": "work-123", "payload": {"operation": "arbitrary_instruction"}})


if __name__ == "__main__":
    unittest.main()
