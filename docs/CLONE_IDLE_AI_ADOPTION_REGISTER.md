# Clone Idle-AI and Reserve-Agent Adoption Register

**Checkpoint:** 2026-12-08  
**Repository branch:** `review/clone-writing-language-communications-2026-12-08`  
**Purpose:** Identify every AI/worker identity evidenced by source records, distinguish real instances from logical roles and code modules, and define the safe adoption path into the independent Clone Concierge.

## Executive finding

The source records do **not** currently prove that any idle, independent AI worker instance exists in the production or Clone Render environment. The current reserve inventory explicitly records **0 verified production workers, 0 verified standby workers, and 0 of 9 reserve slots assigned**. The Clone's Render service is one web-service instance, not a fleet of separate AI processes. Its registry database was previously reported unavailable to the running Clone process because `DATABASE_URL` was read as missing. Therefore no source-only inspection can identify the live database's idle rows or certify that an idle process is safe to move.

This is a verification blocker, not a decision to discard the user's created AIs. All source-defined components and logical roles are retained in this register for reconciliation. No worker has been activated, stopped, deleted, or reassigned by this document.

## Inventory evidence and distinctions

### A. Source-recorded created components

The existing creation log records seven original component/application entries:

| Existing identity | Source reference | Classification for Clone |
|---|---|---|
| GreenCo Master Concierge | `app.py`, `greenco_conversation_ai.py` | Replace with the independent Clone Concierge; do not copy Master identity or authority |
| GreenCo Concierge Evolution Test | Render test service | Existing Clone host identity; not a separate model |
| GreenCo Conversation AI | `greenco_conversation_ai.py` | Retain as Clone specialist |
| GreenCo Reasoning Core | `greenco_reasoning_core.py` | Retain as Clone specialist; persist only sanitized human-readable summaries |
| GreenCo Conversation Blend | `greenco_conversation_blend.py` | Retain as Clone composition capability |
| GreenCo Coordination AI | `concierge_coordination_ai.py` | Rebuild as Clone-owned evidence/coordination capability; current routing is Master-bound |
| GreenCo Master Control | `greenco_master_control.py` | Rebuild as Clone-owned coordinator; current ID and some control assumptions remain Master-bound |

The creation log explicitly states that a module in the same web process is not an independent AI process. Its original creation dates are not consistently recorded.

### B. Clone's current 11-agent communication allowlist

The Clone writing/communications contract currently names exactly these 11 Clone-scoped identities:

1. `greenco-concierge-evolution-test`
2. `greenco-conversation-ai`
3. `greenco-reasoning-core`
4. `greenco-conversation-blend`
5. `greenco-program-evolution-ai`
6. `greenco-fix-coding-ai`
7. `greenco-program-creation-ai`
8. `greenco-librarian`
9. `greenco-creator-agent`
10. `greenco-video-evolution-ai`
11. `greenco-integration-deployment-ai`

This is a source-level allowlist, not proof that all eleven are independently running or have durable memory. The Clone Concierge host is the parent web application; imported specialist modules are not to be counted as separate model instances unless separate process/runtime evidence exists.

### C. Master-bound identities that must be replaced, not copied

- `greenco-master-concierge`
- `greenco-master-control`
- `greenco-coordination-ai`

The coordination source still contains Master-only requester allowlists, Master route IDs, Master handoff labels, and Master approval assumptions. The evolution source still has Master escalation and Master-directed work-order references. These capabilities may be preserved, but their authority owner, identity, routing, logging and tests must be changed to Clone-owned equivalents before activation. Do not simply rename IDs or enable the existing modules unchanged.

### D. Nine logical specialist roles and reserve pool

The public-site workforce catalog defines exactly nine logical responsibilities: (1) Concierge/Project Director, (2) Master Control/Operations Coordinator, (3) Research & Information, (4) Requirements & Planning, (5) Software Architecture & API Discovery, (6) Programming & Product Creation, (7) QA, Security & Compliance Review, (8) Integration & Deployment, and (9) Delivery & Customer Support. These are role contracts, not nine live AIs. The catalog is currently on public-site main; its worker-store implementation is not present in the Clone branch and must not be mistaken for deployed Clone agents.

The reserve roster has nine empty labels (Ready 1–9). It explicitly records:
- verified independent production workers: **0**
- verified production standby workers: **0**
- reserve assignments: **0/9**
- no confirmed duplicate instances
- no worker moved out of service

Do not create empty agents just to fill reserve labels. A role is adopted only when it has a distinct useful responsibility and a tested implementation.

### E. Public-site worker framework not yet integrated into Clone

The public `main` branch contains `ai_workforce.py` and `ai_workforce_store.py`, including nine role contracts, individual worker work tables, heartbeat-gated routing, standby lifecycle controls, task leases, and Matrix reporting. The Clone branch does not contain `ai_workforce_store.py`; it already has a different AI registry, coordinator work-order queue and knowledge matrix.

The public-site framework's CI uses temporary PostgreSQL test workers. Those are test fixtures, not idle production AIs. Do not copy the store wholesale or count test workers as real agents. Reuse compatible design/contracts selectively and integrate additively with Clone-native persistence only after Clone database ownership is proven.

### F. Proposed or unverified creations

The existing creation log lists the following as proposed/prototyped rather than verified independent agents: Market AI, Quant AI, Mining AI, Risk AI, Challenger AI, Investment Coordinator; industrial engineering, production, materials, robotics and logistics specialists; Business Workflow Planner, Research Question Builder and Scientific Pattern Explorer. The Render job named `investments and market funding` is not proof of a separate AI. These remain candidates for source/deployment/registry reconciliation, not agents to activate automatically.

## Adoption rules

1. Preserve every verified source module, stable identity, version, specialization history, work history, test evidence and rollback reference.
2. For each actual idle worker, first establish stable agent ID, runtime/process ID, service, code/config version, current heartbeat, active tasks, scheduled jobs, queue subscriptions, data/work-table ownership, permissions, provider/model configuration, and external cost exposure.
3. Classify each as: **already Clone-owned**, **Master-bound capability to rebuild**, **idle verified instance eligible for Clone adoption**, **duplicate**, **obsolete**, **logical role only**, or **unverified**.
4. Adopt only after its task/queue dependencies are drained or explicitly transferred; issue a new Clone-scoped identity only where identity isolation requires it. Preserve a cross-reference to the original identity in the audit record, never in credentials.
5. Give each adopted agent a bounded job description, least-privilege tools, Clone-only routing, readable memory summaries, its own durable operational log, heartbeat, health check, and acceptance tests.
6. Keep reserve agents parked: no customer tasks, no continuous model inference, no paid provider usage, and no external actions while in standby.
7. Activate only through Clone coordinator policy after validation, with human approval retained for consequential actions, deployments, spending, credential changes and production data changes.
8. Never copy Master secrets. Never connect the Clone to Master databases or queues. Never migrate data until database separation, backup and data classification are proven.
9. Do not retire Master until the Clone replacement and all adopted agents pass independent live acceptance.

## Next verification sequence

1. Resolve the Clone's own database connection target without revealing secret values or reading Master data.
2. Once Clone-only database ownership is proven, perform a read-only inventory of the AI registry, lifecycle events, work-order queues, coordinator nodes, worker tables, heartbeats and scheduled work. Do not mutate records during discovery.
3. Reconcile database identities against source modules, Render services/jobs and deployment history. Distinguish stale registry rows from fresh runtime heartbeats.
4. Inventory Master-side identities and dependencies using metadata/source only; selectively rebuild required capabilities under Clone ownership.
5. Produce an individual adoption card and test plan for every verified idle candidate.
6. Implement Clone-native worker notes and any needed per-agent durable work tables without duplicating the existing Clone registry or queue.
7. Validate all agents, logs, routing, communication, memory, writing/language and speech fallback; then seek the separate deployment approval required by the release gate.

## Current status

**Inventory source review: complete for the reviewed repository branch.**  
**Verified idle independent agents: 0 from currently available evidence.**  
**Candidate logical roles: 9.**  
**Clone communication allowlist: 11 identities.**  
**Live database-backed idle-agent inventory: blocked until Clone database target and connection are verified.**  
**Master retirement: blocked until independent Clone acceptance.**

No Render service, database, secret, queue, worker, or deployment was changed by this inventory.


## Clone transition checkpoint — 2026-12-08

The following source-level transition has now been committed to this branch:

- Added `clone_governance_coordinator.py` as the Clone-owned routing/governance layer. It uses the existing 11-agent Clone allowlist and explicitly distinguishes catalogued capability from observed runtime presence.
- Updated `app.py` to load the Clone coordinator in place of the Master-bound `concierge_coordination_ai` and `greenco_master_control` registrations.
- Updated the legacy evidence-coordination `route_issue()` adapter to delegate to Clone-owned routing and return `not_dispatched` until runtime presence is actually observed.
- Added tests for Clone-only role routing, protected-action approval, runtime verification, and summary privacy.
- Added an opt-in reasoning-summary persistence helper. It rejects non-Clone services and non-Clone agent IDs, stores only a bounded human-readable summary, and remains disabled unless `GREENCO_CLONE_REASONING_LOG_ENABLED=true`. Keep this gate disabled until the Clone database target and ownership are independently verified.

**Not yet transferred or verified:** no live worker process, scheduled job, queue subscription, registry row, database record, credential, or Master-owned secret has been moved. No Render deployment has been performed. The new source and tests are awaiting the exact-head GitHub Actions checks; they must pass before merge/deployment consideration.

The coordinator module is an advisory policy layer, not an independent model or worker. The eleven agent IDs remain the accepted identity set; actual independent runtime count remains unverified. Master remains suspended and intact.


### Additional transition hardening

- Program Evolution's funding notices, high-severity escalation, and cycle handoff are now addressed to the Clone Concierge identity and Clone coordination capability; Master-directed routing labels and IDs were removed from that module.
- Both Clone chat handlers now attach Clone-only advisory routing metadata and explicitly report `not_dispatched`; they no longer consult a Master Control result or call the legacy Master workload router.
- The legacy coordination API is guarded in the exact Clone Render service. Its persistence, coordinator-capacity, child-coordinator, network-evaluation, and workload-lease APIs fail closed there until a Clone-native implementation replaces them.
- The Clone chat activity reporter no longer falls back to writing Master identity reports on this branch.

These changes remove additional Master execution paths from the Clone's source flow. They do not prove the source is deployed or that live runtime state has changed.


## Current Clone system-component extension — 2026-12-09

The original 11 specialist-agent identity list remains intact. The Clone now also registers four infrastructure/system-component identities for writing, language access, reporting, and independent tester coverage: `greenco-clone-control`, `greenco-system-maintenance`, `greenco-knowledge-research-worker`, and `greenco-coordinator-worker`. The combined communication/language/tester roster is 15 identities. These are existing Clone system components, not four newly discovered idle independent AIs. The count of verified idle independent AIs remains zero until a live runtime inventory proves otherwise.
