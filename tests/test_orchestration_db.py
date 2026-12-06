import os
import threading
import unittest
from concurrent.futures import ThreadPoolExecutor

import database
import orchestration


@unittest.skipUnless(os.environ.get("DATABASE_URL"), "requires disposable PostgreSQL integration job")
class OrchestrationPostgresIntegrationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        if not database.database_url():
            raise RuntimeError("DATABASE_URL is required for orchestration integration tests")
        with database.connection() as conn:
            conn.execute(
                "DROP TABLE IF EXISTS gc_task_events, gc_tasks, gc_workers, gc_resources, gc_runtime_heartbeats CASCADE"
            )
        orchestration._SCHEMA_READY = False
        orchestration.initialize()

    def setUp(self):
        with database.connection() as conn:
            conn.execute(
                "TRUNCATE gc_task_events, gc_tasks, gc_workers, gc_resources, gc_runtime_heartbeats RESTART IDENTITY CASCADE"
            )

    def enable_executor(self, worker_id):
        with database.connection() as conn:
            conn.execute(
                "UPDATE gc_workers SET executor_enabled=TRUE, status='active', heartbeat_at=NOW() WHERE worker_id=%s",
                (worker_id,),
            )

    def worker(self, name, role, capabilities, concurrency=1, tenant="greenco"):
        row = orchestration.register_worker(
            tenant, name, role, capabilities, max_concurrency=concurrency
        )
        return row["worker_id"]

    def test_worker_registration_creates_isolated_logical_workspace(self):
        worker = orchestration.register_worker(
            "greenco", "Research Worker", "research", ["research"]
        )
        self.assertEqual(worker["status"], "registered")
        self.assertFalse(worker["executor_enabled"])
        with database.connection() as conn:
            resource = conn.execute(
                "SELECT tenant_id, resource_kind, isolated, capacity, used_capacity FROM gc_resources WHERE resource_id=%s",
                (worker["resource_id"],),
            ).fetchone()
        self.assertEqual(resource["tenant_id"], "greenco")
        self.assertEqual(resource["resource_kind"], "worker_workspace")
        self.assertTrue(resource["isolated"])
        self.assertEqual(resource["capacity"], 1)
        self.assertEqual(resource["used_capacity"], 1)

    def test_shared_resource_capacity_is_reserved_atomically(self):
        resource = orchestration.register_resource(
            "greenco", "worker_pool", "one-worker capacity", capacity=1
        )
        first = orchestration.register_worker(
            "greenco", "Worker One", "coding", ["python"],
            resource_id=resource["resource_id"],
        )
        self.assertEqual(first["resource_id"], resource["resource_id"])
        with self.assertRaises(orchestration.OrchestrationError):
            orchestration.register_worker(
                "greenco", "Worker Two", "coding", ["python"],
                resource_id=resource["resource_id"],
            )

    def test_capability_routing_and_project_task_history(self):
        python_worker = self.worker("Python Worker", "coding", ["python"])
        research_worker = self.worker("Research Worker", "research", ["research"])
        self.enable_executor(python_worker)
        self.enable_executor(research_worker)

        python_task = orchestration.create_task(
            "greenco", "project-alpha", "Build parser", "Create parser",
            ["python"], priority=8,
        )
        research_task = orchestration.create_task(
            "greenco", "project-beta", "Review sources", "Research sources",
            ["research"], priority=7,
        )
        waiting_task = orchestration.create_task(
            "greenco", "project-gamma", "Create CAD model", "CAD request",
            ["cad"], priority=6,
        )

        assigned = orchestration.dispatch_queued_tasks("greenco")
        by_task = {item["task_id"]: item["assigned_worker_id"] for item in assigned}
        self.assertEqual(by_task[python_task["task_id"]], python_worker)
        self.assertEqual(by_task[research_task["task_id"]], research_worker)
        self.assertNotIn(waiting_task["task_id"], by_task)

        claimed = orchestration.claim_task(python_worker, python_task["task_id"])
        self.assertEqual(claimed["task_id"], python_task["task_id"])
        result = orchestration.finish_task(
            python_task["task_id"], python_worker, {"artifact": "parser.py"}
        )
        self.assertEqual(result["status"], "completed")
        history = orchestration.task_events(python_task["task_id"], "greenco")
        self.assertEqual(
            [event["event_type"] for event in history],
            ["created", "assigned", "started", "completed"],
        )

    def test_tenant_isolation_prevents_cross_tenant_routing(self):
        customer_worker = self.worker(
            "Customer Worker", "coding", ["python"], tenant="customer-2"
        )
        self.enable_executor(customer_worker)
        task = orchestration.create_task(
            "greenco", "project-green", "GreenCo task", "Private task",
            ["python"],
        )
        self.assertEqual(orchestration.dispatch_queued_tasks("greenco"), [])
        with database.connection() as conn:
            stored = conn.execute(
                "SELECT status, assigned_worker_id FROM gc_tasks WHERE task_id=%s",
                (task["task_id"],),
            ).fetchone()
        self.assertEqual(stored["status"], "queued")
        self.assertIsNone(stored["assigned_worker_id"])

    def test_concurrent_dispatch_respects_worker_capacity_and_unique_assignment(self):
        workers = [
            self.worker("Worker A", "general", ["python"], concurrency=2),
            self.worker("Worker B", "general", ["python"], concurrency=2),
        ]
        for worker_id in workers:
            self.enable_executor(worker_id)
        tasks = [
            orchestration.create_task(
                "greenco", "project-%02d" % i, "Task %02d" % i, "",
                ["python"], priority=5,
            )
            for i in range(10)
        ]

        barrier = threading.Barrier(4)

        def dispatch(_):
            barrier.wait()
            return orchestration.dispatch_queued_tasks("greenco", limit=10)

        with ThreadPoolExecutor(max_workers=4) as pool:
            results = list(pool.map(dispatch, range(4)))

        assigned_ids = [
            item["task_id"] for batch in results for item in batch
        ]
        # A second pass catches work deliberately skipped while another
        # transaction held worker row locks.
        while True:
            next_batch = orchestration.dispatch_queued_tasks("greenco", limit=10)
            if not next_batch:
                break
            assigned_ids.extend(item["task_id"] for item in next_batch)

        self.assertEqual(len(assigned_ids), len(set(assigned_ids)))
        self.assertLessEqual(len(assigned_ids), 4)
        self.assertTrue(set(assigned_ids).issubset({t["task_id"] for t in tasks}))
        with database.connection() as conn:
            counts = conn.execute(
                "SELECT worker_id, active_tasks, max_concurrency FROM gc_workers WHERE tenant_id='greenco'"
            ).fetchall()
        for row in counts:
            self.assertLessEqual(row["active_tasks"], row["max_concurrency"])

    def test_expired_leases_requeue_then_fail_after_retry_limit(self):
        worker_id = self.worker("Recovery Worker", "general", ["python"])
        self.enable_executor(worker_id)
        task = orchestration.create_task(
            "greenco", "project-recovery", "Recover me", "", ["python"],
            max_attempts=3,
        )
        for expected in ("queued", "queued", "failed"):
            assigned = orchestration.dispatch_queued_tasks("greenco", lease_seconds=1)
            self.assertTrue(assigned)
            with database.connection() as conn:
                conn.execute(
                    "UPDATE gc_tasks SET lease_expires_at=NOW() - INTERVAL '1 second' WHERE task_id=%s",
                    (task["task_id"],),
                )
            recovered = orchestration.recover_expired_tasks("greenco")
            self.assertEqual(recovered[0]["status"], expected)
        with database.connection() as conn:
            stored = conn.execute(
                "SELECT status, attempts, assigned_worker_id FROM gc_tasks WHERE task_id=%s",
                (task["task_id"],),
            ).fetchone()
        self.assertEqual(stored["status"], "failed")
        self.assertEqual(stored["attempts"], 3)
        self.assertIsNone(stored["assigned_worker_id"])

    def test_stale_worker_is_degraded_and_healthy_heartbeat_restores_registered_state(self):
        worker_id = self.worker("Heartbeat Worker", "general", ["python"])
        self.enable_executor(worker_id)
        with database.connection() as conn:
            conn.execute(
                "UPDATE gc_workers SET heartbeat_at=NOW() - INTERVAL '10 minutes' WHERE worker_id=%s",
                (worker_id,),
            )
        self.assertEqual(
            orchestration.monitor_stale_workers("greenco", stale_after_seconds=60),
            [worker_id],
        )
        with database.connection() as conn:
            status = conn.execute(
                "SELECT status FROM gc_workers WHERE worker_id=%s", (worker_id,)
            ).fetchone()["status"]
        self.assertEqual(status, "degraded")
        orchestration.heartbeat(worker_id, "greenco", "worker", "healthy")
        with database.connection() as conn:
            status = conn.execute(
                "SELECT status FROM gc_workers WHERE worker_id=%s", (worker_id,)
            ).fetchone()["status"]
        self.assertEqual(status, "active")


if __name__ == "__main__":
    unittest.main()
