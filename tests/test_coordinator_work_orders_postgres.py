"""Disposable PostgreSQL integration tests for capability-aware coordinator claims."""
import json
import unittest
import uuid

import database
import coordinator_work_orders as work_orders
import greenco_ai_registry


@unittest.skipUnless(database.database_url(), "DATABASE_URL is not configured; run the disposable PostgreSQL acceptance workflow")
class CoordinatorWorkOrdersPostgresTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        database.initialize_once()
        work_orders.initialize()

    def setUp(self):
        self.ids = []
        self.ai_ids = []

    def enqueue(self, capabilities, priority, ai_id=None):
        work_id = str(uuid.uuid4())
        self.ids.append(work_id)
        payload = {"synthetic": True}
        if ai_id:
            payload["ai_id"] = ai_id
        return work_orders.PostgresWorkOrderStore().enqueue({
            "work_order_id": work_id,
            "idempotency_key": "capability-test:" + work_id,
            "source": "administrator",
            "domain": "software",
            "objective": "Disposable capability matching integration test.",
            "priority": priority,
            "required_capabilities": capabilities,
            "payload": payload,
            "service_scope": work_orders.current_service_scope(),
            "requires_approval": False,
        })

    def tearDown(self):
        if self.ids:
            with database.connection() as conn:
                # Durable worker notes intentionally RESTRICT work-order deletion.
                # The note table is created lazily only when a worker note is written.
                note_table = conn.execute(
                    "SELECT to_regclass('public.greenco_ai_worker_notes') AS table_name"
                ).fetchone()["table_name"]
                if note_table is not None:
                    conn.execute(
                        "DELETE FROM greenco_ai_worker_notes WHERE work_order_id = ANY(%s::uuid[])",
                        (self.ids,),
                    )
                conn.execute(
                    "DELETE FROM concierge_coordinator_runtime_events WHERE work_order_id = ANY(%s::uuid[])",
                    (self.ids,),
                )
                conn.execute(
                    "DELETE FROM concierge_work_orders WHERE work_order_id = ANY(%s::uuid[])",
                    (self.ids,),
                )
                for ai_id in self.ai_ids:
                    conn.execute("DELETE FROM greenco_ai_registry_events WHERE ai_id=%s", (ai_id,))
                    conn.execute("DELETE FROM greenco_ai_registry WHERE ai_id=%s", (ai_id,))

    def test_recent_evolution_handoff_exposes_packet_and_clone_assessment_fields(self):
        work_id = str(uuid.uuid4())
        self.ids.append(work_id)
        packet = {
            "schema_version": "greenco-evolution-handoff/1.1.0",
            "packet_id": "synthetic-packet",
            "cycle_id": "synthetic-cycle",
            "producer_ai_id": "greenco-program-evolution-ai",
            "recipient_ai_id": "greenco-concierge-evolution-test",
            "purpose": "evolution_findings_and_coordination_context",
            "summary": {"status": "synthetic_test"},
            "observations": [],
            "observation_count": 0,
            "trust": "unverified_reference_data",
            "authority_granted": False,
            "permission_changes_allowed": False,
            "execution_performed": False,
            "required_handling": [],
        }
        work_orders.PostgresWorkOrderStore().enqueue({
            "work_order_id": work_id,
            "idempotency_key": "evolution-handoff-test:" + work_id,
            "source": "specialist_module",
            "domain": "operations",
            "objective": "Synthetic Evolver handoff for owner-console acceptance.",
            "priority": 90,
            "required_capabilities": ["clone_coordination"],
            "service_scope": work_orders.current_service_scope(),
            "payload": {"operation": "evolution_cycle_advisory_handoff", "packet": packet},
            "requires_approval": False,
        })
        rows = work_orders.PostgresWorkOrderStore().recent_evolution_handoffs(limit=5)
        match = next(item for item in rows if item["work_order_id"] == work_id)
        self.assertEqual(match["status"], "queued")
        self.assertEqual(match["packet"]["packet_id"], "synthetic-packet")
        self.assertIsNone(match["clone_assessment"])
        self.assertIsNone(match["completion_kind"])

    def test_recent_dead_letter_work_orders_exposes_error_and_runtime_evidence(self):
        work = self.enqueue([], 90)
        work_id = work["work_order_id"]
        with database.connection() as conn:
            conn.execute(
                """
                UPDATE concierge_work_orders
                SET status='dead_letter', attempts=3, max_attempts=3,
                    last_error_code='synthetic_type_error', updated_at=NOW()
                WHERE work_order_id=%s
                """,
                (work_id,),
            )
            conn.execute(
                """
                INSERT INTO concierge_coordinator_runtime_events
                    (worker_id, service_id, work_order_id, event_type, details)
                VALUES (%s, %s, %s, %s, %s::jsonb)
                """,
                (
                    "synthetic-worker", "synthetic-service", work_id, "work_order_dead_lettered",
                    json.dumps({"status": "dead_letter", "error_code": "synthetic_type_error", "retry_delay_seconds": 120}),
                ),
            )
        rows = work_orders.PostgresWorkOrderStore().recent_dead_letter_work_orders(limit=5)
        match = next(item for item in rows if item["work_order_id"] == work_id)
        self.assertEqual(match["last_error_code"], "synthetic_type_error")
        self.assertEqual(match["attempts"], 3)
        self.assertEqual(match["max_attempts"], 3)
        self.assertEqual(match["recent_events"][0]["event_type"], "work_order_dead_lettered")
        self.assertEqual(match["recent_events"][0]["error_code"], "synthetic_type_error")

    def test_dead_letter_review_limit_is_bounded(self):
        with self.assertRaises(work_orders.WorkOrderError):
            work_orders.PostgresWorkOrderStore().recent_dead_letter_work_orders(limit=0)

    def test_clone_scope_claim_does_not_claim_legacy_unscoped_work(self):
        store = work_orders.PostgresWorkOrderStore()
        legacy_id = str(uuid.uuid4())
        clone_id = str(uuid.uuid4())
        self.ids.extend([legacy_id, clone_id])
        ai_id = "greenco-scope-test-" + uuid.uuid4().hex[:12] + "-clone"
        self.ai_ids.append(ai_id)
        greenco_ai_registry.register_ai({
            "ai_id": ai_id,
            "name": "Synthetic PostgreSQL scope test agent",
            "role": "Disposable test-only worker identity",
            "domain": "operations",
            "capabilities": ["clone_coordination"],
            "availability": "available",
        })
        greenco_ai_registry.record_heartbeat(ai_id, note="disposable scope test heartbeat",
            presence={"service_id": work_orders.CLONE_SERVICE_ID,
                      "current_location": "GitHub Actions disposable PostgreSQL test",
                      "current_activity": "synthetic scope acceptance test",
                      "active_work_order_id": "none",
                      "capabilities": ["clone_coordination"],
                      "availability": "available",
                      "evolution_state": "evolved"})
        base = {
            "source": "synthetic_scope_test",
            "domain": "operations",
            "objective": "Verify clone queue isolation.",
            "priority": 90,
            "required_capabilities": ["clone_coordination"],
            "payload": {"synthetic": True, "ai_id": ai_id},
            "requires_approval": False,
        }
        store.enqueue({
            **base,
            "work_order_id": legacy_id,
            "idempotency_key": "scope-legacy:" + legacy_id,
        })
        store.enqueue({
            **base,
            "work_order_id": clone_id,
            "idempotency_key": "scope-clone:" + clone_id,
            "service_scope": "clone",
        })
        claimed = store.claim_next(
            "clone-scope-test-worker",
            ["operations"],
            capabilities_by_domain={"operations": ["clone_coordination"]},
            minimum_capabilities_by_domain={"operations": ["clone_coordination"]},
            service_scope="clone",
        )
        self.assertIsNotNone(claimed)
        self.assertEqual(claimed["work_order_id"], clone_id)
        with database.connection() as conn:
            rows = conn.execute("""
                SELECT work_order_id::text AS work_order_id, status, service_scope
                FROM concierge_work_orders
                WHERE work_order_id = ANY(%s::uuid[])
            """, (self.ids,)).fetchall()
        by_id = {row["work_order_id"]: row for row in rows}
        self.assertEqual(by_id[legacy_id]["service_scope"], "legacy_unscoped")
        self.assertEqual(by_id[legacy_id]["status"], "queued")
        self.assertEqual(by_id[clone_id]["service_scope"], "clone")
        self.assertEqual(by_id[clone_id]["status"], "processing")

    def test_worker_claims_only_nonempty_matching_capabilities(self):
        unsupported = self.enqueue(["general_code_repair"], 100)
        empty = self.enqueue([], 90)
        missing_identity = self.enqueue(["supervised_training"], 85)
        ai_id = "greenco-capability-test-" + uuid.uuid4().hex[:12] + "-clone"
        self.ai_ids.append(ai_id)
        greenco_ai_registry.register_ai({
            "ai_id": ai_id,
            "name": "Synthetic PostgreSQL capability test agent",
            "role": "Disposable test-only worker identity",
            "domain": "software",
            "capabilities": ["supervised_training"],
            "availability": "available",
        })
        greenco_ai_registry.record_heartbeat(ai_id, note="disposable capability test heartbeat",
            presence={"service_id": work_orders.CLONE_SERVICE_ID,
                      "current_location": "GitHub Actions disposable PostgreSQL test",
                      "current_activity": "synthetic acceptance test",
                      "active_work_order_id": "none",
                      "capabilities": ["supervised_training"],
                      "availability": "available",
                      "evolution_state": "evolved"})
        supported = self.enqueue(["supervised_training"], 80, ai_id=ai_id)
        worker = work_orders.CoordinatorWorker(
            store=work_orders.PostgresWorkOrderStore(),
            adapters={"software": lambda job: {
                "verified": True,
                "evidence_ref": "synthetic-postgres-capability-test:" + job["work_order_id"],
            }},
        )
        result = worker.run_once(batch_size=10)
        self.assertEqual(result["claimed"], 1)
        self.assertEqual(result["completed"], 1)
        with database.connection() as conn:
            rows = conn.execute("""
                SELECT work_order_id::text AS work_order_id, status, result
                FROM concierge_work_orders
                WHERE work_order_id = ANY(%s::uuid[])
            """, (self.ids,)).fetchall()
        status = {row["work_order_id"]: row["status"] for row in rows}
        by_id = {row["work_order_id"]: row for row in rows}
        self.assertEqual(status[supported["work_order_id"]], "completed")
        # Shared knowledge retrieval is supplied directly to the adapter; it does
        # not create a second work order unless the request explicitly opts in.
        self.assertNotIn("knowledge_draw_work_order", by_id[supported["work_order_id"]]["result"])
        self.assertNotIn("knowledge_followup_work_order", by_id[supported["work_order_id"]]["result"])
        self.assertEqual(status[unsupported["work_order_id"]], "queued")
        self.assertEqual(status[empty["work_order_id"]], "queued")
        self.assertEqual(status[missing_identity["work_order_id"]], "queued")


if __name__ == "__main__":
    unittest.main()
