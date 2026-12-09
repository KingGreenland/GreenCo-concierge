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
        self.assertEqual(result["owner_identity"], "greenco-concierge-evolution-test")
        self.assertEqual(result["package"]["owner_identity"], "greenco-concierge-evolution-test")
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
            ("GET", "/api/admin/coordination/work-order-status"),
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


    @patch("greenco_operational_log.record_event")
    def test_clone_control_exposes_cross_trained_collaboration_without_dispatch(self, record_event):
        result = greenco_clone_control.plan_specialist_collaboration(
            required_capabilities=["code_diagnostics", "knowledge_curation"],
            agent_states=[
                {"ai_id": "greenco-fix-coding-ai", "state": "idle"},
                {"ai_id": "greenco-librarian", "state": "idle"},
            ],
        )
        self.assertEqual(result["status"], "planned")
        self.assertEqual(result["lead_ai_id"], "greenco-fix-coding-ai")
        self.assertEqual(result["helper_ai_ids"], ["greenco-librarian"])
        self.assertEqual(result["service_scope"], "clone")
        self.assertFalse(result["execution_performed"])
        self.assertFalse(result["authority_granted"])
        self.assertEqual(result["dispatch_status"], "advisory_only_until_live_queue_verification")
        self.assertEqual(result["audit_log_status"], "recorded")
        record_event.assert_called_once()

    @patch("greenco_operational_log.record_event")
    def test_clone_control_never_preempts_active_specialist(self, record_event):
        result = greenco_clone_control.plan_specialist_collaboration(
            required_capabilities=["code_diagnostics"],
            agent_states=[
                {"ai_id": "greenco-fix-coding-ai", "state": "idle"},
                {"ai_id": "greenco-librarian", "state": "idle"},
            ],
            active_assignments=[
                {"ai_id": "greenco-fix-coding-ai", "status": "processing"},
            ],
        )
        self.assertNotEqual(result["lead_ai_id"], "greenco-fix-coding-ai")
        self.assertTrue(any(
            item["reason"] == "active_assignment_protected"
            for item in result["rejected_agents"]
        ))
        record_event.assert_called_once()


    @patch.dict("os.environ", {"RENDER_SERVICE_ID": "srv-dc9j8jou01pc73a9sa10"})
    @patch("coordinator_work_orders.PostgresWorkOrderStore.get_work_order", return_value={
        "work_order_id": "00000000-0000-4000-8000-000000000001",
        "status": "completed", "service_scope": "clone",
        "worker_notes": [{"event_type": "completed", "evidence_ref": "test:evidence"}],
    })
    def test_concierge_can_read_clone_work_order_status_and_evidence(self, get_order):
        result = greenco_clone_control.work_order_status(
            "00000000-0000-4000-8000-000000000001"
        )
        self.assertEqual(result["status"], "available")
        self.assertEqual(result["owner_identity"], "greenco-concierge-evolution-test")
        self.assertEqual(result["work_order"]["status"], "completed")
        self.assertEqual(result["work_order"]["worker_notes"][0]["evidence_ref"], "test:evidence")
        self.assertFalse(result["master_control_invoked"])
        self.assertFalse(result["authority_granted"])
        get_order.assert_called_once()

    @patch.dict("os.environ", {"RENDER_SERVICE_ID": "srv-dc9j8jou01pc73a9sa10"})
    @patch("coordinator_work_orders.PostgresWorkOrderStore.get_work_order", side_effect=[
        {
            "work_order_id": "00000000-0000-4000-8000-000000000002",
            "status": "queued", "service_scope": "clone",
            "dependencies": ["00000000-0000-4000-8000-000000000001"],
            "worker_notes": [],
        },
        {
            "work_order_id": "00000000-0000-4000-8000-000000000001",
            "status": "retry_wait", "service_scope": "clone",
            "evidence_ref": None, "last_error_code": "adapter_unavailable",
        },
    ])
    def test_concierge_status_exposes_blocked_helper_dependency(self, get_order):
        result = greenco_clone_control.work_order_status(
            "00000000-0000-4000-8000-000000000002"
        )
        self.assertEqual(result["status"], "available")
        self.assertEqual(
            result["work_order"]["dependency_statuses"][0]["status"], "retry_wait"
        )
        self.assertEqual(
            result["work_order"]["dependency_statuses"][0]["last_error_code"],
            "adapter_unavailable",
        )
        self.assertEqual(get_order.call_count, 2)

    @patch.dict("os.environ", {"RENDER_SERVICE_ID": "srv-dc83l9tg1s2s738k9cfg"})
    def test_concierge_status_readback_refuses_master_scope(self):
        result = greenco_clone_control.work_order_status(
            "00000000-0000-4000-8000-000000000001"
        )
        self.assertEqual(result["status"], "blocked")
        self.assertEqual(result["reason"], "not_clone_scope")


    @patch.dict("os.environ", {"RENDER_SERVICE_ID": "srv-dc9j8jou01pc73a9sa10"})
    @patch("coordinator_work_orders.enqueue_work_order", side_effect=[
        {"work_order_id": "00000000-0000-4000-8000-000000000091", "status": "queued"},
        {"work_order_id": "00000000-0000-4000-8000-000000000099", "status": "blocked_approval"},
    ])
    @patch("coordinator_work_orders.capability_report", return_value={
        "configured_adapter_domains": ["software"],
        "adapter_capabilities": {
            "software": ["code_diagnostics", "code_repair_proposal"],
            "support": ["shared_knowledge_review", "reasoning_support", "role_capability_review"],
        },
    })
    @patch("coordinator_work_orders.active_work_order_for_ai", return_value=None)
    @patch("greenco_ai_registry.discover_ais")
    def test_live_clone_roster_plan_becomes_approval_gated_work_order(
        self, discover, active, capabilities, enqueue
    ):
        discover.return_value = [
            {"ai_id": "greenco-fix-coding-ai-clone", "availability": "available",
             "current_status": {"operational_state": "idle"}, "signal_fresh": True},
            {"ai_id": "greenco-librarian-clone", "availability": "available",
             "current_status": {"operational_state": "idle"}, "signal_fresh": True},
        ]
        result = greenco_clone_control.submit_coordinated_work_order({
            "domain": "software",
            "objective": "Review a small isolated code change",
            "required_capabilities": ["code_diagnostics", "knowledge_curation"],
            "payload": {"operation": "diagnose_and_propose_repair", "change_id": "synthetic-test"},
        })
        self.assertEqual(result["status"], "queued_for_owner_review")
        self.assertEqual(result["assigned_lead_ai_id"], "greenco-fix-coding-ai-clone")
        self.assertEqual(result["assigned_helper_ai_ids"], ["greenco-librarian-clone"])
        self.assertTrue(result["requires_approval"])
        self.assertTrue(result["queued"])
        self.assertEqual(result["work_order_id"], "00000000-0000-4000-8000-000000000099")
        self.assertTrue(result["durably_queued"])
        self.assertFalse(result["execution_performed"])
        self.assertEqual(result["helper_dispatch_status"], "queued")
        self.assertEqual(result["helper_work_order_ids"], ["00000000-0000-4000-8000-000000000091"])
        self.assertEqual(len(enqueue.call_args_list), 2)
        helper_order = enqueue.call_args_list[0].kwargs
        queued = enqueue.call_args_list[1].kwargs
        self.assertEqual(helper_order["domain"], "support")
        self.assertEqual(helper_order["payload"]["ai_id"], "greenco-librarian-clone")
        self.assertFalse(helper_order["requires_approval"])
        self.assertEqual(queued["dependencies"], ["00000000-0000-4000-8000-000000000091"])
        self.assertTrue(queued["requires_approval"])
        self.assertEqual(queued["payload"]["ai_id"], "greenco-fix-coding-ai-clone")
        self.assertEqual(
            queued["payload"]["assignment"]["helper_ai_ids"], ["greenco-librarian-clone"]
        )
        self.assertEqual(
            queued["payload"]["assignment"]["helper_work_order_ids"],
            ["00000000-0000-4000-8000-000000000091"],
        )
        self.assertEqual(queued["source"], "clone_concierge")
        active.assert_any_call("greenco-fix-coding-ai-clone")
        active.assert_any_call("greenco-librarian-clone")

    @patch.dict("os.environ", {"RENDER_SERVICE_ID": "srv-dc9j8jou01pc73a9sa10"})
    @patch("coordinator_work_orders.enqueue_work_order")
    @patch("coordinator_work_orders.active_work_order_for_ai", return_value=None)
    @patch("coordinator_work_orders.capability_report", return_value={
        "configured_adapter_domains": ["program_creation"],
        "adapter_capabilities": {"program_creation": ["program_design", "program_scaffolding", "api_design"]},
    })
    @patch("greenco_ai_registry.discover_ais", return_value=[
        {"ai_id": "greenco-librarian-clone", "availability": "available",
         "current_status": {"operational_state": "idle"}, "signal_fresh": True},
    ])
    def test_dispatch_refuses_lead_that_does_not_match_domain_adapter(
        self, discover, capabilities, active, enqueue
    ):
        result = greenco_clone_control.submit_coordinated_work_order({
            "domain": "program_creation",
            "objective": "Prepare a program plan",
            "required_capabilities": ["knowledge_curation"],
            "payload": {"operation": "create_program_plan", "request": {
                "title": "Example", "description": "Create a simple example program."
            }},
        })
        self.assertEqual(result["status"], "unassigned")
        self.assertEqual(
            result["reason"],
            "selected_domain_adapter_does_not_match_accountable_specialist",
        )
        enqueue.assert_not_called()

    @patch.dict("os.environ", {"RENDER_SERVICE_ID": "srv-dc9j8jou01pc73a9sa10"})
    @patch("coordinator_work_orders.enqueue_work_order", side_effect=RuntimeError("queue unavailable"))
    @patch("coordinator_work_orders.capability_report", return_value={
        "configured_adapter_domains": ["software"],
        "adapter_capabilities": {
            "software": ["code_diagnostics", "code_repair_proposal"],
            "support": ["shared_knowledge_review", "reasoning_support", "role_capability_review"],
        },
    })
    @patch("coordinator_work_orders.active_work_order_for_ai", return_value=None)
    @patch("greenco_ai_registry.discover_ais", return_value=[
        {"ai_id": "greenco-fix-coding-ai-clone", "availability": "available",
         "current_status": {"operational_state": "idle"}, "signal_fresh": True},
        {"ai_id": "greenco-librarian-clone", "availability": "available",
         "current_status": {"operational_state": "idle"}, "signal_fresh": True},
    ])
    def test_lead_order_is_not_created_when_required_helper_queue_fails(
        self, discover, active, capabilities, enqueue
    ):
        result = greenco_clone_control.submit_coordinated_work_order({
            "domain": "software",
            "objective": "Review a small isolated code change",
            "required_capabilities": ["code_diagnostics", "knowledge_curation"],
            "payload": {"operation": "diagnose_and_propose_repair"},
        })
        self.assertEqual(result["status"], "blocked")
        self.assertEqual(result["reason"], "helper_support_queue_incomplete")
        self.assertFalse(result["lead_work_order_created"])
        enqueue.assert_called_once()

    @patch.dict("os.environ", {"RENDER_SERVICE_ID": "srv-dc9j8jou01pc73a9sa10"})
    @patch("coordinator_work_orders.enqueue_work_order", return_value={
        "work_order_id": "00000000-0000-4000-8000-000000000098", "status": "queued"
    })
    @patch("coordinator_work_orders.capability_report", return_value={
        "configured_adapter_domains": ["program_creation"],
        "adapter_capabilities": {"program_creation": ["program_design", "program_scaffolding", "api_design"]},
    })
    @patch("coordinator_work_orders.active_work_order_for_ai", return_value=None)
    @patch("greenco_ai_registry.discover_ais", return_value=[
        {"ai_id": "greenco-program-creation-ai-clone", "availability": "available",
         "current_status": {"operational_state": "idle"}, "signal_fresh": True},
    ])
    def test_program_creation_request_routes_to_program_creation_specialist_adapter(
        self, discover, active, capabilities, enqueue
    ):
        result = greenco_clone_control.submit_coordinated_work_order({
            "domain": "program_creation",
            "objective": "Prepare a reviewable plan for a small inventory program",
            "required_capabilities": ["program_design"],
            "payload": {
                "operation": "create_program_plan",
                "request": {"title": "Inventory", "description": "Create a small inventory tracking program."},
            },
        })
        self.assertEqual(result["status"], "queued_for_owner_review")
        self.assertEqual(result["assigned_lead_ai_id"], "greenco-program-creation-ai-clone")
        self.assertTrue(result["queued"])
        self.assertEqual(result["work_order_id"], "00000000-0000-4000-8000-000000000098")
        self.assertEqual(enqueue.call_args.kwargs["payload"]["ai_id"], "greenco-program-creation-ai-clone")
        self.assertTrue(enqueue.call_args.kwargs["requires_approval"])

    @patch.dict("os.environ", {"RENDER_SERVICE_ID": "srv-dc9j8jou01pc73a9sa10"})
    @patch("coordinator_work_orders.enqueue_work_order")
    @patch("coordinator_work_orders.active_work_order_for_ai", return_value=None)
    @patch("coordinator_work_orders.capability_report", return_value={
        "configured_adapter_domains": ["software"],
        "adapter_capabilities": {"software": ["code_diagnostics", "code_repair_proposal"]},
    })
    @patch("greenco_ai_registry.discover_ais", return_value=[
        {"ai_id": "greenco-fix-coding-ai-clone", "availability": "available",
         "current_status": {"operational_state": "idle"}, "signal_fresh": True},
    ])
    def test_coordinated_dispatch_rejects_unregistered_adapter_operation(
        self, discover, capabilities, active, enqueue
    ):
        with self.assertRaisesRegex(ValueError, "allow-listed operation"):
            greenco_clone_control.submit_coordinated_work_order({
                "domain": "software", "objective": "Test",
                "required_capabilities": ["code_diagnostics"],
                "payload": {"operation": "execute_arbitrary_code"},
            })
        enqueue.assert_not_called()

    @patch.dict("os.environ", {"RENDER_SERVICE_ID": "srv-dc9j8jou01pc73a9sa10"})
    @patch("coordinator_work_orders.enqueue_work_order")
    @patch("greenco_ai_registry.discover_ais", return_value=[
        {"ai_id": "greenco-fix-coding-ai-clone", "availability": "available",
         "current_status": {"operational_state": "idle"}, "signal_fresh": False},
    ])
    def test_stale_or_incomplete_live_roster_fails_closed(self, discover, enqueue):
        result = greenco_clone_control.submit_coordinated_work_order({
            "domain": "software", "objective": "Test", "required_capabilities": ["code_diagnostics"],
            "payload": {"operation": "diagnose_and_propose_repair"}
        })
        self.assertEqual(result["status"], "unassigned")
        self.assertFalse(result["queued"])
        enqueue.assert_not_called()

    @patch.dict("os.environ", {"RENDER_SERVICE_ID": "srv-dc9j8jou01pc73a9sa10"})
    @patch("coordinator_work_orders.enqueue_work_order")
    def test_internal_support_adapter_cannot_be_submitted_directly(self, enqueue):
        with self.assertRaisesRegex(ValueError, "internal-only"):
            greenco_clone_control.submit_work_order({
                "domain": "support", "objective": "Direct support request",
                "payload": {"operation": "cross_trained_support_review"},
            })
        enqueue.assert_not_called()

    @patch.dict("os.environ", {"RENDER_SERVICE_ID": "srv-dc83l9tg1s2s738k9cfg"})
    @patch("coordinator_work_orders.enqueue_work_order")
    def test_coordinated_submission_refuses_master_service(self, enqueue):
        result = greenco_clone_control.submit_coordinated_work_order({
            "domain": "software", "objective": "Test", "required_capabilities": ["code_diagnostics"]
        })
        self.assertEqual(result["reason"], "not_clone_scope")
        enqueue.assert_not_called()


    @patch.dict("os.environ", {"RENDER_SERVICE_ID": "srv-dc9j8jou01pc73a9sa10"})
    @patch("greenco_clone_control.submit_coordinated_work_order", return_value={
        "status": "queued_for_owner_review", "queued": True,
        "requires_approval": True, "execution_performed": False,
    })
    def test_explicit_program_build_chat_is_routed_to_approval_gated_specialist(self, submit):
        response = {"understanding": {"intent": "program"}}
        result = greenco_clone_control.coordinate_chat(
            "Build a website for a recycling business", response=response
        )
        self.assertEqual(result["dispatch_status"], "queued_for_owner_review")
        self.assertFalse(result["assignment_dispatch_enabled"])
        self.assertTrue(result["work_order_queued_for_owner_review"])
        self.assertTrue(result["coordinator_assignment"]["requires_approval"])
        self.assertFalse(result["coordinator_assignment"]["execution_performed"])
        payload = submit.call_args.args[0]
        self.assertEqual(payload["domain"], "program_creation")
        self.assertEqual(payload["payload"]["operation"], "create_program_plan")
        self.assertEqual(payload["required_capabilities"], [
            "program_design", "program_scaffolding", "api_design"
        ])

    @patch("greenco_clone_control.submit_coordinated_work_order")
    def test_program_how_to_question_does_not_create_work_order(self, submit):
        response = {"understanding": {"intent": "program"}}
        result = greenco_clone_control.coordinate_chat(
            "How do I create a website?", response=response
        )
        self.assertEqual(result["dispatch_status"], "not_requested")
        submit.assert_not_called()

    @patch("greenco_clone_control.submit_coordinated_work_order")
    def test_general_advisory_chat_does_not_create_work_order(self, submit):
        response = {"understanding": {"intent": "explain"}}
        result = greenco_clone_control.coordinate_chat(
            "Explain how the coordinator works", response=response
        )
        self.assertEqual(result["dispatch_status"], "not_requested")
        submit.assert_not_called()


if __name__ == "__main__":
    unittest.main()
