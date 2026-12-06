"""Disposable PostgreSQL integration tests for capability-aware coordinator claims."""
import unittest
import uuid
from unittest.mock import patch

import database
import coordinator_work_orders as work_orders


@unittest.skipUnless(database.database_url(), "DATABASE_URL is not configured; run the disposable PostgreSQL acceptance workflow")
class CoordinatorWorkOrdersPostgresTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        database.initialize_once()
        work_orders.initialize()

    def setUp(self):
        self.ids = []

    def enqueue(self, capabilities, priority):
        work_id = str(uuid.uuid4())
        self.ids.append(work_id)
        return work_orders.PostgresWorkOrderStore().enqueue({
            "work_order_id": work_id,
            "idempotency_key": "capability-test:" + work_id,
            "source": "administrator",
            "domain": "software",
            "objective": "Disposable capability matching integration test.",
            "priority": priority,
            "required_capabilities": capabilities,
            "payload": {"synthetic": True},
            "requires_approval": False,
        })

    def tearDown(self):
        if self.ids:
            with database.connection() as conn:
                conn.execute(
                    "DELETE FROM concierge_work_orders WHERE work_order_id = ANY(%s::uuid[])",
                    (self.ids,),
                )

    def test_worker_claims_only_nonempty_matching_capabilities(self):
        unsupported = self.enqueue(["general_code_repair"], 100)
        empty = self.enqueue([], 90)
        supported = self.enqueue(["supervised_training"], 80)
        worker = work_orders.CoordinatorWorker(
            store=work_orders.PostgresWorkOrderStore(),
            adapters={"software": lambda job: {
                "verified": True,
                "evidence_ref": "synthetic-postgres-capability-test:" + job["work_order_id"],
            }},
        )
        # This test isolates capability filtering; founder HOLD is tested separately.
        with patch("founder_runtime_guard.assert_execution_allowed"):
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
        result_payload = by_id[supported["work_order_id"]]["result"]
        self.assertEqual(
            result_payload["evidence_ref"],
            "synthetic-postgres-capability-test:" + supported["work_order_id"],
        )
        # A Librarian child is expected only when the preflight draw found a
        # genuine Matrix coverage gap. A Matrix-backed hit correctly creates none.
        handoff = result_payload.get("knowledge_draw_work_order")
        if handoff:
            self.ids.append(handoff["work_order_id"])
            self.assertEqual(handoff["status"], "queued")
            self.assertIsInstance(handoff["created_at"], str)
        self.assertEqual(status[unsupported["work_order_id"]], "queued")
        self.assertEqual(status[empty["work_order_id"]], "queued")


if __name__ == "__main__":
    unittest.main()
