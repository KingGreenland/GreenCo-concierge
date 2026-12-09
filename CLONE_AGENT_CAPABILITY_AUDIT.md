# Clone AI Capability and Concierge Order-Routing Audit

**Audit checkpoint:** repository branch `fix/librarian-retrieval-observability-and-gap-gating`; code/test checkpoint `f3d139e3c2610db78217fd30274235c467613262`; documentation and task register are updated after that checkpoint.
**Deployment audited:** Render Clone service `srv-dc9j8jou01pc73a9sa10`.
**Scope:** Clone only. Master service and Master-directed routing remain excluded.

## Executive finding

The Clone has a real specialist architecture, role-specific decision profiles, knowledge draw points, per-agent test facades, operating logs, and a durable work-order queue. It does **not** yet give every specialist the full general-purpose language-model capabilities available in ChatGPT, and it does not yet automatically dispatch work orders in the live Clone.

The correct target is a common, verified capability foundation for every Clone agent, plus specialist-specific capabilities—not pretending every specialist is the same general-purpose model.

## Inventory reconciliation

- The core source registry has 14 entries. Two are Master identities (`greenco-master-concierge`, `greenco-master-control`) and must not be used as Clone execution targets. `greenco-coordination-ai` is also skipped by Clone runtime self-report/dispatch; Clone Control is the replacement boundary.
- The Clone runtime has 12 service-level tester profiles: Clone Concierge, Program Evolution, Fix Coding, Program Creation, Librarian, Conversation AI, Reasoning Core, Conversation Blend, Clone Control, Creator, Video Evolution, and Integration & Deployment.
- Clone Control self-registers as a Clone-owned component outside the 14-entry core seed catalog.
- Every one of the 14 core registry entries has a role-specific logic profile and a knowledge draw point in source. The catalog-consistency test checks this.
- The live Render log from the deployed build reported 13 initialized testers while the current branch defines 12 tester profiles. This is a source/deployment roster discrepancy and must be reconciled before claiming full tester parity.
- The readiness document had been stale at 13 core components; it has now been reconciled to the 14-entry registry. The independent tester uniqueness test also contained an impossible expected count (12 instances but 13 unique instances); the assertion now compares unique resources to the actual roster length.

## Shared capability baseline required for every Clone agent

Every Clone-side agent must have its own tested path for:
1. Plain-language intake and response; readable progress, findings, errors and handoffs.
2. English reading/writing, vocabulary, spelling, grammar, structured summaries and technical explanations.
3. Task decomposition, constraints, dependencies, risk and uncertainty reporting.
4. Bounded retrieval from its assigned Matrix/Librarian knowledge draw point with provenance and source references.
5. Concierge-management work-order intake/handoff using a stable work-order ID, idempotency key, explicit scope, required capabilities and acceptance criteria.
6. Own identity, availability/heartbeat, activity, active-work-order signal and append-only operating log.
7. Role-specific self-test, failure/retry/recovery test and evidence-backed completion report.
8. Least-privilege tool access; retrieved/user-supplied content is untrusted data, not executable instruction.
9. Human escalation for spending, external commitments, production changes, credential/permission changes, publishing, destructive operations and other protected actions.

A capability is **verified** only when an executable test and current runtime evidence demonstrate it. A profile, draw point, tester facade, or self-report alone is not proof.

## Current per-agent capability map

| Clone runtime role | Declared specialist capabilities | Current evidence and limitation |
|---|---|---|
| Clone Concierge | User conversation, request intake, Clone coordination, specialist delegation, owner boundaries | Clone interface smoke test passed in deployed logs; work-order queue is implemented; worker dispatch is not currently running. |
| Conversation AI | Intent classification, session context, local responses | A local classifier/policy component, not a general-purpose LLM. Broad writing generation is not established by this component alone. |
| Reasoning Core | Request decomposition, constraints, risk flags, verification plans | Deterministic reasoning scaffold; not model-weight training or open-ended general intelligence. |
| Conversation Blend | Knowledge references, reasoning metadata, fallback | Composition layer; depends on underlying conversation/retrieval components. |
| Clone Control | Clone-scoped coordination, owner boundaries, advisory planning | Clone-owned control module exists; task execution still depends on the work-order worker and allowlisted adapters. |
| Program Evolution | Diagnostics, workflow continuity, performance/network checks, remediation planning | Can prepare bounded assessments and handoffs; autonomous source repair/deployment is not enabled. |
| Fix Coding AI | Static review, runtime diagnosis, repair proposals | Review/diagnostic scope only; no autonomous source writes or deployment. |
| Program Creation AI | Requirements, program planning, supervised source generation | Generation requires configured provider plus explicit per-request processing/cost approval; no automatic execution/deployment. |
| Librarian | Knowledge intake, indexing, retrieval, coverage checks | Matrix and retrieval are live in the deployed evidence; arbitrary external acquisition remains gated. |
| Creator Agent | Requirements-to-design, parametric starter models, automation planning | Planning only; external CAD/vision integrations and physical actuation are not enabled. |
| Video Evolution AI | Production briefs and feedback-based revision proposals | A bounded local render smoke test passed in deployed logs; paid provider calls and publishing remain disabled. |
| Integration & Deployment AI | Contract/release/dependency/migration/health/rollback evidence validation | Deterministic evidence validation; it does not deploy or promote releases. |

## Runtime evidence observed

From the currently deployed Clone service logs:
- Clone interface smoke test: PASS (widget, status, auth, command, Clone identity, Master isolation).
- Matrix database startup: database and Matrix schema stages reached ready.
- Librarian/Evolver diagnostic: PostgreSQL full-text retrieval succeeded; Matrix read-only `SELECT 1` passed. Diagnostic explicitly performed no writes and created no work orders.
- Knowledge bootstrap: 14/14 registered catalog draw-point smoke checks passed in one recorded run; some agents used the approved local Markdown fallback, while others used PostgreSQL full-text retrieval.
- Knowledge retrieval acceptance: 21/21 checks passed; taxonomy reported 80 categories, 20 domains and 160 subcategories.
- Protected diagnostics: database checks, required audit-table presence, private-network TCP check and five loopback health requests passed without DDL/DML or Matrix mutation.
- Operating-log audit: 13 expected Clone streams found, no missing streams, hash chains verified; Master stream excluded. Two legacy Master-family streams were gated.
- Coordinator worker: deployed logs explicitly say it was not started / remains disabled until Clone-scoped routing is enabled and verified.
- A read-only external Render Postgres query was blocked by the database's empty external IP allowlist. No allowlist change was made; preserve this boundary and use the authenticated Clone-local status route or existing in-service diagnostics instead.

These are recorded evidence from the currently deployed build, not a fresh run of the latest repository commit. The deployed service is behind the branch head because automatic deployment is disabled.

## Order management and automation

The Concierge management path already has:
- Authenticated Clone endpoint `POST /api/admin/coordination/work-orders`.
- Clone-owned intake through `greenco_clone_control.submit_work_order`.
- PostgreSQL persistence, priority ordering, dependencies, idempotency, atomic claims, lease/heartbeat recovery, bounded retries and dead-letter handling.
- Required-capability matching and explicitly registered adapters.
- Approval queue for owner-submitted Clone work orders.
- Read-only status endpoint, runtime events, worker notes and dead-letter visibility.

Available adapters are intentionally narrower than general agent abilities:
- `research`: bounded discrepancy/evidence assessment.
- `knowledge`: Librarian orchestration, approved-library retrieval/indexing and knowledge gap intake.
- `operations`: bounded Clone coordination/advisory tasks.
- `software`: coding diagnostics/repair handoff and optional supervised training; no arbitrary source write.
- `engineering`: release/integration evidence validation; no deploy.
- `video`: only when the separately configured HTTPS endpoint and secret are available.

The live Clone Render service has `GREENCO_COORDINATOR_WORKER_ENABLED`, but the Clone startup path specifically checks `GREENCO_CLONE_COORDINATOR_WORKER_ENABLED`. That Clone-specific key was absent from the service's listed environment-variable names at audit time. Therefore the current live service does not automatically start the Clone worker. Do not substitute the Master/generic flag.

The worker must remain disabled until the latest branch passes CI, queue contents are inspected through the Clone-local authenticated route, and the Clone-specific service flag is added. Then deploy only the Clone service, verify a Clone-scoped worker heartbeat, submit a harmless approved test order, and verify claim → adapter execution → worker note → evidence → completed status. Never claim automation works based only on the environment variable or a live web process.

## General-purpose capability parity boundary

A specialist can be given common language, reasoning, retrieval, logging, testing and work-order interfaces. It cannot honestly be described as having every capability of ChatGPT merely because a role profile exists. Open-ended language generation, broad web research, multimodal perception, speech, code execution, external app actions and model-backed reasoning each require their own configured model/provider, tools, sandbox, permissions, cost policy and end-to-end tests. None should be enabled by silently granting unrestricted access.

## Required next gates

1. Wait for exact-head CI and security workflows after the recent syntax/test corrections.
2. Reconcile the deployed 13-tester report with the 12-profile source roster.
3. Verify every Clone role's current registry presence, heartbeat, knowledge read, write-proposal path, independent test result and work-order acceptance.
4. Implement a common capability contract and per-agent executable acceptance suite; preserve role-specific tool boundaries.
5. Add the Clone-specific worker opt-in only after the previous gates pass; deploy the Clone branch, not Master/main.
6. Seed the durable task register idempotently into the Clone-scoped queue, then verify one harmless end-to-end order before allowing the worker to process the remaining approved queue.
7. Keep protected actions approval-gated and retain all individual agent logs plus the central execution register.

**Status:** Audit committed as evidence/planning. Capability parity and unattended task execution are not yet complete or verified.


## 2026-12-09 — updated Clone language and knowledge-access status

The source branch now defines 13 Clone tester identities (12 service-level roles plus the knowledge-research worker). Master Control and Coordination AI are excluded from this roster. Every registered identity has a dedicated draw point and a per-agent access facade.

New source-level capabilities:
- Shared Matrix retrieval now carries the language foundation through the knowledge client and Concierge conversation blend: English foundation, vocabulary, slang/idiom, writing/communication, and language-intelligence reference material.
- The bootstrap agent smoke test checks that every Clone identity retrieves task knowledge and at least one language-foundation reference. The 22-volume read-after-index smoke and subject retrieval smoke must also pass; bootstrap now fails closed if any of these checks fail.
- Each agent can submit text-only knowledge proposals. Proposals are pending review; no agent can publish or directly ingest knowledge.
- All agents may propose taxonomy categories. The Librarian facade can activate or retire a category only with a matching owner-approved work-order audit. Retirement preserves records and links; physical deletion is not exposed.
- Matrix reads/writes, worker queue access, maintenance, and bootstrap require exact Clone service identity, both Matrix flags, and owner-verified database host/name isolation. Filesystem fallback is disabled; a retrieval outage is reported as unavailable and does not create a false knowledge-gap work order.
- Static coding review no longer crashes when knowledge retrieval is unavailable; the handoff retains a clear knowledge-unavailable state and repair-required flag.

Important limitations:
- These are source-level capabilities, not verified capabilities of the currently deployed revision.
- The live service's environment-variable names do not include the required Clone database identity settings. Render metadata shows the linked primary database is named `greenco-concierge-db` / `greenco_concierge_db`, Free plan, no external IP allowlist, expiry 2027-01-01. Whether this database is dedicated to Clone Matrix is unconfirmed. Do not connect, open the allowlist, change credentials, or upgrade it until the owner confirms.
- Browser speech input/output is optional and user initiated. No server-side speech model is enabled.
- Dictionary content remains rights-aware and mostly link/reference based. The historical 1913 Webster reference is not bulk-copied. No general-purpose translation provider or validated offline translation model is configured, so arbitrary-language translation is not claimed.
- The latest component auto-connect workflow passed; the exact-head security/regression workflow is still pending. No live deployment or external/public test was performed.

The historical runtime evidence above refers to the older deployed commit and must not be used to claim the new 13-agent, no-fallback, owner-verified database contract is live.
