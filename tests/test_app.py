import json
import app
import http.client
import threading
import unittest
from pathlib import Path
from http.server import ThreadingHTTPServer
from urllib.request import Request, urlopen
from urllib.error import HTTPError
from unittest.mock import patch

from app import Handler, rate_limited


class ConciergeHTTPTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
        cls.thread = threading.Thread(target=cls.server.serve_forever, daemon=True)
        cls.thread.start()
        cls.base_url = "http://127.0.0.1:%s" % cls.server.server_address[1]

    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown()
        cls.server.server_close()
        cls.thread.join(timeout=2)

    def get(self, path, headers=None):
        try:
            request = Request(self.base_url + path, headers=headers or {})
            with urlopen(request, timeout=3) as response:
                return response.status, response.headers, response.read()
        except HTTPError as response:
            return response.code, response.headers, response.read()

    def post(self, path, payload):
        body = json.dumps(payload).encode()
        connection = http.client.HTTPConnection("127.0.0.1", self.server.server_address[1], timeout=3)
        connection.request("POST", path, body=body, headers={
            "Content-Type": "application/json", "Content-Length": str(len(body)),
            "Host": "127.0.0.1:%s" % self.server.server_address[1],
        })
        response = connection.getresponse()
        result = response.status, response.headers, response.read()
        connection.close()
        return result

    def test_ai_registry_diagnostic_is_safe_and_actionable(self):
        self.assertEqual(
            app._safe_ai_registry_error_code(RuntimeError("DATABASE_URL is not configured")),
            "database_url_missing",
        )
        self.assertEqual(
            app._safe_ai_registry_error_code(RuntimeError("secret=do-not-log")),
            "registry_operation_failed",
        )

    def test_head_homepage_returns_success_without_a_response_body(self):
        connection = http.client.HTTPConnection("127.0.0.1", self.server.server_address[1], timeout=3)
        connection.request("HEAD", "/")
        response = connection.getresponse()
        body = response.read()
        self.assertEqual(response.status, 200)
        self.assertEqual(body, b"")
        self.assertGreater(int(response.getheader("Content-Length", "0")), 0)
        connection.close()

    def test_internal_testing_assessment_is_owner_authenticated(self):
        with patch.object(Handler, "authorized", return_value=False):
            status, _, body = self.get("/api/admin/internal-testing/assessment")
        self.assertEqual(status, 401)
        self.assertIn("Administrator authentication required", body.decode())

    def test_internal_testing_assessment_is_local_and_read_only(self):
        with (
            patch.object(Handler, "authorized", return_value=True),
            patch.object(app.database, "database_url", side_effect=AssertionError("database must not be touched")),
        ):
            status, headers, body = self.get("/api/admin/internal-testing/assessment")
        result = json.loads(body)
        self.assertEqual(status, 200)
        self.assertEqual(headers.get("Cache-Control"), "no-store")
        self.assertGreater(result["source_module_count"], 50)
        self.assertGreaterEqual(result["inventory"]["component_count"], 15)
        self.assertFalse(result["inventory"]["network_accessed"])
        self.assertFalse(result["inventory"]["database_accessed"])
        self.assertFalse(result["inventory"]["modules_imported"])
        self.assertFalse(result["inventory"]["source_executed"])
        self.assertFalse(result["safety_invariants"]["production_matrix_write_performed"])
        self.assertFalse(result["safety_invariants"]["automated_execution_authorized"])

    def test_offline_internal_test_runner_is_owner_authenticated_and_non_mutating(self):
        with patch.object(Handler, "authorized", return_value=False):
            status, _, _ = self.get("/api/admin/internal-testing/run-offline")
        self.assertEqual(status, 401)

        with (
            patch.object(Handler, "authorized", return_value=True),
            patch.object(app.database, "database_url", side_effect=AssertionError("database must not be touched")),
        ):
            status, _, body = self.get("/api/admin/internal-testing/run-offline")
        report = json.loads(body)
        self.assertEqual(status, 200)
        self.assertIn(report["status"], {"passed", "failed"})
        self.assertGreater(report["summary"]["source_modules_parsed"], 50)
        self.assertFalse(report["safety"]["network_accessed"])
        self.assertFalse(report["safety"]["database_accessed"])
        self.assertFalse(report["safety"]["project_code_executed"])
        self.assertFalse(report["safety"]["matrix_changed"])

    def test_clone_site_acceptance_requires_clone_identity_and_bearer_auth(self):
        path = "/api/clone-interface/internal-testing/run-site-acceptance"
        with (
            patch.object(app, "is_clone_deployment", return_value=True),
            patch.object(Handler, "secure_transport_request", return_value=True),
            patch.object(Handler, "clone_interface_token_authorized", return_value=False),
            patch("app.run_clone_site_acceptance") as run_acceptance,
        ):
            status, _, body = self.post(path, {})
        self.assertEqual(status, 401)
        self.assertIn("bearer token", json.loads(body)["error"])
        run_acceptance.assert_not_called()

        with (
            patch.object(app, "is_clone_deployment", return_value=False),
            patch("app.run_clone_site_acceptance") as run_acceptance,
        ):
            status, _, body = self.post(path, {})
        self.assertEqual(status, 404)
        run_acceptance.assert_not_called()

    def test_clone_site_acceptance_returns_report_only_after_authenticated_clone_run(self):
        path = "/api/clone-interface/internal-testing/run-site-acceptance"
        report = {
            "accepted": True,
            "state": "ready",
            "summary": {"checks_run": 12, "passed": 12, "failed": 0},
            "safety": {
                "network_accessed": False,
                "database_accessed": False,
                "repository_mutated": False,
                "project_code_executed": False,
                "sandbox_started": False,
                "deployment_performed": False,
                "master_fallback_used": False,
            },
        }
        with (
            patch.object(app, "is_clone_deployment", return_value=True),
            patch.object(Handler, "secure_transport_request", return_value=True),
            patch.object(Handler, "clone_interface_token_authorized", return_value=True),
            patch("app.rate_limited", return_value=False),
            patch("app._initialize_clone_agent_testers"),
            patch("app.run_clone_site_acceptance", return_value=report) as run_acceptance,
        ):
            status, headers, body = self.post(path, {})
        result = json.loads(body)
        self.assertEqual(status, 200)
        self.assertEqual(headers.get("Cache-Control"), "no-store")
        self.assertEqual(result["clone_id"], "greenco-concierge-evolution-test")
        self.assertFalse(result["master_included"])
        self.assertEqual(result["site_acceptance"], report)
        run_acceptance.assert_called_once()

    def test_clone_site_acceptance_failure_is_not_reported_as_success(self):
        path = "/api/clone-interface/internal-testing/run-site-acceptance"
        report = {"accepted": False, "state": "degraded", "summary": {"checks_run": 12, "passed": 11, "failed": 1}}
        with (
            patch.object(app, "is_clone_deployment", return_value=True),
            patch.object(Handler, "secure_transport_request", return_value=True),
            patch.object(Handler, "clone_interface_token_authorized", return_value=True),
            patch("app.rate_limited", return_value=False),
            patch("app._initialize_clone_agent_testers"),
            patch("app.run_clone_site_acceptance", return_value=report),
        ):
            status, _, body = self.post(path, {})
        self.assertEqual(status, 503)
        self.assertFalse(json.loads(body)["site_acceptance"]["accepted"])

    def test_clone_internal_test_status_requires_clone_token(self):
        with (
            patch.object(app, "is_clone_deployment", return_value=True),
            patch.object(Handler, "secure_transport_request", return_value=True),
            patch.object(Handler, "clone_interface_token_authorized", return_value=False),
        ):
            status, _, body = self.get("/api/clone-interface/internal-testing")
        self.assertEqual(status, 401)
        self.assertIn("bearer token", json.loads(body)["error"])

    def test_clone_surface_inventory_route_requires_bearer_auth(self):
        path = "/api/clone-interface/internal-testing/surface-inventory"
        with (
            patch.object(app, "is_clone_deployment", return_value=True),
            patch.object(Handler, "secure_transport_request", return_value=True),
            patch.object(Handler, "clone_interface_token_authorized", return_value=False),
            patch.object(app.internal_runtime_surface_inventory, "discover_runtime_surface_inventory") as discover,
        ):
            status, _, body = self.get(path)
        self.assertEqual(status, 401)
        discover.assert_not_called()

    def test_clone_surface_inventory_route_returns_static_route_table_worker_report(self):
        path = "/api/clone-interface/internal-testing/surface-inventory"
        report = {
            "inventory_status": "complete",
            "coverage_status": "test_mapping_gaps",
            "counts": {"routes": 10, "database_tables": 8, "worker_surfaces": 4},
            "safety": {"project_code_executed": False, "database_accessed": False},
        }
        with (
            patch.object(app, "is_clone_deployment", return_value=True),
            patch.object(Handler, "secure_transport_request", return_value=True),
            patch.object(Handler, "clone_interface_token_authorized", return_value=True),
            patch.object(app.internal_runtime_surface_inventory, "discover_runtime_surface_inventory", return_value=report) as discover,
        ):
            status, headers, body = self.get(path)
        result = json.loads(body)
        self.assertEqual(status, 200, body.decode("utf-8"))
        self.assertEqual(headers.get("Cache-Control"), "no-store")
        self.assertEqual(result["runtime_surface_inventory"], report)
        self.assertFalse(result["master_included"])
        discover.assert_called_once_with(app.ROOT)

    def test_clone_qualification_preflight_route_requires_bearer_auth(self):
        path = "/api/clone-interface/internal-testing/qualification"
        with (
            patch.object(app, "is_clone_deployment", return_value=True),
            patch.object(Handler, "secure_transport_request", return_value=True),
            patch.object(Handler, "clone_interface_token_authorized", return_value=False),
            patch.object(app.clone_qualification_campaign, "preflight") as preflight,
        ):
            status, _, body = self.get(path)
        self.assertEqual(status, 401)
        preflight.assert_not_called()

    def test_clone_qualification_preflight_route_reports_blocked_100_case_catalog(self):
        path = "/api/clone-interface/internal-testing/qualification"
        report = {
            "campaign": "clone_program_creation_and_evolution_qualification",
            "case_count": 100,
            "end_to_end_cases_executed": 0,
            "end_to_end_cases_passed": 0,
            "gate": "blocked",
            "execution_gate_ready": False,
            "execution_authorized": False,
            "block_reason": "Clone-owned runner not available",
        }
        with (
            patch.object(app, "is_clone_deployment", return_value=True),
            patch.object(Handler, "secure_transport_request", return_value=True),
            patch.object(Handler, "clone_interface_token_authorized", return_value=True),
            patch.object(app.clone_qualification_campaign, "preflight", return_value=report) as preflight,
        ):
            status, headers, body = self.get(path)
        result = json.loads(body)
        self.assertEqual(status, 200, body.decode("utf-8"))
        self.assertEqual(headers.get("Cache-Control"), "no-store")
        self.assertEqual(result["qualification_campaign"], report)
        self.assertFalse(result["qualification_campaign"]["execution_authorized"])
        preflight.assert_called_once_with(app.ROOT)

    def test_clone_site_acceptance_records_hash_bound_test_ledger_entry(self):
        report = {
            "accepted": True,
            "state": "ready",
            "summary": {"checks_run": 15, "passed": 15, "failed": 0},
            "results": [{"check_id": "clone_identity", "status": "passed"}],
            "safety": {"project_code_executed": False, "deployment_performed": False},
        }
        ledger = {"recorded": True, "durable": False, "persistence": "local_ephemeral_hash_chained"}
        with (
            patch.object(app, "is_clone_deployment", return_value=True),
            patch("app._initialize_clone_agent_testers", return_value={"status": "initialized"}),
            patch("app._register_clone_site_acceptance_checks"),
            patch.object(app.CLONE_SITE_ACCEPTANCE_TESTER, "run", return_value=report),
            patch.object(app.internal_test_result_ledger, "record_test_run", return_value=ledger) as record,
            patch.object(app.operational_log, "record_event"),
            patch.dict("os.environ", {"RENDER_SERVICE_ID": "srv-dc9j8jou01pc73a9sa10"}),
        ):
            result = app.run_clone_site_acceptance()
        self.assertEqual(result["test_ledger"], ledger)
        record.assert_called_once()
        self.assertEqual(record.call_args.args[0], "site_acceptance")
        self.assertEqual(record.call_args.kwargs["context"]["service_id"], "srv-dc9j8jou01pc73a9sa10")

    def test_site_acceptance_registers_qualification_campaign_gate(self):
        registered = []
        with (
            patch.object(app, "_CLONE_SITE_ACCEPTANCE_CHECKS_REGISTERED", False),
            patch.object(app.CLONE_SITE_ACCEPTANCE_TESTER, "register_check",
                         side_effect=lambda name, check: registered.append((name, check))),
        ):
            app._register_clone_site_acceptance_checks()
        names = {name for name, _ in registered}
        self.assertIn("qualification_campaign_gate", names)
        self.assertIn("runtime_surface_static_test_mapping", names)
        self.assertIn("component_catalog", names)

    def test_workforce_role_inventory_is_authenticated_and_read_only(self):
        with patch.object(Handler, "authorized", return_value=False):
            status, _, _ = self.get("/api/admin/coordination/workforce-roles")
        self.assertEqual(status, 401)

        with (
            patch.object(Handler, "authorized", return_value=True),
            patch.object(app.database, "database_url", return_value=""),
        ):
            status, _, body = self.get("/api/admin/coordination/workforce-roles")
        result = json.loads(body)
        self.assertEqual(status, 200)
        self.assertEqual(result["role_count"], 9)
        self.assertEqual(result["registry_status"], "not_configured")
        self.assertFalse(result["runtime_instances_verified"])

    def test_owner_console_exposes_read_only_dead_letter_review(self):
        html_path = Path(__file__).resolve().parents[1] / "owner-console.html"
        html = html_path.read_text(encoding="utf-8")
        self.assertIn('id="masterDeadLetters"', html)
        self.assertIn('id="refreshDeadLetters"', html)
        self.assertIn("Nothing is automatically retried or requeued", html)

    def test_admin_work_order_status_includes_worker_and_federation_capabilities(self):
        expected_queue = {"status_counts": {"queued": 0}, "oldest_pending_age_seconds": 0.0}
        worker_status = {
            "configured_adapter_domains": ["research"], "worker_runtime_verified": False,
            "in_process_poller_enabled_by_environment": False,
        }
        federation_status = {"deployed_background_worker": False, "live_peer_registration": False}
        runtime_status = {"state": "running", "worker_id": "test-worker", "heartbeat_age_seconds": 4.0}
        runtime_events = [{"event_type": "worker_started", "worker_id": "test-worker"}]
        with (
            patch.object(Handler, "authorized", return_value=True),
            patch.object(app.database, "database_url", return_value="postgresql://configured"),
            patch.object(app.coordinator_work_orders, "initialize"),
            patch.object(app.coordinator_work_orders.PostgresWorkOrderStore, "metrics", return_value=expected_queue),
            patch.object(app.coordinator_work_orders.PostgresWorkOrderStore, "runtime_status", return_value=runtime_status),
            patch.object(app.coordinator_work_orders.PostgresWorkOrderStore, "runtime_events", return_value=runtime_events),
            patch.object(app.coordinator_work_orders.PostgresWorkOrderStore, "recent_evolution_handoffs", return_value=[]),
            patch.object(app.coordinator_work_orders.PostgresWorkOrderStore, "recent_dead_letter_work_orders", return_value=[]),
            patch.object(app.coordinator_work_orders, "capability_report", return_value=worker_status),
            patch.object(app.central_federation_worker, "capability_report", return_value=federation_status),
        ):
            status, _, body = self.get("/api/admin/coordination/work-orders")
        result = json.loads(body)
        self.assertEqual(status, 200)
        self.assertEqual(result["queue"], expected_queue)
        self.assertEqual(result["worker_capabilities"], worker_status)
        self.assertEqual(result["coordinator_control"]["active"], app._COORDINATOR_WORKER_ENABLED.is_set())
        self.assertEqual(result["runtime_monitor"], runtime_status)
        self.assertEqual(result["recent_runtime_events"], runtime_events)
        self.assertEqual(result["dead_letter_work_orders"], [])
        self.assertEqual(result["federation_worker"], federation_status)

    def test_research_task_status_reports_actual_worker_state(self):
        original_state = app._COORDINATOR_WORKER_ENABLED.is_set()
        tasks = [{"task_id": "task-1", "status": "queued"}]
        try:
            app._COORDINATOR_WORKER_ENABLED.set()
            with (
                patch.object(Handler, "authorized", return_value=True),
                patch.object(app.database, "database_url", return_value="postgresql://configured"),
                patch("greenco_knowledge_matrix.list_research_tasks", return_value=tasks),
            ):
                status, _, body = self.get("/api/admin/knowledge/research-tasks")
            result = json.loads(body)
            self.assertEqual(status, 200)
            self.assertEqual(result["tasks"], tasks)
            self.assertEqual(result["worker_status"], "active")
            self.assertTrue(result["coordinator_control"]["active"])
        finally:
            if original_state:
                app._COORDINATOR_WORKER_ENABLED.set()
            else:
                app._COORDINATOR_WORKER_ENABLED.clear()

    def test_owner_can_activate_and_deactivate_coordinator_worker(self):
        original_state = app._COORDINATOR_WORKER_ENABLED.is_set()
        with (
            patch.object(Handler, "authorized", return_value=True),
            patch.object(Handler, "same_origin_request", return_value=True),
            patch.object(app.database, "database_url", return_value="postgresql://configured"),
        ):
            try:
                status, _, body = self.post("/api/admin/coordination/worker-control", {"active": True})
                self.assertEqual(status, 200)
                self.assertTrue(json.loads(body)["coordinator_control"]["active"])
                status, _, body = self.post("/api/admin/coordination/worker-control", {"active": False})
                self.assertEqual(status, 200)
                self.assertFalse(json.loads(body)["coordinator_control"]["active"])
            finally:
                if original_state:
                    app._COORDINATOR_WORKER_ENABLED.set()
                else:
                    app._COORDINATOR_WORKER_ENABLED.clear()

    def test_owner_can_approve_blocked_work_order(self):
        with (
            patch.object(Handler, "authorized", return_value=True),
            patch.object(Handler, "authenticated_email", return_value="owner@example.test"),
            patch.object(Handler, "same_origin_request", return_value=True),
            patch.object(app.database, "database_url", return_value="postgresql://configured"),
            patch.object(app.coordinator_work_orders.PostgresWorkOrderStore, "approve", return_value=True) as approve,
        ):
            status, _, body = self.post("/api/admin/coordination/work-orders/approve", {
                "work_order_id": "00000000-0000-4000-8000-000000000001"
            })
        self.assertEqual(status, 200)
        self.assertTrue(json.loads(body)["approved"])
        approve.assert_called_once_with(
            "00000000-0000-4000-8000-000000000001", approved_by="owner@example.test"
        )

    def test_owner_can_read_knowledge_matrix_status(self):
        expected = {"version": "greenco-knowledge-matrix/0.1.0", "database_schema": "initialized", "sources": 0, "system_id": "greenco-filing-system-clone", "system_name": "GreenCo Clone Filing and Knowledge System", "owner": "clone_concierge", "master_connected": False}
        with (
            patch.object(Handler, "authorized", return_value=True),
            patch.object(app.database, "database_url", return_value="postgresql://configured"),
            patch("greenco_knowledge_matrix.matrix_status", return_value=expected),
        ):
            status, _, body = self.get("/api/admin/knowledge/matrix")
        self.assertEqual(status, 200)
        self.assertEqual(json.loads(body), expected)

    def test_owner_can_initialize_knowledge_library_without_activating_coordinator(self):
        expected = {"run_id": "run-1", "documents_seen": 2, "documents_added": 2, "chunks_added": 4, "errors": []}
        original_state = app._COORDINATOR_WORKER_ENABLED.is_set()
        with (
            patch.object(Handler, "authorized", return_value=True),
            patch.object(Handler, "same_origin_request", return_value=True),
            patch.object(app.database, "database_url", return_value="postgresql://configured"),
            patch("greenco_knowledge_matrix.index_local_library", return_value=expected),
        ):
            status, _, body = self.post("/api/admin/knowledge/index-local-library", {})
        self.assertEqual(status, 200)
        self.assertEqual(json.loads(body)["indexing"], expected)
        self.assertEqual(app._COORDINATOR_WORKER_ENABLED.is_set(), original_state)

    def test_admin_can_queue_bounded_librarian_request(self):
        expected = {"work_order_id": "work-1", "status": "queued"}
        payload = {
            "objective": "Prepare networking administration knowledge",
            "subjects": ["DNS", "IP configuration"],
            "jurisdiction_code": "US",
            "priority": 70,
        }
        with (
            patch.object(Handler, "authorized", return_value=True),
            patch.object(Handler, "same_origin_request", return_value=True),
            patch.object(app.database, "database_url", return_value="postgresql://configured"),
            patch("app.rate_limited", return_value=False),
            patch("librarian_orchestrator.submit_request", return_value=expected) as submit,
        ):
            status, _, body = self.post("/api/admin/knowledge/librarian/request", payload)
        self.assertEqual(status, 202)
        self.assertEqual(json.loads(body)["request"], expected)
        submit.assert_called_once_with(
            objective=payload["objective"], subjects=payload["subjects"],
            requested_by="administrator", jurisdiction_code="US", priority=70,
            source="administrator", requires_approval=False,
        )

    def test_librarian_request_rejects_unknown_fields(self):
        payload = {"objective": "Research", "subjects": ["DNS"], "url": "https://example.org"}
        with (
            patch.object(Handler, "authorized", return_value=True),
            patch.object(Handler, "same_origin_request", return_value=True),
            patch.object(app.database, "database_url", return_value="postgresql://configured"),
        ):
            status, _, body = self.post("/api/admin/knowledge/librarian/request", payload)
        self.assertEqual(status, 400)
        self.assertIn("Unsupported", json.loads(body)["error"])

    def test_worker_notes_endpoint_is_owner_authenticated_and_matrix_backed(self):
        with patch.object(Handler, "authorized", return_value=False):
            status, _, _ = self.get("/api/admin/coordination/worker-notes")
        self.assertEqual(status, 401)
        expected = [{"note_id": "note-1", "event_type": "completed"}]
        with (
            patch.object(Handler, "authorized", return_value=True),
            patch.object(app.database, "database_url", return_value="postgresql://configured"),
            patch("greenco_worker_notes.list_notes", return_value=expected),
        ):
            status, _, body = self.get("/api/admin/coordination/worker-notes")
        self.assertEqual(status, 200)
        self.assertEqual(json.loads(body)["notes"], expected)
        self.assertEqual(json.loads(body)["matrix_reporting"], "knowledge_access_audit")

    def test_advancement_and_worker_note_reads_reject_cross_origin(self):
        for path in (
            "/api/admin/advancement/reviews",
            "/api/admin/coordination/worker-notes",
            "/api/admin/advancement/status?ai_id=investment-agent-1",
        ):
            with patch.object(Handler, "authorized", return_value=True):
                status, _, body = self.get(path, headers={"Origin": "https://attacker.example"})
            self.assertEqual(status, 403, path)
            self.assertIn("Cross-origin request rejected", json.loads(body)["error"])

    def test_advancement_reviews_endpoint_requires_owner_authentication(self):
        with patch.object(Handler, "authorized", return_value=False):
            status, _, body = self.get("/api/admin/advancement/reviews")
        self.assertEqual(status, 401)
        self.assertIn("Administrator authentication required", json.loads(body)["error"])

    def test_owner_can_propose_advancement_but_rank_remains_pending(self):
        payload = {
            "action": "propose", "ai_id": "investment-agent-1",
            "proposed_rank": "Analyst", "period_start": "2026-01-01",
            "period_end": "2026-04-01",
            "evidence": [{"criterion": "sustained_verified_performance", "evidence_ref": "test:1", "summary": "test"}],
        }
        expected = {"review_id": "review-1", "status": "pending", "current_rank": "Observer"}
        with (
            patch.object(Handler, "authorized", return_value=True),
            patch.object(Handler, "authenticated_email", return_value="owner@example.test"),
            patch.object(Handler, "same_origin_request", return_value=True),
            patch.object(app.database, "database_url", return_value="postgresql://configured"),
            patch("app.rate_limited", return_value=False),
            patch("advancement_reviews.propose_advancement", return_value=expected) as propose,
        ):
            status, _, body = self.post("/api/admin/advancement/reviews", payload)
        self.assertEqual(status, 201)
        self.assertEqual(json.loads(body)["review"], expected)
        propose.assert_called_once_with(
            ai_id="investment-agent-1", proposed_rank="Analyst",
            evidence=payload["evidence"], period_start="2026-01-01",
            period_end="2026-04-01", proposed_by="owner@example.test",
        )

    def test_owner_approval_records_decision_without_authority_change(self):
        payload = {"action": "approve", "review_id": "00000000-0000-4000-8000-000000000001", "note": "Evidence reviewed"}
        expected = {"review_id": payload["review_id"], "decision": "approved", "authority_changed": False}
        with (
            patch.object(Handler, "authorized", return_value=True),
            patch.object(Handler, "authenticated_email", return_value="owner@example.test"),
            patch.object(Handler, "same_origin_request", return_value=True),
            patch.object(app.database, "database_url", return_value="postgresql://configured"),
            patch("app.rate_limited", return_value=False),
            patch("advancement_reviews.decide_review", return_value=expected) as decide,
        ):
            status, _, body = self.post("/api/admin/advancement/reviews", payload)
        self.assertEqual(status, 200)
        self.assertEqual(json.loads(body)["decision"], expected)
        decide.assert_called_once_with(
            review_id=payload["review_id"], decision="approved",
            reviewed_by="owner@example.test", note="Evidence reviewed",
        )

    def test_health_is_degraded_when_database_is_up_but_master_registry_is_missing(self):
        with (
            patch.object(app, "report_deployment_health", return_value=False),
            patch.object(app.database, "database_url", return_value="postgresql://configured"),
            patch.object(app.database, "ping", return_value=True),
            patch("greenco_ai_registry.get_ai", return_value=None),
            patch.object(app.artifact_security, "scanner_status", return_value={"reachable": False}),
            patch.object(app.model_gateway, "provider_status", return_value={"configured": False, "source_generation_enabled": False}),
            patch.object(app.sandbox_runner, "status", return_value={"configured": False, "execution_enabled": False}),
        ):
            status, _, body = self.get("/health")
        result = json.loads(body)
        self.assertEqual(status, 503)
        self.assertFalse(result["ready"])
        self.assertTrue(result["database_connected"])
        self.assertFalse(result["ai_registry_ready"])
        self.assertFalse(result["ai_registry_write_ready"])

    def test_health_is_ready_when_database_and_master_registry_are_reachable(self):
        with (
            patch.object(app, "report_deployment_health", return_value=True),
            patch.object(app.database, "database_url", return_value="postgresql://configured"),
            patch.object(app.database, "ping", return_value=True),
            patch("greenco_ai_registry.get_ai", return_value={"ai_id": "greenco-master-concierge"}),
            patch.object(app.artifact_security, "scanner_status", return_value={"reachable": False}),
            patch.object(app.model_gateway, "provider_status", return_value={"configured": False, "source_generation_enabled": False}),
            patch.object(app.sandbox_runner, "status", return_value={"configured": False, "execution_enabled": False}),
        ):
            status, _, body = self.get("/health")
        result = json.loads(body)
        self.assertEqual(status, 200)
        self.assertTrue(result["ready"])
        self.assertTrue(result["database_connected"])
        self.assertTrue(result["ai_registry_ready"])
        self.assertTrue(result["ai_registry_write_ready"])

    def test_api_status_does_not_require_health_report_write_on_every_poll(self):
        with (
            patch.object(app.database, "database_url", return_value="postgresql://configured"),
            patch.object(app.database, "ping", return_value=True),
            patch("greenco_ai_registry.get_ai", return_value={"ai_id": "greenco-master-concierge"}),
            patch.object(app.artifact_security, "scanner_status", return_value={"reachable": False}),
            patch.object(app.model_gateway, "provider_status", return_value={"configured": False, "source_generation_enabled": False}),
            patch.object(app.sandbox_runner, "status", return_value={"configured": False, "execution_enabled": False}),
        ):
            status, _, body = self.get("/api/status")
        result = json.loads(body)
        self.assertEqual(status, 200)
        self.assertTrue(result["ready"])
        self.assertIsNone(result["ai_registry_write_ready"])

    def test_ai_status_log_requires_admin_authentication(self):
        with (
            patch.object(Handler, "same_origin_request", return_value=True),
            patch.object(Handler, "authorized", return_value=False),
        ):
            status, _, body = self.get("/api/admin/ai-status")
        self.assertEqual(status, 401)
        self.assertIn("Administrator authentication required", json.loads(body)["error"])

    def test_admin_can_read_ai_status_register_and_event_log(self):
        expected_ais = [{"ai_id": "greenco-master-concierge", "availability": "available"}]
        expected_events = [{"ai_id": "greenco-master-concierge", "event_type": "self_report"}]
        with (
            patch.object(Handler, "same_origin_request", return_value=True),
            patch.object(Handler, "authorized", return_value=True),
            patch("greenco_ai_registry.ensure_schema") as ensure_schema,
            patch("greenco_ai_registry.discover_ais", return_value=expected_ais),
            patch("greenco_ai_registry.list_events", return_value=expected_events),
        ):
            status, _, body = self.get("/api/admin/ai-status")
        result = json.loads(body)
        self.assertEqual(status, 200)
        self.assertEqual(result["ais"], expected_ais)
        self.assertEqual(result["events"], expected_events)
        self.assertIn("Self-reports are component claims", result["status_semantics"])
        self.assertIn("Fresh signals were emitted", result["discovery_semantics"])
        ensure_schema.assert_called_once()

    def test_concierge_handoff_requires_same_origin_and_member_session(self):
        with (
            patch.object(Handler, "same_origin_request", return_value=True),
            patch.object(Handler, "member_id", return_value=None),
            patch.object(app.member_accounts, "initialize"),
        ):
            status, _, body = self.post("/api/member/concierge/handoff", {
                "handoff_type": "program_plan",
                "description": "Create a simple project plan",
            })
        self.assertEqual(status, 401)
        self.assertIn("sign in", json.loads(body)["error"].lower())

    def test_concierge_handoff_routes_to_program_creation_for_signed_member(self):
        expected = {
            "handoff": "program_creation_ai",
            "result": {"status": "draft_for_review"},
            "source_written": False,
            "execution_enabled": False,
            "deployment_enabled": False,
        }
        with (
            patch.object(Handler, "same_origin_request", return_value=True),
            patch.object(Handler, "member_id", return_value="11111111-1111-4111-8111-111111111111"),
            patch.object(app.member_accounts, "initialize"),
            patch.object(app.concierge_ai_bridge, "dispatch_handoff", return_value=expected) as dispatch,
        ):
            status, _, body = self.post("/api/member/concierge/handoff", {
                "handoff_type": "program_plan",
                "description": "Create a simple project plan",
            })
        self.assertEqual(status, 200)
        self.assertEqual(json.loads(body), expected)
        dispatch.assert_called_once()

    def test_concierge_handoff_rejects_cross_origin_and_unknown_specialist(self):
        with patch.object(Handler, "same_origin_request", return_value=False):
            status, _, body = self.post("/api/member/concierge/handoff", {
                "handoff_type": "program_plan",
                "description": "Create a project plan",
            })
        self.assertEqual(status, 403)
        self.assertIn("Cross-origin", json.loads(body)["error"])
        with (
            patch.object(Handler, "same_origin_request", return_value=True),
            patch.object(Handler, "member_id", return_value="11111111-1111-4111-8111-111111111111"),
            patch.object(app.member_accounts, "initialize"),
            patch.object(app.concierge_ai_bridge, "dispatch_handoff", side_effect=app.concierge_ai_bridge.ConciergeHandoffError("Choose a valid handoff")),
        ):
            status, _, body = self.post("/api/member/concierge/handoff", {
                "handoff_type": "execute_arbitrary_code",
            })
        self.assertEqual(status, 400)
        self.assertIn("valid handoff", json.loads(body)["error"])





    def test_clone_agent_initialization_registers_profile_contract_for_all_thirteen(self):
        testers = {}
        accesses = {}
        with (
            patch.object(app, "is_clone_deployment", return_value=True),
            patch.object(app, "_CLONE_AGENT_TESTERS_INITIALIZED", False),
            patch.object(app, "CLONE_AGENT_TESTERS", testers),
            patch.object(app, "CLONE_AGENT_TEST_ACCESS", accesses),
            patch.object(app, "CLONE_AGENT_MODULES", {}),
            patch.object(app, "CLONE_CONCIERGE_TESTER", None),
            patch.object(app, "CLONE_CONCIERGE_TEST_ACCESS", None),
            patch.object(app, "internal_test_access", None, create=True),
            patch.object(app, "agent_tester", None, create=True),
            patch.object(app.greenco_system_maintenance, "register_testers", return_value=[]),
            patch.object(app.operational_log, "record_event"),
        ):
            result = app._initialize_clone_agent_testers()
        self.assertEqual(result["status"], "initialized")
        self.assertEqual(result["tester_count"], 13)
        self.assertEqual(len(testers), 13)
        self.assertEqual(len(accesses), 13)
        for tester in testers.values():
            self.assertIn("assigned_component_test_plan", tester._checks)
            self.assertIn("agent_profile_contract", tester._checks)


    def test_site_acceptance_runs_all_thirteen_agent_profile_testers(self):
        class FakeSiteTester:
            def __init__(self):
                self.checks = {}
            def register_check(self, name, callback):
                self.checks[name] = callback

        class FakeAgentTester:
            state = app.greenco_agent_tester.READY
            def __init__(self, ai_id):
                self.ai_id = ai_id
                self.calls = 0
            def run(self, *, synchronize):
                self.calls += 1
                return {
                    "ai_id": self.ai_id, "state": app.greenco_agent_tester.READY,
                    "accepted": True, "passed": 3, "failed": 0,
                    "results": [{"check": "agent_profile_contract", "status": "passed"}],
                }

        import greenco_agent_tester
        ids = sorted(greenco_agent_tester.SERVICE_TESTER_PROFILES)
        fake_tester = FakeSiteTester()
        agent_testers = {ai_id: FakeAgentTester(ai_id) for ai_id in ids}
        with (
            patch.object(app, "CLONE_SITE_ACCEPTANCE_TESTER", fake_tester),
            patch.object(app, "CLONE_AGENT_TESTERS", agent_testers),
            patch.object(app, "_CLONE_SITE_ACCEPTANCE_CHECKS_REGISTERED", False),
            patch.object(app.greenco_system_maintenance, "synchronize_registered_testers", return_value=[]),
        ):
            app._register_clone_site_acceptance_checks()
            result = fake_tester.checks["agent_readiness"]({})
        self.assertTrue(result["passed"])
        self.assertEqual(result["evidence"]["agents_run"], 13)
        self.assertEqual(result["evidence"]["agents_passed"], 13)
        self.assertTrue(all(item.calls == 1 for item in agent_testers.values()))

    def test_site_acceptance_fails_when_any_agent_profile_test_fails(self):
        class FakeSiteTester:
            def __init__(self):
                self.checks = {}
            def register_check(self, name, callback):
                self.checks[name] = callback

        class FakeAgentTester:
            state = app.greenco_agent_tester.READY
            def __init__(self, ai_id, failed=False):
                self.ai_id = ai_id
                self.failed = failed
            def run(self, *, synchronize):
                return {
                    "ai_id": self.ai_id,
                    "state": app.greenco_agent_tester.DEGRADED if self.failed else app.greenco_agent_tester.READY,
                    "accepted": True, "passed": 2 if self.failed else 3,
                    "failed": 1 if self.failed else 0,
                    "results": [{"check": "agent_profile_contract", "status": "failed" if self.failed else "passed"}],
                }

        import greenco_agent_tester
        ids = sorted(greenco_agent_tester.SERVICE_TESTER_PROFILES)
        fake_tester = FakeSiteTester()
        agent_testers = {ai_id: FakeAgentTester(ai_id, failed=(ai_id == ids[0])) for ai_id in ids}
        with (
            patch.object(app, "CLONE_SITE_ACCEPTANCE_TESTER", fake_tester),
            patch.object(app, "CLONE_AGENT_TESTERS", agent_testers),
            patch.object(app, "_CLONE_SITE_ACCEPTANCE_CHECKS_REGISTERED", False),
            patch.object(app.greenco_system_maintenance, "synchronize_registered_testers", return_value=[]),
        ):
            app._register_clone_site_acceptance_checks()
            result = fake_tester.checks["agent_readiness"]({})
        self.assertFalse(result["passed"])
        self.assertIn(ids[0], result["detail"])

    def test_site_acceptance_requires_agent_retrieval_and_text_proposal_methods(self):
        class FakeSiteTester:
            def __init__(self):
                self.checks = {}
            def register_check(self, name, callback):
                self.checks[name] = callback

        class FakeFacade:
            def knowledge_capabilities(self):
                return {"registered_clone_agent": True, "mode": "pending_review_proposal_only",
                        "publishing_allowed": False, "direct_ingestion_allowed": False,
                        "catalog_categories": {"proposal_allowed": True,
                            "activation_requires_owner_approved_work_order": True,
                            "retirement_requires_owner_approved_work_order": True,
                            "physical_delete_allowed": False}}
            def draw_knowledge(self, task, *, limit=5):
                return {"status": "ok", "results": []}
            def propose_knowledge(self, title, body, *, topic_keys, source_refs):
                return {"status": "proposal_only", "published": False}

        import greenco_agent_tester
        expected = sorted(greenco_agent_tester.SERVICE_TESTER_PROFILES)
        fake_tester = FakeSiteTester()
        facades = {ai_id: FakeFacade() for ai_id in expected}
        facades[expected[0]].propose_knowledge = None
        with (
            patch.object(app, "CLONE_SITE_ACCEPTANCE_TESTER", fake_tester),
            patch.object(app, "CLONE_AGENT_TEST_ACCESS", facades),
            patch.object(app, "_CLONE_SITE_ACCEPTANCE_CHECKS_REGISTERED", False),
        ):
            app._register_clone_site_acceptance_checks()
            result = fake_tester.checks["agent_knowledge_access"]({})
        self.assertFalse(result["passed"])
        self.assertIn(expected[0], result["detail"])

    def test_site_acceptance_requires_language_volumes_for_every_clone_agent(self):
        class FakeSiteTester:
            def __init__(self):
                self.checks = {}
            def register_check(self, name, callback):
                self.checks[name] = callback

        class FakeFacade:
            def read_program_source(self, relative_path):
                return {"content": "GreenCo test knowledge", "sha256": app.hashlib.sha256(relative_path.encode()).hexdigest()}

            def program_workbench_capabilities(self):
                return {"capabilities": [], "unavailable_capabilities": ["repository_write"]}

            def knowledge_capabilities(self):
                return {"registered_clone_agent": True, "mode": "pending_review_proposal_only",
                        "publishing_allowed": False, "direct_ingestion_allowed": False,
                        "catalog_categories": {"proposal_allowed": True,
                            "activation_requires_owner_approved_work_order": True,
                            "retirement_requires_owner_approved_work_order": True,
                            "physical_delete_allowed": False}}

        import greenco_agent_tester
        expected = set(greenco_agent_tester.SERVICE_TESTER_PROFILES)
        fake_tester = FakeSiteTester()
        facades = {ai_id: FakeFacade() for ai_id in expected}
        with (
            patch.object(app, "CLONE_SITE_ACCEPTANCE_TESTER", fake_tester),
            patch.object(app, "CLONE_AGENT_TEST_ACCESS", facades),
            patch.object(app, "_CLONE_SITE_ACCEPTANCE_CHECKS_REGISTERED", False),
        ):
            app._register_clone_site_acceptance_checks()
            result = fake_tester.checks["developer_knowledge"]({})
        self.assertTrue(result["passed"])
        self.assertEqual(result["evidence"]["agents_expected"], len(expected))
        self.assertEqual(result["evidence"]["agents_checked"], len(expected))
        self.assertEqual(result["evidence"]["volumes_per_agent"], 4)

    def test_site_acceptance_fails_when_one_agent_cannot_read_english_volume(self):
        class FakeSiteTester:
            def __init__(self):
                self.checks = {}
            def register_check(self, name, callback):
                self.checks[name] = callback

        class FakeFacade:
            def __init__(self, fail=False):
                self.fail = fail
            def read_program_source(self, relative_path):
                if self.fail and relative_path.endswith("english-language-foundation.md"):
                    raise RuntimeError("missing")
                return {"content": "GreenCo test knowledge", "sha256": "a" * 64}

        import greenco_agent_tester
        expected = sorted(greenco_agent_tester.SERVICE_TESTER_PROFILES)
        fake_tester = FakeSiteTester()
        facades = {ai_id: FakeFacade(fail=(ai_id == expected[0])) for ai_id in expected}
        with (
            patch.object(app, "CLONE_SITE_ACCEPTANCE_TESTER", fake_tester),
            patch.object(app, "CLONE_AGENT_TEST_ACCESS", facades),
            patch.object(app, "_CLONE_SITE_ACCEPTANCE_CHECKS_REGISTERED", False),
        ):
            app._register_clone_site_acceptance_checks()
            result = fake_tester.checks["developer_knowledge"]({})
        self.assertFalse(result["passed"])
        self.assertIn(expected[0] + ":english", result["detail"])

    def test_program_generation_rejects_master_before_database_or_model_access(self):
        with (
            patch.object(app, "is_clone_deployment", return_value=False),
            patch.object(Handler, "authorized", return_value=True),
            patch.object(app.database, "initialize", side_effect=AssertionError("Master DB must not be touched")),
            patch.object(app.model_gateway, "generate_source") as generate,
        ):
            status, _, body = self.post("/api/programs/generate", {
                "title": "Demo", "description": "Create a demo", "language": "python",
                "data_sensitivity": "public", "provider_processing_approved": True,
                "model_usage_cost_approved": True,
            })
        self.assertEqual(status, 404)
        self.assertIn("Clone-only", json.loads(body)["error"])
        generate.assert_not_called()

    def test_program_generation_checks_storage_before_external_model_call(self):
        payload = {
            "title": "Inventory Tool", "description": "Create a public inventory application",
            "language": "python", "data_sensitivity": "public",
            "provider_processing_approved": True,
            "model_usage_cost_approved": True,
        }
        with (
            patch.object(app, "is_clone_deployment", return_value=True),
            patch.object(Handler, "authorized", return_value=True),
            patch.object(app.database, "initialize", side_effect=RuntimeError("database unavailable")),
            patch.object(app.model_gateway, "generate_source") as generate,
            patch("app.rate_limited", return_value=False),
        ):
            status, _, body = self.post("/api/programs/generate", payload)
        self.assertEqual(status, 503)
        generate.assert_not_called()
        self.assertIn("temporarily unavailable", json.loads(body)["error"])

    def test_program_generation_requires_owner_authentication(self):
        with (
            patch.object(app, "is_clone_deployment", return_value=True),
            patch.object(Handler, "authorized", return_value=False),
        ):
            status, _, body = self.post("/api/programs/generate", {
                "title": "Demo", "description": "Create a demo", "language": "python",
                "data_sensitivity": "public", "provider_processing_approved": True,
            })
        self.assertEqual(status, 401)
        self.assertIn("Administrator authentication required", json.loads(body)["error"])

    def test_program_generation_persists_owner_scoped_downloadable_artifact(self):
        generated = {
            "title": "Inventory Tool", "language": "python", "source": "print('inventory')\\n",
            "model": "test-model", "provider": "openai",
        }
        stored = {
            "artifact_id": "11111111-1111-4111-8111-111111111111",
            "title": "Inventory Tool", "language": "python", "filename": "Inventory-Tool.py",
            "source_sha256": "a" * 64, "created_at": "2026-12-04T00:00:00Z",
            "expires_at": "2027-01-03T00:00:00Z",
        }
        payload = {
            "title": "Inventory Tool", "description": "Create an inventory application",
            "language": "python", "data_sensitivity": "public",
            "provider_processing_approved": True,
        }
        with (
            patch.object(app, "is_clone_deployment", return_value=True),
            patch.object(Handler, "authorized", return_value=True),
            patch.object(Handler, "authenticated_email", return_value="owner@example.com"),
            patch.object(app.model_gateway, "generate_source", return_value=generated),
            patch.object(app.database, "initialize"),
            patch.object(app.uuid, "uuid4", return_value=__import__("uuid").UUID(stored["artifact_id"])),
            patch.object(app.database, "create_program_artifact", return_value=stored) as save,
            patch("app.rate_limited", return_value=False),
        ):
            status, _, body = self.post("/api/programs/generate", payload)
        result = json.loads(body)
        self.assertEqual(status, 201)
        self.assertEqual(result["status"], "artifact_created")
        self.assertEqual(result["artifact"]["download_url"], "/api/programs/artifacts/" + stored["artifact_id"])
        self.assertTrue(result["review_required"])
        self.assertEqual(result["execution"], "not_run")
        self.assertEqual(result["adjacent_build_rule"]["rule_id"], "greenco-adjacent-build-v1")
        self.assertEqual(result["commercial_terms"]["customer_upfront_creation_fee_minor"], 0)
        self.assertEqual(result["commercial_terms"]["participation_rate_bps"], 500)
        self.assertFalse(result["commercial_terms"]["collection_enabled"])
        save.assert_called_once()
        self.assertEqual(save.call_args.args[0]["owner_email"], "owner@example.com")


    def test_program_sandbox_worker_records_hash_pinned_execution_evidence(self):
        run_id = "22222222-2222-4222-8222-222222222222"
        artifact_id = "11111111-1111-4111-8111-111111111111"
        source = "print('hello')\n"
        sandbox_result = {
            "status": "passed", "sandbox_id": "sbx-test",
            "exit_code": 0, "output": "hello",
        }
        with (
            patch.object(app.sandbox_runner, "execute_python", return_value=sandbox_result),
            patch.object(app.database, "get_program_sandbox_run", return_value={"status": "running"}),
            patch.object(app.database, "update_program_sandbox_run") as update_run,
            patch.object(app.internal_test_result_ledger, "record_test_run", return_value={
                "recorded": True, "durable": False,
            }) as record,
        ):
            app.run_program_sandbox_job(run_id, "owner@example.com", artifact_id, source)
        self.assertTrue(update_run.called)
        record.assert_called_once()
        args, kwargs = record.call_args
        self.assertEqual(args[0], "program_sandbox_execution")
        self.assertEqual(args[1]["status"], "passed")
        self.assertTrue(args[1]["safety"]["project_code_executed"])
        self.assertFalse(args[1]["safety"]["deployment_performed"])
        self.assertEqual(kwargs["context"]["approval_ref"], run_id)
        self.assertEqual(kwargs["context"]["sandbox_id"], "sbx-test")
        self.assertEqual(
            kwargs["context"]["artifact_sha256"],
            app.hashlib.sha256(source.encode("utf-8")).hexdigest(),
        )

    def test_program_sandbox_execution_requires_explicit_user_approval(self):
        with (
            patch.object(app, "is_clone_deployment", return_value=True),
            patch.object(Handler, "authorized", return_value=True),
            patch("app.rate_limited", return_value=False),
        ):
            status, _, body = self.post("/api/programs/artifacts/test", {
                "artifact_id": "11111111-1111-4111-8111-111111111111",
                "user_approved": False,
            })
        self.assertEqual(status, 403)
        self.assertIn("Explicit user approval", json.loads(body)["error"])


    def test_program_sandbox_execution_rejects_master_before_database_access(self):
        with (
            patch.object(app, "is_clone_deployment", return_value=False),
            patch.object(Handler, "authorized", return_value=True),
            patch.object(app.database, "initialize", side_effect=AssertionError("Master DB must not be touched")),
        ):
            status, _, body = self.post("/api/programs/artifacts/test", {
                "artifact_id": "11111111-1111-4111-8111-111111111111",
                "user_approved": True,
            })
        self.assertEqual(status, 404)
        self.assertIn("Clone-only", json.loads(body)["error"])

    def test_sandbox_run_is_queued_for_async_execution_and_status_polling(self):
        artifact_id = "11111111-1111-4111-8111-111111111111"
        run_id = "22222222-2222-4222-8222-222222222222"
        item = {
            "artifact_id": artifact_id, "owner_email": "owner@example.com",
            "language": "python", "source_text": "print('hello')\\n",
        }
        with (
            patch.object(app, "is_clone_deployment", return_value=True),
            patch.object(Handler, "authorized", return_value=True),
            patch.object(Handler, "authenticated_email", return_value="owner@example.com"),
            patch.object(app.uuid, "uuid4", return_value=__import__("uuid").UUID(run_id)),
            patch.object(app.database, "initialize"),
            patch.object(app.database, "get_program_artifact", return_value=item),
            patch.object(app.database, "create_program_sandbox_run") as create_run,
            patch.object(app, "start_program_sandbox_job") as start_job,
            patch("app.rate_limited", return_value=False),
        ):
            status, _, body = self.post("/api/programs/artifacts/test", {
                "artifact_id": artifact_id, "user_approved": True,
            })
        result = json.loads(body)
        self.assertEqual(status, 202)
        self.assertEqual(result["run_id"], run_id)
        self.assertEqual(result["status"], "requested")
        self.assertEqual(result["status_url"], "/api/programs/sandbox-runs/" + run_id)
        self.assertEqual(result["cancel_url"], "/api/programs/sandbox-runs/" + run_id + "/cancel")
        create_run.assert_called_once_with(run_id, "owner@example.com", artifact_id)
        start_job.assert_called_once_with(run_id, "owner@example.com", artifact_id, item["source_text"])

    def test_sandbox_run_cancellation_is_owner_scoped_and_persisted(self):
        run_id = "22222222-2222-4222-8222-222222222222"
        requested = {"run_id": run_id, "owner_email": "owner@example.com", "status": "cancellation_requested"}
        with (
            patch.object(app, "is_clone_deployment", return_value=True),
            patch.object(Handler, "authorized", return_value=True),
            patch.object(Handler, "authenticated_email", return_value="owner@example.com"),
            patch.object(app.database, "initialize"),
            patch.object(app.database, "request_program_sandbox_cancel", return_value=requested) as cancel_run,
        ):
            status, _, body = self.post("/api/programs/sandbox-runs/" + run_id + "/cancel", {})
        self.assertEqual(status, 202)
        self.assertTrue(json.loads(body)["cancellation_requested"])
        cancel_run.assert_called_once_with(run_id, "owner@example.com")

    def test_sandbox_run_status_is_owner_scoped(self):
        run_id = "22222222-2222-4222-8222-222222222222"
        run = {"run_id": run_id, "status": "passed", "sandbox_id": "sbx-test"}
        with (
            patch.object(app, "is_clone_deployment", return_value=True),
            patch.object(Handler, "authorized", return_value=True),
            patch.object(Handler, "authenticated_email", return_value="owner@example.com"),
            patch.object(app.database, "initialize"),
            patch.object(app.database, "get_program_sandbox_run", return_value=run) as get_run,
        ):
            status, _, body = self.get("/api/programs/sandbox-runs/" + run_id)
        self.assertEqual(status, 200)
        self.assertEqual(json.loads(body)["run"]["sandbox_id"], "sbx-test")
        get_run.assert_called_once_with(run_id, "owner@example.com")

    def test_program_artifact_download_requires_owner_and_sets_integrity_headers(self):
        item = {
            "artifact_id": "11111111-1111-4111-8111-111111111111",
            "owner_email": "owner@example.com", "title": "Inventory Tool",
            "language": "python", "filename": "Inventory-Tool.py",
            "source_text": "print('inventory')\\n", "source_sha256": app.hashlib.sha256("print('inventory')\\n".encode()).hexdigest(),
        }
        with (
            patch.object(app, "is_clone_deployment", return_value=True),
            patch.object(Handler, "authorized", return_value=True),
            patch.object(Handler, "authenticated_email", return_value="owner@example.com"),
            patch.object(app.database, "initialize"),
            patch.object(app.database, "get_program_artifact", return_value=item),
        ):
            status, headers, body = self.get("/api/programs/artifacts/" + item["artifact_id"])
        self.assertEqual(status, 200)
        self.assertEqual(body.decode(), item["source_text"])
        self.assertIn("attachment", headers.get("Content-Disposition", ""))
        self.assertEqual(headers.get("X-Artifact-SHA256"), item["source_sha256"])
        self.assertEqual(headers.get("Cache-Control"), "no-store")

    def test_program_artifact_download_rejects_integrity_mismatch(self):
        original = "print('inventory')\\n"
        item = {
            "artifact_id": "11111111-1111-4111-8111-111111111111",
            "owner_email": "owner@example.com", "title": "Inventory Tool",
            "language": "python", "filename": "Inventory-Tool.py",
            "source_text": "tampered source\\n",
            "source_sha256": app.hashlib.sha256(original.encode()).hexdigest(),
        }
        with (
            patch.object(app, "is_clone_deployment", return_value=True),
            patch.object(Handler, "authorized", return_value=True),
            patch.object(Handler, "authenticated_email", return_value="owner@example.com"),
            patch.object(app.database, "initialize"),
            patch.object(app.database, "get_program_artifact", return_value=item),
        ):
            status, headers, body = self.get("/api/programs/artifacts/" + item["artifact_id"])
        self.assertEqual(status, 500)
        self.assertNotIn("attachment", headers.get("Content-Disposition", ""))
        self.assertIn("integrity check failed", json.loads(body)["error"])

    def test_adaptive_extension_manager_page_is_served_and_uses_local_capability_profile(self):
        status, headers, body = self.get("/extensions")
        page = body.decode("utf-8")
        self.assertEqual(status, 200)
        self.assertIn("text/html", headers.get("Content-Type", ""))
        self.assertIn("navigator.deviceMemory", page)
        self.assertIn("navigator.hardwareConcurrency", page)
        self.assertIn("greenco.local.extensions.v1", page)
        self.assertIn("greenco.local.notes.v1", page)
        self.assertIn("SHA-256", page)
        self.assertIn("Batch Image Preview", page)
        self.assertIn("does not transmit this profile", page)
        self.assertIn('href="/extensions"', (app.ROOT / "index.html").read_text(encoding="utf-8"))

    def test_business_operations_page_exposes_private_project_workspace(self):
        status, _, body = self.get("/business-operations")
        page = body.decode("utf-8")
        self.assertEqual(status, 200)
        self.assertIn('id="business-project-form"', page)
        self.assertIn("/api/business/projects", page)
        self.assertIn("Sign in", page)
        self.assertIn('id="bo-source-mode"', page)
        self.assertIn('value="image_reference"', page)
        self.assertIn('value="cad_design_adaptation"', page)
        self.assertIn('id="bo-outputs"', page)
        self.assertIn("image analysis not yet active", page)

    def test_business_project_submission_requires_member_session(self):
        payload = json.dumps({"business_name": "Example", "description": "Build inventory software"}).encode()
        with patch.object(app.member_accounts, "initialize"), patch.object(Handler, "member_id", return_value=None), patch("app.rate_limited", return_value=False):
            connection = http.client.HTTPConnection("127.0.0.1", self.server.server_address[1], timeout=3)
            connection.request("POST", "/api/business/projects", body=payload, headers={
                "Content-Type": "application/json", "Content-Length": str(len(payload)),
            })
            response = connection.getresponse()
            data = json.loads(response.read())
            self.assertEqual(response.status, 401)
            self.assertIn("Sign in", data["error"])
            connection.close()

    def test_business_project_submission_persists_for_authenticated_member(self):
        member_id = "11111111-1111-4111-8111-111111111111"
        project = {"project_id": "22222222-2222-4222-8222-222222222222", "workspace_id": "33333333-3333-4333-8333-333333333333", "status": "submitted", "title": "Inventory"}
        payload_data = {
            "business_name": "Example Manufacturing",
            "title": "Inventory",
            "description": "Track stock and reorder points",
            "objectives": "Reduce stockouts",
            "requested_capabilities": ["Inventory", "Reporting"],
        }
        payload = json.dumps(payload_data).encode()
        with patch.object(app.member_accounts, "initialize"), patch.object(app.business_operations, "initialize"), patch.object(Handler, "member_id", return_value=member_id), patch.object(app.business_operations, "create_project", return_value=project) as create, patch.object(app.member_commercial, "ensure_member"), patch.object(app.member_commercial, "has_permission", return_value=True), patch.object(app.member_commercial, "associate_creation"), patch("app.rate_limited", return_value=False):
            connection = http.client.HTTPConnection("127.0.0.1", self.server.server_address[1], timeout=3)
            connection.request("POST", "/api/business/projects", body=payload, headers={
                "Content-Type": "application/json", "Content-Length": str(len(payload)),
                "Origin": self.base_url,
            })
            response = connection.getresponse()
            data = json.loads(response.read())
            self.assertEqual(response.status, 201)
            self.assertTrue(data["created"])
            self.assertEqual(data["project"]["status"], "submitted")
            create.assert_called_once_with(member_id, payload_data)
            connection.close()

    def test_business_project_list_is_member_scoped(self):
        member_id = "11111111-1111-4111-8111-111111111111"
        projects = [{"project_id": "22222222-2222-4222-8222-222222222222", "title": "Private"}]
        with patch.object(app.member_accounts, "initialize"), patch.object(app.business_operations, "initialize"), patch.object(Handler, "member_id", return_value=member_id), patch.object(app.business_operations, "list_projects", return_value=projects) as listing, patch.object(app.member_commercial, "ensure_member"), patch.object(app.member_commercial, "has_permission", return_value=True), patch("app.rate_limited", return_value=False):
            connection = http.client.HTTPConnection("127.0.0.1", self.server.server_address[1], timeout=3)
            connection.request("GET", "/api/business/projects")
            response = connection.getresponse()
            data = json.loads(response.read())
            self.assertEqual(response.status, 200)
            self.assertEqual(data["projects"], projects)
            listing.assert_called_once_with(member_id)
            connection.close()

    def test_business_project_detail_only_returns_owner_scoped_records(self):
        member_id = "11111111-1111-4111-8111-111111111111"
        project_id = "22222222-2222-4222-8222-222222222222"
        project = {"project_id": project_id, "title": "Private", "status": "submitted"}
        with patch.object(app.member_accounts, "initialize"), patch.object(app.business_operations, "initialize"), patch.object(Handler, "member_id", return_value=member_id), patch.object(app.business_operations, "get_project", return_value=project) as get_project, patch.object(app.member_commercial, "ensure_member"), patch.object(app.member_commercial, "has_permission", return_value=True), patch("app.rate_limited", return_value=False):
            connection = http.client.HTTPConnection("127.0.0.1", self.server.server_address[1], timeout=3)
            connection.request("GET", "/api/business/projects/" + project_id)
            response = connection.getresponse()
            data = json.loads(response.read())
            self.assertEqual(response.status, 200)
            self.assertEqual(data["project"], project)
            get_project.assert_called_once_with(member_id, project_id)
            connection.close()

    def test_business_project_api_rejects_cross_origin_submission(self):
        payload = json.dumps({"business_name": "Example", "description": "Test"}).encode()
        with patch("app.rate_limited", return_value=False):
            connection = http.client.HTTPConnection("127.0.0.1", self.server.server_address[1], timeout=3)
            connection.request("POST", "/api/business/projects", body=payload, headers={
                "Content-Type": "application/json", "Content-Length": str(len(payload)),
                "Origin": "https://attacker.example",
            })
            response = connection.getresponse()
            data = json.loads(response.read())
            self.assertEqual(response.status, 403)
            self.assertIn("Cross-origin", data["error"])
            connection.close()

    def test_federation_peer_registry_requires_owner_authentication(self):
        with patch.object(Handler, "authorized", return_value=False):
            connection = http.client.HTTPConnection("127.0.0.1", self.server.server_address[1], timeout=3)
            connection.request("GET", "/api/admin/federation/peers")
            response = connection.getresponse()
            data = json.loads(response.read())
            self.assertEqual(response.status, 401)
            self.assertIn("Administrator", data["error"])
            connection.close()

    def test_federation_peer_registration_is_owner_only_and_uses_secret_reference(self):
        peer = {
            "company_id": "11111111-1111-4111-8111-111111111111",
            "base_url": "https://peer.example",
            "allowed_hosts": ["peer.example"],
            "concierge_id": "bizconcierge-11111111-1111-4111-8111-111111111111",
        }
        payload = json.dumps({
            "company_id": peer["company_id"],
            "base_url": peer["base_url"],
            "allowed_hosts": peer["allowed_hosts"],
        }).encode()
        with patch.object(Handler, "authorized", return_value=True), patch.object(Handler, "authenticated_email", return_value="owner@greenco.example"), patch.object(app.central_federation_worker, "register_peer", return_value=peer) as register:
            connection = http.client.HTTPConnection("127.0.0.1", self.server.server_address[1], timeout=3)
            connection.request("POST", "/api/admin/federation/peers", body=payload, headers={
                "Content-Type": "application/json", "Content-Length": str(len(payload)),
            })
            response = connection.getresponse()
            data = json.loads(response.read())
            self.assertEqual(response.status, 201)
            self.assertEqual(data["peer"], peer)
            register.assert_called_once_with(
                peer["company_id"], peer["base_url"], peer["allowed_hosts"], "owner@greenco.example"
            )
            connection.close()

    def test_federation_peer_revocation_is_owner_only(self):
        company_id = "11111111-1111-4111-8111-111111111111"
        with patch.object(Handler, "authorized", return_value=True), patch.object(Handler, "authenticated_email", return_value="owner@greenco.example"), patch.object(app.central_federation_worker, "revoke_peer", return_value=True) as revoke:
            connection = http.client.HTTPConnection("127.0.0.1", self.server.server_address[1], timeout=3)
            connection.request("DELETE", "/api/admin/federation/peers/" + company_id, headers={
                "Origin": self.base_url,
            })
            response = connection.getresponse()
            data = json.loads(response.read())
            self.assertEqual(response.status, 200)
            self.assertTrue(data["revoked"])
            revoke.assert_called_once_with(company_id, "owner@greenco.example")
            connection.close()

    def test_federation_peer_mutations_reject_wrong_http_methods(self):
        company_id = "11111111-1111-4111-8111-111111111111"
        with patch.object(app.central_federation_worker, "register_peer") as register, patch.object(
            app.central_federation_worker, "enqueue_delivery"
        ) as enqueue:
            for method, path in (
                ("PUT", "/api/admin/federation/peers"),
                ("DELETE", "/api/admin/federation/peers/" + company_id + "/messages"),
            ):
                connection = http.client.HTTPConnection("127.0.0.1", self.server.server_address[1], timeout=3)
                connection.request(method, path, body=b"{}", headers={
                    "Content-Type": "application/json", "Content-Length": "2",
                })
                response = connection.getresponse()
                response.read()
                self.assertEqual(response.status, 405)
                connection.close()
            register.assert_not_called()
            enqueue.assert_not_called()

    def test_federation_peer_list_returns_only_to_owner(self):
        peers = [{"company_id": "11111111-1111-4111-8111-111111111111", "status": "active"}]
        with patch.object(Handler, "authorized", return_value=True), patch.object(app.central_federation_worker, "list_registered_peers", return_value=peers):
            connection = http.client.HTTPConnection("127.0.0.1", self.server.server_address[1], timeout=3)
            connection.request("GET", "/api/admin/federation/peers")
            response = connection.getresponse()
            data = json.loads(response.read())
            self.assertEqual(response.status, 200)
            self.assertEqual(data["peers"], peers)
            connection.close()

    def test_federation_message_enqueue_requires_active_owner_approved_peer(self):
        company_id = "11111111-1111-4111-8111-111111111111"
        message = {
            "message_id": "22222222-2222-4222-8222-222222222222",
            "message_type": "capability_query",
            "reference_id": "project-1",
            "summary": "Request a capability summary",
            "requested_action": "Return approved capability information",
        }
        payload = json.dumps(message).encode()
        with patch.object(Handler, "authorized", return_value=True), patch.object(app.central_federation_worker, "initialize"), patch.object(app.central_federation_worker.DatabasePeerConfigProvider, "list_peers", return_value={company_id: {}}), patch.object(app.central_federation_worker, "enqueue_delivery", return_value={"message_id": message["message_id"], "status": "queued"}) as enqueue:
            connection = http.client.HTTPConnection("127.0.0.1", self.server.server_address[1], timeout=3)
            connection.request("POST", "/api/admin/federation/peers/" + company_id + "/messages", body=payload, headers={
                "Content-Type": "application/json", "Content-Length": str(len(payload)),
            })
            response = connection.getresponse()
            data = json.loads(response.read())
            self.assertEqual(response.status, 202)
            self.assertTrue(data["queued"])
            enqueue.assert_called_once_with(company_id, message)
            connection.close()

    def test_federation_queue_status_is_owner_only_and_metadata_only(self):
        rows = [{"queue_id": 1, "message_id": "22222222-2222-4222-8222-222222222222", "status": "queued", "attempts": 0}]
        with patch.object(Handler, "authorized", return_value=True), patch.object(app.central_federation_worker, "list_deliveries", return_value=rows) as listing:
            connection = http.client.HTTPConnection("127.0.0.1", self.server.server_address[1], timeout=3)
            connection.request("GET", "/api/admin/federation/queue?status=queued&limit=25")
            response = connection.getresponse()
            data = json.loads(response.read())
            self.assertEqual(response.status, 200)
            self.assertEqual(data["deliveries"], rows)
            listing.assert_called_once_with("queued", 25)
            connection.close()

    def test_federation_dead_letter_retry_requires_owner_and_active_peer(self):
        company_id = "11111111-1111-4111-8111-111111111111"
        message_id = "22222222-2222-4222-8222-222222222222"
        delivery = {"message_id": message_id, "status": "queued"}
        with patch.object(Handler, "authorized", return_value=True), patch.object(app.central_federation_worker, "retry_dead_letter", return_value=delivery) as retry:
            connection = http.client.HTTPConnection("127.0.0.1", self.server.server_address[1], timeout=3)
            connection.request("POST", "/api/admin/federation/peers/" + company_id + "/messages/" + message_id + "/retry")
            response = connection.getresponse()
            data = json.loads(response.read())
            self.assertEqual(response.status, 200)
            self.assertEqual(data["delivery"], delivery)
            retry.assert_called_once_with(company_id, message_id)
            connection.close()

    def test_creator_studio_page_is_served_with_capability_disclosures(self):
        status, _, body = self.get("/creator-studio")
        page = body.decode("utf-8")
        self.assertEqual(status, 200)
        self.assertIn("Create from scratch", page)
        self.assertIn("Picture or drawing to model", page)
        self.assertIn("AutoCAD", page)
        self.assertIn("Plant safety boundary", page)
        self.assertIn("file itself is not uploaded or analyzed", page)

    def test_creator_capability_endpoint_reports_beta_boundaries(self):
        status, _, body = self.get("/api/creator/capabilities")
        data = json.loads(body)
        self.assertEqual(status, 200)
        self.assertEqual(data["agent"], "greenco-creator-agent")
        self.assertFalse(data["connected_runtime"]["vision_model"])
        self.assertFalse(data["connected_runtime"]["live_plant_control"])
        adapter_ids = {item["adapter_id"] for item in data["integration_adapters"]}
        self.assertIn("autocad", adapter_ids)
        self.assertIn("opc_ua", adapter_ids)
        self.assertFalse(data["integration_status"]["live_plant_writes_enabled"])

    def test_creator_plan_api_returns_from_scratch_plan(self):
        payload = json.dumps({
            "mode": "from_scratch",
            "title": "Factory scheduling",
            "description": "Create a factory workflow scheduling system.",
        }).encode()
        member_id = "11111111-1111-4111-8111-111111111111"
        with patch.object(Handler, "member_id", return_value=member_id), patch.object(app.member_commercial, "ensure_member"), patch.object(app.member_commercial, "has_permission", return_value=True), patch.object(app.member_commercial, "associate_creation"), patch.object(app.member_identity, "record_event"), patch("app.rate_limited", return_value=False):
            connection = http.client.HTTPConnection("127.0.0.1", self.server.server_address[1], timeout=3)
            connection.request("POST", "/api/creator/plan", body=payload, headers={
                "Content-Type": "application/json", "Content-Length": str(len(payload)),
            })
            response = connection.getresponse()
            data = json.loads(response.read())
            self.assertEqual(response.status, 200)
            self.assertEqual(data["plan"]["mode"], "from_scratch")
            self.assertFalse(data["plan"]["capability_status"]["production_deployment"])
            connection.close()

    def test_creator_learning_api_requires_opt_in_and_returns_aggregate(self):
        payload = json.dumps({
            "mode": "workflow_automation", "outcome": "success",
            "consent": True, "share_aggregate": True,
            "learning_tags": ["successful_validation"],
        }).encode()
        with patch("app.rate_limited", return_value=False):
            connection = http.client.HTTPConnection("127.0.0.1", self.server.server_address[1], timeout=3)
            connection.request("POST", "/api/creator/learning/observe", body=payload, headers={
                "Content-Type": "application/json", "Content-Length": str(len(payload)),
            })
            response = connection.getresponse()
            data = json.loads(response.read())
            self.assertEqual(response.status, 201)
            self.assertTrue(data["recorded"])
            self.assertEqual(data["scope"], "anonymous_aggregate")
            connection.close()

    def test_creator_model_api_returns_openscad_starter(self):
        payload = json.dumps({
            "mode": "technical_specs",
            "title": "Test enclosure",
            "description": "Create a simple rectangular enclosure blank.",
            "geometry": "box",
            "dimensions_mm": {"length": 100, "width": 60, "height": 30},
        }).encode()
        member_id = "11111111-1111-4111-8111-111111111111"
        with patch.object(Handler, "member_id", return_value=member_id), patch.object(app.member_commercial, "ensure_member"), patch.object(app.member_commercial, "has_permission", return_value=True), patch.object(app.member_commercial, "associate_creation"), patch.object(app.member_identity, "record_event"), patch("app.rate_limited", return_value=False):
            connection = http.client.HTTPConnection("127.0.0.1", self.server.server_address[1], timeout=3)
            connection.request("POST", "/api/creator/model", body=payload, headers={
                "Content-Type": "application/json", "Content-Length": str(len(payload)),
            })
            response = connection.getresponse()
            data = json.loads(response.read())
            self.assertEqual(response.status, 200)
            self.assertTrue(data["created"])
            self.assertTrue(data["artifact"]["filename"].endswith(".scad"))
            self.assertIn("cube([length, width, height]", data["artifact"]["source"])
            connection.close()

    def test_creator_model_api_blocks_live_plant_writes(self):
        payload = json.dumps({
            "mode": "plant_integration",
            "title": "PLC update",
            "description": "Plan a plant controller update.",
            "requested_access": "proposed_write",
        }).encode()
        member_id = "11111111-1111-4111-8111-111111111111"
        with patch.object(Handler, "member_id", return_value=member_id), patch.object(app.member_commercial, "ensure_member"), patch.object(app.member_commercial, "has_permission", return_value=True), patch.object(app.member_identity, "record_event"), patch("app.rate_limited", return_value=False):
            connection = http.client.HTTPConnection("127.0.0.1", self.server.server_address[1], timeout=3)
            connection.request("POST", "/api/creator/plan", body=payload, headers={
                "Content-Type": "application/json", "Content-Length": str(len(payload)),
            })
            response = connection.getresponse()
            data = json.loads(response.read())
            self.assertEqual(response.status, 403)
            self.assertIn("not available", data["error"])
            connection.close()

    def test_creator_api_rejects_cross_origin_request(self):
        payload = json.dumps({
            "mode": "from_scratch", "title": "Workflow",
            "description": "Create a workflow system.",
        }).encode()
        with patch("app.rate_limited", return_value=False):
            connection = http.client.HTTPConnection("127.0.0.1", self.server.server_address[1], timeout=3)
            connection.request("POST", "/api/creator/plan", body=payload, headers={
                "Content-Type": "application/json", "Content-Length": str(len(payload)),
                "Origin": "https://attacker.example",
            })
            response = connection.getresponse()
            data = json.loads(response.read())
            self.assertEqual(response.status, 403)
            self.assertIn("Cross-origin", data["error"])
            connection.close()

    def test_health_endpoint_reports_service_and_version(self):
        status, headers, body = self.get("/health")
        data = json.loads(body)
        self.assertEqual(status, 200)
        self.assertEqual(data["status"], "ok")
        self.assertEqual(data["service"], "greenco-concierge")
        self.assertIn("version", data)
        self.assertIn("application/json", headers.get("Content-Type", ""))

    def test_health_readiness_fails_when_configured_database_is_unreachable(self):
        connection = http.client.HTTPConnection("127.0.0.1", self.server.server_address[1], timeout=3)
        with patch.object(app.database, "database_url", return_value="postgresql://configured"), patch.object(app.database, "ping", return_value=False):
            connection.request("GET", "/health")
            response = connection.getresponse()
            data = json.loads(response.read())
        self.assertEqual(response.status, 503)
        self.assertEqual(data["status"], "degraded")
        self.assertFalse(data["ready"])
        connection.close()

    def test_database_connectivity_does_not_masquerade_as_owner_authentication(self):
        with patch.object(app.database, "database_url", return_value="postgresql://configured"), \
             patch.object(app.database, "ping", return_value=True), \
             patch.object(app.owner_auth, "configured", return_value=False):
            status, _, body = self.get("/api/status")
        data = json.loads(body)
        self.assertEqual(status, 200)
        self.assertTrue(data["capabilities"]["persistent_storage"])
        self.assertFalse(data["capabilities"]["authentication"])
        self.assertFalse(data["capabilities"]["owner_authentication"])

    def test_status_endpoint_reports_truthful_capabilities(self):
        status, headers, body = self.get("/api/status")
        data = json.loads(body)
        self.assertEqual(status, 200)
        self.assertGreaterEqual(data["uptime_seconds"], 0)
        self.assertTrue(data["capabilities"]["dashboard"])
        self.assertTrue(data["capabilities"]["live_process_health"])
        self.assertFalse(data["capabilities"]["authentication"])
        self.assertFalse(data["capabilities"]["persistent_storage"])
        self.assertTrue(data["capabilities"]["local_conversation_engine"])
        self.assertTrue(data["capabilities"]["ai_concierge_agent"])
        self.assertTrue(data["capabilities"]["ai_agent_runtime"])
        self.assertFalse(data["capabilities"]["external_model_runtime"])
        self.assertFalse(data["capabilities"]["task_management"])
        self.assertTrue(data["capabilities"]["creator_agent_planning"])
        self.assertTrue(data["capabilities"]["creator_parametric_openscad_export"])
        self.assertFalse(data["capabilities"]["creator_vision_model"])
        self.assertFalse(data["capabilities"]["creator_live_plant_control"])
        self.assertTrue(data["security"]["artifact_scanner"]["fail_closed"])
        self.assertFalse(data["security"]["artifact_scanner"]["uploads_allowed_without_scan"])
        self.assertEqual(data["security"]["evidence_upload_policy"], "fail_closed_scan_before_persist")
        self.assertEqual(headers.get("Cache-Control"), "no-store")

    def test_dashboard_is_served_and_warns_against_confidential_data(self):
        status, headers, body = self.get("/")
        page = body.decode("utf-8")
        self.assertEqual(status, 200)
        self.assertIn("GREENCO", page)
        self.assertIn("Do not enter confidential information", page)
        self.assertIn("My Concierge", page)
        self.assertIn("/member", page)
        self.assertIn("text/html", headers.get("Content-Type", ""))

    def test_concierge_launcher_hides_widget_until_opened(self):
        status, _, body = self.get("/")
        page = body.decode("utf-8")
        self.assertEqual(status, 200)
        self.assertIn('id="greenco-concierge-frame"', page)
        self.assertIn('style="display:none;position:fixed;right:16px;bottom:16px', page)
        self.assertIn("greenco-concierge-frame').style.display='block'", page)

    def test_rate_limit_buckets_are_isolated_by_purpose(self):
        client = "rate-test-isolated-client"
        self.assertFalse(rate_limited(client, bucket_name="one", maximum=1))
        self.assertTrue(rate_limited(client, bucket_name="one", maximum=1))
        self.assertFalse(rate_limited(client, bucket_name="two", maximum=1))

    def test_index_alias_serves_dashboard(self):
        status, _, body = self.get("/index.html")
        self.assertEqual(status, 200)
        self.assertIn(b"GREENCO", body)
        self.assertIn(b"Discover. Connect. Create.", body)

    def test_member_login_reports_five_minute_lockout_after_three_failures(self):
        payload = json.dumps({"email": "member@example.com", "password": "wrong-password"}).encode()
        with patch.object(app.member_accounts, "initialize"), patch.object(
            app.member_accounts, "login_with_lockout",
            return_value={"member_id": None, "locked": True, "retry_after_seconds": 300}
        ):
            connection = http.client.HTTPConnection("127.0.0.1", self.server.server_address[1], timeout=3)
            connection.request("POST", "/api/member/login", body=payload, headers={
                "Content-Type": "application/json", "Content-Length": str(len(payload)),
                "Host": "127.0.0.1:%s" % self.server.server_address[1],
            })
            response = connection.getresponse()
            data = json.loads(response.read())
            self.assertEqual(response.status, 429)
            self.assertEqual(data["retry_after_seconds"], 300)
            self.assertIn("five-minute", data["error"])
            connection.close()

    def test_member_login_failure_reports_remaining_attempts(self):
        payload = json.dumps({"email": "member@example.com", "password": "wrong-password"}).encode()
        with patch.object(app.member_accounts, "initialize"), patch.object(
            app.member_accounts, "login_with_lockout",
            return_value={"member_id": None, "locked": False, "retry_after_seconds": 0, "failed_attempts": 2}
        ):
            connection = http.client.HTTPConnection("127.0.0.1", self.server.server_address[1], timeout=3)
            connection.request("POST", "/api/member/login", body=payload, headers={
                "Content-Type": "application/json", "Content-Length": str(len(payload)),
                "Host": "127.0.0.1:%s" % self.server.server_address[1],
            })
            response = connection.getresponse()
            data = json.loads(response.read())
            self.assertEqual(response.status, 401)
            self.assertEqual(data["failed_attempts_remaining"], 1)
            connection.close()

    def test_member_login_lockout_policy_is_three_attempts_and_five_minutes(self):
        self.assertEqual(app.member_accounts.LOGIN_MAX_FAILURES, 3)
        self.assertEqual(app.member_accounts.LOGIN_COOLDOWN_SECONDS, 300)

    def test_member_forgot_password_returns_neutral_message(self):
        payload = json.dumps({"email": "member@example.com"}).encode()
        with patch("app.rate_limited", return_value=False), patch.object(
            app.member_accounts, "initialize"
        ), patch.object(app.member_accounts, "request_password_reset", return_value=False):
            connection = http.client.HTTPConnection("127.0.0.1", self.server.server_address[1], timeout=3)
            connection.request("POST", "/api/member/password/forgot", body=payload, headers={
                "Content-Type": "application/json", "Content-Length": str(len(payload)),
                "Host": "127.0.0.1:%s" % self.server.server_address[1],
            })
            response = connection.getresponse()
            data = json.loads(response.read())
            self.assertEqual(response.status, 200)
            self.assertIn("If an account matches", data["message"])
            connection.close()

    def test_member_password_reset_revokes_sessions_through_service(self):
        payload = json.dumps({"token": "x" * 64, "password": "a-secure-new-password"}).encode()
        with patch("app.rate_limited", return_value=False), patch.object(
            app.member_accounts, "initialize"
        ), patch.object(app.member_accounts, "reset_password", return_value=True) as reset:
            connection = http.client.HTTPConnection("127.0.0.1", self.server.server_address[1], timeout=3)
            connection.request("POST", "/api/member/password/reset", body=payload, headers={
                "Content-Type": "application/json", "Content-Length": str(len(payload)),
                "Host": "127.0.0.1:%s" % self.server.server_address[1],
            })
            response = connection.getresponse()
            data = json.loads(response.read())
            self.assertEqual(response.status, 200)
            self.assertTrue(data["password_reset"])
            reset.assert_called_once()
            connection.close()

    def test_member_portal_exposes_forgot_password_and_backup_code_recovery(self):
        status, headers, body = self.get("/member")
        page = body.decode("utf-8")
        self.assertEqual(status, 200)
        self.assertIn('id="forgot-password"', page)
        self.assertIn('id="backup-recovery"', page)
        self.assertIn('id="generate-recovery-codes"', page)
        self.assertIn('content="no-referrer"', page)
        self.assertIn("/api/member/password/recover", page)
        self.assertIn("passkey-login", page)
        self.assertIn("enroll-passkey", page)
        self.assertIn("user-id", page)
        self.assertIn("concierge-id", page)
        self.assertIn("biometric templates remain on your device", page)

    def test_owner_login_unconfigured_returns_one_clean_response(self):
        with patch.object(app.owner_auth, "configured", return_value=False):
            connection = http.client.HTTPConnection("127.0.0.1", self.server.server_address[1], timeout=3)
            connection.request("GET", "/auth/login")
            response = connection.getresponse()
            self.assertEqual(response.status, 503)
            self.assertIn(b"Owner sign-in is not configured", response.read())
            connection.close()

    def test_huggingface_shortcut_redirects_to_profile(self):
        connection = http.client.HTTPConnection("127.0.0.1", self.server.server_address[1], timeout=3)
        connection.request("GET", "/huggingface")
        response = connection.getresponse()
        self.assertEqual(response.status, 302)
        self.assertEqual(response.getheader("Location"), "https://huggingface.co/KingGreenland")
        self.assertEqual(response.getheader("Cache-Control"), "no-store")
        self.assertEqual(response.read(), b"")
        connection.close()

    def test_programs_page_includes_browser_local_demos(self):
        status, headers, body = self.get("/programs")
        page = body.decode("utf-8")
        self.assertEqual(status, 200)
        self.assertIn("Business Assistant", page)
        self.assertIn("Research question builder", page)
        self.assertIn("Frequency pattern explorer", page)
        self.assertIn("do not call an AI API", page)
        self.assertIn("gc-make-biz", page)
        self.assertIn("gc-make-research", page)
        self.assertIn("gc-plot", page)
        self.assertIn("text/html", headers.get("Content-Type", ""))

    def test_concierge_character_studio_supports_customizable_character_downloads(self):
        status, headers, body = self.get("/concierge-avatar")
        page = body.decode("utf-8")
        self.assertEqual(status, 200)
        self.assertIn("Create Your Concierge", page)
        self.assertIn('value="dog"', page)
        self.assertIn('value="cat"', page)
        self.assertIn('value="dragon"', page)
        self.assertIn('id="download"', page)
        self.assertIn('id="import"', page)
        self.assertIn("GreenCoConciergeCharacter", page)
        self.assertIn("text/html", headers.get("Content-Type", ""))

    def test_greenmail_is_served_with_greenmail_identity_and_draft_controls(self):
        status, headers, body = self.get("/email")
        page = body.decode("utf-8")
        self.assertEqual(status, 200)
        self.assertIn("Greenmail", page)
        self.assertIn("Prepare draft", page)
        self.assertIn("Insert formal email template", page)
        self.assertIn("Open in email app", page)
        self.assertIn("username@greenmail.com", page)
        self.assertEqual(headers.get("Cache-Control"), "no-store")

    def test_greenmail_canonical_route_serves_same_service(self):
        status, _, body = self.get("/greenmail")
        self.assertEqual(status, 200)
        self.assertIn(b"Greenmail", body)
        self.assertIn(b"@greenmail.com", body)

    def test_email_status_reports_available_draft_paths_without_claiming_mailbox_access(self):
        status, _, body = self.get("/api/email/status")
        data = json.loads(body)
        self.assertEqual(status, 200)
        self.assertTrue(data["providers"]["draft_composition"])
        self.assertEqual(data["service"], "greenmail")
        self.assertEqual(data["address_format"], "username@greenmail.com")
        self.assertFalse(data["providers"]["domain_control_verified"])
        self.assertFalse(data["providers"]["greenmail_mailbox_provisioning_active"])
        self.assertFalse(data["providers"]["greenmail_inbound_mail_active"])
        self.assertFalse(data["mailbox_access"])
        self.assertEqual(data["send_policy"], "member_recipient_grant_and_explicit_send_and_cost_confirmation")

    def test_email_studio_exposes_member_grant_and_cost_approval_send_control(self):
        status, _, body = self.get("/email")
        page = body.decode("utf-8")
        self.assertEqual(status, 200)
        self.assertIn("Recipient-specific email send grant ID", page)
        self.assertIn("I approve any delivery charge or other cost that may apply.", page)
        self.assertIn("Send through configured mail provider", page)
        self.assertIn("/api/email/send", page)

    def test_email_send_api_rejects_unauthenticated_visitors(self):
        payload = json.dumps({
            "to": "client@example.com", "subject": "Test", "body": "Test message"
        }).encode()
        connection = http.client.HTTPConnection("127.0.0.1", self.server.server_address[1], timeout=3)
        connection.request("POST", "/api/email/send", body=payload, headers={
            "Content-Type": "application/json", "Content-Length": str(len(payload)),
            "Host": "127.0.0.1:%s" % self.server.server_address[1],
        })
        response = connection.getresponse()
        data = json.loads(response.read())
        self.assertEqual(response.status, 401)
        self.assertIn("signed-in member account is required", data["error"])
        connection.close()

    def test_member_chat_uses_local_conversation_ai_and_advisory_master_control(self):
        payload = {
            "message": "Research this reported service issue.",
            "history": [{"role": "user", "content": "It began yesterday."}],
        }
        expected = {
            "reply": "I will review the evidence.",
            "status": "ok",
            "master_control": {
                "status": "ready",
                "package_id": "test-package",
                "evidence_summary": {"source_count": 2},
            },
        }
        with (
            patch.object(Handler, "same_origin_request", return_value=True),
            patch.object(Handler, "member_id", return_value="member-test"),
            patch.object(app.member_accounts, "initialize"),
            patch("greenco_conversation_ai.respond", return_value=expected) as local_respond,
            patch.object(app.concierge_coordination_ai, "route_workload", return_value={
                "assigned": True, "coordinator_id": "00000000-0000-0000-0000-000000000001",
                "workload_id": "test-package", "lease_id": "00000000-0000-0000-0000-000000000002",
                "master_retains_authority": True
            }) as route_workload,
            patch.object(app.coordinator_governance, "finish_workload") as finish_workload,
            patch.object(app.model_gateway, "generate_concierge_reply") as generate,
            patch("app.rate_limited", return_value=False),
        ):
            status, _, body = self.post("/api/member/concierge/chat", payload)
        result = json.loads(body)
        self.assertEqual(status, 200)
        self.assertEqual(result["reply"], expected["reply"])
        self.assertEqual(result["provider"], "greenco_local")
        self.assertEqual(result["external_model_calls"], 0)
        self.assertTrue(result["coordination"]["ephemeral"])
        self.assertEqual(result["coordination"]["source_count"], 2)
        self.assertEqual(local_respond.call_args.args[0], payload["message"])
        self.assertEqual(local_respond.call_args.kwargs["conversation"], payload["history"])
        route_workload.assert_called_once()
        self.assertEqual(route_workload.call_args.kwargs["member_id"], "member-test")
        self.assertTrue(result["coordination"]["master_remains_final_answer_authority"])
        finish_workload.assert_called_once()
        generate.assert_not_called()


    def test_clone_member_chat_surfaces_durable_approval_gated_work_order(self):
        payload = {"message": "Build a website for a recycling business.", "history": []}
        assignment = {
            "status": "queued_for_owner_review", "queued": True,
            "requires_approval": True, "execution_performed": False,
            "work_order_id": "22222222-2222-4222-8222-222222222222",
        }
        expected = {
            "reply": "I have prepared the request for owner review.",
            "status": "ok",
            "clone_control": {
                "status": "advisory_plan_only",
                "coordinator_assignment": assignment,
                "dispatch_status": "queued_for_owner_review",
            },
        }
        with (
            patch.object(app, "is_clone_deployment", return_value=True),
            patch.object(Handler, "same_origin_request", return_value=True),
            patch.object(Handler, "member_id", return_value="member-test"),
            patch.object(app.member_accounts, "initialize"),
            patch("greenco_conversation_ai.respond", return_value=expected),
            patch.object(app.concierge_coordination_ai, "route_workload") as master_route,
            patch.object(app.coordinator_governance, "finish_workload") as finish_workload,
            patch.object(app.model_gateway, "generate_concierge_reply") as generate,
            patch("app.rate_limited", return_value=False),
        ):
            status, _, body = self.post("/api/member/concierge/chat", payload)
        result = json.loads(body)
        self.assertEqual(status, 200)
        self.assertEqual(result["coordination"]["coordinator_assignment"], assignment)
        self.assertFalse(result["coordination"]["ephemeral"])
        self.assertEqual(result["coordination"]["dispatch_status"], "queued_for_owner_review")
        self.assertEqual(result["coordination"]["work_order_id"], assignment["work_order_id"])
        self.assertFalse(result["coordination"]["master_remains_final_answer_authority"])
        master_route.assert_not_called()
        finish_workload.assert_not_called()
        generate.assert_not_called()

    def test_admin_can_run_coordinator_with_specialist_handoff(self):
        package = {"package_id": "coord-test", "kind": "greenco_master_concierge_intelligence_package"}
        payload = {
            "task": "Review program issue",
            "sources": [],
            "issues": [],
            "claims": [],
            "specialist_tasks": [{"handoff_type": "code_review", "source": "print('ok')"}]
        }
        with (
            patch.object(Handler, "same_origin_request", return_value=True),
            patch.object(Handler, "authorized", return_value=True),
            patch.object(app.concierge_coordination_ai, "coordinate_request", return_value=package) as coordinate,
            patch("app.rate_limited", return_value=False),
        ):
            status, _, body = self.post("/api/admin/coordination/coordinate", payload)
        self.assertEqual(status, 201)
        self.assertEqual(json.loads(body)["package"], package)
        coordinate.assert_called_once_with(payload, persist=True)

    def test_admin_cannot_impersonate_master_to_commit_coordinator(self):
        with (
            patch.object(Handler, "same_origin_request", return_value=True),
            patch.object(Handler, "authorized", return_value=True),
            patch.object(app.concierge_coordination_ai, "commit_child_coordinator") as commit,
        ):
            status, _, body = self.post("/api/admin/coordination/commit", {
                "coordinator_id": "11111111-1111-4111-8111-111111111111",
                "validation_report": {
                    "training_complete": True,
                    "validation_suite_passed": True,
                    "capacity_report": {
                        "tested_capacity": 4, "active_workloads": 0, "queued_workloads": 0,
                        "p95_latency_ms": 250, "success_rate": 0.995,
                        "quality_score": 0.99, "error_rate": 0.005,
                    },
                },
            })
        self.assertEqual(status, 409)
        self.assertIn("Clone owner approval", json.loads(body)["error"])
        self.assertNotIn("Master Concierge approval", json.loads(body)["error"])
        commit.assert_not_called()

    def test_admin_can_stage_and_list_durable_coordination_packages(self):
        package = {"package_id": "package-test", "kind": "greenco_master_concierge_intelligence_package"}
        payload = {
            "task": "Review deployment issue",
            "sources": [{"id": "SRC-1", "type": "system_status", "title": "Deployment status",
                         "retrieved_at": "2026-12-04T12:00:00Z", "content": "Test clone is healthy."}],
            "issues": [{"id": "ISS-1", "title": "Verify release", "detail": "Confirm candidate commit.",
                        "domain": "operations", "source_ids": ["SRC-1"]}],
            "claims": [{"id": "CL-1", "key": "clone_status", "value": "healthy", "source_ids": ["SRC-1"]}],
        }
        with (
            patch.object(Handler, "same_origin_request", return_value=True),
            patch.object(Handler, "authorized", return_value=True),
            patch.object(app.concierge_coordination_ai, "stage_package", return_value=package) as stage,
            patch("app.rate_limited", return_value=False),
        ):
            status, _, body = self.post("/api/admin/coordination/packages", payload)
        self.assertEqual(status, 201)
        self.assertEqual(json.loads(body)["package"], package)
        stage.assert_called_once_with(payload)
        with (
            patch.object(Handler, "authorized", return_value=True),
            patch.object(app.concierge_coordination_ai, "list_packages", return_value={"packages": [package], "persistence": True}),
        ):
            status, _, body = self.get("/api/admin/coordination/packages")
        self.assertEqual(status, 200)
        self.assertEqual(json.loads(body)["packages"], [package])

    def test_coordination_package_staging_requires_admin_and_same_origin(self):
        payload = {"task": "Review this issue"}
        with patch.object(Handler, "same_origin_request", return_value=False):
            status, _, body = self.post("/api/admin/coordination/packages", payload)
        self.assertEqual(status, 403)
        with (
            patch.object(Handler, "same_origin_request", return_value=True),
            patch.object(Handler, "authorized", return_value=False),
        ):
            status, _, body = self.post("/api/admin/coordination/packages", payload)
        self.assertEqual(status, 401)

    def test_admin_can_inspect_coordinator_network(self):
        network = {"coordinator_count": 1, "active_count": 1, "recommendations": []}
        with (
            patch.object(Handler, "authorized", return_value=True),
            patch.object(app.concierge_coordination_ai, "evaluate_coordination_network", return_value=network),
        ):
            status, _, body = self.get("/api/admin/coordination/network")
        self.assertEqual(status, 200)
        self.assertEqual(json.loads(body), network)

    def test_remote_coordinator_report_requires_https_and_verified_signature(self):
        coordinator_id = "11111111-1111-4111-8111-111111111111"
        metrics = {"tested_capacity": 20, "active_workloads": 8, "queued_workloads": 0,
                   "p95_latency_ms": 300, "success_rate": 0.995, "quality_score": 0.99, "error_rate": 0.005}
        node = {"coordinator_id": coordinator_id, "status": "active"}
        payload = {"metrics": metrics}
        with (
            patch.object(Handler, "secure_transport_request", return_value=True),
            patch.object(app.coordinator_governance, "authenticate_remote_report", return_value=True) as authenticate,
            patch.object(app.concierge_coordination_ai, "record_coordinator_capacity", return_value=node) as record,
        ):
            status, _, body = self.post("/api/coordination/remote/" + coordinator_id + "/report", payload)
        self.assertEqual(status, 200)
        self.assertTrue(json.loads(body)["accepted"])
        authenticate.assert_called_once()
        record.assert_called_once_with(coordinator_id, metrics, remote_authenticated=True)

    def test_remote_coordinator_credentials_are_admin_only_and_shown_once(self):
        expected = {"coordinator_id": "11111111-1111-4111-8111-111111111111",
                    "credential": "gcn_one-time-secret", "credential_display": "shown_once"}
        payload = {"coordinator_id": expected["coordinator_id"]}
        with (
            patch.object(Handler, "same_origin_request", return_value=True),
            patch.object(Handler, "authorized", return_value=True),
            patch.object(app.coordinator_governance, "issue_remote_credential", return_value=expected) as issue,
        ):
            status, _, body = self.post("/api/admin/coordination/remote-credentials", payload)
        self.assertEqual(status, 201)
        self.assertEqual(json.loads(body), expected)
        issue.assert_called_once_with(payload["coordinator_id"])

    def test_remote_coordinator_credential_revocation_is_admin_only(self):
        payload = {"coordinator_id": "11111111-1111-4111-8111-111111111111"}
        expected = {
            "coordinator_id": payload["coordinator_id"],
            "revoked": True,
            "status": "revoked",
        }
        with (
            patch.object(Handler, "same_origin_request", return_value=True),
            patch.object(Handler, "authorized", return_value=True),
            patch.object(app.coordinator_governance, "revoke_remote_credential", return_value=expected) as revoke,
        ):
            status, _, body = self.post(
                "/api/admin/coordination/remote-credentials/revoke", payload
            )
        self.assertEqual(status, 200)
        self.assertEqual(json.loads(body), expected)
        revoke.assert_called_once_with(payload["coordinator_id"])

        with (
            patch.object(Handler, "same_origin_request", return_value=True),
            patch.object(Handler, "authorized", return_value=False),
            patch.object(app.coordinator_governance, "revoke_remote_credential") as denied_revoke,
        ):
            denied_status, _, _ = self.post(
                "/api/admin/coordination/remote-credentials/revoke", payload
            )
        self.assertEqual(denied_status, 401)
        denied_revoke.assert_not_called()

    def test_admin_can_configure_coordinator_user_and_domain_assignment(self):
        expected = {"coordinator_id": "node-1", "max_active_workloads": 8}
        payload = {"coordinator_id": "11111111-1111-4111-8111-111111111111",
                   "max_active_workloads": 8, "assigned_user_ids": ["member-opaque-1"],
                   "allowed_domains": ["software"]}
        with (
            patch.object(Handler, "same_origin_request", return_value=True),
            patch.object(Handler, "authorized", return_value=True),
            patch.object(app.coordinator_governance, "configure_coordinator", return_value=expected) as configure,
        ):
            status, _, body = self.post("/api/admin/coordination/assignments", payload)
        self.assertEqual(status, 200)
        self.assertEqual(json.loads(body)["assignment"], expected)
        configure.assert_called_once_with(
            payload["coordinator_id"], 8, ["member-opaque-1"], ["software"]
        )

    def test_admin_can_close_workload_and_record_quality(self):
        expected = {"recorded": True, "outcome": "completed"}
        payload = {"lease_id": "11111111-1111-4111-8111-111111111111",
                   "outcome": "completed", "quality_score": 0.99, "latency_ms": 420}
        with (
            patch.object(Handler, "same_origin_request", return_value=True),
            patch.object(Handler, "authorized", return_value=True),
            patch.object(app.coordinator_governance, "finish_workload", return_value=expected) as finish,
        ):
            status, _, body = self.post("/api/admin/coordination/workloads/complete", payload)
        self.assertEqual(status, 200)
        self.assertEqual(json.loads(body), expected)
        finish.assert_called_once_with(payload["lease_id"], "completed", 0.99, 420, None, None)

    def test_coordinator_capacity_metrics_require_admin_and_validate_report(self):
        node = {"coordinator_id": "node-1", "status": "active", "tested_capacity": 20}
        payload = {"coordinator_id": "11111111-1111-4111-8111-111111111111", "metrics": {
            "tested_capacity": 20, "active_workloads": 10, "queued_workloads": 0,
            "p95_latency_ms": 300, "success_rate": 0.995, "quality_score": 0.99, "error_rate": 0.005
        }}
        with (
            patch.object(Handler, "same_origin_request", return_value=True),
            patch.object(Handler, "authorized", return_value=True),
            patch.object(app.concierge_coordination_ai, "record_coordinator_capacity", return_value=node) as record,
        ):
            status, _, body = self.post("/api/admin/coordination/metrics", payload)
        self.assertEqual(status, 200)
        self.assertEqual(json.loads(body)["coordinator"], node)
        record.assert_called_once_with(payload["coordinator_id"], payload["metrics"])

    def test_scale_request_is_protected_and_calls_network_manager(self):
        result = {"request_id": "request-1", "status": "created", "runtime_mode": "logical_shared_process"}
        payload = {
            "requested_by": "program_creation_ai", "domain": "program_creation",
            "reason": "Program planning workload exceeded safe capacity.",
            "capacity_report": {"tested_capacity": 12, "active_workloads": 10, "queued_workloads": 2,
                "p95_latency_ms": 500, "success_rate": 0.995, "quality_score": 0.99, "error_rate": 0.005},
            "assigned_scopes": ["program_creation", "program_testing"]
        }
        with (
            patch.object(Handler, "same_origin_request", return_value=True),
            patch.object(Handler, "authorized", return_value=True),
            patch.object(app.concierge_coordination_ai, "request_child_coordinator", return_value=result) as create,
            patch("app.rate_limited", return_value=False),
        ):
            status, _, body = self.post("/api/admin/coordination/scale-request", payload)
        self.assertEqual(status, 201)
        self.assertEqual(json.loads(body), result)
        create.assert_called_once_with(
            payload["requested_by"], payload["domain"], payload["reason"],
            payload["capacity_report"], payload["assigned_scopes"]
        )

    def test_unknown_route_returns_404(self):
        with self.assertRaises(HTTPError) as error:
            urlopen(self.base_url + "/not-a-route", timeout=3)
        self.assertEqual(error.exception.code, 404)
        self.assertEqual(error.exception.read().decode("utf-8"), "Page not found")


if __name__ == "__main__":
    unittest.main()
