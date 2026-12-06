"""Adaptive, permission-bounded coordinator core (v2).

This module is an orchestration kernel, not an autonomous authority. The Master
Concierge supplies the policy snapshot; this module can schedule only subordinate
work explicitly delegated to it. It cannot create permissions or mutate Concierge
work orders. Production persistence/AI adapters are injected at the boundary.
"""
from __future__ import annotations

from concurrent.futures import ThreadPoolExecutor, as_completed
from dataclasses import dataclass, field
from enum import Enum
import hashlib
import json
import threading
import time
import uuid
from typing import Any, Callable, Iterable


class CoordinatorError(ValueError):
    pass


class TaskState(str, Enum):
    QUEUED = "queued"
    RUNNING = "running"
    HANDOFF_PENDING = "handoff_pending"
    COMPLETED = "completed"
    BLOCKED_APPROVAL = "blocked_approval"
    RETRY_WAIT = "retry_wait"
    FAILED = "failed"
    CANCELLED = "cancelled"


class WorkerState(str, Enum):
    REGISTERED = "registered"
    ACTIVE = "active"
    DRAINING = "draining"
    PAUSED = "paused"
    STOPPED = "stopped"


@dataclass(frozen=True)
class ConciergePolicy:
    """Immutable authority snapshot issued by the Master Concierge."""
    policy_version: str
    allowed_roles: frozenset[str]
    allowed_capabilities: frozenset[str]
    allowed_permissions: frozenset[str]
    max_parallel_tasks: int = 8
    concierge_reserved_slots: int = 2
    adaptation_enabled: bool = True
    min_parallel_tasks: int = 1
    max_worker_instances: int = 24

    def __post_init__(self):
        if not self.policy_version:
            raise CoordinatorError("A Concierge policy version is required.")
        if not 1 <= self.min_parallel_tasks <= self.max_parallel_tasks <= 64:
            raise CoordinatorError("Invalid concurrency bounds.")
        if not 0 <= self.concierge_reserved_slots < self.max_parallel_tasks:
            raise CoordinatorError("Reserved Concierge slots must be below total capacity.")
        if not 1 <= self.max_worker_instances <= 128:
            raise CoordinatorError("Invalid worker instance limit.")


@dataclass(frozen=True)
class WorkerProfile:
    role: str
    capabilities: frozenset[str]
    permissions: frozenset[str]


# These are software worker profiles, not independent model instances.
BUILTIN_WORKER_PROFILES = {
    "code_writer": WorkerProfile("code_writer", frozenset({"code_write", "code_review", "test_authoring"}), frozenset({"repo_read", "branch_write"})),
    "program_designer": WorkerProfile("program_designer", frozenset({"architecture_design", "interface_design", "schema_design"}), frozenset({"repo_read"})),
    "research": WorkerProfile("research", frozenset({"research_synthesis", "source_assessment"}), frozenset({"knowledge_read"})),
    "quality_assurance": WorkerProfile("quality_assurance", frozenset({"test_execution", "regression_analysis"}), frozenset({"repo_read", "test_run"})),
    "librarian": WorkerProfile("librarian", frozenset({"knowledge_index", "knowledge_retrieval"}), frozenset({"knowledge_read", "knowledge_write"})),
    "operations": WorkerProfile("operations", frozenset({"runtime_observation", "health_diagnostics"}), frozenset({"metrics_read", "logs_read"})),
}


@dataclass
class WorkerRecord:
    worker_id: str
    role: str
    state: WorkerState
    capabilities: frozenset[str]
    permissions: frozenset[str]
    created_at: float
    last_seen_at: float
    active_task_id: str | None = None
    generation: int = 1
    stop_after_task: bool = False


@dataclass(frozen=True)
class TaskSpec:
    objective: str
    domain: str
    source: str
    requester: str
    priority: int = 50
    required_capabilities: frozenset[str] = frozenset()
    requested_permissions: frozenset[str] = frozenset()
    payload: dict[str, Any] = field(default_factory=dict)
    idempotency_key: str | None = None
    run_nonce: str | None = None
    requires_approval: bool = False
    parent_task_id: str | None = None
    resource_key: str | None = None
    lane: str = "delegated"
    max_attempts: int = 5


@dataclass
class TaskRecord:
    task_id: str
    spec: TaskSpec
    dedupe_key: str
    state: TaskState
    policy_version: str
    assigned_worker_id: str | None = None
    attempts: int = 0
    result: dict[str, Any] | None = None
    error_code: str | None = None
    created_at: float = field(default_factory=time.time)
    updated_at: float = field(default_factory=time.time)


@dataclass
class HandoffRecord:
    handoff_id: str
    parent_task_id: str
    child_task_id: str
    recipient_role: str
    contract_hash: str
    state: str = "pending"
    created_at: float = field(default_factory=time.time)
    acknowledged_at: float | None = None


def _canonical(value: Any) -> str:
    return json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False, default=str)


def _fingerprint(spec: TaskSpec) -> str:
    # Explicit nonce allows an intentional repeat without weakening default deduplication.
    material = {
        "requester": spec.requester,
        "source": spec.source,
        "domain": spec.domain,
        "objective": " ".join(spec.objective.casefold().split()),
        "payload": spec.payload,
        "parent_task_id": spec.parent_task_id,
        "run_nonce": spec.run_nonce,
        "required_capabilities": sorted(spec.required_capabilities),
        "requested_permissions": sorted(spec.requested_permissions),
        "requires_approval": spec.requires_approval,
        "priority": spec.priority,
        "resource_key": spec.resource_key,
        "max_attempts": spec.max_attempts,
    }
    return hashlib.sha256(_canonical(material).encode()).hexdigest()


class AdaptiveCoordinator:
    """Bounded scheduler, worker registry, handoff tracker and append-only audit log."""

    def __init__(self, policy: ConciergePolicy, profiles: dict[str, WorkerProfile] | None = None,
                 clock: Callable[[], float] = time.time):
        self.policy = policy
        self.profiles = dict(profiles or BUILTIN_WORKER_PROFILES)
        self.clock = clock
        self._lock = threading.RLock()
        self.tasks: dict[str, TaskRecord] = {}
        self.dedupe: dict[str, str] = {}
        self.workers: dict[str, WorkerRecord] = {}
        self.handoffs: dict[str, HandoffRecord] = {}
        self.events: list[dict[str, Any]] = []
        self._resource_locks: set[str] = set()
        self._parallel_limit = policy.max_parallel_tasks
        self._recent_outcomes: list[bool] = []

    def _event(self, kind: str, **details):
        self.events.append({"event_id": str(uuid.uuid4()), "at": self.clock(),
                            "type": kind, "details": details})

    def refresh_policy(self, policy: ConciergePolicy) -> None:
        """Replace authority only with a new Concierge-issued policy snapshot."""
        with self._lock:
            old = self.policy
            # A refresh may tighten authority. It cannot silently broaden it.
            if not policy.allowed_roles <= old.allowed_roles:
                raise CoordinatorError("Policy refresh cannot add worker roles; Concierge re-authorization required.")
            if not policy.allowed_capabilities <= old.allowed_capabilities:
                raise CoordinatorError("Policy refresh cannot add capabilities; Concierge re-authorization required.")
            if not policy.allowed_permissions <= old.allowed_permissions:
                raise CoordinatorError("Policy refresh cannot add permissions; Concierge re-authorization required.")
            if policy.max_parallel_tasks > old.max_parallel_tasks:
                raise CoordinatorError("Policy refresh cannot raise concurrency; Concierge re-authorization required.")
            if policy.concierge_reserved_slots < old.concierge_reserved_slots:
                raise CoordinatorError("Policy refresh cannot release Concierge-reserved capacity; Concierge re-authorization required.")
            if policy.min_parallel_tasks > old.min_parallel_tasks:
                raise CoordinatorError("Policy refresh cannot raise the minimum concurrency floor; Concierge re-authorization required.")
            if policy.max_worker_instances > old.max_worker_instances:
                raise CoordinatorError("Policy refresh cannot raise the worker-instance ceiling; Concierge re-authorization required.")
            if policy.adaptation_enabled and not old.adaptation_enabled:
                raise CoordinatorError("Policy refresh cannot enable adaptation without Concierge re-authorization.")
            self.policy = policy
            self._parallel_limit = min(self._parallel_limit, policy.max_parallel_tasks)
            revoked = []
            for worker in self.workers.values():
                still_authorized = (
                    worker.role in policy.allowed_roles
                    and worker.capabilities <= policy.allowed_capabilities
                    and worker.permissions <= policy.allowed_permissions
                )
                if not still_authorized:
                    previous_task = worker.active_task_id
                    if previous_task:
                        task = self.tasks[previous_task]
                        task.state = TaskState.RETRY_WAIT if task.attempts < task.spec.max_attempts else TaskState.FAILED
                        task.error_code = "worker_authority_revoked"
                        task.updated_at = self.clock()
                        self._release(worker, task)
                    worker.state = WorkerState.PAUSED
                    revoked.append(worker.worker_id)
                    self._event("worker_authority_revoked", worker_id=worker.worker_id,
                                active_task_id=previous_task)
            self._event("policy_refreshed", old_version=old.policy_version,
                        new_version=policy.policy_version, revoked_workers=revoked)

    def register_worker(self, role: str, worker_id: str | None = None) -> WorkerRecord:
        with self._lock:
            profile = self.profiles.get(role)
            if profile is None or role not in self.policy.allowed_roles:
                raise CoordinatorError("Worker role is not authorized by the Concierge.")
            if len(self.workers) >= self.policy.max_worker_instances:
                raise CoordinatorError("Worker instance ceiling reached.")
            if not profile.capabilities <= self.policy.allowed_capabilities:
                raise CoordinatorError("Worker profile exceeds Concierge capability grant.")
            if not profile.permissions <= self.policy.allowed_permissions:
                raise CoordinatorError("Worker profile exceeds Concierge permission grant.")
            wid = worker_id or role + "-" + uuid.uuid4().hex[:12]
            if wid in self.workers:
                if self.workers[wid].role != role:
                    raise CoordinatorError("Worker ID is already registered to a different role.")
                return self.workers[wid]
            now = self.clock()
            record = WorkerRecord(wid, role, WorkerState.REGISTERED,
                                  profile.capabilities, profile.permissions, now, now)
            self.workers[wid] = record
            self._event("worker_registered", worker_id=wid, role=role)
            return record

    def activate_worker(self, worker_id: str) -> WorkerRecord:
        with self._lock:
            worker = self.workers.get(worker_id)
            if worker is None or worker.state not in {WorkerState.REGISTERED, WorkerState.ACTIVE}:
                raise CoordinatorError("Worker is unavailable for activation; draining or paused workers must be explicitly re-registered.")
            worker.state = WorkerState.ACTIVE
            worker.last_seen_at = self.clock()
            self._event("worker_activated", worker_id=worker_id, role=worker.role)
            return worker

    def resume_worker(self, worker_id: str) -> WorkerRecord:
        with self._lock:
            worker = self.workers.get(worker_id)
            if worker is None or worker.state != WorkerState.PAUSED:
                raise CoordinatorError("Only a paused, registered worker can be resumed.")
            if (worker.role not in self.policy.allowed_roles
                    or not worker.capabilities <= self.policy.allowed_capabilities
                    or not worker.permissions <= self.policy.allowed_permissions):
                raise CoordinatorError("Worker no longer fits current Concierge policy.")
            worker.generation += 1
            worker.state = WorkerState.ACTIVE
            worker.last_seen_at = self.clock()
            self._event("worker_resumed", worker_id=worker_id, generation=worker.generation)
            return worker

    def stop_worker(self, worker_id: str, drain: bool = True) -> None:
        with self._lock:
            worker = self.workers[worker_id]
            if worker.active_task_id and drain:
                worker.state = WorkerState.DRAINING
                worker.stop_after_task = True
            elif worker.active_task_id:
                raise CoordinatorError("Cannot force-stop a worker with an active task; use drain or recover its lease.")
            else:
                worker.state = WorkerState.STOPPED
            self._event("worker_stop_requested", worker_id=worker_id, drain=drain)

    def heartbeat_worker(self, worker_id: str) -> bool:
        with self._lock:
            worker = self.workers.get(worker_id)
            if worker is None or worker.state not in {WorkerState.ACTIVE, WorkerState.DRAINING}:
                return False
            worker.last_seen_at = self.clock()
            self._event("worker_heartbeat", worker_id=worker_id, generation=worker.generation)
            return True

    def sweep_stale_workers(self, stale_after_seconds: int = 90) -> list[str]:
        if isinstance(stale_after_seconds, bool) or not isinstance(stale_after_seconds, int) or not 15 <= stale_after_seconds <= 3600:
            raise CoordinatorError("stale_after_seconds must be 15..3600.")
        with self._lock:
            now = self.clock()
            stale_ids = []
            for worker in self.workers.values():
                if worker.state not in {WorkerState.ACTIVE, WorkerState.DRAINING}:
                    continue
                if now - worker.last_seen_at <= stale_after_seconds:
                    continue
                task_id = worker.active_task_id
                if task_id:
                    task = self.tasks[task_id]
                    task.state = TaskState.RETRY_WAIT if task.attempts < task.spec.max_attempts else TaskState.FAILED
                    task.error_code = "worker_heartbeat_expired"
                    task.updated_at = now
                    self._release(worker, task)
                worker.state = WorkerState.PAUSED
                stale_ids.append(worker.worker_id)
                self._event("worker_interrupted", worker_id=worker.worker_id,
                            last_task_id=task_id, generation=worker.generation,
                            recovery="task moved to retry_wait or failed; adapter side effects must be idempotent")
            return stale_ids

    def pause_worker(self, worker_id: str, drain: bool = True) -> None:
        with self._lock:
            worker = self.workers[worker_id]
            worker.state = WorkerState.DRAINING if drain and worker.active_task_id else WorkerState.PAUSED
            self._event("worker_pause_requested", worker_id=worker_id, drain=drain)

    def enqueue(self, spec: TaskSpec) -> tuple[TaskRecord, bool]:
        with self._lock:
            if spec.lane != "delegated":
                raise CoordinatorError("Coordinator may only accept delegated-lane work; Concierge lane is immutable.")
            if not all(isinstance(value, str) for value in (spec.objective, spec.requester, spec.source)):
                raise CoordinatorError("Task objective, requester and source must be text.")
            if not spec.objective.strip() or not spec.requester.strip() or not spec.source.strip():
                raise CoordinatorError("Task objective, requester and source are required.")
            if not isinstance(spec.payload, dict):
                raise CoordinatorError("Task payload must be an object.")
            if isinstance(spec.priority, bool) or not isinstance(spec.priority, int) or not 0 <= spec.priority <= 100:
                raise CoordinatorError("Priority must be an integer from 0..100.")
            if not isinstance(spec.required_capabilities, (set, frozenset)) or not isinstance(spec.requested_permissions, (set, frozenset)):
                raise CoordinatorError("Capabilities and permissions must be sets.")
            if not all(isinstance(x, str) and x for x in spec.required_capabilities | spec.requested_permissions):
                raise CoordinatorError("Capability and permission names must be non-empty text.")
            if not isinstance(spec.requires_approval, bool):
                raise CoordinatorError("requires_approval must be a boolean.")
            if not spec.required_capabilities <= self.policy.allowed_capabilities:
                raise CoordinatorError("Task requests capabilities outside Concierge policy.")
            if not spec.requested_permissions <= self.policy.allowed_permissions:
                raise CoordinatorError("Task requests permissions outside Concierge policy.")
            if len(_canonical(spec.payload).encode()) > 64000:
                raise CoordinatorError("Task payload exceeds 64 KB.")
            if isinstance(spec.max_attempts, bool) or not isinstance(spec.max_attempts, int) or not 1 <= spec.max_attempts <= 20:
                raise CoordinatorError("max_attempts must be an integer from 1..20.")
            fingerprint = _fingerprint(spec)
            key = spec.idempotency_key or fingerprint
            if key in self.dedupe:
                existing = self.tasks[self.dedupe[key]]
                if _fingerprint(existing.spec) != fingerprint:
                    raise CoordinatorError("Idempotency key reused with different task content.")
                self._event("duplicate_task_suppressed", existing_task_id=existing.task_id, idempotency_key=key)
                return existing, False
            task_id = str(uuid.uuid4())
            state = TaskState.BLOCKED_APPROVAL if spec.requires_approval else TaskState.QUEUED
            task = TaskRecord(task_id, spec, key, state, self.policy.policy_version)
            self.tasks[task_id] = task
            self.dedupe[key] = task_id
            self._event("task_created", task_id=task_id, domain=spec.domain,
                        priority=spec.priority, state=state.value, lane=spec.lane)
            return task, True

    def create_handoff(self, parent_task_id: str, child_spec: TaskSpec, recipient_role: str) -> HandoffRecord:
        with self._lock:
            parent = self.tasks.get(parent_task_id)
            if parent is None or parent.state not in {TaskState.RUNNING, TaskState.HANDOFF_PENDING}:
                raise CoordinatorError("Handoff parent must be an active coordinator task.")
            if recipient_role not in self.policy.allowed_roles:
                raise CoordinatorError("Handoff recipient role is not Concierge-authorized.")
            profile = self.profiles.get(recipient_role)
            if profile is None:
                raise CoordinatorError("Handoff recipient has no registered worker profile.")
            if not child_spec.required_capabilities <= profile.capabilities:
                raise CoordinatorError("Handoff recipient lacks required task capabilities.")
            if not child_spec.requested_permissions <= profile.permissions:
                raise CoordinatorError("Handoff recipient lacks required task permissions.")
            if child_spec.parent_task_id not in (None, parent_task_id):
                raise CoordinatorError("Handoff child cannot be attached to another parent.")
            child_spec = TaskSpec(**{**child_spec.__dict__, "parent_task_id": parent_task_id})
            child_key = child_spec.idempotency_key or _fingerprint(child_spec)
            existing_child_id = self.dedupe.get(child_key)
            if existing_child_id:
                prior_handoffs = [h for h in self.handoffs.values()
                                  if h.child_task_id == existing_child_id
                                  and h.state in {"pending", "acknowledged"}]
                if prior_handoffs and any(h.recipient_role != recipient_role for h in prior_handoffs):
                    raise CoordinatorError("A deduplicated child task cannot be reassigned to a different worker role.")
            child, created = self.enqueue(child_spec)
            contract = {"parent": parent_task_id, "child": child.task_id,
                        "recipient_role": recipient_role, "policy_version": self.policy.policy_version,
                        "capabilities": sorted(child_spec.required_capabilities)}
            handoff = HandoffRecord(str(uuid.uuid4()), parent_task_id, child.task_id,
                                    recipient_role, hashlib.sha256(_canonical(contract).encode()).hexdigest(),
                                    state="pending" if created else "duplicate_reused")
            self.handoffs[handoff.handoff_id] = handoff
            parent.state = TaskState.HANDOFF_PENDING
            parent.updated_at = self.clock()
            self._event("handoff_created", handoff_id=handoff.handoff_id,
                        parent_task_id=parent_task_id, child_task_id=child.task_id,
                        duplicate_reused=not created)
            return handoff

    def acknowledge_handoff(self, handoff_id: str, worker_id: str) -> None:
        with self._lock:
            handoff = self.handoffs[handoff_id]
            worker = self.workers.get(worker_id)
            if worker is None or worker.role != handoff.recipient_role or worker.state != WorkerState.ACTIVE:
                raise CoordinatorError("Only an active worker of the designated role can acknowledge handoff.")
            handoff.state = "acknowledged"
            handoff.acknowledged_at = self.clock()
            self._event("handoff_acknowledged", handoff_id=handoff_id, worker_id=worker_id)

    def resolve_handoff(self, handoff_id: str) -> None:
        with self._lock:
            handoff = self.handoffs[handoff_id]
            parent = self.tasks[handoff.parent_task_id]
            child = self.tasks[handoff.child_task_id]
            if handoff.state != "acknowledged" or child.state != TaskState.COMPLETED:
                raise CoordinatorError("Handoff resolves only after acknowledgement and child completion.")
            handoff.state = "completed"
            if parent.state == TaskState.HANDOFF_PENDING:
                parent.state = TaskState.RUNNING
                parent.updated_at = self.clock()
            self._event("handoff_completed", handoff_id=handoff_id,
                        parent_task_id=parent.task_id, child_task_id=child.task_id)

    def claim(self, worker_id: str) -> TaskRecord | None:
        with self._lock:
            worker = self.workers.get(worker_id)
            if worker is None or worker.state != WorkerState.ACTIVE or worker.active_task_id:
                return None
            active = sum(t.state == TaskState.RUNNING for t in self.tasks.values())
            # Reserve capacity for the Concierge's own scheduler; delegated work never takes those slots.
            if active >= max(0, self._parallel_limit - self.policy.concierge_reserved_slots):
                return None
            candidates = sorted((t for t in self.tasks.values()
                                 if t.state == TaskState.QUEUED
                                 and t.spec.required_capabilities <= worker.capabilities
                                 and t.spec.requested_permissions <= worker.permissions
                                 and all(h.recipient_role == worker.role
                                         for h in self.handoffs.values()
                                         if h.child_task_id == t.task_id and h.state in {"pending", "acknowledged"})
                                 and (not t.spec.resource_key or t.spec.resource_key not in self._resource_locks)),
                                key=lambda t: (-t.spec.priority, t.created_at))
            if not candidates:
                return None
            task = candidates[0]
            task.state = TaskState.RUNNING
            task.assigned_worker_id = worker_id
            task.attempts += 1
            task.updated_at = self.clock()
            worker.active_task_id = task.task_id
            worker.last_seen_at = self.clock()
            if task.spec.resource_key:
                self._resource_locks.add(task.spec.resource_key)
            self._event("task_claimed", task_id=task.task_id, worker_id=worker_id, attempt=task.attempts)
            return task

    def complete(self, worker_id: str, task_id: str, result: dict[str, Any]) -> None:
        with self._lock:
            task = self.tasks[task_id]
            worker = self.workers[worker_id]
            if task.state != TaskState.RUNNING or task.assigned_worker_id != worker_id or worker.active_task_id != task_id:
                raise CoordinatorError("Completion rejected: worker does not hold the task lease.")
            if not isinstance(result, dict) or result.get("verified") is not True:
                raise CoordinatorError("Completion requires a verified structured result.")
            task.result = result
            task.state = TaskState.COMPLETED
            task.updated_at = self.clock()
            self._release(worker, task)
            self._recent_outcomes.append(True)
            self._adapt()
            self._event("task_completed", task_id=task_id, worker_id=worker_id)

    def fail(self, worker_id: str, task_id: str, error_code: str, retry: bool = True) -> None:
        with self._lock:
            task = self.tasks[task_id]
            worker = self.workers[worker_id]
            if task.state != TaskState.RUNNING or task.assigned_worker_id != worker_id:
                raise CoordinatorError("Failure rejected: worker does not hold the task lease.")
            task.error_code = error_code[:80]
            will_retry = retry and task.attempts < task.spec.max_attempts
            task.state = TaskState.RETRY_WAIT if will_retry else TaskState.FAILED
            task.updated_at = self.clock()
            self._release(worker, task)
            self._recent_outcomes.append(False)
            self._adapt()
            self._event("task_failed", task_id=task_id, worker_id=worker_id,
                        error_code=task.error_code, retry=will_retry)

    def _release(self, worker: WorkerRecord, task: TaskRecord):
        if task.spec.resource_key:
            self._resource_locks.discard(task.spec.resource_key)
        worker.active_task_id = None
        worker.last_seen_at = self.clock()
        if worker.state == WorkerState.DRAINING:
            worker.state = WorkerState.STOPPED if worker.stop_after_task else WorkerState.PAUSED
            worker.stop_after_task = False
        task.assigned_worker_id = None

    def retry(self, task_id: str) -> None:
        with self._lock:
            task = self.tasks[task_id]
            if task.state != TaskState.RETRY_WAIT:
                raise CoordinatorError("Only retry-wait tasks can be requeued.")
            task.state = TaskState.QUEUED
            task.updated_at = self.clock()
            self._event("task_requeued", task_id=task_id)

    def _adapt(self):
        if not self.policy.adaptation_enabled or len(self._recent_outcomes) < 4:
            return
        sample = self._recent_outcomes[-8:]
        success_rate = sum(sample) / len(sample)
        old = self._parallel_limit
        if success_rate >= 0.9:
            self._parallel_limit = min(self.policy.max_parallel_tasks, self._parallel_limit + 1)
        elif success_rate < 0.6:
            self._parallel_limit = max(self.policy.min_parallel_tasks, self._parallel_limit - 1)
        if old != self._parallel_limit:
            self._event("concurrency_adapted", old_limit=old, new_limit=self._parallel_limit,
                        success_rate=success_rate, policy_version=self.policy.policy_version)

    def snapshot(self) -> dict[str, Any]:
        with self._lock:
            return {
                "policy_version": self.policy.policy_version,
                "parallel_limit": self._parallel_limit,
                "concierge_reserved_slots": self.policy.concierge_reserved_slots,
                "tasks": {state.value: sum(t.state == state for t in self.tasks.values()) for state in TaskState},
                "workers": {state.value: sum(w.state == state for w in self.workers.values()) for state in WorkerState},
                "handoffs": {state: sum(h.state == state for h in self.handoffs.values())
                             for state in ("pending", "acknowledged", "completed", "duplicate_reused")},
                "event_count": len(self.events),
            }


def execute_ready(coordinator: AdaptiveCoordinator, adapters: dict[str, Callable[[TaskRecord], dict]],
                  worker_ids: Iterable[str], max_batch: int = 16) -> dict[str, int]:
    """Run one bounded batch; adapters are explicit functions, never payload code."""
    if not 1 <= max_batch <= 64:
        raise CoordinatorError("max_batch must be 1..64.")
    claimed: list[tuple[str, TaskRecord]] = []
    for wid in worker_ids:
        task = coordinator.claim(wid)
        if task is None:
            continue
        worker = coordinator.workers[wid]
        adapter = adapters.get(worker.role)
        if adapter is None:
            coordinator.fail(wid, task.task_id, "adapter_unavailable", retry=True)
        else:
            claimed.append((wid, task))
        if len(claimed) >= max_batch:
            break

    def run_one(pair):
        wid, task = pair
        try:
            result = adapters[coordinator.workers[wid].role](task)
            coordinator.complete(wid, task.task_id, result)
            return "completed"
        except Exception as exc:
            try:
                coordinator.fail(wid, task.task_id, "adapter_" + type(exc).__name__, retry=True)
            except CoordinatorError:
                pass
            return "failed"

    totals = {"claimed": len(claimed), "completed": 0, "failed": 0}
    if claimed:
        with ThreadPoolExecutor(max_workers=min(len(claimed), coordinator._parallel_limit)) as pool:
            for future in as_completed([pool.submit(run_one, item) for item in claimed]):
                totals[future.result()] += 1
    return totals
