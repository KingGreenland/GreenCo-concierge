"""Behavioral tests for the adaptive coordinator v2 kernel."""
import unittest
from concurrent.futures import ThreadPoolExecutor

from adaptive_coordinator import (
    AdaptiveCoordinator, ConciergePolicy, CoordinatorError, TaskSpec,
    TaskState, WorkerState, BUILTIN_WORKER_PROFILES, execute_ready,
)


ALL_CAPS = frozenset().union(*(p.capabilities for p in BUILTIN_WORKER_PROFILES.values()))
ALL_PERMS = frozenset().union(*(p.permissions for p in BUILTIN_WORKER_PROFILES.values()))
ALL_ROLES = frozenset(BUILTIN_WORKER_PROFILES)


def policy(**overrides):
    values = dict(
        policy_version="concierge-policy-test-v1",
        allowed_roles=ALL_ROLES,
        allowed_capabilities=ALL_CAPS,
        allowed_permissions=ALL_PERMS,
        max_parallel_tasks=4,
        concierge_reserved_slots=1,
        adaptation_enabled=True,
        min_parallel_tasks=1,
        max_worker_instances=12,
    )
    values.update(overrides)
    return ConciergePolicy(**values)


def spec(objective="Build a bounded worker", **kwargs):
    values = dict(
        objective=objective, domain="software", source="master_concierge",
        requester="concierge", required_capabilities=frozenset({"code_write"}),
        requested_permissions=frozenset({"repo_read", "branch_write"}),
    )
    values.update(kwargs)
    return TaskSpec(**values)


class AdaptiveCoordinatorTests(unittest.TestCase):
    def setUp(self):
        self.coordinator = AdaptiveCoordinator(policy())
        self.code_worker = self.coordinator.register_worker("code_writer", "code-1")
        self.coordinator.activate_worker("code-1")

    def test_duplicate_request_is_suppressed(self):
        first, created = self.coordinator.enqueue(spec())
        second, created_again = self.coordinator.enqueue(spec())
        self.assertTrue(created)
        self.assertFalse(created_again)
        self.assertEqual(first.task_id, second.task_id)
        self.assertEqual(self.coordinator.snapshot()["tasks"]["queued"], 1)

    def test_explicit_idempotency_key_cannot_hide_different_payload(self):
        self.coordinator.enqueue(spec(idempotency_key="fixed-key"))
        with self.assertRaises(CoordinatorError):
            self.coordinator.enqueue(spec("Different objective", idempotency_key="fixed-key"))

    def test_intentional_repeat_requires_distinct_nonce(self):
        a, _ = self.coordinator.enqueue(spec())
        b, created = self.coordinator.enqueue(spec(run_nonce="repeat-2"))
        self.assertTrue(created)
        self.assertNotEqual(a.task_id, b.task_id)

    def test_coordinator_cannot_accept_concierge_lane(self):
        with self.assertRaises(CoordinatorError):
            self.coordinator.enqueue(spec(lane="concierge"))

    def test_permission_escalation_is_rejected(self):
        with self.assertRaises(CoordinatorError):
            self.coordinator.enqueue(spec(requested_permissions=frozenset({"payments_execute"})))

    def test_worker_creation_requires_concierge_role_grant(self):
        restricted = AdaptiveCoordinator(policy(allowed_roles=frozenset({"code_writer"})))
        with self.assertRaises(CoordinatorError):
            restricted.register_worker("operations")

    def test_worker_cannot_claim_task_outside_its_capabilities(self):
        task, _ = self.coordinator.enqueue(spec(required_capabilities=frozenset({"knowledge_index"})))
        self.assertIsNone(self.coordinator.claim("code-1"))
        self.assertEqual(task.state, TaskState.QUEUED)

    def test_concierge_capacity_is_reserved(self):
        c = self.coordinator
        c.register_worker("code_writer", "code-2")
        c.activate_worker("code-2")
        c.register_worker("code_writer", "code-3")
        c.activate_worker("code-3")
        tasks = [c.enqueue(spec(f"task-{i}"))[0] for i in range(4)]
        claimed = [c.claim(wid) for wid in ("code-1", "code-2", "code-3")]
        self.assertEqual(sum(x is not None for x in claimed), 3)
        self.assertEqual(sum(t.state == TaskState.RUNNING for t in tasks), 3)

    def test_resource_key_prevents_conflicting_parallel_claims(self):
        c = self.coordinator
        c.register_worker("code_writer", "code-2")
        c.activate_worker("code-2")
        a, _ = c.enqueue(spec("edit file A", resource_key="repo:path/A.py"))
        b, _ = c.enqueue(spec("edit file A again", resource_key="repo:path/A.py"))
        self.assertIsNotNone(c.claim("code-1"))
        self.assertIsNone(c.claim("code-2"))
        c.complete("code-1", a.task_id, {"verified": True})
        self.assertIsNotNone(c.claim("code-2"))
        self.assertEqual(b.state, TaskState.RUNNING)

    def test_handoff_requires_authorized_active_recipient_and_completed_child(self):
        c = self.coordinator
        parent, _ = c.enqueue(spec("Design then implement"))
        claimed_parent = c.claim("code-1")
        self.assertEqual(parent.task_id, claimed_parent.task_id)
        # A designer is explicitly delegated only the capabilities it needs.
        c.profiles["program_designer"] = type(BUILTIN_WORKER_PROFILES["program_designer"])(
            "program_designer",
            frozenset({"architecture_design"}),
            frozenset({"repo_read"}),
        )
        child_spec = TaskSpec(
            objective="Design module boundaries", domain="software", source="coordinator",
            requester="concierge", required_capabilities=frozenset({"architecture_design"}),
            requested_permissions=frozenset({"repo_read"}), parent_task_id=parent.task_id,
        )
        handoff = c.create_handoff(parent.task_id, child_spec, "program_designer")
        c.profiles["quality_assurance"] = type(BUILTIN_WORKER_PROFILES["quality_assurance"])(
            "quality_assurance", frozenset({"architecture_design"}), frozenset({"repo_read"})
        )
        c.register_worker("quality_assurance", "qa-1")
        c.activate_worker("qa-1")
        self.assertIsNone(c.claim("qa-1"), "handoff child must be routed only to its designated role")
        c.register_worker("program_designer", "designer-1")
        c.activate_worker("designer-1")
        with self.assertRaises(CoordinatorError):
            c.acknowledge_handoff(handoff.handoff_id, "code-1")
        c.acknowledge_handoff(handoff.handoff_id, "designer-1")
        child = c.tasks[handoff.child_task_id]
        c.claim("designer-1")
        c.complete("designer-1", child.task_id, {"verified": True, "design_ref": "test-design"})
        c.resolve_handoff(handoff.handoff_id)
        self.assertEqual(handoff.state, "completed")
        self.assertEqual(parent.state, TaskState.RUNNING)

    def test_handoff_rejects_unapproved_role(self):
        task, _ = self.coordinator.enqueue(spec())
        self.coordinator.claim("code-1")
        child = TaskSpec("Write code", "software", "coordinator", "concierge")
        with self.assertRaises(CoordinatorError):
            self.coordinator.create_handoff(task.task_id, child, "unregistered_agent")

    def test_approval_required_task_never_claimed(self):
        task, _ = self.coordinator.enqueue(spec(requires_approval=True))
        self.assertEqual(task.state, TaskState.BLOCKED_APPROVAL)
        self.assertIsNone(self.coordinator.claim("code-1"))

    def test_retry_limit_is_enforced(self):
        task, _ = self.coordinator.enqueue(spec(max_attempts=1))
        self.coordinator.claim("code-1")
        self.coordinator.fail("code-1", task.task_id, "test_error", retry=True)
        self.assertEqual(task.state, TaskState.FAILED)
        with self.assertRaises(CoordinatorError):
            self.coordinator.retry(task.task_id)

    def test_adaptive_concurrency_decreases_after_failure_burst(self):
        c = self.coordinator
        c.register_worker("code_writer", "code-2")
        c.activate_worker("code-2")
        c.register_worker("code_writer", "code-3")
        c.activate_worker("code-3")
        for i in range(4):
            task, _ = c.enqueue(spec(f"failure-{i}"))
            wid = next(w for w in ("code-1", "code-2", "code-3") if c.workers[w].active_task_id is None)
            c.claim(wid)
            c.fail(wid, task.task_id, "synthetic_failure", retry=False)
        self.assertEqual(c.snapshot()["parallel_limit"], 3)
        self.assertLessEqual(c.snapshot()["parallel_limit"], c.policy.max_parallel_tasks)

    def test_policy_refresh_can_tighten_but_not_expand(self):
        tightened = policy(
            policy_version="v2-tightened",
            allowed_roles=frozenset({"code_writer"}),
            allowed_capabilities=BUILTIN_WORKER_PROFILES["code_writer"].capabilities,
            allowed_permissions=BUILTIN_WORKER_PROFILES["code_writer"].permissions,
            max_parallel_tasks=2,
            concierge_reserved_slots=0,
        )
        self.coordinator.refresh_policy(tightened)
        self.assertEqual(self.coordinator.snapshot()["parallel_limit"], 2)
        with self.assertRaises(CoordinatorError):
            self.coordinator.refresh_policy(policy(policy_version="v3-expanded"))

    def test_policy_refresh_cannot_expand_worker_or_reserved_capacity(self):
        c = self.coordinator
        broader_policies = [
            policy(policy_version="v2-more-workers", max_worker_instances=13),
            policy(policy_version="v2-less-reserved", concierge_reserved_slots=0),
            policy(policy_version="v2-higher-minimum", min_parallel_tasks=2),
        ]
        for candidate in broader_policies:
            with self.subTest(version=candidate.policy_version):
                with self.assertRaises(CoordinatorError):
                    c.refresh_policy(candidate)

    def test_policy_refresh_cannot_enable_adaptation_without_authorization(self):
        c = AdaptiveCoordinator(policy(adaptation_enabled=False))
        with self.assertRaises(CoordinatorError):
            c.refresh_policy(policy(policy_version="v2-enable-adaptation", adaptation_enabled=True))

    def test_worker_pause_drains_current_task(self):
        task, _ = self.coordinator.enqueue(spec())
        self.coordinator.claim("code-1")
        self.coordinator.pause_worker("code-1", drain=True)
        self.assertEqual(self.code_worker.state, WorkerState.DRAINING)
        with self.assertRaises(CoordinatorError):
            self.coordinator.activate_worker("code-1")
        self.coordinator.complete("code-1", task.task_id, {"verified": True})
        self.assertEqual(self.code_worker.state, WorkerState.PAUSED)


    def test_concurrent_claims_never_assign_one_task_twice(self):
        c = self.coordinator
        for index in range(5):
            wid = f"code-{index + 2}"
            c.register_worker("code_writer", wid)
            c.activate_worker(wid)
        task, _ = c.enqueue(spec("single exclusive task"))
        with ThreadPoolExecutor(max_workers=6) as pool:
            claims = list(pool.map(c.claim, ["code-1", "code-2", "code-3", "code-4", "code-5", "code-6"]))
        winners = [item for item in claims if item is not None]
        self.assertEqual(len(winners), 1)
        self.assertEqual(winners[0].task_id, task.task_id)

    def test_duplicate_handoff_reuses_child_and_records_lineage(self):
        c = self.coordinator
        parent, _ = c.enqueue(spec("Parent task"))
        c.claim("code-1")
        child_spec = TaskSpec(
            objective="Write the test plan", domain="software", source="coordinator",
            requester="concierge", required_capabilities=frozenset({"test_authoring"}),
            requested_permissions=frozenset({"repo_read", "branch_write"}),
        )
        first = c.create_handoff(parent.task_id, child_spec, "code_writer")
        second = c.create_handoff(parent.task_id, child_spec, "code_writer")
        self.assertEqual(first.child_task_id, second.child_task_id)
        self.assertEqual(second.state, "duplicate_reused")
        self.assertEqual(c.snapshot()["tasks"]["queued"], 1)


    def test_stale_worker_is_paused_and_task_returns_to_retry(self):
        now = [100.0]
        c = AdaptiveCoordinator(policy(), clock=lambda: now[0])
        worker = c.register_worker("code_writer", "clock-worker")
        c.activate_worker(worker.worker_id)
        task, _ = c.enqueue(spec("Recover after interruption"))
        c.claim(worker.worker_id)
        now[0] = 250.0
        stale = c.sweep_stale_workers(stale_after_seconds=90)
        self.assertEqual(stale, ["clock-worker"])
        self.assertEqual(worker.state, WorkerState.PAUSED)
        self.assertEqual(task.state, TaskState.RETRY_WAIT)
        c.resume_worker(worker.worker_id)
        self.assertEqual(worker.generation, 2)
        self.assertEqual(worker.state, WorkerState.ACTIVE)

    def test_policy_tightening_revokes_worker_and_releases_active_task(self):
        task, _ = self.coordinator.enqueue(spec("Must not survive authority revocation"))
        self.coordinator.claim("code-1")
        tightened = policy(
            policy_version="v2-no-code-writer",
            allowed_roles=frozenset({"program_designer"}),
            allowed_capabilities=BUILTIN_WORKER_PROFILES["program_designer"].capabilities,
            allowed_permissions=BUILTIN_WORKER_PROFILES["program_designer"].permissions,
            max_parallel_tasks=2,
            concierge_reserved_slots=0,
        )
        self.coordinator.refresh_policy(tightened)
        self.assertEqual(self.code_worker.state, WorkerState.PAUSED)
        self.assertEqual(task.state, TaskState.RETRY_WAIT)
        with self.assertRaises(CoordinatorError):
            self.coordinator.complete("code-1", task.task_id, {"verified": True})

    def test_stop_worker_drains_active_task_then_stops(self):
        task, _ = self.coordinator.enqueue(spec("Drain then stop"))
        self.coordinator.claim("code-1")
        self.coordinator.stop_worker("code-1", drain=True)
        self.assertEqual(self.code_worker.state, WorkerState.DRAINING)
        self.coordinator.complete("code-1", task.task_id, {"verified": True})
        self.assertEqual(self.code_worker.state, WorkerState.STOPPED)

    def test_worker_id_cannot_be_rebound_to_another_role(self):
        with self.assertRaises(CoordinatorError):
            self.coordinator.register_worker("librarian", "code-1")


    def test_execute_ready_runs_multiple_delegated_tasks_in_parallel(self):
        c = self.coordinator
        for index in (2, 3):
            wid = f"parallel-{index}"
            c.register_worker("code_writer", wid)
            c.activate_worker(wid)
        for index in range(3):
            c.enqueue(spec(f"parallel task {index}", run_nonce=f"parallel-{index}"))
        result = execute_ready(
            c,
            {"code_writer": lambda task: {"verified": True, "task_ref": task.task_id}},
            ["code-1", "parallel-2", "parallel-3"],
            max_batch=3,
        )
        self.assertEqual(result, {"claimed": 3, "completed": 3, "failed": 0})
        self.assertEqual(c.snapshot()["tasks"]["completed"], 3)

    def test_adaptive_concurrency_increases_after_stable_success(self):
        c = self.coordinator
        c._parallel_limit = 2
        for index in range(4):
            task, _ = c.enqueue(spec(f"successful task {index}", run_nonce=f"success-{index}"))
            c.claim("code-1")
            c.complete("code-1", task.task_id, {"verified": True})
        self.assertEqual(c.snapshot()["parallel_limit"], 3)
        self.assertLessEqual(c.snapshot()["parallel_limit"], c.policy.max_parallel_tasks)

    def test_events_capture_worker_task_and_duplicate_lifecycle(self):
        task, _ = self.coordinator.enqueue(spec())
        self.coordinator.enqueue(spec())
        self.coordinator.claim("code-1")
        self.coordinator.complete("code-1", task.task_id, {"verified": True})
        kinds = [event["type"] for event in self.coordinator.events]
        self.assertIn("worker_registered", kinds)
        self.assertIn("task_created", kinds)
        self.assertIn("duplicate_task_suppressed", kinds)
        self.assertIn("task_claimed", kinds)
        self.assertIn("task_completed", kinds)


if __name__ == "__main__":
    unittest.main()
