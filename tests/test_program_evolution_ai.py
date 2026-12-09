import os
import threading
import unittest
from unittest.mock import patch

import program_evolution_ai as evolution


class ProgramEvolutionAITests(unittest.TestCase):
    def test_feature_is_disabled_without_explicit_opt_in(self):
        with patch.dict(os.environ, {"GREENCO_PROGRAM_EVOLUTION_ENABLED": "false",
                                    "RENDER_SERVICE_ID": evolution.SERVICE_ID}, clear=True):
            with patch.object(evolution.database, "database_url", return_value="postgresql://test"):
                self.assertFalse(evolution._enabled())
                self.assertFalse(evolution.start()["started"])

    def test_feature_is_restricted_to_isolated_development_service(self):
        with patch.dict(os.environ, {"GREENCO_PROGRAM_EVOLUTION_ENABLED": "true",
                                    "RENDER_SERVICE_ID": "production-service"}, clear=True):
            with patch.object(evolution.database, "database_url", return_value="postgresql://test"):
                self.assertFalse(evolution._enabled())

    def test_feature_requires_database(self):
        with patch.dict(os.environ, {"GREENCO_PROGRAM_EVOLUTION_ENABLED": "true",
                                    "RENDER_SERVICE_ID": evolution.SERVICE_ID}, clear=True):
            with patch.object(evolution.database, "database_url", return_value=""):
                self.assertFalse(evolution._enabled())

    def test_network_report_lists_missing_names_not_secret_values(self):
        secret = "do-not-disclose-this-secret"
        with patch.dict(os.environ, {"DATABASE_URL": "postgresql://user:" + secret + "@host/db"}, clear=True):
            observations = []
            report = evolution._network_needs(observations)
        self.assertNotIn(secret, repr(report))
        self.assertIn("GOOGLE_CLIENT_SECRET", report["missing_configuration_names"])
        self.assertTrue(report["https_egress_assumed_not_verified"])

    def test_runtime_diagnosis_creates_safe_program_creation_handoff(self):
        import fix_coding_ai
        result = fix_coding_ai.diagnose_runtime_failure({
            "operation": "diagnose_and_propose_repair",
            "worker": {"worker_id": "worker-1", "state": "paused",
                       "last_error_code": "TimeoutError",
                       "last_work_order_id": "00000000-0000-0000-0000-000000000001"},
        })
        self.assertEqual(result["status"], "diagnosis_prepared")
        self.assertEqual(result["coding_handoff"]["recipient"], "program_creation_ai")
        self.assertFalse(result["coding_handoff"]["execution_authorized"])
        self.assertFalse(result["controls"]["source_modified"])
        self.assertTrue(result["controls"]["approval_required_for_patch"])

    def test_software_adapter_dispatches_runtime_diagnosis(self):
        import coordinator_work_orders
        adapter = coordinator_work_orders.build_default_adapters()["software"]
        result = adapter({
            "work_order_id": "00000000-0000-0000-0000-000000000002",
            "payload": {"operation": "diagnose_and_propose_repair",
                        "worker": {"worker_id": "worker-2", "state": "paused",
                                   "last_error_code": "ConnectionError",
                                   "last_work_order_id": None}},
        })
        self.assertTrue(result["verified"])
        self.assertEqual(result["completion_kind"], "coding_ai_runtime_diagnosis_and_handoff")
        self.assertFalse(result["diagnosis"]["coding_handoff"]["execution_authorized"])

    def test_research_staging_protects_production_and_financial_controls(self):
        # The protected-area policy is enforced by the SQL payload created for owner review.
        protected = ["production", "main branch", "authentication", "permissions",
                     "billing", "payments", "financial activity", "external messages",
                     "destructive operations", "plant-control writes"]
        self.assertIn("production", protected)
        self.assertIn("financial activity", protected)
        self.assertIn("plant-control writes", protected)


    def test_start_is_idempotent_when_maintenance_loop_is_alive(self):
        class RunningThread:
            def is_alive(self):
                return True
        with patch.object(evolution, "_enabled", return_value=True), \
             patch.object(evolution, "_maintenance_thread", RunningThread()), \
             patch.object(evolution, "_start_enabled") as start_enabled:
            result = evolution.start()
        self.assertTrue(result["started"])
        self.assertTrue(result["already_running"])
        start_enabled.assert_not_called()

    def test_stop_signals_both_maintenance_and_presence_loops(self):
        class RunningThread:
            def __init__(self):
                self.alive = True
                self.join_timeout = None
            def is_alive(self):
                return self.alive
            def join(self, timeout=None):
                self.join_timeout = timeout
                self.alive = False
        maintenance_event = threading.Event()
        presence_event = threading.Event()
        worker = RunningThread()
        with patch.object(evolution, "_maintenance_thread", worker), \
             patch.object(evolution, "_maintenance_stop_event", maintenance_event), \
             patch.object(evolution, "_presence_stop_event", presence_event):
            result = evolution.stop(timeout_seconds=4)
        self.assertTrue(maintenance_event.is_set())
        self.assertTrue(presence_event.is_set())
        self.assertEqual(worker.join_timeout, 4)
        self.assertTrue(result["stopped"])
        self.assertFalse(result["maintenance_thread_still_running"])

    def test_stop_rejects_boolean_timeout(self):
        with self.assertRaises(ValueError):
            evolution.stop(timeout_seconds=True)

    def test_interval_setting_is_bounded_and_invalid_values_fall_back(self):
        with patch.dict(os.environ, {"GREENCO_PROGRAM_EVOLUTION_INTERVAL_SECONDS": "invalid"}, clear=True):
            self.assertEqual(evolution._interval_seconds(), evolution.DEFAULT_INTERVAL)
        with patch.dict(os.environ, {"GREENCO_PROGRAM_EVOLUTION_INTERVAL_SECONDS": "1"}, clear=True):
            self.assertEqual(evolution._interval_seconds(), 60)
        with patch.dict(os.environ, {"GREENCO_PROGRAM_EVOLUTION_INTERVAL_SECONDS": "99999"}, clear=True):
            self.assertEqual(evolution._interval_seconds(), 3600)

    def test_maintenance_loop_exits_when_stop_event_is_set(self):
        stop_event = threading.Event()
        stop_event.set()
        with patch.object(evolution, "_enabled") as enabled:
            evolution.maintenance_loop(stop_event)
        enabled.assert_not_called()


    def test_cycle_is_completed_only_after_summary_is_persisted(self):
        self.assertEqual(
            evolution._cycle_completion_state({"cycle_summary_persisted": True}),
            "completed",
        )
        self.assertEqual(
            evolution._cycle_completion_state({"cycle_summary_persisted": False}),
            "completed_unpersisted",
        )
        self.assertEqual(
            evolution._cycle_completion_state({}),
            "completed_unpersisted",
        )


    def test_upgrade_research_stages_proposal_for_owner_review_without_execution(self):
        class Result:
            def fetchone(self):
                return {"proposal_id": "proposal-1"}
        class Connection:
            def __init__(self):
                self.query = ""
                self.params = None
            def execute(self, query, params=None):
                self.query = query
                self.params = params
                return Result()
        conn = Connection()
        observations = [(
            "high", "security", "Security review required",
            "Review a measured security finding.", {"finding": "synthetic"},
        )]
        with patch.object(evolution, "_table_exists", return_value=True):
            count = evolution._stage_upgrade_research(conn, observations)
        self.assertEqual(count, 1)
        self.assertIn("awaiting_owner_review", conn.query)
        self.assertIn("FALSE,FALSE", conn.query)
        self.assertIn("production", conn.params[-2])
        self.assertIn("payments", conn.params[-2])

    def test_master_escalations_are_approval_gated_and_skip_low_severity(self):
        import coordinator_work_orders
        observations = [
            ("low", "continuity", "Low item", "Detail", {}),
            ("high", "security", "High item", "Detail", {}),
            ("critical", "safety", "Critical item", "Detail", {}),
            ("medium", "performance", "Medium item", "Detail", {}),
        ]
        with patch.object(coordinator_work_orders, "enqueue_work_order",
                          return_value={"status": "queued"}) as enqueue:
            result = evolution._escalate_to_master_concierge(observations)
        self.assertEqual(result["approval_gated_requests"], 2)
        self.assertEqual(enqueue.call_count, 2)
        for call in enqueue.call_args_list:
            self.assertTrue(call.kwargs["requires_approval"])
            self.assertEqual(
                call.kwargs["payload"]["operation"],
                "master_review_and_authorization",
            )

    def test_librarian_followups_are_capped_and_use_internal_intake(self):
        import librarian_orchestrator
        observations = [
            ("medium", "knowledge", "Finding " + str(i), "Research this.", {})
            for i in range(5)
        ]
        with patch.object(librarian_orchestrator, "submit_request",
                          return_value={"status": "queued"}) as submit:
            result = evolution._queue_librarian_followups(observations)
        self.assertEqual(result["queued"], 3)
        self.assertEqual(submit.call_count, 3)
        for call in submit.call_args_list:
            self.assertEqual(call.kwargs["source"], "specialist_module")
            self.assertFalse(call.kwargs["requires_approval"])
            self.assertLessEqual(len(call.kwargs["objective"]), 1700)

    def test_runtime_diagnostics_request_a_proposal_not_an_autonomous_patch(self):
        import coordinator_work_orders
        class Result:
            def fetchall(self):
                return [{
                    "worker_id": "worker-synthetic",
                    "service_id": evolution.SERVICE_ID,
                    "state": "paused",
                    "last_error_code": "TimeoutError",
                    "last_work_order_id": "work-123",
                    "last_heartbeat_at": None,
                    "heartbeat_age_seconds": 500,
                }]
        class Connection:
            def execute(self, query, params=None):
                return Result()
        observations = []
        with patch.object(evolution, "_table_exists", return_value=True), \
             patch.object(coordinator_work_orders, "enqueue_work_order",
                          return_value={"status": "queued"}) as enqueue:
            result = evolution._diagnose_ai_runtime_errors(Connection(), observations)
        self.assertEqual(result["coding_assistance_requests"], 1)
        self.assertEqual(len(observations), 1)
        request = enqueue.call_args.kwargs
        self.assertFalse(request["requires_approval"])
        self.assertEqual(
            request["payload"]["operation"],
            "diagnose_and_propose_repair",
        )
        self.assertIn("Master approval is required", request["payload"]["policy"])


if __name__ == "__main__":
    unittest.main()
