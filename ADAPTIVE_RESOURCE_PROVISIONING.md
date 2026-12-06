# GreenCo Adaptive Resource Provisioning and Orchestration

Status: **Implemented in development branch; database integration and CI validation pending; feature flag off; not deployed.**

## Scope and seven deliverables

1. **Testing and review:** pure routing/recovery tests cover capability matching, tenant boundaries, least-loaded selection, worker saturation, retry exhaustion and concurrent reservation behavior. A dedicated CI job now starts disposable PostgreSQL 16 and runs database integration tests for worker/resource registration, capability routing, task history, tenant isolation, concurrent dispatch capacity, lease recovery and stale-worker heartbeats. This CI job is pending for the latest candidate.
2. **Librarian registry:** PostgreSQL tables `gc_resources`, `gc_workers`, `gc_tasks`, `gc_task_events` and `gc_runtime_heartbeats` form the persistent resource/worker/task inventory and audit trail.
3. **Coordinator integration:** authenticated admin APIs create work orders, register workers/resources, dispatch queued tasks, claim/finish work, record heartbeats and retrieve task history. The coordinator loop runs only when `ORCHESTRATION_ENABLED=true`.
4. **Automatic routing:** task requirements are matched against worker capabilities; routing is tenant-scoped, capacity-aware, least-loaded and transactionally locked. Tasks without a match remain queued.
5. **Worker registration:** workers have a stable ID, role, capabilities, tenant, optional isolated resource, concurrency ceiling, status and heartbeat. Resource capacity is reserved atomically. New logical resources are internal, isolated and zero-cost only.
6. **Parallel projects:** task and worker records are tenant-scoped; SQL row locks and `SKIP LOCKED` avoid duplicate claims; independent project/task IDs and concurrency limits prevent task ownership overlap. The unit suite includes in-memory concurrency policy tests; the separate PostgreSQL CI job exercises concurrent database dispatch and capacity locking.
7. **Monitoring and recovery:** a coordinator supervisor records heartbeats, detects stale workers, requeues expired leases with bounded retries, fails exhausted work, and writes task event history. A task lease is not proof of successful execution.

## API surface (owner-authenticated)

- `GET /api/admin/orchestration` — registry overview.
- `GET /api/admin/orchestration/tasks/{task_id}/events` — durable task history.
- `POST /api/admin/orchestration/resources` — register an internal, isolated, zero-cost logical resource.
- `POST /api/admin/orchestration/workers` — register a logical worker and optional resource allocation.
- `POST /api/admin/orchestration/tasks` — create a task and attempt immediate dispatch.
- `POST /api/admin/orchestration/dispatch` — recover expired leases and dispatch queued tasks.
- `POST /api/admin/orchestration/tasks/{task_id}/claim` — claim only the specified task for the assigned worker.
- `POST /api/admin/orchestration/tasks/{task_id}/finish` — record completion/failure for the assigned worker.
- `POST /api/admin/orchestration/heartbeat` — record component/worker heartbeat.

Every route requires the existing owner authentication session. The current API is scoped to the GreenCo internal tenant. It is not a customer-facing multi-tenant task API.

## Safety and current boundaries

- `ORCHESTRATION_ENABLED` defaults to off. Do not enable it until CI passes, PostgreSQL schema initialization is verified, owner authentication is configured and a staging review is complete.
- No paid resources, external providers, cloud worker instances, new subscriptions, production releases, or public service exposure are created.
- The $300 initial capital ceiling remains a hard limit; it is not spending authorization.
- The resource registry can record only internal, isolated, zero-cost logical resources through this API.
- Worker records and their workspaces are logical registrations. New records default to `registered` with `executor_enabled=false`; the Coordinator's SQL dispatcher excludes them until an execution adapter has been separately implemented, tested and enabled. No model, code-execution, browser, shell, or external-service adapter is connected. The API explicitly reports `execution_started: false`; assigned tasks are not represented as completed work.
- The supervisor routes and recovers work, but does not execute task payloads. A separate least-privilege worker adapter is required before specialist AI tasks can run.
- Worker claims and task completion are owner-authenticated prototype endpoints, not production machine-to-machine worker credentials. Do not expose them to customers or external workers.
- Existing production deployment and environment variables are unchanged.

## Release and verification gates

1. Run `python -m unittest discover -s tests -v` in CI on the exact PR head and the complete existing suite.
2. Review PostgreSQL SQL, transaction/locking behavior, tenant constraints, retry semantics and event durability.
3. Test schema initialization and full create/register/dispatch/claim/finish/recovery flows against a disposable PostgreSQL instance.
4. Run concurrent multi-project stress tests against PostgreSQL, including worker capacity saturation, duplicate dispatch, tenant isolation and crash/restart recovery.
5. Add authenticated worker credentials, least-privilege roles, task payload schemas, execution sandbox and artifact validation before connecting actual AI/code execution.
6. Confirm backup/restore and the expiry/retention plan for the existing free PostgreSQL database.
7. Keep the feature flag off until the owner reviews the exact test evidence. Enabling a feature flag is an operational change and is not performed by this PR.
8. No merge to main or deployment is authorized by this development task.

## Remaining blockers to operational completion

- CI has not yet verified this candidate.
- The new PostgreSQL integration job has been added; its latest run is pending.
- No actual specialist worker executor or model/tool adapter exists.
- No dedicated admin UI for resource/worker/task management exists; the owner-authenticated API is the current interface.
- The existing Render free database has a previously recorded expiry of 2027-01-01; durability beyond that date requires a separately approved plan.
- Runtime activation, merge and public deployment remain separate owner decisions.


## Foundational governance dependency

The Founder Safeguard in [`FOUNDER_SAFEGUARD.md`](FOUNDER_SAFEGUARD.md) is a release blocker for every future worker executor, scheduler, payment rail, autonomous deployment, and external-action integration. The current founder command endpoint is audit/queue only and does not enforce runtime shutdown. No such integration may be enabled until a durable, fail-closed governance gate is implemented across all execution paths, independently reviewed, staging-tested, and explicitly approved by the founder. Emergency containment must preserve audit evidence and respect customer/collaborator data rights; no covert backdoor or destructive data-wipe mechanism is permitted.
