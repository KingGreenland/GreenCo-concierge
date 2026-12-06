import threading
import unittest
from concurrent.futures import ThreadPoolExecutor

from orchestration import (
    OrchestrationError,
    WorkerCandidate,
    choose_worker,
    recovery_target_status,
    validate_capabilities,
)


class WorkerRoutingTests(unittest.TestCase):
    def worker(self, worker_id, active=0, maximum=1, caps=("python", "testing"),
               tenant="greenco", status="active"):
        return WorkerCandidate(worker_id, tenant, caps, status, active, maximum)

    def test_selects_least_loaded_capable_worker(self):
        candidates = [
            self.worker("busy", active=2, maximum=3),
            self.worker("light", active=0, maximum=2),
        ]
        selected = choose_worker(candidates, "greenco", ["python"])
        self.assertEqual(selected.worker_id, "light")

    def test_never_routes_across_tenants(self):
        candidates = [self.worker("other-tenant", tenant="customer-2")]
        self.assertIsNone(choose_worker(candidates, "greenco", ["python"]))

    def test_requires_all_capabilities(self):
        candidates = [self.worker("limited", caps=("python",))]
        self.assertIsNone(choose_worker(candidates, "greenco", ["python", "testing"]))

    def test_ignores_paused_or_full_workers(self):
        candidates = [
            self.worker("paused", status="paused"),
            self.worker("full", active=2, maximum=2),
        ]
        self.assertIsNone(choose_worker(candidates, "greenco", ["python"]))

    def test_capabilities_are_normalized_and_deduplicated(self):
        self.assertEqual(validate_capabilities([" Python ", "python", "Testing"]),
                         ["python", "testing"])

    def test_rejects_malformed_capability_input(self):
        with self.assertRaises(OrchestrationError):
            validate_capabilities("python")

    def test_registered_worker_without_executor_is_not_dispatchable(self):
        worker = self.worker("logical-only", active=0, maximum=1)
        object.__setattr__(worker, "executor_enabled", False)
        self.assertIsNone(choose_worker([worker], "greenco", ["python"]))

    def test_lease_recovery_retries_then_fails_at_limit(self):
        self.assertEqual(recovery_target_status(0, 3), "queued")
        self.assertEqual(recovery_target_status(1, 3), "queued")
        self.assertEqual(recovery_target_status(2, 3), "failed")

    def test_parallel_dispatch_never_exceeds_worker_capacity(self):
        lock = threading.Lock()
        worker = self.worker("single-slot", active=0, maximum=1)
        assignments = []

        def reserve(_):
            with lock:
                selected = choose_worker([worker], "greenco", ["python"])
                if selected is None:
                    assignments.append(False)
                    return
                assignments.append(True)
                # Simulate the database transaction's atomic active_tasks increment.
                object.__setattr__(worker, "active_tasks", worker.active_tasks + 1)

        with ThreadPoolExecutor(max_workers=12) as pool:
            list(pool.map(reserve, range(12)))

        self.assertEqual(sum(assignments), 1)
        self.assertLessEqual(worker.active_tasks, worker.max_concurrency)

    def test_two_projects_route_to_distinct_available_workers(self):
        workers = [
            self.worker("worker-python", caps=("python",), maximum=1),
            self.worker("worker-research", caps=("research",), maximum=1),
        ]
        project_tasks = [
            ("project-alpha", "task-alpha", ["python"]),
            ("project-beta", "task-beta", ["research"]),
        ]
        assignments = {}
        for project_id, task_id, required in project_tasks:
            selected = choose_worker(workers, "greenco", required)
            self.assertIsNotNone(selected)
            assignments[task_id] = (project_id, selected.worker_id)
            object.__setattr__(selected, "active_tasks", selected.active_tasks + 1)
        self.assertEqual(assignments["task-alpha"], ("project-alpha", "worker-python"))
        self.assertEqual(assignments["task-beta"], ("project-beta", "worker-research"))
        self.assertEqual(len({value[1] for value in assignments.values()}), 2)

    def test_independent_projects_keep_tenant_scopes_separate(self):
        workers = [
            self.worker("greenco-worker", tenant="greenco"),
            self.worker("customer-worker", tenant="customer-2"),
        ]
        self.assertEqual(choose_worker(workers, "greenco", ["python"]).worker_id,
                         "greenco-worker")
        self.assertEqual(choose_worker(workers, "customer-2", ["python"]).worker_id,
                         "customer-worker")


if __name__ == "__main__":
    unittest.main()
