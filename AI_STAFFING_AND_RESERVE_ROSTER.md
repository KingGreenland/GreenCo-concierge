# AI Staffing and Reserve Roster

**Recorded:** 2026-12-06  
**Purpose:** Consolidate overlapping specialist responsibilities into nine accountable role definitions and preserve a flexible, parked spare pool for future reprogramming. Nine is a maximum label capacity, not a required headcount.

## Important runtime distinction

This is an architecture and staffing-control record, not proof that nine independent AI agents are deployed. The public-site branch and the isolated clone have different implementation states: the clone contains a source-implemented Concierge coordinator, PostgreSQL work-order queue, AI component registry, and Librarian knowledge matrix, but a registry entry or in-process coordinator does not prove a separately running model-backed specialist. Render web/static services are not evidence of nine AI workers.

No running service, process, model instance, or database record has been stopped or deleted as part of this roster decision. Do not suspend a Render service to simulate moving an AI role into reserve.


## Clone-specific status correction — 2026-12-06

The isolated clone contains a source-implemented Master Concierge coordination layer, PostgreSQL work-order queue, coordinator worker loop, AI component registry, heartbeat/event tracking, and Librarian knowledge matrix. Those components are more developed than the public-site branch's smaller workforce control-plane implementation. However, source code and a registry row do not prove a live model-backed agent or independent worker process. The clone's Render test service is configured with auto-deploy disabled; no deployment was performed by this reconciliation. The nine role definitions below should be mapped to the clone's existing components, not used to create duplicate registries or queue consumers.

## Nine retained operational role definitions

These are the nine roles to retain in the target active architecture. They are logical responsibilities, not claims of currently running agents.

| Position | Retained role | Accountable responsibility | Consolidation rule |
|---|---|---|---|
| 1 | Master Concierge / Project Director | Own intake, project graph, prioritization, customer-facing coordination, escalation and status | Merge duplicate concierge/director functions into one accountable lead |
| 2 | Master Control / Operations Coordinator | Route work, manage dependencies, workload limits, retries and health signals | One control plane; specialist agents do not create competing routing authorities |
| 3 | Research & Information | Search, source verification, citations, knowledge retrieval and evidence summaries | Merge overlapping research/information-gathering functions |
| 4 | Requirements & Planning | Clarify requests, define scope, acceptance criteria, milestones and task contracts | Keep requirements analysis separate from implementation |
| 5 | Software Architecture & API Discovery | Select architecture, integrations, data models, interfaces and technical constraints | Consolidate architecture and existing-software/API discovery |
| 6 | Programming & Product Creation | Build or adapt approved software, scripts, workflows and digital deliverables | One implementation owner; front-end/back-end/mobile skills can be task-level specializations |
| 7 | QA, Security & Compliance Review | Independent testing, dependency/secret checks, security review and release evidence | Reviewer must be independent of the agent that produced the work |
| 8 | Integration & Deployment | Assemble components, verify compatibility, prepare releases and deployment plans | Production deployment remains approval-gated |
| 9 | Delivery & Customer Support | Package artifacts, documentation, handoff, customer feedback and support coordination | Consolidate delivery and support coordination without granting approval authority |

## Ready for Action — parked spare pool

The reserve is elastic. Keep only the spare agents that actually exist and have been verified; do not create empty agents merely to fill nine labels. Nine is the maximum number of reserve labels supported by this initial roster, not a staffing target or quota. Two additional labels may remain unused until needed.

A parked spare is **out of service**: it receives no customer tasks, does not consume ordinary queue work, does not run continuous model inference, and cannot make external changes. Preserve its agent identity, code/configuration version, specialization history, work-table reference, test evidence and rollback reference. Keep secrets in managed secret storage, never in the roster. A lightweight health/status check may be used if it is inexpensive and does not activate the model workload.

| Reserve label | Status | Assignment |
|---|---|---|
| Ready 1 | Available for verified spare | Assign only after inventory |
| Ready 2 | Available for verified spare | Assign only after inventory |
| Ready 3 | Available for verified spare | Assign only after inventory |
| Ready 4 | Available for verified spare | Assign only after inventory |
| Ready 5 | Available for verified spare | Assign only after inventory |
| Ready 6 | Available for verified spare | Assign only after inventory |
| Ready 7 | Available for verified spare | Assign only after inventory |
| Ready 8 | Unused unless needed | No agent required |
| Ready 9 | Unused unless needed | No agent required |

### Activation under workload pressure

The Concierge/Operations Coordinator may request a spare when measured queue depth, oldest-task wait time, concurrency saturation, error rate or service latency crosses configured thresholds for a sustained interval. Activation must be bounded by per-agent concurrency, CPU/memory, model/API budget and total system limits. A spare must pass a health check, load its approved version and permissions, register as available, then receive a bounded task lease. When pressure falls and its tasks finish, drain it, checkpoint its state and return it to parked standby. Do not repeatedly start/stop it on brief traffic spikes; use cooldown and hysteresis.

Prefer this order: (1) scale concurrency within safe limits on existing workers; (2) activate a compatible parked spare; (3) create a new specialist only when no suitable role exists and capacity/budget/approval allow it. Never scale by spawning unlimited workers. The master Concierge remains the coordinator and must not delegate its authority or approval controls to a spare.

Standby spares improve burst capacity and recovery, but they do not guarantee uptime: they need compatible runtime capacity, credentials, data access, queue routing and tested startup. Keep a separate backup of source/configuration and persistent work data; a parked agent is not itself a substitute for backups.

## Duplicate retirement and reprogramming policy

1. Compare actual agent IDs, runtime process IDs, model/provider configuration, task permissions, tool access, code version, memory/work-table ownership and dependency references.
2. A role is a duplicate only when its responsibilities and authority materially overlap another role and no distinct dependency requires it.
3. Keep the most capable tested implementation as the primary for that responsibility.
4. Move a redundant instance to reserve only after checking that no live task, scheduled job, customer session, database writer, queue consumer or service depends on it.
5. Preserve its code, configuration template, work history, test results and rollback reference. Never copy secrets into the reserve record.
6. Reprogram a reserve instance for a distinct unmet specialization; run isolated tests before it can be activated.
7. Reactivation requires health checks, permission review, regression tests and an authorized release.
8. Do not delete agent history or source merely to reduce clutter. Apply retention/cleanup only after backup, dependency verification and audit.

## Current disposition

- **Retained:** Nine target role definitions above.
- **Reserve:** Flexible parked-spare pool; use only verified existing spares. Ready 8 and Ready 9 may remain empty.
- **Confirmed duplicate agent instances:** None can currently be identified from the verified deployment inventory.
- **Instances actually moved out of service:** None. The current release audit does not verify a running specialist-agent runtime to reclassify or stop.
- **Site-branch implementation snapshot:** The public-site `main` branch contains the worker/floor registry, individual work tables, heartbeat-gated routing, Matrix reporting and lease recovery described in the December 7 section below. Those persistence components were not copied unchanged into the clone because the clone already has its own registry, work-order queue and knowledge matrix.
- **Clone integration gate:** The clone now has the nine-role contract catalog and a read-only mapping to its existing registry. Dedicated per-worker work-note persistence and persistent cross-specialization candidate records still need additive integration against the clone's existing records. No production worker state has been changed.


## Site `main` branch implementation snapshot — December 7

The following implementation and test evidence describes the public-site `main` branch, not the isolated clone. Clone-specific differences and integration status are recorded in `SITE_CONCIERGE_SYNC_AUDIT.md`.

### Workforce registry and all-floor routing foundation

The source now contains a versioned logical workforce catalog for all nine retained roles, grouped into seven proposed logical floors: Command & Coordination, Research & Information, Requirements & Planning, Architecture & API Discovery, Programming & Product Creation, QA/Security/Integration, and Delivery/Customer Support. This is a routing taxonomy for implementation; it does not claim that seven deployed floor services exist.

Implemented source components:
- `ai_workforce.py`: one universal worker contract applied to every role, plus distinct specialization logic for each of the nine roles. The universal contract covers typed task contracts, least privilege, untrusted input, protected permissions/approval policy, human approval for consequential actions, evidence and failure logging, individual work-table reporting, Matrix reporting, and tenant isolation.
- `ai_workforce_store.py`: persistent worker registration, automatic individual work-table creation, append-only heartbeat history, bounded task assignment, task state transitions, work-note recording, and expired-lease recovery.
- `database.py`: schema for floor and worker registries, per-worker work tables and notes, heartbeats, task queue, and routing events.
- `app.py`: founder-only inventory route reports every logical floor, registered worker, heartbeat freshness, individual work-table count, task status counts, and cross-specialization/Librarian records.
- Tests cover role/floor completeness, universal and specialized logic, fail-closed routing, heartbeat freshness, input validation, schema presence, and unauthenticated access denial.

Safety and runtime boundaries:
- Worker registration does not create a process or model instance.
- A worker is counted as runtime-verified only with an active registry status and a heartbeat no older than 120 seconds from an identified runtime instance.
- Task routing refuses to assign work without a matching healthy worker heartbeat and caps a worker at three concurrent tasks.
- New workers cannot be registered directly as active; a registered worker must send a valid heartbeat.
- Standby workers cannot send active heartbeats or receive queued tasks through this router.
- Task leases expire after five minutes; expired assignments can be safely returned to the queue with a routing audit event.
- No model provider, external Librarian connector, automatic reserve activation, or production deployment is connected yet.

The exact-head GitHub Actions test and CodeQL results must be checked before this checkpoint is marked verified. Render remains intentionally suspended; database migration and live runtime verification are therefore pending. No AI process was fabricated, activated, stopped, or deleted.

### Central Matrix and Librarian handoff

Every recorded worker note and task-state transition now writes a corresponding entry to `ai_information_matrix_entries` in the same database transaction as its individual work-table note. Matrix records carry the worker identity, task/project reference, short summary, artifact/evidence references and an internal or project-scoped visibility label. The worker-note row links back to the Matrix entry. Bounded internal retrieval is provided by `list_matrix_entries`; the existing Librarian capability-package registry remains the approved source for cross-specialization packages.

This is a durable database-backed information path in source code, not proof that a Librarian AI or worker runtime is connected. It has not been migrated or exercised against the suspended Render database. Matrix entries are metadata/reference records; do not store secrets or raw credentials in summaries.
### Automated PostgreSQL verification — December 7

- The test workflow now starts a disposable PostgreSQL 16 service and discovers the root test suite plus the `tests/` package. This closes the prior discovery gap where package tests were not consistently included.
- Exact commit `88f3d698215d2c31b002b425726ff4c9cff6c741` passed **150 tests** in GitHub Actions, including live PostgreSQL schema initialization/idempotency, worker registration with persisted universal/specialized logic, automatic per-worker work-table creation, heartbeat verification, task routing and concurrency caps, standby rejection, lease recovery, Matrix note/reporting and the founder inventory endpoint.
- This CI database is temporary and isolated. It does not register or start any production worker and does not migrate the Render database.
- CodeQL for the exact commit was still running at the time this note was added.

The separate machine-readable reserve inventory is maintained in [READY_FOR_ACTION.md](READY_FOR_ACTION.md). It contains nine empty slot labels and is not a claim that spare AI instances exist.

### Final workforce verification checkpoint

- Exact commit `99cc7a5dd1221b651ee72c3f508c558fbb790466` passed 151 CI tests with disposable PostgreSQL 16 and passed CodeQL.
- The same run passed the bounded local HTTP load smoke test: 60 health requests, 12 concurrent clients, all HTTP 200. This does not establish Render's live capacity.
- The dedicated reserve-pool file is `READY_FOR_ACTION.md`; all nine slots remain empty pending verified production agent IDs and runtime heartbeats.
### Lifecycle, concurrency and database-growth controls — December 7

- Added an auditable lifecycle transition ledger. A worker cannot enter standby or disabled while assigned/running work remains. Returning a parked worker changes it to `registered`, clears the prior runtime ID and requires a fresh heartbeat before routing.
- Task assignment now locks a candidate worker and rechecks the latest heartbeat and active task count after acquiring the lock. Six simultaneous router calls are integration-tested against the three-task per-worker ceiling.
- Heartbeat history is pruned to the latest 100 records per worker; work notes, Matrix records and lifecycle history remain durable audit data.
- Exact commit `a16d53abe33b4faee23e392349ca792efabbfa4b` passed 154 PostgreSQL 16-backed tests and CodeQL. No live worker process was created by these tests.
- Follow-up exact commit `8f380161dfda4d5ac451f5b5fadb51761b62a57f` passed 157 PostgreSQL 16-backed tests and CodeQL. Assignment, state transitions, blocked-task requeue and lease recovery all produce worker-table and Matrix notes; blocked work must be requeued before parking. No live worker process was created by these tests.

### Clone follow-up — Integration & Deployment and advancement (2026-12-06)

- The isolated clone now registers a dedicated Integration & Deployment source component and routes bounded `engineering` work orders to its metadata/evidence validation adapter through the existing coordinator. It prepares release-readiness assessments only; test execution, database migration, traffic changes and production deployment remain outside the adapter.
- Each PostgreSQL-backed coordinator work-order lifecycle can write an append-only worker note to `greenco_ai_worker_notes`; a corresponding event is written to the existing Librarian `knowledge_access_audit` stream. The worker identity is the actual coordinator instance ID. A separate specialist AI ID is recorded only when the work order explicitly supplies one.
- The advancement classification build rule is now part of every universal/specialist work contract and the Concierge workforce inventory. Evidence-backed investment-agent rank proposals and owner decisions are persisted separately with an append-only event trail. Rank never expands authority.
- These are source changes and CI acceptance tests, not live production worker instances. Ready 1–9 remain unassigned until real process identities and fresh heartbeats are observed. No production database migration or deployment occurred.


### Live test-clone registration blocker — December 7, 2026
- Render test service `srv-dc9j8jou01pc73a9sa10` is a single free web-service instance. It is not a fleet of independent agents.
- The latest diagnostic deployment reports `database_url_missing`: Render lists the `DATABASE_URL` variable name, but the process reads no usable value. The registry cannot persist registrations or fresh heartbeats until the internal PostgreSQL connection URL is configured.
- Consequently, no independent AI worker is runtime-verified. The one Master Concierge application identity, module imports, nine logical role definitions and reserve labels must not be counted as separate live agents.
- Verified independent workers: **0**; nine logical specialist roles: **9**; reserve assignments: **0/9**.
- No parked worker was reassigned or evolved because no idle independent worker could be proven. This avoids duplicating work or disrupting an unverified task/queue dependency.
- The Render metrics connector returned no CPU, memory, HTTP or instance samples. No load/stress test or capacity certification is claimed.
- The homepage HEAD probe is now handled with HTTP 200; this is a narrow request-compatibility fix, not a full route-acceptance result.
