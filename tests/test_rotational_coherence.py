"""Deterministic virtual acceptance tests for Concierge coordinator rotation.

This is a simulation only: it performs no network calls, external dispatch,
account access, email, payments, deployment, or production mutations.
"""
from dataclasses import dataclass, field
import unittest


@dataclass
class Coordinator:
    name: str
    domains: set
    workload_limit: int
    available: bool = True
    active: int = 0
    assigned: int = 0
    completed: int = 0
    failed: int = 0


@dataclass
class Task:
    task_id: str
    domain: str
    payload: dict
    status: str = "queued"
    assigned_to: str = ""
    handoffs: int = 0


class MasterMatrix:
    """Master-owned deterministic scheduler with bounded coordinator capacity."""

    def __init__(self, coordinators):
        self.master_id = "master-concierge"
        self.coordinators = {c.name: c for c in coordinators}
        self.tasks = {}
        self.audit = []
        self._rotation = {}

    def submit(self, task_id, domain, payload, actor="master-concierge"):
        if actor != self.master_id:
            raise PermissionError("Only Master Concierge may submit or dispatch matrix work.")
        if task_id in self.tasks:
            return self.tasks[task_id]
        task = Task(task_id=task_id, domain=domain, payload=dict(payload))
        self.tasks[task_id] = task
        self.audit.append(("task.accepted", task_id, self.master_id))
        return task

    def dispatch(self, task_id, actor="master-concierge"):
        if actor != self.master_id:
            raise PermissionError("Coordinator cannot assume Master authority.")
        task = self.tasks[task_id]
        if task.status == "completed":
            return task
        if task.status == "assigned":
            return task
        eligible = [
            c for c in self.coordinators.values()
            if c.available and task.domain in c.domains and c.active < c.workload_limit
        ]
        if not eligible:
            self.audit.append(("dispatch.deferred", task_id, self.master_id))
            return task
        eligible.sort(key=lambda c: (c.assigned, c.name))
        selected = eligible[0]
        selected.active += 1
        selected.assigned += 1
        task.status = "assigned"
        task.assigned_to = selected.name
        task.handoffs += 1
        self.audit.append(("task.handoff", task_id, selected.name))
        return task

    def complete(self, task_id, coordinator_name):
        task = self.tasks[task_id]
        if task.status != "assigned" or task.assigned_to != coordinator_name:
            raise ValueError("Only the assigned coordinator may complete this task.")
        coordinator = self.coordinators[coordinator_name]
        coordinator.active -= 1
        coordinator.completed += 1
        task.status = "completed"
        self.audit.append(("task.completed", task_id, coordinator_name))
        return task

    def failover(self, task_id, coordinator_name):
        task = self.tasks[task_id]
        coordinator = self.coordinators[coordinator_name]
        coordinator.available = False
        if task.status == "assigned" and task.assigned_to == coordinator_name:
            coordinator.active = max(0, coordinator.active - 1)
            coordinator.failed += 1
            task.status = "queued"
            task.assigned_to = ""
            self.audit.append(("task.requeued", task_id, coordinator_name))
        return self.dispatch(task_id)


class RotationalCoherenceTests(unittest.TestCase):
    def matrix(self):
        return MasterMatrix([
            Coordinator("research", {"research", "analysis"}, 2),
            Coordinator("engineering", {"engineering", "analysis"}, 2),
            Coordinator("operations", {"operations"}, 1),
        ])

    def test_master_retains_authority(self):
        matrix = self.matrix()
        with self.assertRaises(PermissionError):
            matrix.submit("unauthorized", "research", {}, actor="research")
        matrix.submit("authorized", "research", {})
        with self.assertRaises(PermissionError):
            matrix.dispatch("authorized", actor="research")
        self.assertEqual(matrix.master_id, "master-concierge")

    def test_rotation_respects_domains_and_records_handoffs(self):
        matrix = self.matrix()
        matrix.coordinators["engineering"].domains.add("research")
        assigned = []
        for number in range(6):
            task = matrix.submit(f"research-{number}", "research", {"sequence": number})
            matrix.dispatch(task.task_id)
            assigned.append(task.assigned_to)
            matrix.complete(task.task_id, task.assigned_to)
        self.assertEqual(set(assigned), {"research", "engineering"})
        self.assertLessEqual(abs(assigned.count("research") - assigned.count("engineering")), 1)
        self.assertEqual(len([event for event in matrix.audit if event[0] == "task.handoff"]), 6)
        self.assertTrue(all(t.status == "completed" for t in matrix.tasks.values()))

    def test_workload_limit_defers_extra_work_until_capacity_returns(self):
        matrix = self.matrix()
        first = matrix.submit("r1", "research", {})
        second = matrix.submit("r2", "research", {})
        third = matrix.submit("r3", "research", {})
        matrix.dispatch(first.task_id)
        matrix.dispatch(second.task_id)
        deferred = matrix.dispatch(third.task_id)
        self.assertEqual(deferred.status, "queued")
        self.assertEqual(matrix.coordinators["research"].active, 2)
        matrix.complete(first.task_id, "research")
        self.assertEqual(matrix.dispatch(third.task_id).status, "assigned")

    def test_duplicate_submission_and_dispatch_do_not_duplicate_work(self):
        matrix = self.matrix()
        original = matrix.submit("same-id", "research", {"value": 1})
        duplicate = matrix.submit("same-id", "research", {"value": 2})
        matrix.dispatch("same-id")
        matrix.dispatch("same-id")
        self.assertIs(original, duplicate)
        self.assertEqual(len(matrix.tasks), 1)
        self.assertEqual(original.handoffs, 1)

    def test_failed_coordinator_requeues_and_fails_over(self):
        matrix = self.matrix()
        matrix.coordinators["research"].domains.add("analysis")
        task = matrix.submit("analysis-1", "analysis", {})
        matrix.dispatch(task.task_id)
        first_owner = task.assigned_to
        replacement = matrix.failover(task.task_id, first_owner)
        self.assertEqual(replacement.status, "assigned")
        self.assertNotEqual(replacement.assigned_to, first_owner)
        self.assertEqual(replacement.handoffs, 2)
        self.assertIn(("task.requeued", task.task_id, first_owner), matrix.audit)

    def test_context_and_audit_trail_survive_multiple_handoffs(self):
        matrix = self.matrix()
        matrix.coordinators["research"].domains.add("analysis")
        matrix.coordinators["engineering"].domains.add("analysis")
        task = matrix.submit("context-1", "analysis", {"case": "preserve", "facts": [1, 2, 3]})
        matrix.dispatch(task.task_id)
        first_owner = task.assigned_to
        matrix.failover(task.task_id, first_owner)
        self.assertEqual(task.payload, {"case": "preserve", "facts": [1, 2, 3]})
        self.assertEqual(task.status, "assigned")
        self.assertEqual(task.handoffs, 2)
        self.assertEqual(sum(1 for e in matrix.audit if e[1] == "context-1"), 4)


if __name__ == "__main__":
    unittest.main()
