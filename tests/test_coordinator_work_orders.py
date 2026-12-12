"""Unit tests for coordinator routing policy using a deterministic in-memory queue."""
import unittest
import uuid
import os
from unittest.mock import patch

from coordinator_work_orders import (CoordinatorWorker, PostgresWorkOrderStore, WorkOrderError, ALLOWED_DOMAINS, current_service_scope, enqueue_work_order, worker_enabled_by_environment)


class MemoryStore:
    def __init__(self, rows):
        self.rows = rows
        self.seen = set()

    def claim_next(self, worker_id, domains, lease_seconds=180, capabilities_by_domain=None,
                   minimum_capabilities_by_domain=None):
        ready = [
            row for row in self.rows
            if row["status"] in {"queued", "retry_wait"}
            and row["domain"] in domains
            and bool(row.get("required_capabilities", []))
            and set(row.get("required_capabilities", [])).issubset(
                set((capabilities_by_domain or {}).get(row["domain"], []))
            )
            and set((minimum_capabilities_by_domain or {}).get(row["domain"], [])).issubset(
                set(row.get("required_capabilities", []))
            )
            and not row.get("requires_approval")
            and row.get("dependencies_ready", True)
        ]
        if not ready:
            return None
        row = sorted(ready, key=lambda x: (-x["priority"], x["created"]))[0]
        row["status"] = "processing"
        row["attempts"] += 1
        row["lease_owner"] = worker_id
        return dict(row)

    def complete(self, work_order_id, worker_id, result):
        row = next(x for x in self.rows if x["work_order_id"] == work_order_id)
        if row["status"] != "processing" or row["lease_owner"] != worker_id:
            return False
        row["status"] = "completed"
        row["result"] = result
        return True

    def fail(self, work_order_id, worker_id, attempts, max_attempts, error_code):
        row = next(x for x in self.rows if x["work_order_id"] == work_order_id)
        row["status"] = "dead_letter" if attempts >= max_attempts else "retry_wait"
        return row["status"]


def job(priority, created, domain="software", **kwargs):
    defaults = {
        "software": ["supervised_training"],
        "research": ["evidence_staging", "conflict_detection", "discrepancy_assessment"],
        "video": ["video_quality_analysis", "render_validation"],
    }
    kwargs.setdefault("required_capabilities", defaults.get(domain, []))
    return {
        "work_order_id": str(uuid.uuid4()), "domain": domain, "objective": "synthetic test",
        "priority": priority, "created": created, "attempts": 0, "max_attempts": 3,
        "payload": {"synthetic": True}, "status": "queued", **kwargs,
    }


class CoordinatorWorkerTests(unittest.TestCase):
    def test_clone_dispatch_loads_mandatory_build_context_before_adapter(self):
        class Store:
            def __init__(self):
                self.completed = None
                self.failed = None
            def complete(self, work_order_id, worker_id, result):
                self.completed = result
                return True
            def fail(self, work_order_id, worker_id, attempts, max_attempts, error_code):
                self.failed = error_code
                return "retry_wait"

        expected_context = {
            "status": "available", "mandatory_before_work": True,
            "agent_id": "greenco-program-evolution-ai", "scope": "clone_only",
            "documents": [{"path": "CLONE_STANDING_OPERATING_INSTRUCTIONS.md"}],
        }
        class Facade:
            def required_build_context(self):
                return expected_context

        seen = {}
        def adapter(item):
            seen.update(item)
            return {"verified": True, "evidence_ref": "test://build-context"}

        store = Store()
        worker = CoordinatorWorker(
            store=store, adapters={"software": adapter}, service_scope="clone"
        )
        job_data = {
            "work_order_id": "00000000-0000-4000-8000-000000000011",
            "domain": "software", "objective": "test mandatory context",
            "attempts": 1, "max_attempts": 3,
            "payload": {"ai_id": "greenco-program-evolution-ai"},
        }
        with patch("internal_test_access.create_agent_access", return_value=Facade()) as create:
            result = worker._dispatch_claimed(job_data)
        self.assertEqual(result["completed"], 1)
        create.assert_called_once_with("greenco-program-evolution-ai")
        self.assertEqual(seen["mandatory_build_context"], expected_context)
        self.assertEqual(seen["payload"]["mandatory_build_context"], expected_context)

    def test_clone_dispatch_fails_closed_when_accountable_agent_identity_is_missing(self):
        class Store:
            def __init__(self):
                self.failed = None
            def complete(self, *args):
                self.fail("unexpected_complete")
                return False
            def fail(self, work_order_id, worker_id, attempts, max_attempts, error_code):
                self.failed = error_code
                return "retry_wait"

        called = []
        store = Store()
        worker = CoordinatorWorker(
            store=store, adapters={"software": lambda item: called.append(item) or {"verified": True}},
            service_scope="clone",
        )
        job_data = {
            "work_order_id": "00000000-0000-4000-8000-000000000012",
            "domain": "software", "objective": "must not run without ai identity",
            "attempts": 1, "max_attempts": 3, "payload": {},
        }
        result = worker._dispatch_claimed(job_data)
        self.assertEqual(result["completed"], 0)
        self.assertEqual(result["retried"], 1)
        self.assertEqual(called, [])
        self.assertTrue(store.failed.startswith("adapter_error_"))

    def test_long_running_adapter_renews_its_work_order_lease(self):
        import time

        class Store:
            def __init__(self):
                self.heartbeats = 0

            def heartbeat(self, work_order_id, worker_id):
                self.heartbeats += 1
                return True

            def complete(self, work_order_id, worker_id, result):
                return True

            def fail(self, *args):
                return "retry_wait"

        store = Store()

        def slow_adapter(job):
            time.sleep(0.06)
            return {"verified": True, "evidence_ref": "test://lease-renewal"}

        worker = CoordinatorWorker(store=store, adapters={"knowledge": slow_adapter})
        job = {
            "work_order_id": "00000000-0000-4000-8000-000000000001",
            "domain": "knowledge", "objective": "Test lease renewal",
            "attempts": 1, "max_attempts": 3, "payload": {},
        }
        with patch("coordinator_work_orders.WORK_ORDER_HEARTBEAT_INTERVAL_SECONDS", 0.01):
            result = worker._dispatch_claimed(job)
        self.assertEqual(result["completed"], 1)
        self.assertGreaterEqual(store.heartbeats, 1)

    def test_start_worker_records_interruption_and_resume_checkpoint(self):
        statements = []
        stale = [{
            "worker_id": "old-worker",
            "last_work_order_id": "00000000-0000-4000-8000-000000000001",
            "last_checkpoint_at": None,
            "last_heartbeat_at": None,
        }]

        class Cursor:
            def __init__(self, rows=None, row=None):
                self.rows = rows or []
                self.row = row

            def fetchall(self):
                return self.rows

            def fetchone(self):
                return self.row

        class Connection:
            def execute(self, sql, args=None):
                statements.append((sql, args))
                if "UPDATE concierge_coordinator_runtime_state" in sql and "RETURNING worker_id, last_work_order_id" in sql:
                    return Cursor(rows=stale)
                return Cursor()

        from contextlib import contextmanager

        @contextmanager
        def connection():
            yield Connection()

        with patch("coordinator_work_orders.database.connection", side_effect=connection):
            result = PostgresWorkOrderStore().start_worker(
                "new-worker", "test-service", "instance-2", stale_after_seconds=90
            )
        self.assertEqual(result["state"], "running")
        self.assertEqual(result["recovered_worker_count"], 1)
        self.assertTrue(any("'worker_interrupted'" in sql for sql, _ in statements))
        self.assertTrue(any(args and "worker_resumed" in args for _, args in statements))

    def test_live_monitor_marks_stale_prior_worker_paused(self):
        statements = []
        stale = [{
            "worker_id": "old-worker",
            "last_work_order_id": "00000000-0000-4000-8000-000000000001",
            "last_checkpoint_at": None,
            "last_heartbeat_at": None,
        }]

        class Cursor:
            def fetchall(self):
                return stale

        class Connection:
            def execute(self, sql, args=None):
                statements.append((sql, args))
                if "UPDATE concierge_coordinator_runtime_state" in sql:
                    return Cursor()
                return Cursor()

        from contextlib import contextmanager

        @contextmanager
        def connection():
            yield Connection()

        with patch("coordinator_work_orders.database.connection", side_effect=connection):
            count = PostgresWorkOrderStore().mark_stale_workers(
                "test-service", "current-worker", stale_after_seconds=90
            )
        self.assertEqual(count, 1)
        self.assertTrue(any("'worker_interrupted'" in sql for sql, _ in statements))

    def test_runtime_status_filters_to_requested_service(self):
        captured = {}

        class Cursor:
            def fetchone(self):
                return None

        class Connection:
            def execute(self, sql, args=None):
                captured["sql"] = sql
                captured["args"] = args
                return Cursor()

        from contextlib import contextmanager

        @contextmanager
        def connection():
            yield Connection()

        with patch("coordinator_work_orders.database.connection", side_effect=connection):
            result = PostgresWorkOrderStore().runtime_status(service_id="test-service")
        self.assertEqual(result["state"], "not_started")
        self.assertEqual(captured["args"], (90, "test-service", "test-service"))

    def test_runtime_status_reports_stale_worker_as_paused(self):
        class Cursor:
            def fetchone(self):
                return {
                    "worker_id": "old-worker", "service_id": "test-service",
                    "instance_id": "instance-1", "state": "running",
                    "heartbeat_age_seconds": 240.0, "last_heartbeat_at": None,
                    "last_checkpoint_at": None, "last_work_order_id": None,
                    "last_error_code": None, "effective_state": "paused",
                }

        class Connection:
            def execute(self, sql, args=None):
                return Cursor()

        from contextlib import contextmanager

        @contextmanager
        def connection():
            yield Connection()

        with patch("coordinator_work_orders.database.connection", side_effect=connection):
            result = PostgresWorkOrderStore().runtime_status()
        self.assertEqual(result["state"], "paused")
        self.assertEqual(result["heartbeat_age_seconds"], 240.0)

    def test_completed_work_order_writes_runtime_checkpoint(self):
        statements = []

        class Cursor:
            def fetchone(self):
                return {"work_order_id": "00000000-0000-4000-8000-000000000001"}

        class Connection:
            def execute(self, sql, args=None):
                statements.append((sql, args))
                return Cursor()

        from contextlib import contextmanager

        @contextmanager
        def connection():
            yield Connection()

        with patch("coordinator_work_orders.database.connection", side_effect=connection):
            result = PostgresWorkOrderStore().complete(
                "00000000-0000-4000-8000-000000000001",
                "worker-1",
                {"verified": True, "evidence_ref": "test://result"},
            )
        self.assertTrue(result)
        self.assertTrue(any("INSERT INTO concierge_coordinator_runtime_events" in sql for sql, _ in statements))

    def test_work_order_approval_persists_authenticated_actor_audit(self):
        statements = []

        class Cursor:
            def __init__(self, row=None):
                self.row = row

            def fetchone(self):
                return self.row

        class Connection:
            def execute(self, sql, args=None):
                statements.append((sql, args))
                if "UPDATE concierge_work_orders" in sql:
                    return Cursor({"work_order_id": "00000000-0000-4000-8000-000000000001"})
                return Cursor()

        from contextlib import contextmanager

        @contextmanager
        def connection():
            yield Connection()

        with patch("coordinator_work_orders.database.connection", side_effect=connection):
            approved = PostgresWorkOrderStore().approve(
                "00000000-0000-4000-8000-000000000001",
                approved_by="owner@example.test",
                note="Reviewed the scoped local-index operation",
            )
        self.assertTrue(approved)
        audit = next(args for sql, args in statements if "INSERT INTO concierge_work_order_approval_audit" in sql)
        self.assertEqual(audit[1], "owner@example.test")
        self.assertEqual(audit[2], "Reviewed the scoped local-index operation")

    def test_work_order_approval_requires_authenticated_actor(self):
        with self.assertRaises(WorkOrderError):
            PostgresWorkOrderStore().approve(
                "00000000-0000-4000-8000-000000000001", approved_by=""
            )

    def test_issue_work_order_and_governance_domain_allowlists_stay_aligned(self):
        from concierge_coordination_ai import ALLOWED_DOMAINS as issue_domains
        from coordinator_governance import ALLOWED_DOMAINS as governance_domains
        # Clone work-order domains must be governed; the Master coordinator keeps
        # its own narrower issue-routing allowlist and is not rewritten by Clone work.
        self.assertTrue(ALLOWED_DOMAINS.issubset(governance_domains))
        self.assertTrue(issue_domains.issubset(governance_domains))
        self.assertTrue({
            "finance", "investment", "payments", "infrastructure", "identity",
            "creator", "engineering", "manufacturing", "legal", "testing", "knowledge"
        }.issubset(ALLOWED_DOMAINS))

    def test_1000_synthetic_work_orders_are_priority_dispatched(self):
        rows = [job(i % 101, i) for i in range(1000)]
        store = MemoryStore(rows)
        worker = CoordinatorWorker(store=store, adapters={"software": lambda item: {"verified": True, "evidence_ref": "synthetic://test"}})
        total = 0
        while True:
            result = worker.run_once(batch_size=100)
            total += result["completed"]
            if result["claimed"] == 0:
                break
        self.assertEqual(total, 1000)
        self.assertTrue(all(row["status"] == "completed" for row in rows))

    def test_painted_trace_order_routes_correctly_amid_1000_other_orders(self):
        # One visibly tagged trace ticket is mixed into a second 1,000-order backlog.
        trace_id = "TRACE-GREENCO-ROUTE-0001"
        rows = [job(i % 101, i, domain="software") for i in range(1000)]
        trace = job(100, 1001, domain="research")
        trace["objective"] = "PAINTED TRACE: verify research adapter destination"
        trace["payload"] = {
            "synthetic": True,
            "trace_marker": trace_id,
            "expected_destination": "research",
        }
        rows.append(trace)
        route_log = []

        def software_adapter(item):
            route_log.append((item["work_order_id"], "software"))
            return {"verified": True, "evidence_ref": "synthetic://software"}

        def research_adapter(item):
            route_log.append((item["work_order_id"], "research"))
            return {
                "verified": True,
                "evidence_ref": "synthetic://trace/" + item["payload"]["trace_marker"],
                "trace_marker": item["payload"]["trace_marker"],
                "actual_destination": "research",
            }

        store = MemoryStore(rows)
        worker = CoordinatorWorker(
            store=store,
            adapters={"software": software_adapter, "research": research_adapter},
            max_concurrency=2,
        )
        totals = {"claimed": 0, "completed": 0}
        while True:
            result = worker.run_once(batch_size=100)
            totals["claimed"] += result["claimed"]
            totals["completed"] += result["completed"]
            if result["claimed"] == 0:
                break

        trace_routes = [destination for work_id, destination in route_log
                        if work_id == trace["work_order_id"]]
        self.assertEqual(trace_routes, ["research"])
        self.assertEqual(trace["status"], "completed")
        self.assertEqual(trace["result"]["trace_marker"], trace_id)
        self.assertEqual(trace["result"]["actual_destination"], "research")
        self.assertEqual(totals["claimed"], 1001)
        self.assertEqual(totals["completed"], 1001)
        self.assertTrue(all(row["status"] == "completed" for row in rows))

    def test_required_capabilities_are_checked_before_claim(self):
        supported = job(80, 1, required_capabilities=["supervised_training"])
        unsupported = job(90, 0, required_capabilities=["general_code_repair"])
        store = MemoryStore([unsupported, supported])
        worker = CoordinatorWorker(
            store=store,
            adapters={"software": lambda item: {
                "verified": True, "evidence_ref": "synthetic://capability-check"
            }},
            adapter_capabilities={"software": ["supervised_training"]},
        )
        result = worker.run_once()
        self.assertEqual(result["claimed"], 1)
        self.assertEqual(result["completed"], 1)
        self.assertEqual(unsupported["status"], "queued")
        self.assertEqual(supported["status"], "completed")

    def test_default_adapter_capability_map_is_explicit_and_environment_aware(self):
        from unittest.mock import patch
        from coordinator_work_orders import capability_report
        with patch.dict("os.environ", {}, clear=True):
            report = capability_report()
        self.assertTrue(report["required_capabilities_enforced_before_claim"])
        self.assertTrue(report["adapter_minimum_capabilities_enforced"])
        self.assertEqual(report["configured_adapter_domains"], ["creator", "engineering", "knowledge", "operations", "program_creation", "research", "software", "support", "video"])
        self.assertEqual(
            report["adapter_capabilities"]["engineering"],
            ["component_contract_validation", "release_manifest_validation", "dependency_audit_evidence_review", "migration_validation_evidence_review", "health_check_evidence_review", "rollback_plan_evidence_review"],
        )
        self.assertEqual(
            report["adapter_capabilities"]["operations"],
            ["clone_coordination", "owner_authority_boundaries"],
        )
        self.assertEqual(
            report["adapter_capabilities"]["software"],
            ["code_diagnostics", "code_repair_proposal"],
        )
        self.assertEqual(
            report["adapter_capabilities"]["research"],
            ["evidence_staging", "conflict_detection", "discrepancy_assessment",
             "reasoning", "risk_analysis", "dependency_analysis"],
        )
        self.assertEqual(
            report["adapter_capabilities"]["program_creation"],
            ["program_design", "program_scaffolding", "api_design"],
        )
        self.assertEqual(
            report["adapter_capabilities"]["creator"],
            ["product_design", "engineering_design", "workflow_design"],
        )
        self.assertEqual(
            report["adapter_capabilities"]["video"],
            ["video_production", "media_quality", "storyboarding"],
        )
        self.assertEqual(
            report["adapter_capabilities"]["support"],
            ["shared_knowledge_review", "reasoning_support", "role_capability_review"],
        )
        self.assertFalse(report["worker_runtime_verified"])
        from coordinator_work_orders import build_default_adapters
        with patch.dict("os.environ", {}, clear=True):
            self.assertEqual(sorted(build_default_adapters()), report["configured_adapter_domains"])

    def test_program_creator_video_and_reasoning_adapters_return_reviewable_outputs(self):
        from coordinator_work_orders import build_default_adapters
        adapters = build_default_adapters()
        program = adapters["program_creation"]({
            "work_order_id": "synthetic-program-plan",
            "payload": {"operation": "create_program_plan", "request": {
                "title": "Inventory", "description": "Create a small inventory tracking program."
            }},
        })
        creator = adapters["creator"]({
            "work_order_id": "synthetic-creator-plan",
            "payload": {"operation": "create_creator_plan", "request": {
                "title": "Enclosure", "description": "Design a small protective enclosure."
            }},
        })
        video = adapters["video"]({
            "work_order_id": "synthetic-video-plan",
            "payload": {"operation": "create_video_plan", "message": "Create a short educational explainer."},
        })
        research = adapters["research"]({
            "work_order_id": "synthetic-reasoning",
            "objective": "Design a safe, testable application.",
            "payload": {"operation": "analyze_request", "message": "Design a safe, testable application."},
        })
        for result in (program, creator, video, research):
            self.assertTrue(result["verified"])
            self.assertIn("evidence_ref", result)
        self.assertFalse(program["execution_performed"])
        self.assertFalse(creator["execution_performed"])
        self.assertFalse(video["rendering_enabled"])
        self.assertFalse(video["publishing_enabled"])

    @patch.dict("os.environ", {
        "RENDER_SERVICE_ID": "srv-dc9j8jou01pc73a9sa10",
        "GREENCO_CLONE_MATRIX_ENABLED": "false",
    })
    def test_cross_trained_support_adapter_returns_role_specific_evidence(self):
        from coordinator_work_orders import build_default_adapters
        adapters = build_default_adapters()
        result = adapters["support"]({
            "work_order_id": "synthetic-helper-support",
            "objective": "Prepare a supporting knowledge review.",
            "payload": {
                "operation": "cross_trained_support_review",
                "ai_id": "greenco-librarian-clone",
                "lead_objective": "Design and test a secure program.",
                "contributes": ["knowledge_curation"],
            },
        })
        self.assertTrue(result["verified"])
        self.assertEqual(result["support_ai_id"], "greenco-librarian-clone")
        self.assertEqual(result["support_report"]["support_status"], "reference_support_ready")
        self.assertEqual(result["support_report"]["knowledge_authority"], "reference_only")
        self.assertEqual(result["support_report"]["contributes"], ["knowledge_curation"])
        self.assertFalse(result["authority_granted"])
        self.assertFalse(result["execution_performed"])

    def test_completed_helper_evidence_is_passed_to_lead_adapter(self):
        from coordinator_work_orders import PostgresWorkOrderStore

        class DependencyStore(PostgresWorkOrderStore):
            def __init__(self):
                self.completed_result = None

            def get_work_order(self, work_order_id):
                return {
                    "work_order_id": work_order_id,
                    "status": "completed",
                    "evidence_ref": "helper:evidence",
                    "result": {"support_report": {
                        "support_ai_id": "greenco-librarian-clone",
                        "contributes": ["knowledge_curation"],
                        "support_status": "reference_support_ready",
                    }},
                }

            def heartbeat(self, work_order_id, worker_id):
                return True

            def complete(self, work_order_id, worker_id, result):
                self.completed_result = result
                return True

            def fail(self, *args):
                return "retry_wait"

        store = DependencyStore()
        received = {}

        def lead_adapter(job):
            received["dependency_evidence"] = job.get("dependency_evidence")
            return {"verified": True, "evidence_ref": "lead:completed"}

        worker = CoordinatorWorker(store=store, adapters={"knowledge": lead_adapter})
        with patch("greenco_worker_notes.record_note"):
            result = worker._dispatch_claimed({
                "work_order_id": "00000000-0000-4000-8000-000000000002",
                "domain": "knowledge", "objective": "Use helper evidence",
                "attempts": 1, "max_attempts": 3, "payload": {},
                "dependencies": ["00000000-0000-4000-8000-000000000001"],
            })
        self.assertEqual(result["completed"], 1)
        self.assertEqual(
            received["dependency_evidence"][0]["support_report"]["support_ai_id"],
            "greenco-librarian-clone",
        )
        self.assertEqual(
            store.completed_result["dependency_evidence"][0]["evidence_ref"],
            "helper:evidence",
        )

    def test_claim_next_requires_fresh_heartbeat_and_returns_dependencies(self):
        from contextlib import contextmanager
        statements = []
        row = {
            "work_order_id": "00000000-0000-4000-8000-000000000002",
            "domain": "support", "objective": "Support review", "priority": 50,
            "payload": {"ai_id": "greenco-librarian-clone"},
            "required_capabilities": ["shared_knowledge_review", "reasoning_support", "role_capability_review"],
            "dependencies": [], "attempts": 1, "max_attempts": 3, "lease_owner": "worker",
        }

        class Cursor:
            def fetchall(self):
                return []

            def fetchone(self):
                return row

        class Connection:
            def execute(self, sql, args=None):
                statements.append(sql)
                return Cursor()

        @contextmanager
        def connection():
            yield Connection()

        with patch("coordinator_work_orders.database.connection", side_effect=connection):
            claimed = PostgresWorkOrderStore().claim_next(
                "worker", ["support"], service_scope="clone",
                capabilities_by_domain={"support": [
                    "shared_knowledge_review", "reasoning_support", "role_capability_review"
                ]},
                minimum_capabilities_by_domain={"support": [
                    "shared_knowledge_review", "reasoning_support"
                ]},
            )
        claim_sql = next(sql for sql in statements if "RETURNING q.work_order_id" in sql)
        self.assertIn("ai.last_seen_at >= NOW() - INTERVAL '300 seconds'", claim_sql)
        self.assertIn("q.dependencies", claim_sql)
        self.assertEqual(claimed["dependencies"], [])

    def test_generic_work_order_without_declared_capabilities_is_not_claimed(self):
        row = job(80, 1, domain="general")
        store = MemoryStore([row])
        worker = CoordinatorWorker(
            store=store,
            adapters={"software": lambda item: {"verified": True, "evidence_ref": "synthetic://test"}},
        )
        self.assertEqual(worker.run_once()["claimed"], 0)
        self.assertEqual(row["status"], "queued")

    def test_approval_blocked_jobs_are_not_claimed(self):
        row = job(100, 1, requires_approval=True)
        store = MemoryStore([row])
        worker = CoordinatorWorker(store=store, adapters={"software": lambda item: {"verified": True}})
        self.assertEqual(worker.run_once()["claimed"], 0)
        self.assertEqual(row["status"], "queued")

    def test_dependencies_must_be_ready(self):
        row = job(90, 1, dependencies_ready=False)
        store = MemoryStore([row])
        worker = CoordinatorWorker(store=store, adapters={"software": lambda item: {"verified": True}})
        self.assertEqual(worker.run_once()["claimed"], 0)

    def test_unverified_adapter_result_is_retried(self):
        row = job(50, 1)
        store = MemoryStore([row])
        worker = CoordinatorWorker(store=store, adapters={"software": lambda item: {"verified": False}})
        result = worker.run_once()
        self.assertEqual(result["retried"], 1)
        self.assertEqual(row["status"], "retry_wait")

    def test_only_registered_domains_are_claimed(self):
        row = job(50, 1, domain="video")
        store = MemoryStore([row])
        worker = CoordinatorWorker(store=store, adapters={"software": lambda item: {"verified": True}})
        self.assertEqual(worker.run_once()["claimed"], 0)
        self.assertEqual(row["status"], "queued")

    def test_concurrency_bounds_are_validated(self):
        with self.assertRaises(WorkOrderError):
            CoordinatorWorker(store=MemoryStore([]), adapters={}, max_concurrency=0)

    def test_non_knowledge_work_receives_direct_librarian_context_without_extra_queue(self):
        row = job(50, 1)
        store = MemoryStore([row])
        observed = {}
        context = {
            "ai_id": "greenco-fix-coding-ai",
            "knowledge_state": "drawn",
            "retrieval_mode": "postgres_full_text",
            "results": [{"title": "Secure coding guide"}],
            "result_count": 1,
            "authority": "reference_only",
        }

        def adapter(item):
            observed["top_level"] = item.get("knowledge_context", {})
            observed["payload"] = item.get("payload", {}).get("shared_knowledge_context", {})
            return {"verified": True, "evidence_ref": "test-result"}

        with patch("greenco_knowledge_client.retrieve_for_domain", return_value=context) as retrieve:
            worker = CoordinatorWorker(store=store, adapters={"software": adapter})
            result = worker.run_once()
        self.assertEqual(result["completed"], 1)
        self.assertEqual(observed["top_level"], context)
        self.assertEqual(observed["payload"], context)
        retrieve.assert_called_once_with(
            "software", "synthetic test", requested_ai_id=None,
            jurisdiction_code=None, limit=5, queue_gaps=True,
        )
        self.assertNotIn("knowledge_draw_work_order", store.rows[0]["result"])

    @patch("greenco_knowledge_client.retrieve_for_domain", side_effect=RuntimeError("librarian unavailable"))
    def test_librarian_outage_is_recorded_without_blocking_specialist_task(self, retrieve):
        observed = {}
        row = job(50, 1)
        store = MemoryStore([row])

        def adapter(item):
            observed["knowledge_context"] = item.get("knowledge_context")
            observed["payload_context"] = item.get("payload", {}).get("shared_knowledge_context")
            return {"verified": True, "evidence_ref": "test-result"}

        worker = CoordinatorWorker(store=store, adapters={"software": adapter})
        result = worker.run_once()
        self.assertEqual(result["completed"], 1)
        self.assertEqual(observed["knowledge_context"]["knowledge_state"], "unavailable")
        self.assertEqual(observed["knowledge_context"]["error_code"], "RuntimeError")
        self.assertEqual(observed["payload_context"]["knowledge_state"], "unavailable")
        retrieve.assert_called_once()

    @patch("coordinator_work_orders.enqueue_work_order")
    @patch("greenco_knowledge_client.retrieve_for_domain")
    def test_post_task_knowledge_followup_is_opt_in(self, retrieve, enqueue):
        retrieve.return_value = {
            "knowledge_state": "drawn", "retrieval_mode": "postgres_full_text",
            "results": [], "result_count": 0, "authority": "reference_only",
        }
        enqueue.return_value = {"work_order_id": "librarian-followup", "status": "queued"}
        row = job(50, 1, payload={"request_knowledge_followup": True})
        store = MemoryStore([row])
        worker = CoordinatorWorker(
            store=store,
            adapters={"software": lambda item: {"verified": True, "evidence_ref": "test-result"}},
        )
        result = worker.run_once()
        self.assertEqual(result["completed"], 1)
        self.assertEqual(store.rows[0]["result"]["knowledge_followup_work_order"]["work_order_id"], "librarian-followup")
        self.assertEqual(enqueue.call_args.kwargs["payload"]["operation"], "completion_draw")
        self.assertFalse(enqueue.call_args.kwargs["requires_approval"])

    @patch("coordinator_work_orders.enqueue_work_order")
    def test_librarian_work_does_not_recursively_queue_completion_draw(self, enqueue):
        row = job(50, 1, domain="knowledge", required_capabilities=[
            "filing_catalog_index", "filing_search_retrieval", "filing_request_intake"
        ])
        store = MemoryStore([row])
        worker = CoordinatorWorker(
            store=store,
            adapters={"knowledge": lambda item: {"verified": True, "evidence_ref": "index-result"}},
        )
        result = worker.run_once()
        self.assertEqual(result["completed"], 1)
        enqueue.assert_not_called()


    def test_legacy_master_worker_flag_cannot_enable_clone_worker(self):
        with patch.dict(os.environ, {
            "RENDER_SERVICE_ID": "srv-dc9j8jou01pc73a9sa10",
            "GREENCO_COORDINATOR_WORKER_ENABLED": "true",
            "GREENCO_CLONE_COORDINATOR_WORKER_ENABLED": "false",
        }):
            self.assertFalse(worker_enabled_by_environment())

    def test_clone_worker_requires_its_own_explicit_flag(self):
        with patch.dict(os.environ, {
            "RENDER_SERVICE_ID": "srv-dc9j8jou01pc73a9sa10",
            "GREENCO_COORDINATOR_WORKER_ENABLED": "false",
            "GREENCO_CLONE_COORDINATOR_WORKER_ENABLED": "true",
        }):
            self.assertTrue(worker_enabled_by_environment())

    def test_clone_worker_is_pinned_to_clone_work_order_scope(self):
        with patch.dict(os.environ, {"RENDER_SERVICE_ID": "srv-dc9j8jou01pc73a9sa10"}):
            store = PostgresWorkOrderStore()
            with patch.object(store, "claim_next", return_value=None) as claim:
                worker = CoordinatorWorker(store=store, adapters={"operations": lambda item: {"verified": True}})
                self.assertEqual(worker.service_scope, "clone")
                worker.run_once()
            self.assertEqual(claim.call_args.kwargs["service_scope"], "clone")

    def test_master_worker_has_a_distinct_work_order_scope(self):
        with patch.dict(os.environ, {"RENDER_SERVICE_ID": "srv-dc83l9tg1s2s738k9cfg"}):
            self.assertEqual(current_service_scope(), "master")
            store = PostgresWorkOrderStore()
            with patch.object(store, "claim_next", return_value=None) as claim:
                worker = CoordinatorWorker(store=store, adapters={"operations": lambda item: {"verified": True}})
                worker.run_once()
            self.assertEqual(claim.call_args.kwargs["service_scope"], "master")

    def test_new_clone_work_orders_are_tagged_with_clone_scope(self):
        with patch.dict(os.environ, {"RENDER_SERVICE_ID": "srv-dc9j8jou01pc73a9sa10"}):
            with patch("coordinator_work_orders.initialize"):
                with patch.object(PostgresWorkOrderStore, "enqueue", return_value={"status": "queued"}) as enqueue:
                    enqueue_work_order(
                        source="specialist_module", domain="operations",
                        objective="Clone-scoped synthetic work order",
                        idempotency_key="clone-scope-test-001",
                    )
            self.assertEqual(enqueue.call_args.args[0]["service_scope"], "clone")

if __name__ == "__main__":
    unittest.main()
