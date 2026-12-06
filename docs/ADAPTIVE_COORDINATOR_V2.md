# GreenCo Adaptive Coordinator v2 — project design

Status: new development project. The coordinator v2 kernel is implemented as an isolated prototype. It is not integrated into the running Concierge, not deployed, and not yet approved to replace the existing queue.

## Mission and authority boundary

The coordinator is a delegated-work scheduler. It is not a second Concierge and is not a policy authority.

- The Master Concierge remains the sole source of user intent, task priority, policy, permission grants, approvals, and cancellation decisions.
- The coordinator accepts only work in its `delegated` lane. It cannot claim, reprioritize, edit, cancel, or complete Concierge-owned tasks.
- Every worker receives a fixed role profile and a Concierge-issued policy snapshot. A worker can use only capabilities and permissions present in both.
- The coordinator cannot grant permissions, add worker roles, or increase its concurrency ceiling by self-modification.
- Policy refresh is fail-closed: a refresh may tighten permissions/capabilities/roles/capacity. Expanding authority requires a new explicit Concierge authorization workflow.
- Approval-gated tasks remain blocked. No task payload is executed as code, shell, SQL, or dynamic imports. Work runs only through explicitly registered adapters.
- The coordinator records events and handoff lineage. It does not write into the Concierge conversation/task store.

## Collaborating design roles

These are logical software roles to be hosted by existing AI components, not proof of separate autonomous model processes:

1. Master Concierge — project owner, requirements, priorities, policy and acceptance.
2. Code Writer AI — implementation of the coordinator kernel, adapters and tests.
3. Program Designer AI — architecture, contracts, state machine, concurrency and safety design.
4. QA worker — deterministic test execution and regression review.
5. Librarian worker — evidence cataloging, retrieval and completion records.
6. Operations worker — runtime observation, worker health and recovery reporting.

Worker registration creates an auditable software worker slot. It does not provision a new LLM, external account, paid compute, cloud service or unrestricted agent.

## Architecture

### A. Policy gateway
Receives an immutable policy snapshot from the Concierge. Snapshot contains version, allowed worker roles, capabilities, permissions, maximum parallel tasks, reserved Concierge capacity, worker-instance ceiling and whether bounded adaptation is enabled.

### B. Work intake and duplicate guard
Validates objective, requester, source, capability/permission requests, payload size, approval state and lane. A canonical SHA-256 fingerprint suppresses identical requests. Intentional repeats require a distinct `run_nonce`. Reuse of an explicit idempotency key with different task content is rejected rather than silently merged.

### C. Worker registry and activation controller
Workers are registered only from a known role profile and only when the role is in the Concierge grant. Lifecycle: registered → active → draining → paused/stopped. Draining prevents new claims and lets a current task finish. Every lifecycle change is logged.

### D. Adaptive scheduler
Uses priority and creation order within the delegated lane, role capability matching, resource-key exclusion and a bounded parallelism controller. It reserves capacity for Concierge work. It can increase/decrease only the coordinator's internal concurrency within the Concierge ceiling. It never changes permissions, priorities, task objectives or approval requirements. A future production scheduler must use atomic PostgreSQL claims/leases and service-scoped worker heartbeats; the prototype's in-memory state is for tests only.

### E. Execution adapters
Only explicit, registered functions receive tasks. Payloads are treated as untrusted structured data. Results must be structured and include `verified: true`. Adapter failure is classified and retried up to a per-task attempt ceiling. No dynamic code execution path is permitted.

### F. Handoff protocol
Parent creates a child task with parent lineage and a recipient role. Handoff includes a canonical contract hash and a durable ID. Only an active worker of the designated role can acknowledge it. Parent remains `handoff_pending` until the child is completed and the handoff is explicitly resolved. Duplicate child requests reuse the original child task and are logged.

### G. Oversight and audit
Append-only event records cover worker registration/activation/pause, task creation/deduplication/claim/completion/failure/retry, policy refresh, concurrency adaptation and handoff creation/acknowledgement/resolution. Snapshot reports state counts and the policy version. Production persistence must make events append-only in PostgreSQL and expose them only through authenticated admin endpoints.

## State model

Task states: queued, running, handoff_pending, completed, blocked_approval, retry_wait, failed, cancelled.

Worker states: registered, active, draining, paused, stopped.

Handoff states: pending, acknowledged, completed, duplicate_reused.

Required invariants:
- one active lease per task and one active task per worker;
- a worker's effective authority is the intersection of Concierge policy, role profile and task request;
- a resource key cannot be concurrently claimed twice;
- delegated work cannot consume reserved Concierge slots;
- duplicate submissions do not create duplicate side effects;
- a stale or wrong worker cannot complete a task it does not own;
- handoff parent cannot resume until child completion is verified;
- every state transition has a corresponding event;
- adaptation cannot exceed policy ceilings or modify authority.

## Adaptive behavior

The prototype uses a conservative rolling success/failure signal to adjust internal parallelism by one slot at a time. It has hard minimum/maximum bounds from the Concierge policy. It does not change task priority, permissions, approval requirements, retry ceiling or adapter allowlists. Production version should add:
- queue age and service-time measurements;
- per-domain concurrency budgets and circuit breakers;
- memory/CPU/database connection pressure signals;
- starvation prevention and weighted fair scheduling;
- back-pressure and pause/drain controls;
- human-readable explanation for every adaptation;
- hysteresis/cooldown to prevent oscillation;
- per-tenant/service isolation.

## Implementation delivered in this project branch

- `adaptive_coordinator.py`: pure-Python orchestration kernel, worker registry, immutable Concierge policy boundary, idempotent intake, capability/permission matching, reserved capacity, resource locks, bounded adaptation, handoff protocol, event log, worker heartbeat/stale detection, drain/resume and immediate authority revocation.
- `tests/test_adaptive_coordinator.py`: deterministic safety and lifecycle tests.
- This is a prototype core. It is not wired to the existing PostgreSQL work-order tables, Concierge chat, external model adapters or Render worker loop.

## Required acceptance test plan before integration

1. Unit tests: policy boundary, role registry, task validation, duplicate detection, nonce repeat, worker activation and pause/drain.
2. Scheduling: priority ordering, role/capability matching, reserved Concierge capacity, resource lock, concurrent claims and starvation.
3. Handoffs: contract hash, duplicate child, unauthorized recipient, acknowledgement, child completion, parent resume and failure recovery.
4. Worker lifecycle: activation, heartbeat, pause, drain, crash, lease expiry, replacement and checkpoint resume.
5. Adaptive load: bursts, queue saturation, failure spikes, latency/pressure signals, min/max bounds, cooldown and no permission changes.
6. Security: prompt injection in payload, oversized payload, invalid role, capability escalation, permission escalation, forged worker identity, stale lease completion, duplicate side-effect prevention.
7. Persistence: PostgreSQL transactions, uniqueness constraints, atomic claims, lease renewal, append-only audit, restart recovery and schema migration.
8. End-to-end: Concierge submits delegated work → coordinator records → worker is activated → task is claimed → adapter executes → handoff accepted → child completed → parent resumes → Librarian records evidence → Concierge receives result.
9. Regression: existing Concierge conversations, existing coordinator queue, owner approvals, payments disabled, external research disabled, production branch untouched.

## Integration and deployment gates

- Run the new unit suite and full existing regression/security suite.
- Add PostgreSQL persistence and crash-recovery integration tests.
- Add a compatibility bridge that only reads/writes a dedicated coordinator namespace. Never reuse or mutate Concierge-owned work orders.
- Require explicit Concierge policy injection and authenticated owner oversight.
- Verify live worker heartbeats, lease recovery, duplicate protection and full end-to-end handoff in a private test environment.
- Keep the existing test service suspended until private access is configured. Do not deploy this project to public or production services.
- Do not enable payments, customer intake, external research, shell/code execution, or model provisioning as part of this project.
