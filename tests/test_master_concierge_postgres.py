import os
import unittest
from unittest.mock import patch
from uuid import uuid4

import database
import master_concierge


@unittest.skipUnless(os.environ.get("DATABASE_URL"), "PostgreSQL test database is not configured")
class MasterConciergePostgresTests(unittest.TestCase):
    def test_exhausted_coordinator_attempts_escalate_to_master_review(self):
        message = "Master retry exhaustion " + uuid4().hex
        with patch.dict(os.environ, {"MASTER_TASK_STORE_ENABLED": "true"}):
            package = master_concierge.orchestrate(message, {"status": "ok"})
            task_id = package["task_id"]
            try:
                for attempt in range(1, master_concierge.MAX_ATTEMPTS + 1):
                    worker = "retry-worker-" + str(attempt)
                    stage = master_concierge.claim_next_stage("intake", worker)
                    self.assertIsNotNone(stage)
                    expected = "failed" if attempt == master_concierge.MAX_ATTEMPTS else "staged"
                    self.assertEqual(
                        master_concierge.fail_stage(task_id, "intake", worker, "controlled retry test"),
                        expected,
                    )
                record = master_concierge.get_task(task_id)
                self.assertEqual(record["status"], "needs_review")
                intake = next(stage for stage in record["stages"] if stage["coordinator"] == "intake")
                self.assertEqual(intake["status"], "failed")
            finally:
                with database.connection() as conn:
                    conn.execute("DELETE FROM master_concierge_tasks WHERE task_id = %s", (task_id,))


    def test_persistent_queue_workload_limit_failover_and_completion(self):
        marker = uuid4().hex
        message = "Master queue integration " + marker
        with patch.dict(os.environ, {"MASTER_TASK_STORE_ENABLED": "true"}):
            package = master_concierge.orchestrate(message, {"status": "ok", "message": "Test response"})
            task_id = package["task_id"]
            try:
                self.assertTrue(package["task_store"]["persisted"])
                self.assertTrue(package["capabilities"]["cross_request_workload_tracking"])

                first = master_concierge.claim_next_stage("intake", "worker-a")
                self.assertIsNotNone(first)
                self.assertEqual(first["task_id"], task_id)
                # A second worker cannot exceed the coordinator's one-task limit.
                self.assertIsNone(master_concierge.claim_next_stage("intake", "worker-b"))

                # Expire a worker lease; a different worker must be able to take over.
                with database.connection() as conn:
                    conn.execute("""
                        UPDATE master_concierge_task_stages
                        SET lease_until = NOW() - INTERVAL '1 second'
                        WHERE task_id = %s AND coordinator = 'intake'
                    """, (task_id,))
                reassigned = master_concierge.claim_next_stage("intake", "worker-b")
                self.assertIsNotNone(reassigned)
                self.assertEqual(reassigned["task_id"], task_id)
                self.assertTrue(master_concierge.complete_stage(
                    task_id, "intake", "worker-b", {"review_status": "accepted"}
                ))

                # An explicit coordinator failure requeues only that stage.
                research = master_concierge.claim_next_stage("research", "worker-a")
                self.assertIsNotNone(research)
                self.assertEqual(
                    master_concierge.fail_stage(task_id, "research", "worker-a", "simulated worker failure"),
                    "staged",
                )
                reassigned_research = master_concierge.claim_next_stage("research", "worker-b")
                self.assertIsNotNone(reassigned_research)
                self.assertTrue(master_concierge.complete_stage(
                    task_id, "research", "worker-b", {"review_status": "test_completed"}
                ))

                for coordinator in ("safety", "synthesis"):
                    stage = master_concierge.claim_next_stage(coordinator, "worker-b")
                    self.assertIsNotNone(stage)
                    self.assertEqual(stage["task_id"], task_id)
                    self.assertTrue(master_concierge.complete_stage(
                        task_id, coordinator, "worker-b", {"review_status": "test_completed"}
                    ))

                record = master_concierge.get_task(task_id)
                self.assertEqual(record["status"], "completed")
                self.assertEqual(len(record["stages"]), 4)
                self.assertTrue(all(stage["status"] == "completed" for stage in record["stages"]))
                metrics = {row["coordinator"]: row for row in master_concierge.coordinator_performance()}
                self.assertGreaterEqual(metrics["research"]["failed_count"], 1)
                self.assertGreaterEqual(metrics["intake"]["completed_count"], 1)
                self.assertGreaterEqual(metrics["research"]["completed_count"], 1)
            finally:
                with database.connection() as conn:
                    conn.execute("DELETE FROM master_concierge_tasks WHERE task_id = %s", (task_id,))


if __name__ == "__main__":
    unittest.main()
