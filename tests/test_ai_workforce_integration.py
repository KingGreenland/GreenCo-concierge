import secrets
import unittest

import database
from ai_workforce_store import (
    enqueue_work_item,
    list_matrix_entries,
    record_heartbeat,
    record_work_note,
    register_worker,
    requeue_expired_leases,
    route_next_task,
    transition_work_item,
)
from ai_workforce import UNIVERSAL_WORKER_RULES, WorkforceValidationError


class WorkforcePostgresIntegrationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        if not database.database_url():
            raise unittest.SkipTest("DATABASE_URL is not configured; PostgreSQL integration tests require CI database service")
        database.initialize()
        database.initialize()  # Verify schema initialization is repeatable/idempotent.

    def unique(self, prefix):
        return prefix + "-" + secrets.token_hex(6)

    def test_worker_work_table_matrix_and_task_flow(self):
        worker_id = self.unique("it-research")
        runtime_id = self.unique("proc")
        task_ref = self.unique("task")
        project_ref = self.unique("project")
        registered = register_worker(worker_id, "research_information")
        self.assertEqual(registered["work_contract"]["universal_logic"], list(UNIVERSAL_WORKER_RULES))
        self.assertIn("retain_citations_and_dates", registered["work_contract"]["specialization_logic"])
        record_heartbeat(worker_id, runtime_id, "test-1", "idle", 0)

        queued = enqueue_work_item(
            task_ref, "source_review", "research",
            project_ref=project_ref, input_ref="artifact://input", priority=80,
        )
        self.assertEqual(queued["status"], "queued")

        assigned = route_next_task("research")
        self.assertEqual(assigned["assigned_worker_id"], worker_id)
        self.assertEqual(assigned["status"], "assigned")

        running = transition_work_item(task_ref, worker_id, "running")
        self.assertEqual(running["status"], "running")
        completed = transition_work_item(
            task_ref, worker_id, "completed", result_ref="artifact://result"
        )
        self.assertEqual(completed["status"], "completed")

        note = record_work_note(
            worker_id, "research_summary", "Reviewed authoritative sources.",
            task_ref=task_ref, artifact_ref="artifact://summary",
            evidence_refs=["https://example.org/source"], project_ref=project_ref,
        )
        self.assertTrue(note["matrix_ref"].startswith("MTR-"))

        project_entries = list_matrix_entries(project_ref=project_ref, source_worker_id=worker_id)
        all_worker_entries = list_matrix_entries(source_worker_id=worker_id)
        self.assertEqual(len(project_entries), 1)
        self.assertGreaterEqual(len(all_worker_entries), 3)
        self.assertTrue(any(entry["entry_type"] == "task_completed" for entry in all_worker_entries))

        with database.connection() as conn:
            work_table = conn.execute(
                "SELECT COUNT(*) AS count FROM ai_worker_work_tables WHERE worker_id = %s",
                (worker_id,),
            ).fetchone()
            matrix_link = conn.execute(
                """
                SELECT COUNT(*) AS count
                FROM ai_worker_work_notes n
                JOIN ai_information_matrix_entries m ON m.id = n.matrix_entry_id
                JOIN ai_worker_work_tables t ON t.id = n.work_table_id
                WHERE t.worker_id = %s
                """,
                (worker_id,),
            ).fetchone()
            floor = conn.execute(
                "SELECT floor_status FROM ai_floor_registry WHERE floor_id = 'discovery'"
            ).fetchone()
        self.assertEqual(work_table["count"], 1)
        self.assertGreaterEqual(matrix_link["count"], 3)
        self.assertEqual(floor["floor_status"], "active")

    def test_standby_worker_cannot_heartbeat_or_receive_tasks(self):
        worker_id = self.unique("it-standby")
        task_ref = self.unique("task")
        register_worker(worker_id, "delivery_customer_support", lifecycle_status="standby")
        enqueue_work_item(task_ref, "delivery_package", "delivery")
        with self.assertRaises(ValueError):
            record_heartbeat(worker_id, self.unique("proc"), "test-1", "idle", 0)
        self.assertIsNone(route_next_task("delivery"))
        with database.connection() as conn:
            row = conn.execute(
                "SELECT status FROM ai_work_items WHERE task_ref = %s",
                (task_ref,),
            ).fetchone()
        self.assertEqual(row["status"], "queued")

    def test_worker_concurrency_cap_blocks_overassignment(self):
        worker_id = self.unique("it-cap")
        register_worker(worker_id, "requirements_planning")
        record_heartbeat(worker_id, self.unique("proc"), "test-1", "idle", 3)
        task_ref = self.unique("task")
        enqueue_work_item(task_ref, "requirements", "requirements")
        self.assertIsNone(route_next_task("requirements"))
        with database.connection() as conn:
            row = conn.execute(
                "SELECT status FROM ai_work_items WHERE task_ref = %s",
                (task_ref,),
            ).fetchone()
        self.assertEqual(row["status"], "queued")

    def test_expired_task_lease_is_requeued_with_history(self):
        worker_id = self.unique("it-recovery")
        task_ref = self.unique("task")
        register_worker(worker_id, "software_architecture")
        record_heartbeat(worker_id, self.unique("proc"), "test-1", "idle", 0)
        enqueue_work_item(task_ref, "architecture_review", "architecture")
        assigned = route_next_task("architecture")
        self.assertEqual(assigned["assigned_worker_id"], worker_id)
        with database.connection() as conn:
            conn.execute(
                "UPDATE ai_work_items SET lease_expires_at = NOW() - INTERVAL '1 second' WHERE task_ref = %s",
                (task_ref,),
            )
        self.assertEqual(requeue_expired_leases(), 1)
        with database.connection() as conn:
            row = conn.execute(
                "SELECT status, assigned_worker_id FROM ai_work_items WHERE task_ref = %s",
                (task_ref,),
            ).fetchone()
            event = conn.execute(
                """
                SELECT COUNT(*) AS count FROM ai_work_routing_events e
                JOIN ai_work_items t ON t.id = e.task_id
                WHERE t.task_ref = %s AND e.event_type = 'lease_expired_requeued'
                """,
                (task_ref,),
            ).fetchone()
        self.assertEqual(row["status"], "queued")
        self.assertIsNone(row["assigned_worker_id"])
        self.assertEqual(event["count"], 1)


if __name__ == "__main__":
    unittest.main()
