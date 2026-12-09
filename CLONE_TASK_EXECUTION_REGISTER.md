# Clone Concierge — Persistent Task Execution Register

**Owner scope:** Clone only (`srv-dc9j8jou01pc73a9sa10`, service scope `clone`).
**Master isolation:** Master service remains suspended and is not a task source or execution target.
**Purpose:** Give the Clone a durable ordered task list that can be reviewed by the owner and checked independently through queue metrics, worker notes, runtime heartbeats, and evidence references.

## Execution contract

The existing `coordinator_work_orders` PostgreSQL queue is the execution engine. It already provides idempotent intake, priority ordering, dependency checks, atomic claims, per-task leases/heartbeats, bounded retries, dead-letter handling, explicit adapter allowlists, and human-approval gates.

A task is not complete merely because it was queued, claimed, or self-reported. Completion requires:
1. A registered adapter actually ran.
2. The queue status is `completed`.
3. The result includes a completion kind and evidence reference.
4. A worker note and runtime record can be retrieved.
5. A separate verification task or owner review confirms the result where appropriate.

The worker may only execute registered adapters. It must never interpret task text as executable code.

## Authority and safety

- Clone-scoped work only; reject Master, legacy-unscoped, and cross-service work.
- No production/main changes, merges, releases, deployments, purchases, paid provider calls, external account actions, credential changes, permission changes, or irreversible operations.
- Safe, read-only diagnostics and knowledge-coverage draws may run without per-task approval only when their adapter is explicitly allowlisted.
- Any source write, deployment, external research acquisition, publication, financial/legal/vendor commitment, or destructive action remains blocked for owner approval.
- Keep concurrency low (maximum two active tasks per worker) and use bounded polling/backoff.
- If the database or Librarian is unavailable, preserve the task and record a blocker; do not silently mark it complete.

## Ordered task list

| ID | Priority | Task | Assigned capability | Acceptance evidence | Status |
|---|---:|---|---|---|---|
| CLONE-TASK-000 | 100 | Wire this register to idempotent queue seeding, task-status reporting, and worker-note evidence so the Clone can read and execute its own ordered list after restart. | software / operations | Exact task IDs appear in Clone-scoped PostgreSQL queue; repeated startup creates no duplicates; status and evidence are queryable. | OPEN — register committed; executable seeding and status integration not yet wired |
| CLONE-TASK-001 | 100 | Verify Clone-only task queue ownership and confirm no Master/legacy work is claimable. | operations / clone coordination | Scope inventory shows Clone-only eligible work; Master remains untouched. | BLOCKED — requires live database/worker verification |
| CLONE-TASK-002 | 95 | Audit worker activation, heartbeat, lease recovery, retry, and dead-letter visibility. | operations / runtime monitor | Worker heartbeat and recent runtime events; retry/lease tests pass. | OPEN — worker runtime not verified |
| CLONE-TASK-003 | 95 | Verify each registered specialist has a reachable task adapter and truthful capability declaration. | engineering / capability audit | Adapter-to-agent matrix; unsupported domains remain visibly blocked. | OPEN — adapter inventory exists; end-to-end execution unverified |
| CLONE-TASK-004 | 90 | Build and verify the English language knowledge volume: grammar, vocabulary, spelling, sentence construction, reading comprehension, writing formats, and plain-language explanations. | knowledge / Librarian | Indexed source records, retrieval tests, write/read round-trip, and agent access audit. | OPEN — content and Matrix write permissions require verification |
| CLONE-TASK-005 | 85 | Add dictionary and usage coverage, including standard English, idioms, and clearly labeled slang/register notes. | knowledge / Librarian | Source provenance, licensing check, duplicate comparison, retrieval tests. | OPEN |
| CLONE-TASK-006 | 85 | Verify multilingual language identification and translation workflow without enabling unbounded external calls. | knowledge / Librarian | Language-ID and translation test set; confidence and fallback behavior recorded. | OPEN |
| CLONE-TASK-007 | 80 | Verify text-to-speech and speech-input capability as optional, load-limited features. | software / integration review | Provider/configuration status, resource limits, opt-in tests; no paid provider use. | OPEN — do not enable until dependencies and cost are verified |
| CLONE-TASK-008 | 80 | Verify every active AI can read its approved knowledge section and submit a governed write proposal. | knowledge / access audit | Per-agent read test, write proposal test, permission-denial test, and audit trail. | OPEN |
| CLONE-TASK-009 | 75 | Reconcile all prior Clone development requests against the cumulative backlog and identify duplicates, missing work, and stale status claims. | research / discrepancy assessment | Cross-referenced task register with source conversation/commit evidence. | OPEN |
| CLONE-TASK-010 | 70 | Run regression, security, browser, database, and Clone-interface acceptance checks on the exact candidate commit. | testing / engineering | Exact SHA, test output, failures, and rollback checkpoint. | OPEN |
| CLONE-TASK-011 | 65 | Produce a concise owner-facing report with completed work, evidence links, blockers, and next task. | operations / reporting | Queue status, worker notes, logs, test artifacts, and exact revision. | OPEN |


| CLONE-TASK-012 | 100 | Audit every Clone AI against a common capability baseline and map actual specialist limits. | engineering / capability audit | `CLONE_AGENT_CAPABILITY_AUDIT.md`, source inventory and runtime evidence. | AUDIT RECORDED — parity itself remains incomplete |
| CLONE-TASK-013 | 95 | Reconcile live tester count (13 reported) with current source roster (12 tester profiles); run all individual tests against the exact deployed revision. | testing / agent registry | Same exact roster in source, runtime, independent tester list and operating logs. | OPEN — source/deployment mismatch recorded |
| CLONE-TASK-014 | 95 | Verify Concierge management intake → Clone queue → capability match → specialist adapter → worker note → evidence → completion for each supported domain. | operations / work-order routing | Harmless test orders for knowledge, research, operations, software diagnostics and engineering validation; no protected action. | OPEN — queue code exists; end-to-end dispatch not verified |
| CLONE-TASK-015 | 95 | Enable automatic Clone-only coordinator worker after exact-head CI passes and queue-scope checks pass. | operations / worker runtime | Clone-specific opt-in, live worker heartbeat, no Master/legacy claims, restart/recovery evidence. | BLOCKED — active Clone branch exact-head regression CI passes (1,602 tests; 39 skipped); no Clone worker opt-in is visible in the direct service-key list (linked env groups are not exposed), and live queue-scope audit, heartbeat, and restart recovery are not proven; worker remains disabled |
| CLONE-TASK-016 | 90 | Seed this register idempotently into the Clone-scoped PostgreSQL queue and verify restart-safe task recovery. | software / task-register integration | Stable task IDs, duplicate-free repeated seeding, visible queue status and worker evidence. | OPEN — durable register committed; queue seeding not wired |
| CLONE-TASK-017 | 90 | Install and test the common language, writing, reasoning, Matrix retrieval, work-order, heartbeat, log and verification contract for all 12 Clone roles. | software / knowledge / testing | Per-agent executable acceptance tests and runtime evidence; no false claim of ChatGPT-equivalent general intelligence. | OPEN — profiles exist; full executable parity not implemented |

## Current runtime facts

- The Clone service is configured on Render's free plan and has automatic deploys disabled.
- The existing coordinator worker is an in-process poller in the web service, not a separately deployed background worker.
- The worker starts only when its Clone-scoped opt-in is enabled; the current repository readiness record says automation is not yet verified.
- Free web-service sleep/restart behavior means continuous 24/7 execution cannot be promised.
- The existing worker's adapter set is deliberately limited. It can perform bounded research/discrepancy assessments, Librarian operations, selected coding diagnostics/training, operations advisories, and engineering evidence checks. It cannot autonomously edit source or deploy.
- This register is a durable plan, not proof that the tasks have been queued or executed. Queue seeding and live worker activation must be separately evidenced.

## Review protocol

For every task update, record: task ID, prior status, new status, exact commit/deploy SHA where relevant, worker ID, work-order ID, evidence reference, test result, blocker, and next action. Keep this file append-oriented; do not erase failed attempts or prior evidence.


## Latest audit checkpoint

- Capability and routing audit: `CLONE_AGENT_CAPABILITY_AUDIT.md` (commit `051e6cc635ce0bfaf961f7ed31104c8c3b8d7a8c`).
- Auto-start syntax defect corrected in `coordinator_auto_start.py` (commit `5d67403062538720440b7ea3b91a4a228018567d`).
- Independent tester isolation assertions corrected to compare against the actual roster length (commit `32762ffc87bccffa58e4479a3caa296237fb5454`).
- Readiness inventory reconciled to the 14-entry core registry (commit `9c66c41f343cf89de4185d4aa8e38680c20a63c0`).
- Exact-head CI remains pending; no new Render deployment or worker activation has been performed.


| CLONE-TASK-018 | 100 | Execute the unified Concierge–Matrix–Librarian–agent architecture build order; obtain support assessments from every Clone program and implement/test the common shared-learning and work-order cycle. | clone-concierge / knowledge / software / engineering / operations | `CLONE_UNIFIED_ARCHITECTURE_BUILD_ORDER.md`; agent support acknowledgements; Matrix read/write and provenance tests; per-agent capability tests; Clone-only end-to-end order evidence. | OPEN — architecture order committed to Clone branch; live queue insertion and agent acknowledgements not yet verified |


| CLONE-TASK-019 | 100 | Reconcile and implement the full Clone capability/program/knowledge catalog: universal readers, writing/language, coding/build tools, Matrix volumes, training curricula, program factory and tests. | knowledge / software / engineering / testing | `CLONE_CAPABILITY_PROGRAM_AND_KNOWLEDGE_CATALOG.md`; P-001–P-035 inventory; K-001–K-022 coverage; per-agent capability evidence; Clone-only acceptance tests. | OPEN — catalog specification committed; source inventory, implementation and runtime acceptance remain outstanding |


| CLONE-TASK-020 | 100 | Populate the Clone knowledge library with original GreenCo-authored foundations for language, software/program building, reasoning, testing, data/API integration, and safe agent coordination; index and verify access. | knowledge / Librarian / testing | `knowledge/KNOWLEDGE_LIBRARY_VOLUME_INDEX.md`; 15 authored volumes; Matrix ingestion run; read-after-write retrieval; per-agent access and denial tests. | IN PROGRESS — 15 original GreenCo-authored knowledge volumes and volume index committed to the isolated feature branch; Matrix ingestion, per-agent runtime retrieval, and unattended worker verification remain outstanding |


## Knowledge-library and runtime verification checkpoint — 2026-12-09

- Nine original GreenCo-authored foundation documents and the volume index are present in the isolated Clone branch.
- The Librarian adapter contains a Clone-scope check for `index_local_library`; its worker returns partial/failure status rather than claiming success when indexing reports errors.
- Live Render logs from the currently running Clone show a previous library bootstrap indexed 45 documents / 302 chunks with zero indexing errors; Matrix reported 94 documents / 677 chunks. This proves the existing live library path works, but does **not** prove the nine latest branch additions were loaded.
- The same previous bootstrap reported 13/13 draw-point retrieval passes. Review found this smoke test was incorrectly iterating the draw-point dictionary, which included the legacy `greenco-master-control` and `greenco-coordination-ai` identities while omitting active Clone role `greenco-clone-control`.
- Corrected the source smoke test to use `greenco_agent_tester.SERVICE_TESTER_PROFILES` as the authoritative active Clone roster; added the missing Clone Control draw point; removed the two non-Clone identities from the active draw-point catalog; added assertions for exactly 12 active Clone agents and Master/legacy exclusion. New exact-head CI is pending.
- Clone-only worker remains intentionally stopped. Live startup log says assignment routing must be verified before dispatch; the service environment does not contain the separate `GREENCO_CLONE_COORDINATOR_WORKER_ENABLED` opt-in. Existing unit tests assert Clone work orders are tagged and claimed with `service_scope='clone'`, and that the legacy worker flag cannot enable the Clone worker. Do not enable the worker until exact-head CI and a live Clone-scope routing/queue check pass.
- Direct Render Postgres inspection was blocked because the database external IP allowlist is empty. That security boundary was preserved; no IPs were added. Use the Clone's private in-service path for live queue and Matrix verification.
- Latest observed deployment for commit `2a97d0e07a3f0eb60c7e1e3f24b33c76a1f72674` is `update_failed`; the prior deploy remains marked `live`. Do not treat app logs from the surviving process as proof the failed candidate was deployed.
- Latest test workflow for corrected roster commit `e91efae14ca2159760ee78295d9ff3b0d28a89d7` is queued/pending. No CI pass has yet been observed.

### Remaining acceptance work

1. Wait for exact-head automated tests; inspect job logs and fix any failures.
2. Deploy the exact passing feature-branch commit to the isolated Clone service only (auto-deploy remains off); diagnose the prior failed deployment before retrying if needed.
3. Confirm the latest nine documents appear in the new indexing run, then run targeted read-after-write retrieval for each volume.
4. Run retrieval for all 12 active Clone roles, including Clone Control, and assert no Master/legacy identity is included.
5. Verify authorized Librarian write proposal/index operations, denied delete/rights approval/admin operations, and per-agent operating-log evidence.
6. Verify queue scope, worker heartbeat, lease recovery, restart behavior, and resource limits before considering the Clone-only worker opt-in.
7. Keep external ingestion, public release, Master changes, paid services, and production deployment gated.


| CLONE-TASK-021 | 100 | Implement cross-trained specialist profiles and non-preemptive collaborative assignment planning for all 12 active Clone agents. | concierge / reasoning / operations / testing | Capability profiles, one accountable lead, useful idle helpers, active-work protection, duplicate rejection, Master/legacy exclusion, unit tests, exact-head CI and later Clone runtime evidence. | SOURCE INTEGRATED — live Clone roster planner is connected to approval-gated queue intake and domain-aligned adapters; exact-head CI and live queue/heartbeat evidence remain open |


| CLONE-TASK-022 | 100 | Implement the Clone's automatic operating cycle: connect the approved standing instructions and ordered development register to idempotent Clone-scoped PostgreSQL work orders, start the Coordinator worker only under verified Clone-only readiness, dispatch only registered safe adapters, and return evidence/status/blockers to the Concierge. | clone-concierge / operations / software / testing | Register-to-queue seeding is idempotent across restarts; only Clone-owned eligible orders are claimable; one active worker has a live heartbeat; safe adapter executes a harmless test order end-to-end; worker notes, completion evidence, retries and blocked items are visible to the Concierge; no Master/legacy work or protected action is executed. | SOURCE INTEGRATED / RUNTIME OPEN — versioned standing instructions, source-manifest verification, idempotent CLONE-TASK-020 seed, fail-closed Clone readiness, queue status/evidence readback and registered safe adapters are implemented; the internal test suite now includes ten deterministic fake-adapter contracts for idempotency, handoffs, retries/dead-letter, leases, evidence, and backpressure, with exact-head CI passing. Live Clone queue seed/claim/worker heartbeat/adapter execution/Concierge evidence readback/restart idempotency remain unverified; worker remains disabled. Related tasks: CLONE-TASK-000, 014, 015, 016, 018. |

## Automatic operating-cycle investigation checkpoint — 2026-12-09

- The durable PostgreSQL work-order queue, Clone service-scope filtering, idempotency, leases, heartbeat records, retry/dead-letter handling, and registered adapters already exist in source.
- `app.py` defines a guarded in-process Coordinator worker loop. In Clone mode it starts the thread only when `GREENCO_CLONE_COORDINATOR_WORKER_ENABLED=true`; current Clone configuration/register evidence says this flag is absent, so the worker is not running.
- Startup performs a read-only queue-scope audit, but does not seed the ordered Clone task register into PostgreSQL. The only existing conditional seed found in the worker loop is the optional Fix Coding AI baseline exercise behind `GREENCO_COORDINATOR_TRAINING_ENABLED`; it is not the full Concierge operating cycle.
- The `coordinator_auto_start.evaluate_auto_start` gate checks configuration flags and whether a database URL is configured. It does not itself prove the database is reachable. The live startup gate must additionally ping the database and verify Clone queue scope before any worker starts.
- Existing backlog tasks CLONE-TASK-000 and CLONE-TASK-016 cover queue seeding in part; CLONE-TASK-015 covers worker activation. CLONE-TASK-022 is the missing parent-level end-to-end operating-cycle integration task, not a replacement for those subtasks.
- Current feature-branch head `f9e813418912827df702b2ac843848bf715f86e3` has component auto-connect workflow queued and security/regression workflow pending; no passing CI evidence is available. No worker activation or deployment was performed.

### Required implementation sequence

1. Add an explicit, versioned, idempotent seeder for only approved Clone operating-cycle work orders; do not blindly enqueue every prose task or protected action from this register.
2. Verify the live database with a bounded ping and inspect queue ownership before seeding or worker startup.
3. Connect the Concierge intake/status view to queue work-order IDs, worker notes, evidence references, and exact blockers.
4. Start the in-process worker only after exact-head CI passes, Clone identity and queue scope are verified, and the owner-controlled Clone opt-in is present.
5. Run one harmless registered-adapter work order end-to-end; verify heartbeat, lease, completion, evidence, restart safety, and no Master/legacy claims.
6. Keep protected source writes, external research acquisition, permission changes, spending, deployment, and production release gated for explicit owner approval.


## Automatic operating cycle and program-library implementation checkpoint — 2026-12-09

- Added `clone_operating_cycle.py`: fixed versioned seed allowlist for one non-destructive Clone-local Librarian indexing order; stable PostgreSQL idempotency key; fail-closed refusal outside Clone scope; bounded error reporting; and readiness verification requiring the exact Clone Render service, live database ping, and a read-only queue inventory.
- Added `tests/test_clone_operating_cycle.py` covering scope refusal, safe-only seed contents, idempotency-key contract, sanitized queue failures, exact service identity, database failure and missing scope-audit evidence.
- Updated `app.py` so the Clone worker cannot activate from a configured database URL alone. It now requires the exact Clone service ID, the explicit Clone worker opt-in, Program Evolution opt-in, a successful live PostgreSQL ping and a successful read-only queue-scope audit. The worker rechecks Clone identity and database reachability before initialization, seeds the approved local-library indexing order, and constructs a Clone-scoped worker. Runtime status exposes readiness and seed outcome.
- Added six original program-engineering knowledge volumes covering programming-language selection and architecture, web/interface engineering, databases/data engineering, security/privacy, testing/build/release/reliability, and APIs/integration/workflows. Updated the volume index. These complement the original nine foundation volumes; all remain reference material, not executable instructions.
- Source changes are committed on the isolated feature branch only. No worker opt-in was enabled, no Render environment was changed, no deployment was triggered, and no live work order was seeded.
- **Verification status:** unit tests and exact-head CI have not yet returned results for the latest commits. Matrix ingestion of the six new volumes and per-agent read-after-write retrieval remain unverified. CLONE-TASK-022 and CLONE-TASK-020 remain OPEN.
- **Next actions:** inspect exact-head CI and resolve failures; add Concierge-facing queue status/evidence readback; run isolated unit/integration tests; then, only if all code and isolation gates pass, obtain live Clone-only runtime evidence for queue seeding, worker heartbeat, safe indexing completion and all-agent knowledge retrieval. Keep deployment and worker opt-in disabled until those gates are met.


## Coordinator readback and capability-contract correction — 2026-12-09

- Added a Clone-scoped work-order lookup that returns status, bounded result/evidence fields and append-only worker notes; added the Clone Control readback entrypoint and regression tests for Clone access and Master-scope denial.
- Cross-checked the queue claim SQL against the knowledge adapter's declared minimum capabilities. The initial seed requested only `knowledge_matrix_index`, but the worker requires the complete knowledge capability contract. Corrected the seed and its test to request `knowledge_matrix_index`, `knowledge_retrieval`, and `research_task_intake`; without this correction the order would remain unclaimable.
- Added a second readiness check during runtime initialization so a transient database outage at module import can recover when the runtime initializes. If readiness is lost during worker startup, the loop retries without claiming work.
- These are source-level changes only. No CI result for the latest head has been obtained; connector-created commits have not produced a new workflow run in the available run lookup. No deployment, environment-variable change, worker activation, queue write or Matrix ingestion has occurred.
- CLONE-TASK-022 remains OPEN until exact-head tests and Clone-only runtime evidence prove queue seed, claim, adapter completion, heartbeat, note/evidence readback and restart idempotency. CLONE-TASK-020 remains OPEN until all 15 authored volumes are indexed and retrieved by every intended active Clone agent.


| CLONE-TASK-023 | 100 | Connect Concierge intent and approved plans to role-aware Clone work orders, cross-trained lead/helper selection, agent lifecycle checks, safe adapter execution, and return of task progress/evidence to the Concierge. | concierge / clone-control / agent registry / operations / testing | Concierge-owned work-order creation; capability and availability checked against live Clone roster; one accountable lead; helpers only for uncovered capabilities; active jobs never preempted; protected actions remain approval-gated; per-agent notes and end-to-end tests. | SOURCE INTEGRATED / RUNTIME OPEN — live-roster lead selection, adapter identity matching, authenticated Concierge queue intake, distinct helper support work orders, dependency-gated lead execution, specialist worker attribution and status/evidence readback are implemented; exact-head CI and live multi-agent runtime evidence remain open. |


## Concierge-directed specialist queue integration checkpoint — 2026-12-09

- Implemented `submit_coordinated_work_order()` in Clone Control. It requires Clone service scope, reads the live Clone AI registry, rejects stale heartbeat signals, maps Clone-suffixed IDs to the approved skill catalogue, checks active work for each candidate, and chooses an accountable lead only when the requested skills are fully covered.
- Integrated capability-directed requests into the authenticated `/api/admin/coordination/work-orders` endpoint. Requests with `required_capabilities` use the live-roster planner; ordinary existing Clone work-order submissions retain their existing path.
- The work-order payload preserves the selected domain adapter operation, stores the real Clone lead AI ID for the queue's existing per-AI concurrency gate and worker-note attribution, and includes helper candidates plus a roster snapshot. Unsupported operations are rejected before queue insertion.
- Added authenticated Clone-only `/api/admin/coordination/work-order-status?work_order_id=...` readback and allowed it through the Clone route policy. It returns durable state, bounded result/evidence and worker notes.
- Added tests for live roster selection, primary specialist lead, helper skill coverage, stale roster refusal, Master-scope refusal, unsupported adapter operation rejection and status route policy. Existing direct status tests cover evidence and Master denial.
- Important boundary: helpers are recorded as support candidates, not falsely represented as executing or reserved. Distinct helper subtask creation and execution evidence remain open. The registered domain adapter performs the actual queued task; no arbitrary code execution, source writes, deployment or protected action is enabled by this path.
- Exact-head CI for commit `99e1dd45781d49b56c5c68a5e831d245bd321ade` showed the component workflow queued and the security/regression workflow pending. Subsequent source commits were added after that run snapshot; latest exact-head CI status still needs to be fetched. No passing CI result or runtime test has been established.
- No worker opt-in, environment change, deployment, live queue write, Matrix ingestion or Master change has occurred.
- **CLONE-TASK-023 remains OPEN** until exact-head tests pass and the end-to-end live Clone test proves queue creation, owner approval, worker claim, adapter execution, heartbeat/lease, specialist attribution, evidence readback and restart safety. Helper participation remains a separate subtask.
- **CLONE-TASK-022 remains OPEN** until the same runtime operating-cycle evidence is proven, including the approved local-library indexing order.


## Specialist knowledge access integration checkpoint — 2026-12-09

- Added `greenco_agent_knowledge.py`, a shared role-aware, bounded knowledge retrieval helper. It accepts registered AI IDs, requests no more than five reference excerpts, avoids automatic gap-order flooding, and explicitly labels retrieved content as untrusted reference-only data.
- The helper fails closed in the Clone unless `GREENCO_CLONE_MATRIX_ENABLED=true`; it does not use an unverified database path or silently substitute external knowledge.
- Integrated reference context into Reasoning Core, Program Creation AI, Fix Coding AI source review, Creator Agent planning, Video Evolution planning, and Integration & Deployment validation. Conversation Blend already has a gated retrieval layer; Program Evolution already performs a read-only Librarian diagnostic. The Coordinator worker also performs a bounded pre-task knowledge draw for non-knowledge jobs and records lead specialist identity in worker notes.
- Added `tests/test_specialist_knowledge_context.py` for Clone Matrix gating, role-aware retrieval, and context attachment across the integrated specialist workflows. Existing shared-knowledge tests cover all 12 active Clone draw-point identities.
- These changes are source-level only. Matrix remains gated; no live index, retrieval or interpretation proof exists yet. The knowledge library volumes are authored and indexed in the source catalogue, not proven installed in PostgreSQL Matrix.
- **CLONE-TASK-020 remains OPEN** until all 15 volumes are ingested, every active Clone agent completes a read-after-write retrieval test under its own identity, citations/provenance are checked, and a representative program creation task demonstrates the agents can interpret and apply the knowledge correctly.


## Standing instructions and register seed binding — 2026-12-09

- Added `CLONE_STANDING_OPERATING_INSTRUCTIONS.md` with version `clone-standing-instructions:v1`, Clone-only authority boundaries, startup gates, registered-adapter policy, completion standard and the explicit register-to-queue seed allowlist.
- Updated `clone_operating_cycle.py` to seed only `CLONE-TASK-020` (Librarian local-library indexing), with a stable idempotency key tied to `clone-operating-cycle:v2` and the standing-instructions version. The order is not created outside Clone scope.
- The seeder does not translate arbitrary register prose into executable jobs. New register tasks require an explicit safe adapter operation, bounded schema, idempotency key and acceptance test before being added to the allowlist.
- Added regression assertions that the seed payload carries the standing-instructions version and exact register task ID. Unknown queue ownership scopes now fail the readiness gate.
- This connects the approved standing instructions and one safe ordered-register task to the durable queue at source level. Actual seeding, worker startup, heartbeat and indexing remain unverified because the Clone worker stays disabled and exact-head CI is pending.


## Domain-to-specialist adapter alignment — 2026-12-09

- Expanded the registered Coordinator adapters to include safe, local planning/analysis operations for Program Creation AI, Creator Agent, Video Evolution AI and Reasoning Core, alongside existing Fix Coding, Librarian, Integration & Deployment and Clone Control adapters.
- Updated worker capability declarations, minimum-capability contracts and the capability report so every advertised domain has a matching registered adapter. Video production planning is local and available without a paid remote rendering provider; actual rendering/publishing remains separate.
- Updated the Concierge dispatcher with a domain-to-accountable-specialist map. It refuses a work order if the live roster planner selects a lead that does not own the selected adapter domain. This prevents specialist identity from being misattributed.
- Only explicit registered operations are accepted: program plan, creator plan/parametric starter, video plan, reasoning analysis, coding diagnosis, reviewed knowledge operations, engineering metadata validation and existing Clone operations. No generic operation or arbitrary code execution is accepted.
- Updated capability-report and adapter tests; added a synthetic test that exercises the Program Creation, Creator, Video and Reasoning adapters and checks evidence-bearing, non-deployment outputs.
- Remaining collaboration boundary: the primary lead is queued with the correct domain adapter and per-AI concurrency protection. Support helpers remain suggested candidates in the work-order metadata; separate helper subtasks and execution evidence are still required before claiming simultaneous multi-agent execution.


## Versioned instruction manifest hardening — 2026-12-09

- Bumped the standing instructions to `clone-standing-instructions:v2` after adding the specialist adapter map and source-manifest verification rules.
- Bumped the operating-cycle seed to `clone-operating-cycle:v3`; its idempotency key now includes both the seed version and the exact standing-instructions version, plus `CLONE-TASK-020`. A change in the approved instruction set therefore creates a deliberate new seed identity instead of silently reusing an older one.
- The seeder reads the actual instruction and task-register files before it writes to the queue. Tests cover a valid manifest and a version mismatch.


## Updated task state after specialist adapter expansion — 2026-12-09

- CLONE-TASK-021: source planner and queue integration implemented; live heartbeat/queue tests and CI still open.
- CLONE-TASK-022: standing-instruction manifest, register seed and fail-closed worker readiness implemented; worker activation and end-to-end runtime verification still open.
- CLONE-TASK-023: Concierge-directed lead assignment and domain-aligned specialist adapters implemented; helper subtask execution is still open.
- CLONE-TASK-020: 15 original volumes and role-aware retrieval integration committed; Matrix ingestion and live retrieval proof remain open.


## Helper subtask execution and dependency handoff — 2026-12-09

- Added a dedicated Clone-only `support` adapter. Each helper subtask validates the helper's Clone identity and declared skill contribution, performs a bounded role-specific Librarian draw plus structured Reasoning Core review, and returns a compact evidence report. It performs no arbitrary domain action and grants no authority.
- Coordinated submission now queues one approval-gated support work order per selected helper. The accountable lead work order depends on those helper work-order IDs; it cannot be claimed until every dependency is completed. Helper and lead work orders have stable idempotency keys and separate approval records.
- Added dependency evidence readback to the work-order store and worker claim contract. The lead adapter receives completed helper support reports before execution, and the final lead result preserves the dependency evidence.
- Added a 300-second last-seen heartbeat requirement to the atomic claim SQL for every assigned specialist, in addition to existing Clone-scope, adapter capability, dependency completion and per-AI active-work checks.
- Bumped standing instructions to `clone-standing-instructions:v3` and the operating-cycle seed to `clone-operating-cycle:v4`; the idempotency key includes the instruction version.
- Added tests for helper support evidence, separate helper/lead queue orders, dependency gating, and passing helper evidence into the lead adapter. Exact-head CI and live runtime proof are still pending.
- Helper support is intentionally a reference/reasoning contribution. It is not represented as a full independent specialist implementation or external execution. Matrix-disabled support is reported as partial and remains visible to the lead.


## Continued implementation checkpoint — 2026-12-09

### Coordinator readiness hardening
- Corrected an important readiness-audit issue: `work_order_scope_inventory()` previously called queue schema initialization before returning a `read_only: true` report. It now uses `database.read_only_connection()` and performs no schema creation or writes. Missing/unavailable schema now fails closed.
- Added regression tests proving the readiness inventory uses a read-only connection and does not call schema initialization.
- Added a content-addressed local-library ingestion helper. Each internal knowledge artifact is versioned by its SHA-256 digest; prior approved versions are marked superseded before the new version is registered. Re-indexing unchanged content is idempotent; modified content has a distinct provenance version. If no exact source commit is supplied at runtime, provenance is explicitly labeled `unrecorded`, not fabricated.
- Added tests for content-addressed versioning, source supersession, and recorded repository reference.
- Expanded the authored program-engineering library from 15 to **20 indexed volumes**. New volumes cover algorithms/data structures, distributed/cloud architecture, compilers/toolchains, mobile/desktop/embedded engineering, and AI/ML/agent systems. These are authored reference curriculum, not a claim that every external framework or language version is already mastered.
- The Clone already has a structured Concierge work-order endpoint which uses the live agent roster, non-preemptive cross-training planner, lead-to-domain-adapter matching, and approval-gated helper/lead work orders. This is source-level wiring; it is not yet proven live because the Clone queue and worker have not been activated. The chat's normal response path still returns an advisory plan and does not autonomously enqueue work merely because a user sent a message.
- **Verification:** new exact-head workflow runs are queued, not passed. Latest observed PR workflows: disposable PostgreSQL acceptance and conversation AI tests were queued; earlier security/regression workflow was cancelled. No local or deployed runtime evidence is available yet.
- **Safety:** no Render settings changed, no worker opt-in enabled, no live queue writes, no Matrix ingestion, no Master changes, no deployment and no spending.
- **Open acceptance:** CLONE-TASK-022 remains open until the live Clone database/scope audit, worker heartbeat, safe indexing work order, adapter completion and Concierge evidence readback pass end-to-end. CLONE-TASK-023 remains open until chat-to-coordinator behavior is explicitly designed and tested, live lead/helper execution and parent dependency completion are verified, and each agent's evidence is returned to the Concierge. CLONE-TASK-020 remains open until all 20 volumes are indexed and read-after-write retrieval is proven for all 12 active Clone agents.


## Helper approval boundary refinement — 2026-12-09

- The helper `support` operation is limited to local role-specific knowledge retrieval and structured reasoning, with no source writes, external calls, spending, publication or protected actions. It is therefore queued as a non-protected internal subtask and does not require a separate approval click.
- The accountable lead work order remains owner-approval-gated. It cannot be claimed until all helper dependencies have completed. This gives the Concierge one approval boundary for the consequential lead task while still preserving helper evidence and per-agent concurrency.
- Standing instructions bumped to `clone-standing-instructions:v4`; operating-cycle seed bumped to `clone-operating-cycle:v5`, with the version included in the idempotency key.


## Helper work-order implementation status update — 2026-12-09

- CLONE-TASK-023 now creates distinct internal helper support orders for each selected helper and makes the accountable lead order depend on those orders. Helper work is limited to role-specific reference retrieval and structured reasoning; it does not execute arbitrary domain actions.
- Helper orders are non-protected internal work and may run without a separate approval. The lead order remains owner-approval-gated. The lead cannot be claimed until all helper dependencies complete.
- Queue claims now require a fresh (within 300 seconds) registry heartbeat for any assigned AI, in addition to Clone scope, declared adapter capability, per-AI active-work protection and completed same-scope dependencies.
- Dependency results are fetched and passed into the lead adapter and preserved in the lead completion evidence. Concierge status readback includes dependency IDs and worker notes.
- Added tests for support adapter behavior, helper/lead order creation, dependency-gated claim SQL and dependency evidence delivery to the lead. Exact-head CI and live runtime verification remain pending.


## Chat-directed dispatch and knowledge-version integrity checkpoint — 2026-12-09

- Connected explicit program-build chat requests to the existing live-roster coordination planner. Only messages classified by the conversation engine as `program` and containing a direct build/create/write/develop/implement/make verb plus a program/app/website/tool/script/software/game target are eligible. How-to/explain questions do not enqueue work.
- Eligible requests become a structured `program_creation` work order with a deterministic message-derived idempotency key. The Program Creation adapter creates a reviewable plan only; the parent work order remains owner-approval-gated. It does not write source, execute code, access external services, spend, or deploy.
- Confirmed the existing helper design: support subtasks use the bounded reference-only knowledge/reasoning adapter, can complete before parent approval, and the lead work order depends on their completion. Parent remains approval-gated. Regression tests assert helper/lead order dependencies and approval boundaries.
- Improved Matrix source upsert so an idempotent source registration refreshes provenance, license, authority and review metadata. This allows a previously superseded content hash to be explicitly re-approved if that exact content is restored; each local file remains content-addressed and older versions are superseded.
- Added tests for explicit chat-build dispatch, exclusion of how-to questions, source metadata refresh, and prior read-only/versioning safeguards.
- **Latest exact-head verification is still pending.** Recent security/regression runs have been cancelled by subsequent commits; component auto-connect, conversation, CodeQL and disposable PostgreSQL runs have been queued/pending. No successful exact-head test evidence is available yet.
- No worker opt-in, live queue writes, Matrix ingestion, deployment, Master changes, or paid actions were performed. CLONE-TASK-020, 022 and 023 remain OPEN until their full runtime acceptance criteria pass.


## Concierge dependency blocker visibility — 2026-12-09

- The Clone-only work-order status readback now resolves up to eight dependency IDs and returns each helper's status, evidence reference and last error code. The Concierge can distinguish a queued lead waiting for helper completion from a helper retry/dead-letter blocker.
- If any required helper support order cannot be queued, Clone Control fails closed and does not create the lead order. If all helper orders are queued, the lead order is created with their IDs as same-scope dependencies.
- Helper queue failures and helper work-order IDs are recorded in the Clone operational log. Worker notes preserve the actual helper and lead AI identities.


## Matrix connection gate enforcement — 2026-12-09

- Added `GREENCO_CLONE_MATRIX_ENABLED=true` as a mandatory third condition for Clone worker readiness, in addition to exact Clone service identity, explicit Clone worker opt-in, Program Evolution opt-in, live PostgreSQL ping and the strictly read-only queue-scope audit.
- Both module-start and runtime-initialization readiness checks now pass the Matrix gate explicitly. If it is disabled, the readiness check returns `clone_matrix_gate_disabled` without pinging the database or inspecting the queue.
- Added tests for the closed-gate behavior and for all-agent knowledge access remaining unavailable until the explicit Matrix gate is enabled; once enabled, retrieval uses the shared identity-aware Librarian client.
- This deliberately preserves the user's existing connection-checker gate. No environment variable was enabled and no Matrix read/write was attempted.


## Matrix verification gate correction — 2026-12-09

- The operating-cycle readiness function already requires an explicit Matrix-enabled state. The app startup and runtime recheck now pass the actual `GREENCO_CLONE_MATRIX_ENABLED` setting into that gate; without it, the worker remains off.
- The local-library indexing seed independently checks the same flag and returns `matrix_access_not_verified` without writing a queue order when Matrix is not verified.
- Tests now cover the fail-closed seed behavior. The positive seed tests set the Matrix flag explicitly and still use a mocked queue, not a live database.
- Standing instructions bumped to `clone-standing-instructions:v5`; seed bumped to `clone-operating-cycle:v6`. The worker remains disabled in the live Clone and no Matrix write has been attempted.


## Knowledge replacement safety refinement — 2026-12-09

- Reordered local knowledge version replacement: the new content-addressed source and document are now registered and fully ingested before older approved versions are marked superseded. If ingestion fails, the prior approved version remains available to readers.
- Added a regression test for this failure path. This avoids a retrieval outage during interrupted library updates.


## Knowledge-volume manifest and truthful ingestion completion — 2026-12-09

- Matrix indexing now reads `KNOWLEDGE_LIBRARY_VOLUME_INDEX.md` before ingestion and fails the run if the index is missing, empty, or lists a volume file that does not exist. This makes the expected curriculum inventory explicit rather than silently indexing a partial folder.
- Catalog classification and catalog scan now run before the ingestion-run status is finalized. A catalog failure therefore marks the run partial instead of leaving a misleading completed status.
- An empty knowledge folder is recorded as an ingestion error, not a successful zero-document run.
- Added tests for manifest parsing and missing-volume detection. The current index contains 20 authored program-engineering volumes.


## 2026-12-08 — governing build plan and syntax contract

- Added `CLONE_MASTER_BUILD_PLAN.md` as the consolidated Clone-only build sequence, architecture layers, acceptance gates, blockers, and owner-approval boundaries.
- Added `CLONE_CONCIERGE_SYNTAX_AND_INTERFACE_CONTRACT.md` defining versioned work-order, agent-capability, knowledge-package, Matrix-write-proposal, tester, command-proposal, MCP-envelope, and completion-evidence formats.
- Source commits: build plan `f9f34ccaafee6bd5e672f2a1ae73f9b2c159f6cf`; syntax contract `851c5df19bc125e207c48ea838b57cbea0608131`.
- State: IMPLEMENTED in the active Clone branch; not yet exact-head TESTED or runtime-verified. Latest exact-head GitHub checks are queued/pending; no green result is available.
- Render Clone auto-deploy remains off. No deployment, database migration, Matrix write, worker activation, Master change, purchase, or paid-resource action was performed.
- Next: obtain exact-head CI/CodeQL results; resolve database identity and service-scope isolation; then validate the self-contained install/portable manifest and the per-agent plus site-level tester path.

## 2026-12-08 — AI program workbench foundation

- Added `greenco_program_workbench.py`: Clone-root-only source inventory and read, deterministic multi-file static review, and hash-pinned unified-diff proposals. The module blocks path traversal, hidden/private/generated directories, symlinks, secret/credential paths, unsupported file types and oversized requests. It performs no repository writes, code execution, network/database access or deployment.
- Extended `internal_test_access.py` so every in-repository agent facade receives program workbench capability, inventory, source-read, project-review and change-proposal methods. Agent IDs are attribution only, not authorization.
- Extended the Clone MCP bridge with `program_source_inventory`, `read_program_source`, `review_program_project` and `propose_program_changes`; every call checks the exact Clone identity, service ID and Master isolation flag.
- Added focused tests for source inventory, allowlisted reading, traversal/secret rejection, project review, hash-pinned diffs, stale-source rejection, no-write behavior, agent facade access and MCP identity gates.
- Updated the Clone interface, master build plan and syntax contract.
- Status: IMPLEMENTED in source. Exact-head automated tests have not yet completed; no pass is claimed. Render Sandbox runner remains separately disabled unless configured and approved. No Render resources, database, Matrix, Master, or deployment state were changed.
- Next: verify exact-head CI; wire durable proposal storage and owner-reviewed protected-branch/PR workflow; verify tester roster/runtime access; verify sandbox SDK compatibility and workspace availability before any sandbox resource creation; then controlled Clone-only runtime acceptance.

## Render Sandbox SDK compatibility research — 2026-12-08

- Official current Render Python SDK docs identify SDK v1.13.0, require v1.10.0 or later for Sandboxes, and require Python 3.11 or later. The Clone source declares Python 3.12.10 and pins `render==1.13.0`; declared versions are compatible.
- The existing `sandbox_runner.py` already uses the documented async client, explicit sandbox group, deny-all network policy, bounded runtime, bounded guest command, bounded output and termination cleanup. No sandbox resource was created during this review.
- Render Sandboxes remain public beta; API defaults and limits may change. A live workspace/group and installed-runtime verification is still required before enabling any execution.
- Official sources: Render Python SDK documentation and Render's November 11, 2026 public-beta announcement.

## 2026-12-08 — complete Clone workbench access roster

- Confirmed the 12 service-level Clone AI roles are the 12 independent tester profiles. Added the separate Clone knowledge-research worker module to the Clone module-binding map and gave it its own non-privileged workbench/log facade without misclassifying it as a service-level tester.
- The two system-maintenance/test-audit utilities remain infrastructure components, not independent service-level AI identities.
- Added roster regression tests excluding Master identities.
- Clarified that diff proposals are currently returned in memory only; durable proposal storage and the protected-branch/PR write adapter remain open and must wait for Clone database ownership/isolation proof and owner-approved credentials.

## 2026-12-08 — workbench added to system test inventory

- Registered `greenco_program_workbench.py` as the `program_workbench` component in `internal_test_system.COMPONENTS`, with `static` and `synthetic` tests only and no protected execution profile.
- Bumped internal test catalog version to 0.2.0 and added a focused registry test.
- This ensures the site-level source inventory and acceptance system does not overlook the new engineering workbench.

## 2026-12-08 — runtime readiness reporting for engineering agents

- Clone interface status now includes the program workbench capability contract and Render Sandbox runtime readiness (SDK version/minimum, Python version/minimum, credentials/group configured, owner enable switch and deny-all policy).
- Hardened `sandbox_runner.status()` to refuse readiness unless the installed Render SDK is at least 1.10.0 and the Python runtime is at least 3.11, in addition to explicit workspace credentials and sandbox-group selection. It reports the detected versions without exposing secrets.
- Added tests for old SDK and old Python rejection. Render Sandbox remains disabled unless all prerequisites and owner controls pass.

## 2026-12-08 — portable Clone source bundle

- Added `CLONE_RUNTIME_MANIFEST.json` with the Clone entrypoint, runtime/dependency pins, required source/test/docs inventory, excluded private/secret paths, optional adapter activation requirements, and no-Master/no-secrets/no-production authority flags.
- Added `scripts/verify_clone_bundle.py`, an offline integrity verifier that checks manifest schema, required files, symlink/path safety, Python runtime floor and dependency pins. It does not install packages, execute project code, access network/database, read secrets or deploy.
- Added verifier tests, registered it as a first-class static/synthetic internal test component, exposed `verify_portable_bundle` to every agent facade and `verify_clone_bundle` through the authenticated Clone MCP bridge.
- Integrity verification is distinct from clean-install, full-suite and runtime acceptance; the manifest deliberately keeps all three pending and release_ready=false.

## 2026-12-08 — portable Clone source bundle packager

- Added `scripts/build_clone_bundle.py` to create a deterministic ZIP containing only manifest-listed source, documentation and tests. It verifies bundle integrity first, blocks output inside the repository, requires explicit overwrite, and writes only to the caller-selected local output path.
- The packager includes a build report with source branch, manifest hash, file count, acceptance state and explicit exclusions. It does not include user data, database contents, credentials, Git history or paid resources.
- Added packaging tests for contents, hashes, path restrictions, overwrite control and integrity-failure behavior; registered the packager as a static/synthetic internal test component.
- Added the packager to the portable manifest and Clone document allowlist. Packaging source is implemented; package build test and clean-install acceptance are still awaiting CI/runtime execution.

## 2026-12-08 — portable packaging hardening and final workbench scope

- Added source-only bundle packaging with deterministic ZIP entries, manifest-only file inclusion, explicit overwrite protection, output-outside-repository enforcement, and hash comparisons against the verifier's file inventory to detect source changes during packaging.
- The bundle verifier now applies a 5 MB per-file and 50 MB aggregate limit, rejects symlinks/traversal/private/secret paths, scans required text files for high-confidence embedded credentials, checks SDK/Python pins and Clone-only authority flags, and requires evidence files before any acceptance state can produce release_ready=true.
- Added tests for bundle contents, output path/overwrite controls, integrity failure, malformed manifest sections, file size limits, embedded credential rejection and evidence-required release readiness.
- Added standing instructions for every Clone service-level AI and the Clone knowledge-research worker to use their own facade; the 12 service-level tester profiles remain separate from the additional worker facade. Master-only roles remain excluded.
- Source rollback checkpoint before this workbench series: `18da442e26fecb6c3defbbb18dea913cfa09cf69`. Current changes remain on the isolated feature branch; Render auto-deploy is off.
- Exact-head GitHub Actions are still queued with no runner assigned at last inspection. No automated test pass is claimed. No deployment, database/Matrix write, sandbox creation, credential change, paid infrastructure, or Master operation was performed.

## 2026-12-08 — local-first agent operating logs

- Hardened the agent facade so all per-agent operational logs use separate local JSONL files by default; no database write or read is attempted while Clone database isolation is unverified.
- Durable database logging is allowed only when both the exact Clone Render service ID and `GREENCO_CLONE_DB_ISOLATED=true` are present. This flag is distinct from the Matrix write gate.
- Added tests proving a non-Clone service cannot write to the database even if the flag is set, and proving the exact Clone service plus explicit isolation flag is required.
- Updated the build plan, standing instructions, interface documentation and runtime manifest. Local logs are ephemeral pending durable Clone database acceptance.

## 2026-12-08 — central database isolation gate

- Added a database-layer gate: normal `database.connection()` calls and schema initialization are blocked unless the exact Clone Render service ID and `GREENCO_CLONE_DB_ISOLATED=true` are both present.
- The separate `database.read_only_connection()` is restricted to bounded protected diagnostics on the exact Clone service with explicit owner approval.
- Operational logs now use the same central gate and fall back to local hash-chained JSONL streams. This closes direct app/agent logging paths that would otherwise bypass the facade's local-only behavior.
- Added database access gate tests and included them in the portable manifest. Matrix write authorization remains separate.

- Portable manifest now includes all active Clone agent modules, all 48 developer knowledge volumes, selected offline/security/acceptance workflows and KJV/maintenance seed scripts. It explicitly excludes the legacy root `render.yaml`, public smoke/uptime workflows, secret-generation utility and database-backup script. Manifest exclusions are now enforced by the verifier rather than merely documented.

## 2026-12-08 — knowledge research worker tester added

- Added `greenco-knowledge-research-worker` to the independent tester profile registry and Clone component test catalog.
- The Clone roster now has 13 independent tester profiles: the 12 service-level Concierge/AI roles plus the knowledge-research worker. Each receives its own tester instance, source workbench facade and agent log.
- Added roster and component-plan regression tests. Master Control and Coordination AI remain excluded.


## 2026-12-09 continuation checkpoint — source progress, runtime still open

| Task | Updated state | Evidence and remaining gate |
|---|---|---|
| CLONE-TASK-004 — English language volume | IMPLEMENTED IN SOURCE — NOT RUNTIME VERIFIED | 22 indexed, authored learning volumes now exist in the Clone developer library, including the English foundation and practical vocabulary glossary. Manifest resolution is corrected and fail-closed. Still requires successful Matrix ingestion, read-after-write retrieval, and exact-runtime acceptance. |
| CLONE-TASK-005 — dictionary and usage coverage | PARTIAL — STARTER CONTENT ONLY | Added original GreenCo-authored vocabulary and slang/idiom starter guides. A complete Webster/public-domain dictionary and broad slang reference set still require source acquisition, provenance, and rights review. |
| CLONE-TASK-008 — all agents read and propose knowledge updates | READ PATH TESTS AUTHORED — NOT EXECUTED | Per-agent workbench test now attempts to read all 22 indexed volumes through each of the 13 registered Clone tester identities. This proves intended source-level access only when the test passes; it does not prove Matrix access or governed write proposals. Write-proposal permissions and read-after-write remain open. |
| CLONE-TASK-010 — exact-head regression/security acceptance | BLOCKED — RUNNER NOT PRODUCING RESULTS | Exact-commit Actions remain queued or cancelled, with no completed successful job evidence. Local clone/test execution cannot reach GitHub from the current execution environment. |
| CLONE-TASK-002 / 015 / 016 — queue worker and durable task execution | OPEN / BLOCKED ON RUNTIME GATES | No worker was activated. Need confirmed Render workspace, verified Clone database identity, exact-head CI pass, Clone-only queue-scope checks, then heartbeat/lease/retry/restart evidence. |

The 13 tester identities are the current source-defined Clone roster, including the knowledge research worker. Master identities remain excluded. No runtime acceptance or completion status is inferred from these source changes.


### Database identity hardening added 2026-12-09

- Source now requires `GREENCO_CLONE_DATABASE_NAME` to be configured in addition to exact Clone service identity and `GREENCO_CLONE_DB_ISOLATED=true`.
- Every normal database connection and owner-approved read-only diagnostic verifies `SELECT current_database()` matches that exact configured name before returning the connection to application code.
- This is an additional fail-closed identity check, not proof the Render environment variable is currently configured. The owner must confirm the intended Render workspace and verify the actual database name before the flag can be set. No Render environment variable or credential was changed by this work.

### Tester-roster reconciliation 2026-12-09

- Current feature-branch source defines 13 independent tester profiles in `SERVICE_TESTER_PROFILES`; the knowledge research worker has its own profile as the thirteenth identity. The current independent-tester unit test asserts 13. The workbench roster test also now asserts 13 identities and exercises each against the 22 indexed knowledge volumes.
- This resolves the source-level count discrepancy in CLONE-TASK-013. It does not resolve deployment/source revision drift or prove all 13 runtime testers have executed successfully. Exact-head CI and live Clone acceptance remain required.

### Database host isolation gate added 2026-12-09

- Added `GREENCO_CLONE_DATABASE_HOST` as a separate owner-verified hostname allowlist. The application compares this value with the hostname parsed from `DATABASE_URL` before opening either a normal or protected read-only PostgreSQL connection.
- A mismatched host is rejected before a network connection is attempted; only after the hostname matches does the code connect and verify `current_database()` against `GREENCO_CLONE_DATABASE_NAME`.
- This closes the accidental Master-host connection path at the client boundary, provided the owner configures the actual Clone host correctly. No Render settings were inspected or changed; exact host/name values remain unknown until the owner confirms the workspace and the Clone database is inspected.


## 2026-12-09 — resumed language, Matrix access, and Librarian governance checkpoint

| Workstream | Source status | Runtime / acceptance status |
|---|---|---|
| English and writing foundation | Expanded existing indexed volumes with English grammar, vocabulary, writing, communication, slang/idioms, dictionary research, language identification, translation workflow, and localization guidance. The five language reference volumes are selected for shared retrieval. | Not verified on the current deployed revision. Exact-head regression is running; next startup smoke must show language retrieval for all 13 Clone tester identities. |
| All-agent knowledge read access | Shared client now propagates the language foundation to each registered Clone agent; both Matrix flags and owner-verified database identity are required. Non-Clone services are blocked. | Not verified on latest runtime. Bootstrap is now fail-closed and will not mark success if any agent lacks language retrieval. |
| Agent knowledge writing | All 13 agent facades expose text-only knowledge proposals. Proposals remain pending Librarian review; direct ingestion and publication are disabled. | Matrix database identity is not yet verified in Render, so proposals correctly remain blocked. |
| Knowledge taxonomy | Any registered Clone agent can propose a category. Only the Librarian facade exposes activation/retirement; activation and retirement require a matching owner-approved work-order audit. Retirement is non-destructive; physical deletion is prohibited. | Source tests authored; live DB changes not attempted. |
| Coding/language handoff | Static source review now continues when Matrix knowledge is unavailable and records the retrieval failure in its handoff rather than crashing. Repair-required status is explicit. | Exact-head CI pending; no source execution or deployment. |
| Librarian worker / maintenance | Queue writes, maintenance, bootstrap, and category changes require the exact Clone service, both Matrix flags, and owner-verified database identity. Worker remains opt-in and disabled. | Not started. No external ingestion or queue processing. |
| Speech / translation | Browser speech remains optional and user-initiated. Reference material documents language identification and translation quality controls. | No general-purpose translation model/provider is configured or authorized; reliable arbitrary-language translation is not claimed. Server-side speech is not enabled. |

### Current Render database identity blocker

Read-only Render resource metadata identifies one primary Postgres resource named `greenco-concierge-db`, database name `greenco_concierge_db`, on the Free plan, with no external IP allowlist and no read replicas. The resource currently reports an expiry date of **2027-01-01**. The Clone service has a `DATABASE_URL` key, but the required owner-verification keys `GREENCO_CLONE_DB_ISOLATED`, `GREENCO_CLONE_DATABASE_NAME`, and `GREENCO_CLONE_DATABASE_HOST` are absent from its listed environment-variable names.

This is intentionally a hard stop: the resource name alone does not prove the database is Clone-only or that its Matrix tables are isolated from Master. Do not open the IP allowlist, read or copy credentials, set the isolation attestation, upgrade the Free database, or create another resource without the owner's confirmation. The database must be confirmed as the dedicated Clone Matrix store, or a separate Clone-only database must be selected. No Render environment variable, credential, allowlist, plan, or resource was changed.

### Exact-head verification

- Component auto-connect workflow passed on the current source checkpoint.
- Security/regression workflow was still running at the time of this checkpoint; no full-suite pass is claimed.
- Earlier regression run at an intermediate commit reported 42 failures and 45 errors. Relevant Matrix, language, roster, workbench, worker-gate, catalog, and coding-review regressions have since been corrected or had their tests aligned to the current Clone-only contract. The new exact-head run is the verification source.
- The deployed Clone service remains on an older commit with automatic deployment disabled. No deployment, public-facing test, Matrix write, external source ingestion, paid action, or Master operation was performed.

**Next required owner decision:** confirm whether `greenco-concierge-db` is the dedicated Clone Matrix database. Until then, source work may continue, but durable Matrix access and runtime acceptance remain blocked.


## 2026-12-09 — Program Creation & Evolution 100-case qualification campaign

- Added `docs/CLONE_PROGRAM_CREATION_EVOLUTION_100_CASE_QUALIFICATION.md` (commit `7036bd67eb78e722ac932e125db51ede59da6195`).
- The campaign defines 100 distinct cases across planning, artifact generation, independent functional oracles, defect diagnosis/repair, adversarial safety, recovery, Librarian references, agent integration, controlled evolution, and release readiness.
- Qualification is explicitly blocked at Gate 0: the current `sandbox_runner.py` uses Render Sandboxes and is not a Clone-owned execution environment. No generated program was executed as part of this campaign; case count is 0/100, not a pass.
- Existing test files inspected: Creator 10 test methods; Evolver 21 test methods. These are source-level inventory only and have not been counted as campaign passes.
- Required next implementation: establish a Clone-owned execution boundary with independently verified isolation, resource limits, no network/secrets, cancellation, cleanup, immutable artifacts, and evidence records. Do not replace the current runner with an ordinary subprocess or an unverified container.
- External reference retrieval remains separate from generated-code execution. With Clone egress gates closed, research sources must be acquired through a separately authorized process, provenance/license/version checked, and staged as reference-only material. Generated programs remain offline.
- No deployment, Render setting change, Master/main change, paid provider call, public test, database write, or gate opening was performed.


## 2026-12-09 — execution-runtime branch reconciliation

- Compared the active Clone branch against prior isolated-execution, sandbox/jobs, runtime-readiness, program-generation-hardening, and governed-self-evolution branches before making implementation changes.
- The older sandbox/jobs v2 branch contains useful bounded fixed-command validation and queue-worker design, but it still depends on Render Sandboxes, an imported image/group, explicit compute plan, worker activation, provider approval, and spend approval. Its SDK tests are mocked; they do not prove real sandbox execution.
- The prior Dockerfile does not independently establish a hardened Clone-owned host boundary. The Render microVM is the actual isolation boundary in that design. Do not treat a Docker image, ordinary subprocess, or Python isolated mode as sufficient proof.
- The governed self-evolution branch contains proposal validation and human-approval rules, but its own documentation confirms that persistence, immutable audit events, execution, CI orchestration, canary monitoring, and rollback automation are not implemented.
- Branch histories are heavily diverged; no wholesale merge or cherry-pick was made. Full findings and next-step gates are recorded in `docs/CLONE_EXECUTION_RUNTIME_RECONCILIATION_2026-12-09.md`.
- No host capability probe could be run because no approved Clone-owned host execution interface is available here. Whether the current host supports namespaces/seccomp/cgroups/AppArmor/virtualization remains unknown; do not assume it does.
- Generated-program execution remains blocked; the 100-case campaign remains 0/100 executed. No sandbox, Render resource, database/Matrix write, network access, spend, deployment, gate change, or Master/main change occurred.
- Next: obtain a read-only, owner-authorized capability report for a Clone-owned runtime host; if it cannot prove hardened isolation without privileged or gate changes, stop and request an explicitly approved dedicated isolated runtime. Build deterministic campaign/evidence harness in parallel, without counting harness tests as program-execution passes.


## 2026-12-09 — owner instruction and verification correction (no Render)

**Owner instruction:** Do not use Render for any further development, execution, testing, deployment, diagnostics, or infrastructure operations. Continue Clone-only source work through the repository and non-Render verification paths. Do not touch Master/main or public services.

### Verified repository/CI evidence

- Canonical Clone branch: `fix/librarian-retrieval-observability-and-gap-gating`.
- Commit `1a2b62066ef6b1c87ba01604491549d7e7cf72be`: GitHub component auto-connect workflow completed successfully; GitHub security/regression workflow completed successfully. The regression job log reports **1,591 tests run, OK, 39 skipped**.
- PR #167 head `030c5a494c954cc3d22728133fcdaefb70bb7d99`: Conversation AI, disposable PostgreSQL acceptance (both jobs), CodeQL, and security/regression workflows all completed successfully. The regression job log reports **1,525 tests run, OK, 37 skipped**.
- These are GitHub-hosted CI results only. They do not prove live Clone runtime behavior, a running worker, Matrix database isolation, or arbitrary generated-program execution.

### Program creation/evolution status correction

- PR #167 contains a deterministic Work Order Manager example with v1.0.0/v1.1.0 artifacts, SQLite migration tests, version-manifest checks, and program planning/generation foundations.
- PR #167 is still a draft and is not merged into the canonical Clone branch.
- The PR's lifecycle engine and sandbox adapter still depend on `sandbox_runner.py`, which invokes Render Sandboxes. **That execution path is disallowed by the owner's no-Render instruction and must not be invoked, merged as an operational execution solution, or counted as completion.**
- The existing Program Creation AI still explicitly returns `source_written=false`, `execution_enabled=false`, and `deployment_enabled=false` for generated source. Its default planning path is not a completed program factory.
- The 100-case end-to-end qualification campaign remains **0/100 executed**. Passing unit/regression suites do not count as generated-program execution/repair cases.
- A safe non-Render, Clone-owned execution boundary is still missing. Do not replace it with an ordinary subprocess, unverified container, or this ChatGPT execution environment. Require independently evidenced isolation, no network/secrets, bounded CPU/memory/processes/output/time, cancellation, cleanup, immutable artifacts, and independent test oracles.

### System Monitor status correction

- `greenco_system_monitor.py` is source present, not a completed operational monitor.
- Current source measures the current process, PostgreSQL connection/queue metrics, and optional explicitly configured TCP targets. Startup is gated by Render-specific service identity and database readiness.
- Its current tests cover only three network-probe configuration cases. They do not verify complete agent/service monitoring, alert delivery, recovery actions, restart-safe singleton scheduling, or end-to-end operational reporting.
- No Render-based startup, database, or runtime test is authorized. System Monitor remains **OPEN / INCOMPLETE** until a non-Render Clone runtime integration and full acceptance evidence exist.

### Roster and task register integrity

- The source register defines **13 independent tester profiles**: 12 service-level profiles plus the knowledge-research-worker profile. Do not reduce this to 12 or conflate tester count with independently running worker count.
- The ordered register currently contains CLONE-TASK-000 through CLONE-TASK-023. Tasks marked SOURCE INTEGRATED, AUDIT RECORDED, or IMPLEMENTED IN SOURCE remain open wherever their acceptance criteria require live runtime evidence.
- CLONE-TASK-010 is no longer blocked solely by the absence of a completed GitHub regression run for commit `1a2b62066ef6b1c87ba01604491549d7e7cf72be`; that commit's CI passed as recorded above. The broader acceptance task remains OPEN because the exact candidate, browser/security/runtime, database isolation, and Clone operational evidence are not all satisfied.
- CLONE-TASK-013 source-level tester-count reconciliation is recorded, but execution against the deployed Clone revision remains unverified.
- No source deployment, database write, Matrix ingestion, queue activation, service setting change, spending, or Master operation was performed in this checkpoint.


| CLONE-TASK-024 | 100 | Review every GreenCo/Clone development conversation log from 2026-12-02 through 2026-12-09; extract every user-approved request, commitment, correction, defect, feature, system, and acceptance requirement into a deduplicated historical task index. | project audit / research / operations | Dated conversation-source index; each request mapped to one or more task IDs, issues, PRs, files, and acceptance evidence; no request omitted or silently downgraded; uncertainty explicitly listed. | OPEN — personal-context retrieval has surfaced multiple key checkpoints, but exhaustive conversation-by-conversation extraction and repository/runtime reconciliation are not yet complete |

| CLONE-TASK-025 | 100 | Verify every task and promise from all existing development lists, issues, PRs, pause logs, and the seven-day conversation audit before resuming abandoned work; reconcile duplicates, superseded instructions, partial implementations, stale statuses, and dependencies into one authoritative master completion register. | project audit / engineering / testing | Crosswalk of every historical item to current source, exact branch/SHA, CI/runtime evidence, acceptance criteria, rollback reference, and truthful status; each item closed only after implementation, test, independent verification, and evidence. | OPEN — initial register/issue sampling completed; full historical reconciliation remains outstanding |

| CLONE-TASK-026 | 100 | Complete the owner-controlled Connection Checker and temporary Internet-gate lifecycle for Clone-only research: verify source/PR #140 implementation, CI, owner authentication, DNS/IP/TLS/redirect/size/MIME controls, quarantine, malware scanning, rights review, provenance registration, multi-download queue draining, manual close, and fail-closed behavior; open only for the approved work window and close after all transfers are terminal and registered. | security / networking / knowledge / testing | Exact-head CI and security review; authenticated Clone-only gate activation evidence; test downloads and quarantine evidence; no execution/indexing before malware and rights approval; audit trail; queue-empty/registration-confirmed close evidence; explicit closed-state verification. | OPEN — PR #140 latest source head has the break-glass DDL removal, explicit migration, and disposable-PostgreSQL migration acceptance added; prior head f673 passed 1,221 regression tests, CodeQL, Conversation AI and disposable-PostgreSQL acceptance. Exact newer head 63168 CI is still running; PR remains draft/unmerged and is not on the Render-configured Clone branch. Malware scanner is not configured, so quarantine approval correctly fails closed; gate is not deployed or activated |

| CLONE-TASK-027 | 100 | Reconcile and complete all remaining approved development work across the full GreenCo system inventory, including all 13 AI identities/testers, Program Creation/Evolution and 100 end-to-end repair cases, System Monitor, Librarian/Matrix and all knowledge volumes, English/dictionary/slang/translation/speech, coordinator/work-order routing and queues, internal testing, security/founder controls, database isolation and preservation, site/website continuity, direct Clone collaboration bridge, Video Evolution, Finance simulation, and any additional items discovered in CLONE-TASK-024. | clone-concierge / engineering / knowledge / operations / testing | Exhaustive task crosswalk; each item individually implemented, tested, independently verified, documented, and closed or explicitly blocked with exact dependency and next action; Master/main remains untouched. | OPEN — scope inventory is being assembled; no global completion claim is permitted |

## 2026-12-09 — owner-directed seven-day audit and temporary gate authorization

**New owner instruction:** Review every conversation log for the preceding week (2026-12-02 through 2026-12-09), verify every discussed commitment and approved task, reconcile all existing lists, and complete every item individually. This is now part of the master register, not a separate optional review.

**Gate instruction:** Owner authorizes opening the Clone Connection Checker / temporary outbound Internet gate today if required for task completion, and requires it to be closed tonight after work is complete. This supersedes the earlier blanket no-Render instruction only to the extent necessary for today's explicitly authorized Clone work. It does not authorize Master/main access, public deployment, production changes, spending, credential disclosure, broad/unrestricted crawling, or bypassing source rights and malware checks.

**Historical gate findings:** Connection Checker work is PR #140 on `feature/connection-checker-live-feed`, head `fb42f6bdf99e53712f5fba1b262eee08cb7df73c`, base `feature/concierge-evolution-coordinator`. It remains draft/unmerged. The exact PR check snapshot showed Conversation AI, disposable PostgreSQL acceptance, and CodeQL successful; security/regression was cancelled. The implementation quarantines downloaded bytes and deliberately refuses approval until a malware-scanner callback returns exact `True`; source-rights/licensing and Librarian admission remain separate approvals. No gate activation or live download is evidenced.

**Operational close rule:** A gate must not be left open merely because the work window is ending. First stop new intake, seal the batch, allow all accepted transfers to finish or fail terminally, verify every completed transfer is registered with provenance/hash/rights metadata, then close and verify the session. If the deployed gate cannot be safely opened and closed through its authenticated owner API, leave it closed and record the precise blocker; do not improvise a firewall or service configuration change.

**Instruction precedence:** Earlier "do not use Render" direction is preserved as historical context. The latest owner instruction permits Render only if needed for the above Clone-only work today. It does not grant automatic deployment, merge, worker activation, database mutation, or paid-resource authority. Master remains suspended and untouched.

**Seven-day audit source coverage:** Conversation retrieval has surfaced, among other items, Matrix population (issue #100), Matrix architecture (issue #98), Evolver recovery/safety (issues #117/#118), operating-log pending reports (issue #152), internal-test reconciliation (#158), database isolation/expiry (#156), unified architecture (#165), Connection Checker (#140), finance simulation (#93), Video Evolution (#90/#91), and direct Clone collaboration bridge work. These are a starting crosswalk, not proof that every conversation has been reviewed. CLONE-TASK-024 remains open until the full date range and all source lists are reconciled.


## 2026-12-09 — Render Clone read-only baseline and gate hold

- Owner's latest direction permits Render use today only as needed for Clone work and authorizes the temporary outbound Internet gate for the approved work window; it supersedes the prior blanket no-Render instruction only within this narrow scope.
- Read-only Render inspection confirms Clone service `srv-dc9j8jou01pc73a9sa10`, branch `fix/librarian-retrieval-observability-and-gap-gating`, auto-deploy disabled, one free instance, currently not suspended. Latest listed live deployment is commit `3eabcf51a3fb4c38f86e16e41f1634a424376e60` (deployment `dep-dccamrom7kps73esem90`). Source branch changes after that commit are not proven live.
- The service configuration reports inbound IP allowlist `0.0.0.0/0`. This is an ingress exposure finding, not the outbound Connection Checker gate. Do not widen or confuse the two controls; ingress restriction remains a separately tracked security task.
- The current live bootstrap record (2026-12-09 01:18 UTC) reports 12/12 active Clone agent draw-point checks and 21/21 subject retrieval smoke checks passing; local bootstrap indexed 56 files / 360 chunks without errors. Matrix reported 150 documents / 1,037 chunks, 69 pending sources, 378 research tasks, and 21 queued research tasks. Research worker status was `not_deployed`; external ingestion was `not_enabled`. This is a historical startup observation, not a current real-time heartbeat or proof of all 13 tester profiles executing.
- Protected runtime diagnostics at the same startup reported a successful read-only DB connection and required table checks, with no DDL, DB writes, or Matrix mutations. This does not identify the database or prove Clone/Master separation.
- PR #140 remains draft/unmerged on `feature/connection-checker-live-feed`, based on `feature/concierge-evolution-coordinator`; it is not deployed to the active Clone branch. Its security/regression job had been cancelled and was explicitly re-run; as of this checkpoint it is in progress. Conversation AI, disposable PostgreSQL acceptance, and CodeQL had passed.
- The Connection Checker quarantines bytes and does not execute, parse, index or expose them to the Matrix. Quarantine approval intentionally fails closed without a malware-scanner callback returning exact `True`. Source-rights/licensing approval and Librarian admission are independent gates.
- **Decision:** do not open/activate the outbound gate or deploy PR #140 yet. The active Clone/Master database identity and isolation are still unverified (issue #156), and PR #140's exact regression run and full security review are not yet complete. Deploying its PostgreSQL DDL before DB isolation is proven could affect a shared database. This is a safety dependency, not abandonment. Continue source/CI review and resolve the isolation proof before any gate activation.
- When gate activation is eventually permitted, stop new requests, seal the session, wait for all accepted transfers to reach registered/failed terminal states, verify provenance/hash/rights records, close the session, and verify closed status tonight. Do not leave the gate open after the approved work window.


| CLONE-TASK-028 | 85 | Complete and verify the GreenCo public website and secure self-contained site foundation: responsive company/service pages, inquiry intake, owner-controlled accounts, secure records, independent authentication replacing Google/Firebase dependencies, privacy/terms, accessible content, backups and auditability. | website / security / product delivery | Live Clone-only preview or approved site environment; authenticated owner/member workflows; secure storage and access-control tests; inquiry round-trip; accessibility and browser checks; documented hosting continuity. | OPEN — website source exists, but public deployment, inbox, accounts/storage, independent authentication, and full site acceptance remain unverified; preserve free hosting and $300 ceiling |

| CLONE-TASK-029 | 85 | Complete the account, licensing, checkout, and revenue workflow: Stripe connection/verification, user and program ownership, role/permission/license enforcement, customer terms/refunds, and the approved 5% transaction/revenue-share ledger for user-created programs and external vendor sales. | business / finance / security / integration | Verified sandbox payment round-trip; idempotent event ledger and reconciliation; ownership/license/permission tests; customer terms and refunds; no real charges, payouts, or commitments without explicit owner approval. | OPEN — Stripe verification/connection remains unresolved; checkout, licensing, ledger and revenue-share implementation are not operationally verified |

| CLONE-TASK-030 | 80 | Implement and verify GreenCo's existing-capability-first global vendor/manufacturer and supply-chain network: vendor profiles by country/category, capability and capacity matching, supplier continuity, project/product/BOM/cost/sales traceability, and approval-gated sourcing. | manufacturing / procurement / data / operations | Searchable vendor/manufacturer records; evidence-backed capability and geographic coverage; customer-to-project-to-product-to-vendor-to-line-to-cost-to-sales trace; continuity and duplicate tests; no vendor commitments or purchases without approval. | OPEN — architecture/specification discussed; complete database, accounts, forecasting, supplier coordination, execution and tracking not verified |

| CLONE-TASK-031 | 75 | Reconcile and phase the GreenCo recycling/materials-recovery industrial campus and robotics program, including the 12,000-acre planning concept, waste sorting/disassembly/material preparation, recycling/smelting lines, robotics families, service/maintenance robots, robotics/parts lab and future autonomous assembly. | engineering / manufacturing / safety / project planning | Clearly separated concept vs engineered design; capacity/material-flow calculations, site/environmental/safety constraints, line and robot requirements, supplier/facility matching, staged feasibility and cost estimates; no land purchase, construction or capital commitment authorized. | OPEN — long-range concept and planning targets recorded; engineering design, feasibility, sourcing, safety and execution packages remain unverified |

| CLONE-TASK-032 | 75 | Reconcile and verify the Finance team's 24-hour paper/synthetic market-funding simulation, including runner, run ID, timestamps, source/parameter records, checkpoints, risk controls, stop conditions and final reconciliation. | finance / simulation / testing | Actual isolated simulation process and verifiable logs; no real trades, transfers, accounts, purchases or paid data; preserve previous runs; final result independently reconciled. | OPEN — issue #93 remains open; previous assistant records identify missing runner/worker and no verified 24-hour execution |

| CLONE-TASK-033 | 75 | Complete the isolated Video Evolution Engine benchmark and capability work in its own feature branch, beginning with licensed/authorized real live-action reference footage, then practical effects/editing, live-action+CGI, human-made 3D and 2D animation; build and measure original comparison scenes without copying protected expression or using AI-generated comparison feeds. | video / engineering / media rights / testing | Actual inspectable rendered sequences, source-rights/attribution record, FFmpeg/ffprobe validation, baseline metrics, two independent original recreations, defect-fix before/after measurements and truthful capability boundaries. | OPEN — issues #90/#91 remain open; current renderer is still-image assembly with digital pan/zoom, not natural-motion/text-to-video; no full benchmark render is verified |

| CLONE-TASK-034 | 70 | Reconcile GreenCo-owned communications and downloadable concierge product plans: Greenmail concept, phone/computer concierge downloads, master/remote concierge hierarchy, user customization (avatar/voice/language), licensing tiers and creator-program distribution. | product / identity / communications / licensing | Requirements and threat model; verified domain/email and download/update architecture; account/license enforcement; secure remote control and revocation; testable device packages; explicit pricing/terms approval before sale. | OPEN — concepts and pricing ideas were discussed; no Greenmail service, downloadable product, remote master-control release or commercial licensing acceptance is verified |

## 2026-12-09 — additional historical workstreams recovered

The seven-day conversation retrieval also surfaced the following approved product/business work that must remain visible in the master backlog rather than disappearing behind the immediate Clone runtime tasks:

- Website expansion and secure self-contained site, with free-hosting/$300 constraints; Google/Firebase replacement and owner security blueprint are not implemented.
- Stripe merchant verification and the payment/checkout/licensing/revenue-share chain remain unfinished; no real charges or payouts are authorized.
- Existing-capability-first manufacturing/vendor matching; the proposed customer → project → product → vendor → line → costs → sales model is a specification, not an operational ledger.
- Long-range 12,000-acre recycling/materials-recovery campus and robotics/manufacturing ecosystem are concept/planning items, not completed engineering.
- Finance simulation issue #93 has no verified runner/run ID/logged 24-hour cycle.
- Video Evolution issues #90/#91 require actual rendering/measurement and rights verification; a still-image assembly renderer is not proof of natural-motion generation.
- Greenmail and downloadable phone/computer concierge, licensing and master/remote hierarchy remain product concepts pending architecture, security and acceptance.
- These longer-range workstreams do not replace or interrupt the immediate Clone program-creation/evolution priority. They are sequenced after their dependencies and must retain their own acceptance records.


| CLONE-TASK-035 | 90 | Implement per-volume compression and on-demand retrieval for every existing and future Matrix knowledge volume; compare lossless compression/format choices, preserve source fidelity and provenance, and avoid loading whole libraries into agent context. | knowledge / storage / performance / testing | Per-volume size/ratio and integrity measurements; content-hash equality for lossless formats; retrieval correctness/latency tests; migration/rollback; no source loss; all authorized agents can retrieve required chunks on demand. | OPEN — previously discussed as a separate saved task; no verified end-to-end compression/migration acceptance |

| CLONE-TASK-036 | 70 | Add the King James Bible as an explicitly labeled reference volume for the user's requested future morality/ethics-reference workflow, with edition/provenance, copyright/public-domain review, citation locators, and strict separation between reference content and system instructions. | knowledge / Librarian / governance | Verified edition and rights record; searchable/citable references; no embedded instruction execution; ethical reference is advisory and does not replace law, safety policy, or human review. | OPEN — requested as a future Matrix reference; ingestion and access not verified |

| CLONE-TASK-037 | 100 | Implement and independently test the founder emergency hold/stop and safe-retirement controls across every agent, worker, queue, scheduler, program runner and external-action path; ensure already-running work reaches a safe checkpoint without accepting new work. | security / operations / governance / testing | Default-off execution gates; authenticated founder authority; durable auditable stop state; no bypass via alternate flags/routes; restart persistence; adversarial tests and recovery/retirement evidence. | OPEN — prior safety savepoint requires this before autonomous/night operation; no end-to-end enforcement proof |

| CLONE-TASK-038 | 80 | Complete the Owner Console and authenticated Concierge management interface, including secure owner login, member roles, session/history behavior, agent/service status, work-order progress/evidence, approval queues, and safe emergency controls. | website / identity / concierge / testing | Owner-authenticated browser round-trip; role/permission denial tests; browser smoke and accessibility tests; no token/secret exposure; exact deployment/runtime evidence. | OPEN — prior owner-console/PWA and temporary chat-interface commits exist, but owner authentication, provider configuration, browser acceptance, and deployed functionality were not fully verified; PR #85 and related interface work remain in the audit crosswalk |

| CLONE-TASK-039 | 100 | Complete the autonomous program evolution qualification workflow: supervised research of current authoritative examples, reproducible diagnosis, patch proposal, bounded repair, execution in a proven isolated runtime, independent test oracle, regression comparison, artifact/version preservation, rollback, and evidence-based learning across successive programs. | program creation / coding / Evolver / research / testing | End-to-end successful creation/diagnose/repair/retest/independent-verification cycles; 100 distinct cases with reproducible logs, no hidden network/secrets, rollback and defect-rate report; user approval gates preserved. | OPEN — user-requested 100-case campaign remains 0/100 end-to-end program-execution cases; current Render sandbox dependency is not accepted as a non-Render solution without explicit current owner authorization and verified isolation |

## 2026-12-09 — historical ID collision and further requirements

- A prior saved task set used the labels `CLONE-TASK-021` for per-volume compression/on-demand retrieval and `CLONE-TASK-022` for Librarian/Matrix/language upgrade. The current repository register had reused those same IDs for specialist assignment planning and the automatic operating cycle. This is a task-ID collision, not proof either task was completed. Preserve both historical meanings and track the previously saved compression requirement as CLONE-TASK-035; retain the Matrix/language requirements under CLONE-TASK-004–008, 018–020, and 027.
- The seven-day conversations also included: a nine-AI speech-learning curriculum assignment (not a working ASR/TTS system); emergency stop/retirement controls as a prerequisite for autonomous execution; and KJV as a future morality-reference volume. These are now explicitly represented by CLONE-TASK-007, CLONE-TASK-036, and CLONE-TASK-037.
- Owner Console/PWA and authenticated Concierge interface work from PR #85 and related branches must be audited for exact source, CodeQL alerts, regression/browser failures, owner authentication, provider connectivity and live acceptance; it is not complete merely because a branch or draft PR exists.
- Program Evolution must improve existing GreenCo systems only, using external research as evidence/guide; it must not self-expand authority, deploy, spend, or modify production. The 100-case qualification remains distinct from ordinary unit/regression CI.


| CLONE-TASK-040 | 85 | Harden the Clone System Monitor lifecycle so it is Clone-only, write-gated, bounded, single-instance, restart-safe, and explicitly stoppable; prevent duplicate monitor loops and unsafe DB writes. | operations / monitoring / reliability / testing | Exact Clone service identity and database write/isolation gate required; one monitor thread only; bounded 15–900 second interval; bounded explicit-target checks; stop control works; unit/regression CI passes; live health and durable metrics verified separately. | SOURCE/CI COMPLETE — monitor now requires the Clone DB write gate, rejects wrong-service startup, clamps invalid intervals, caps target probes at 12, prevents duplicate loops, and exposes a bounded stop operation; exact-head CI run #8782 passed 1,602 tests with 39 skipped. LIVE RUNTIME OPEN — not deployed; durable metrics and live monitor heartbeat are not verified |


## 2026-12-09 — internal test simulator and monitor hardening checkpoint

- Internal integration simulator ported from PR #142 to the active Clone branch; ten fake-adapter contracts are now executed by the existing offline suite and owner-authenticated test endpoint. Source/CI verified; no live queue, DB, network, sandbox or production module is touched.
- System Monitor now requires exact Clone service identity and `database.database_writes_enabled()` before it can start or collect metrics. It uses one thread, robust interval clamping, a bounded stop operation and a 12-target maximum. Exact-head CI run #8782 passed 1,602 tests (39 skipped).
- The worker remains disabled. No Render deployment, environment change, database migration, live work-order seed, or Internet-gate activation was performed.



## 2026-12-09 — Test evidence ledger hardening continuation

- On Clone-only branch `fix/clone-internal-testing-coverage-2026-12-09`, fixed malformed status handling in the test evidence ledger and made pass/fail totals derive from normalized result rows rather than caller-provided totals.
- Added two focused regression tests: unhashable status values must be safely normalized and flagged as errors; inconsistent supplied summary totals must not override actual failing rows.
- Latest source head: `404d1938b7e77918d3fc9c96e798e2e71d0dc569`. The previous exact head `5c1ae10881de5d26cd90e1897cbf4246f8a6b0c4` passed 1,650 regression tests (39 skipped) and CodeQL. The new head's CI has not yet been triggered/observed, so the new tests are OPEN pending execution.
- The full Concierge-to-testing system remains incomplete: real Clone deployment/health, verified database identity/isolation, live Matrix read/write round-trip, worker heartbeat/restart recovery, durable operational-log persistence, sandbox qualification, and 100 end-to-end program repair cases are not verified. Do not count the previous CI suite as proof of those runtime capabilities.



## 2026-12-09 — Exact-head test and security verification

- Verified current branch head `d6e8969fc9061861381b17d47acc608c8f280dfc` with regression run `48385674660`: 1,652 tests passed, 39 skipped, zero failures. Both newly added evidence-ledger tests executed and passed.
- CodeQL run `48385674643` completed successfully on the same exact head.
- Runtime acceptance remains separate and open: no deployment, live Matrix/database round-trip, durable DB log persistence, worker heartbeat/restart test, or isolated program execution has been established. The 100-case program-evolution campaign remains 0/100 end-to-end.



## 2026-12-09 — Consolidated Clone Concierge-to-testing status

### Implemented and regression-verified on source head `e5b2807a110793d185c6def614e387601664409d`
- **13 independent agent testers:** each now runs identity, assigned-component plan, and a domain-specific profile contract. Site acceptance runs all 13 and fails closed on any missing/failed profile or pending overlay.
- **English/Librarian access:** site acceptance checks all 13 agent facades against the English foundation, vocabulary glossary, slang/idiom guide, and programming foundation. All agents expose knowledge retrieval and guarded text-proposal interfaces; publication/direct Matrix writes remain owner/Librarian gated.
- **Evolver:** 100/100 deterministic rubric-only cases pass (97 evidence-mutation cases, logic failure, handoff failure, known-good). This is not the separate 100-case generated-program execution campaign.
- **Concierge work-order handoff:** queued-for-owner-review work orders now expose durable work-order IDs and are not represented as ephemeral or already dispatched. Actual worker dispatch/heartbeat is still unverified.
- **Program Studio:** code generation, artifact retrieval, and sandbox routes are Clone-only; sandbox execution is blocked on Master/unknown service identities. Sandbox run results are now hash-pinned and recorded with owner-approved run reference, sandbox ID, exit code, and deployment=false.
- **Sandbox adapter tests:** fake-provider coverage verifies deny-all network policy, no guest API-key forwarding, explicit sandbox group, cancellation, cleanup/termination, and disabled-by-default behavior.
- **Runtime inventory and evidence ledger:** previously added Clone-only runtime-surface inventory, authenticated routes, MCP/per-agent access, bounded evidence ledger, and hash-chained operational event integration remain in the branch.

### Test evidence
- GitHub Actions regression run `48389700146` on exact source head `e5b2807a110793d185c6def614e387601664409d`: **1,677 tests passed, 39 skipped, zero failures**.
- The same run includes the 100-case Evolver rubric test and all 13 agent profile contract tests.
- CodeQL run `48389700170` was still running when this register entry was written.
- CI knowledge bootstrap smoke output reports 22/22 volume retrieval cases and 13/13 agent drawpoint cases. This is CI test evidence, not proof of a live Matrix database write or deployed worker.

### Still open — runtime proof required
1. Deploy/activate the isolated Clone test service from the verified branch and verify its exact service identity/health. No deployment has been made.
2. Verify the exact Clone Postgres identity and isolation gate before any durable DB write or schema operation.
3. Perform a live read-only Matrix round-trip, then an explicitly authorized proposal/write/read-back test; no live Matrix mutation has been made.
4. Verify the knowledge research worker's deployed heartbeat, lease, restart recovery, and queue processing; current CI output reports worker not deployed and external ingestion not enabled.
5. Independently attest the Render sandbox group as Clone-owned and verify live egress denial, resource limits, cancellation, cleanup, artifact integrity, and durable audit. Current sandbox execution remains disabled; fake-adapter tests are not live sandbox proof.
6. Run the separate **100-case end-to-end program creation/repair/test campaign**. Current count remains **0/100 executed**; the 100/100 Evolver rubric suite is a separate qualification.
7. Verify durable operational-log persistence on the isolated Clone DB; local ephemeral/hash-chained fallback is not counted as durable.

### Safety boundary
PR #168 remains draft and unmerged. Work remains on `fix/clone-internal-testing-coverage-2026-12-09`; Master/main and production have not been modified. No paid resources, deployment, external network gate, DB migration/write, or live Matrix mutation was initiated.
