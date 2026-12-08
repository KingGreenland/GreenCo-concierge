"""Regression tests for the clone-owned Concierge control plane."""
import unittest
from unittest.mock import patch

import greenco_clone_control


class CloneControlTests(unittest.TestCase):
    @patch("greenco_reasoning_core.analyze", return_value={
        "status": "reasoned",
        "goal": "Build a testable component",
        "plan": ["Define", "Implement", "Test"],
        "actions": [],
        "execution_performed": False,
    })
    def test_clone_control_owns_advisory_chat_without_master_authority(self, analyze):
        result = greenco_clone_control.coordinate_chat(
            "Build a testable component", conversation=[]
        )
        self.assertEqual(result["status"], "advisory_plan_only")
        self.assertEqual(result["final_response_owner"], "greenco-concierge-evolution-test")
        self.assertTrue(result["coordinator_available"])
        self.assertFalse(result["master_control_invoked"])
        self.assertFalse(result["master_concierge_connected"])
        self.assertFalse(result["authority_granted"])
        self.assertTrue(result["human_owner_retains_final_authority"])
        self.assertFalse(result["assignment_dispatch_enabled"])
        self.assertEqual(result["actions"], [])
        analyze.assert_called_once()

    @patch("greenco_reasoning_core.analyze", side_effect=RuntimeError("synthetic failure"))
    def test_reasoning_failure_degrades_without_losing_clone_ownership(self, analyze):
        result = greenco_clone_control.coordinate_chat("Please review this task")
        self.assertEqual(result["status"], "degraded")
        self.assertEqual(result["final_response_owner"], "greenco-concierge-evolution-test")
        self.assertFalse(result["master_control_invoked"])
        self.assertFalse(result["master_concierge_connected"])
        self.assertFalse(result["authority_granted"])
        self.assertFalse(result["assignment_dispatch_enabled"])

    @patch("concierge_evolution_coordinator.assess_discrepancies", return_value={
        "kind": "concierge_discrepancy_assessment",
        "status": "advisory_plan_only",
        "work_packages": [],
        "controls": {"source_changes": False, "deployment": False,
                     "spending": False, "permission_changes": False,
                     "human_approval_required": True},
    })
    @patch("coordinator_work_orders.enqueue_work_order", return_value={"work_order_id": "clone-work-1", "status": "queued"})
    def test_coordinate_request_queues_clone_owned_advisory_assessment(self, enqueue, assess):
        result = greenco_clone_control.coordinate_request({
            "objective": "Review worker health gaps",
            "items": [{
                "id": "gap-1", "class": "operational_gap", "stage": "discovered",
                "title": "Worker heartbeat missing", "detail": "No recent heartbeat evidence.",
                "impact": 4, "urgency": 4, "confidence": 3, "effort": 2,
            }],
        })
        self.assertTrue(result["persisted"])
        self.assertEqual(result["owner_identity"], "greenco-clone-control")
        self.assertEqual(result["package"]["kind"], "greenco_clone_concierge_intelligence_package")
        self.assertFalse(result["authority_granted"])
        self.assertEqual(result["work_order"]["work_order_id"], "clone-work-1")
        kwargs = enqueue.call_args.kwargs
        self.assertEqual(kwargs["source"], "administrator")
        self.assertEqual(kwargs["domain"], "operations")
        self.assertEqual(kwargs["payload"]["operation"], "clone_discrepancy_assessment")
        self.assertEqual(kwargs["required_capabilities"], ["clone_coordination", "owner_authority_boundaries"])
        self.assertFalse(kwargs["requires_approval"])
        assess.assert_called_once()

    @patch.dict("os.environ", {"RENDER_SERVICE_ID": "srv-dc9j8jou01pc73a9sa10"})
    @patch("coordinator_work_orders.enqueue_work_order", return_value={"work_order_id": "clone-admin-1", "status": "blocked_approval"})
    @patch("coordinator_work_orders.capability_report", return_value={
        "configured_adapter_domains": ["software"],
        "adapter_capabilities": {"software": ["code_diagnostics", "code_repair_proposal"]},
    })
    def test_owner_work_order_intake_is_allowlisted_and_requires_approval(self, capability_report, enqueue):
        result = greenco_clone_control.submit_work_order({
            "domain": "software",
            "objective": "Diagnose a reported code failure",
            "payload": {"operation": "diagnose_and_propose_repair"},
        })
        self.assertTrue(result["requires_approval"])
        self.assertFalse(result["execution_performed"])
        self.assertEqual(result["service_scope"], "clone")
        kwargs = enqueue.call_args.kwargs
        self.assertEqual(kwargs["source"], "administrator")
        self.assertEqual(kwargs["required_capabilities"], ["code_diagnostics", "code_repair_proposal"])
        self.assertTrue(kwargs["requires_approval"])

    @patch("coordinator_work_orders.capability_report", return_value={
        "configured_adapter_domains": ["software"],
        "adapter_capabilities": {"software": ["code_diagnostics", "code_repair_proposal"]},
    })
    def test_owner_work_order_intake_rejects_unconfigured_domains(self, capability_report):
        with self.assertRaisesRegex(ValueError, "No verified clone worker adapter"):
            greenco_clone_control.submit_work_order({
                "domain": "payments",
                "objective": "Process a payment",
                "payload": {"operation": "charge"},
            })

    def test_invalid_input_fails_closed(self):
        result = greenco_clone_control.coordinate_chat("")
        self.assertEqual(result["status"], "invalid")
        self.assertEqual(result["final_response_owner"], "greenco-concierge-evolution-test")
        self.assertFalse(result["master_control_invoked"])
        self.assertFalse(result["authority_granted"])
        self.assertEqual(result["actions"], [])

    @patch.dict("os.environ", {"GREENCO_CLONE_COORDINATOR_WORKER_ENABLED": "true"})
    @patch("greenco_reasoning_core.analyze", return_value={"status": "reasoned", "actions": []})
    def test_worker_flag_does_not_claim_runtime_verification(self, analyze):
        result = greenco_clone_control.coordinate_chat("Review the next assignment")
        self.assertTrue(result["worker_activation_configured"])
        self.assertFalse(result["assignment_dispatch_enabled"])
        self.assertEqual(result["dispatch_status"], "pending_runtime_verification")



    def test_clone_coordination_route_policy_allows_local_routes_and_blocks_master_routes(self):
        allowed = [
            ("GET", "/api/admin/coordination/network"),
            ("GET", "/api/admin/coordination/worker-notes"),
            ("GET", "/api/admin/coordination/assignments"),
            ("POST", "/api/admin/coordination/work-orders"),
            ("POST", "/api/admin/coordination/coordinate"),
            ("POST", "/api/admin/coordination/work-orders/approve"),
            ("POST", "/api/admin/coordination/worker-control"),
        ]
        blocked = [
            ("GET", "/api/coordination/remote/00000000-0000-0000-0000-000000000000/report"),
            ("POST", "/api/admin/coordination/remote-credentials"),
            ("POST", "/api/admin/coordination/remote-credentials/revoke"),
            ("POST", "/api/admin/coordination/assignments"),
            ("POST", "/api/admin/coordination/route"),
            ("POST", "/api/admin/coordination/scale-request"),
            ("POST", "/api/admin/coordination/packages"),
            ("DELETE", "/api/admin/coordination/work-orders"),
        ]
        for method, path in allowed:
            with self.subTest(method=method, path=path):
                self.assertTrue(greenco_clone_control.coordination_route_allowed(method, path))
        for method, path in blocked:
            with self.subTest(method=method, path=path):
                self.assertFalse(greenco_clone_control.coordination_route_allowed(method, path))

if __name__ == "__main__":
    unittest.main()
