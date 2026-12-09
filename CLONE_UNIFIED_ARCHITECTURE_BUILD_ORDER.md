# Clone Concierge — Unified Agent, Matrix, and Learning Architecture Build Order

**Build order ID:** CLONE-ARCH-001  
**Authority/scope:** GreenCo Clone development system only  
**Owner:** Founder / authorized owner  
**Status:** APPROVED DESIGN — implementation and runtime acceptance required  
**Master isolation:** Master Concierge, Master Control, and Master-directed queues are excluded. Do not read from, write to, claim work from, deploy to, or reactivate Master resources.  
**Canonical development branch:** `fix/librarian-retrieval-observability-and-gap-gating`



## 0. GreenCo initiative build pattern — governing principle

**The AI agents are the backbone of every initiative build. The programs are the tools the AIs use to carry out the build.**

This is the default GreenCo initiative pattern and applies to future Clone initiatives unless the owner explicitly changes it.

- **Initiative = the outcome to build.** Start with the owner's objective, intended users, boundaries, success criteria, and constraints.
- **AI agents = the coordinated workforce and backbone.** Concierge organizes the initiative, decomposes it into work, assigns specialist responsibilities, coordinates dependencies, reviews evidence, and reports progress. Specialist AIs contribute their reasoning and domain work; the Librarian supplies shared knowledge; the Evolver manages supervised improvement; testing and integration agents validate results.
- **Programs = tools and working instruments.** Programs, services, APIs, databases, sandboxes, interfaces, libraries, and external integrations are resources selected and used by the agents. They are not a substitute for the AI workforce and do not become independent authorities.
- **Shared foundation, reusable tools.** Agents should use common approved services and the Matrix where appropriate instead of creating disconnected duplicate systems. Each program must expose a documented interface, capability, owner/maintainer, permissions, dependencies, health signal, logs, and test contract.
- **Build from the initiative outward.** Translate the objective into architecture and acceptance criteria; map the required agent roles; inventory and select existing programs/tools; identify missing tools; create bounded work orders; integrate the pieces through Concierge; then test the complete outcome.
- **Agents must ask programs to support the initiative through defined interfaces.** A program's support response must state what it can do, what it cannot do, required inputs/outputs, dependencies, limits, permissions, failure modes, and test evidence. Agents must not assume a program supports a capability simply because it exists.
- **No tool gets authority merely by being connected.** Agents operate within least-privilege scopes. Spending, external commitments, credential or permission changes, production actions, publication, destructive operations, and deployment remain subject to the applicable owner-approval gates.
- **Initiative completion is outcome-based.** A collection of created programs or completed work orders is not itself success. The integrated initiative must meet its acceptance criteria, pass independent tests, produce evidence, and have a rollback and operating plan.

### Standard initiative lifecycle

1. Capture the owner's objective and preserve intent.
2. Define outcomes, non-goals, constraints, risks, and measurable acceptance criteria.
3. Concierge creates the initiative record, architecture plan, dependencies, and work breakdown.
4. Map AI roles and request written capability/support assessments from each relevant agent.
5. Inventory existing programs/tools; reuse, repair, or create only what is missing.
6. Assign bounded work orders to agents and program owners/adapters.
7. Integrate program outputs through shared contracts, Matrix knowledge, and Concierge orchestration.
8. Run individual component tests, cross-agent tests, end-to-end initiative tests, security checks, and recovery tests.
9. Evolver analyzes evidence and proposes controlled improvements; changes are retested and reversible.
10. Concierge presents verified outcome, unresolved limitations, operating instructions, and next actions to the owner.

### Required initiative records

Every initiative must have: a stable initiative ID; owner objective; architecture/build plan; agent responsibility and support matrix; program/tool inventory and interface contracts; dependency map; ordered work register; risk/approval register; per-agent operating logs; test and evidence records; rollback checkpoint; and final outcome report.


## 1. Mission

Build one coordinated Clone system in which the Concierge is the user-facing brain and central command point; the Matrix/Librarian is the shared, structured knowledge and language foundation; and every authorized Clone agent can use that foundation, perform its assigned specialist work, learn from verified knowledge, and return readable results through Concierge management.

Do not build isolated duplicate knowledge stores or disconnected agent workflows. Shared capabilities should be implemented once as common services/contracts and exposed to every authorized agent through governed interfaces. Specialist capabilities remain role-specific.

## 2. Required system architecture

1. **Clone Concierge — central command and user interface**
   - Accept user requests in plain language and preserve the user's intent.
   - Decompose requests into bounded work orders with scope, dependencies, required capabilities, priority, acceptance criteria, and approval requirements.
   - Route work to the correct Clone agents and coordinate multi-agent work.
   - Show readable progress, blockers, evidence, handoffs, and completion status.
   - Collect specialist results, reconcile conflicts, and provide one coherent owner-facing response.
   - Remain the only user-facing coordinator for this Clone build.

2. **Matrix / Librarian — shared knowledge and language foundation**
   - Maintain a structured, searchable knowledge matrix with domains, categories, subcategories, metadata, provenance, source/license status, timestamps, confidence, and version history.
   - Provide common retrieval APIs to all authorized Clone agents.
   - Support governed knowledge intake, comparison, deduplication, indexing, revision, archival, and gap tracking.
   - Support English reading and writing foundations: vocabulary, spelling, grammar, sentence construction, reading comprehension, writing formats, plain-language explanation, technical terminology, idioms, and clearly labeled slang/register.
   - Support language identification and translation/localization workflows with confidence reporting and bounded provider use.
   - Allow agents to propose additions and corrections; validate, compare, and approve them before they become shared canonical knowledge.
   - Preserve source references and distinguish verified facts, hypotheses, opinions, instructions, and untrusted input.
   - Enforce per-agent read scopes and governed write scopes; log every change.

3. **Common agent capability contract**
   Every Clone agent must implement and pass tests for:
   - Plain-language input and output.
   - English reading/writing and structured reporting.
   - Task decomposition, constraints, dependencies, uncertainty, and risk reporting.
   - Authenticated Matrix retrieval with provenance.
   - Governed knowledge-write proposals and read-after-write verification.
   - Concierge work-order intake/handoff using stable IDs and idempotency.
   - Identity, availability/heartbeat, current task, and append-only operating log.
   - Role-specific self-test, retry/recovery behavior, and evidence-backed completion.
   - Least-privilege tool access and safe handling of untrusted retrieved content.
   - Escalation for actions requiring owner approval.

4. **Specialist agents**
   - Retain distinct roles and specialist tools; do not flatten all agents into identical generalists.
   - Each agent must declare supported capabilities, unavailable capabilities, dependencies, resource limits, and approval boundaries.
   - Each agent must use the shared Matrix through the common contract and report to Concierge.
   - A declared profile or self-report is not proof; capability status becomes verified only after executable tests and current runtime evidence.

5. **Evolver — supervised continuous improvement**
   - Identify knowledge gaps, test failures, recurring handoff errors, stale information, and workflow inefficiencies.
   - Propose curriculum, knowledge, prompt/profile, and code improvements with provenance and expected outcomes.
   - Run bounded tests in the isolated Clone environment.
   - Compare before/after results and retain rollback points.
   - Never self-authorize source writes, model/provider spending, permission changes, production changes, or deployments.

6. **Concierge management and execution system**
   - Connect request intake to durable Clone-scoped work orders, capability matching, dependencies, adapter execution, worker notes, evidence, and completion verification.
   - Seed this build order and its child tasks idempotently using stable IDs.
   - Support status queries, retries, cancellation, lease recovery, dead-letter handling, and restart-safe resumption.
   - The worker must claim Clone-scoped tasks only. Reject Master, legacy-unscoped, or cross-service work.
   - Keep concurrency bounded and preserve work when Matrix or database services are unavailable.

## 3. Knowledge population / Matrix filling program

Implement the Matrix population pipeline as a first-class service, not a one-off script:

1. Inventory current Matrix schemas, taxonomy, documents, chunks, indexes, permissions, and retrieval interfaces.
2. Compare existing content before adding anything; detect duplicates and near-duplicates without discarding distinct sources.
3. Build and prioritize the English language volume and core agent-operating knowledge.
4. Ingest only approved/local sources unless a separately authorized external acquisition path is configured.
5. Preserve provenance, copyright/license status, source quality, confidence, and update dates.
6. Validate document parsing, chunking, indexing, search ranking, and retrieval references.
7. Run write/read round-trip tests in the Clone's approved sandbox and confirm that every authorized agent can retrieve the newly indexed material.
8. Add coverage reports and actionable gap work orders.
9. Make ingestion idempotent, resumable, observable, rate-limited, and safe under restart.
10. Keep speech optional and load-limited; do not enable paid services or high-resource processing without explicit approval.

## 4. Work-order support request to every program

All Clone programs are directed to support this architecture within their existing role and permission limits:

- **Clone Concierge:** own intake, orchestration, user-facing status, handoffs, and final verification.
- **Librarian:** own Matrix schema/taxonomy review, language-volume population, provenance, indexing, access tests, and knowledge gap reporting.
- **Evolver:** own staged improvement plans, test scheduling, regression analysis, and rollback recommendations.
- **Reasoning Core:** own decomposition, dependency mapping, risk/uncertainty analysis, and acceptance plans.
- **Conversation AI / Conversation Blend:** support natural-language intake, readable responses, context handoff, and language acceptance tests.
- **Fix Coding AI:** inspect implementation, identify defects, propose bounded repairs, and provide test evidence.
- **Program Creation AI:** produce reviewable implementation plans and artifacts when provider and per-request approvals are satisfied.
- **Clone Control:** enforce Clone-only scope, authority boundaries, work-order policy, and protected-action gates.
- **Creator Agent:** support interface/workflow design where assigned.
- **Video Evolution AI:** remain available for its bounded media role; do not make it a dependency for core Concierge operation.
- **Integration & Deployment AI:** validate contracts, migrations, dependencies, health checks, rollback evidence, and release readiness; it does not self-deploy.
- **Operations / testing components:** reconcile roster, tester coverage, heartbeats, logs, worker status, queue evidence, and end-to-end acceptance.

Each program must return a support assessment containing: accepted responsibilities, existing reusable components, missing dependencies, proposed tasks, estimated resource impact (no cost commitment), test plan, security/permission requirements, and blockers. No agent may expand its own authority.

## 5. Delivery phases and acceptance gates

### Phase A — Inventory and architecture mapping
- Reconcile actual Clone runtime agents, tester profiles, modules, Matrix interfaces, schemas, queues, and operating logs.
- Resolve the recorded 13-live-testers versus 12-source-profile discrepancy.
- Produce a component/dependency map and capability-to-agent matrix.
- **Gate:** exact inventory with source references and current runtime evidence.

### Phase B — Shared Matrix and language foundation
- Verify schema, permissions, taxonomy, ingestion pipeline, retrieval API, and per-agent knowledge draw points.
- Populate English language volume using approved sources.
- Implement governed write proposals and audit trails.
- **Gate:** each Clone agent passes read, propose-write, permission-denial, read-after-write, provenance, and restart tests.

### Phase C — Common agent contract
- Implement the common language, reasoning, retrieval, work-order, heartbeat, logging, and evidence interfaces.
- Keep specialist adapters constrained by declared capability and authorization.
- **Gate:** every active Clone role passes its own executable acceptance suite; unsupported capabilities are reported honestly.

### Phase D — Concierge management integration
- Connect intake → work order → capability match → specialist → Matrix draw → execution → worker note → evidence → verification → user-facing response.
- Seed this architecture order and child tasks idempotently.
- **Gate:** harmless end-to-end tests for knowledge, research, operations, software diagnostics, and engineering validation, all Clone-scoped.

### Phase E — Supervised self-learning and evolution
- Run gap detection, source comparison, knowledge proposals, curriculum, regression, and rollback workflows.
- **Gate:** improvements are traceable, tested, reversible, and cannot self-authorize protected actions.

### Phase F — Speech and optional expanded capabilities
- Assess speech input/output, language identification, translation, and other provider-backed abilities.
- Apply opt-in, rate, concurrency, resource, privacy, and cost controls.
- **Gate:** configuration and costs are disclosed; tests pass without overload; no paid provider use without owner approval.

### Phase G — Integrated acceptance and operational readiness
- Run full regression, security, data-isolation, queue, worker, restart/recovery, browser/interface, Matrix, and per-agent tests against one exact candidate revision.
- Verify Clone remains isolated from Master and production.
- **Gate:** complete evidence bundle, all critical findings closed, known limitations listed, rollback checkpoint recorded, owner review before any release.

## 6. Mandatory safety and authority boundaries

- Clone development branch and Clone test service only.
- No Master access or activation; no main/production changes, merges, public tests, or production deployment.
- No paid provider calls, purchases, external commitments, credential or permission changes, publication, destructive changes, or irreversible actions without required owner approval.
- No arbitrary code execution from work-order text, retrieved documents, or user-supplied knowledge.
- Source writes and deployments remain gated; use reviewable diffs, isolated tests, hashes, and rollback.
- Respect existing database network restrictions; do not open external allowlists to bypass the Clone-local access boundary.
- Maintain individual append-only agent logs and a central task/evidence register.
- Never mark a task complete because it was merely planned, queued, claimed, or self-reported.

## 7. Required completion evidence

For each phase, agent, and child task record:
- Stable task ID and assigned agent/capability.
- Prior and new status.
- Exact branch and commit SHA; deployed SHA if applicable.
- Work-order ID, worker ID, timestamps, and runtime heartbeat.
- Test command/suite and pass/fail output.
- Matrix source/document/chunk references and read/write evidence where relevant.
- Worker notes, result artifact, and independent verification.
- Blocker, rollback point, and next action.

## 8. Initial child work orders

- ARCH-001-A: Reconcile Clone runtime roster and tester count.
- ARCH-001-B: Map Matrix schema, taxonomy, ingestion/filling program, retrieval, and access policy.
- ARCH-001-C: Implement common agent capability contract and per-agent acceptance suite.
- ARCH-001-D: Implement idempotent architecture/task-register queue seeding and status evidence.
- ARCH-001-E: Verify Concierge-to-agent end-to-end order routing with harmless Clone-only test orders.
- ARCH-001-F: Implement supervised learning/gap-detection/knowledge proposal cycle.
- ARCH-001-G: Assess optional speech/language services with resource and cost gates.
- ARCH-001-H: Complete integrated Clone-only regression, security, restart, and isolation acceptance.

**Current status:** This document is the authoritative architecture build order in the Clone development repository. It is not yet proof that the order has been inserted into the live PostgreSQL queue or that the agents have accepted/executed it. Queue insertion requires the authenticated Clone-local database/management path. Do not report live acceptance until agent acknowledgements and work-order evidence exist.
