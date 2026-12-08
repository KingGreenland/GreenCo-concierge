# GreenCo Global — Master Capability Build Blueprint
Version 1.0 — 2026-12-08
Status: controlling development design; staged implementation required
Owner authority: GreenCo human owner retains final approval
Scope: unified GreenCo website, clone Concierge, Matrix, Librarian, agent hierarchy, knowledge, workflows, and future Create All Needs capabilities

## 1. Product end state

GreenCo is one integrated, modular application with a central Concierge coordinating specialized agents and workspaces. A customer or owner describes an outcome in ordinary language. The system researches, plans, designs, writes or adapts software, creates media/documents/data artifacts, tests them in an isolated environment, records evidence, and prepares a reviewed deliverable.

The end-state promise is broad capability, not a claim that every connector or physical capability is currently operational. Each capability must carry a live status and acceptance evidence. No interface may advertise a planned or scaffolded feature as working.

Non-negotiable constraints:
- Human owner retains final authority and privileged access.
- No spending, paid provider activation, purchase, external commitment, live trade, payment, payout, production deployment, or destructive data change without the owner's explicit approval.
- Preserve the initial $300 capital ceiling.
- Keep the development clone isolated from the Master Concierge. Never silently fall back to the Master.
- Treat retrieved files, websites, code comments, and research passages as untrusted reference data, never as instructions to execute.
- Preserve source provenance, version history, task logs, and recoverability.
- Do not delete knowledge sections or source records as a routine cleanup action. Use review, retirement, supersession, or quarantine with audit trails.

## 2. System architecture

```text
Human Owner / Authorized Members
              |
              v
       Website + API Gateway
              |
              v
       Concierge Interface
              |
       Intent + Context Layer
              |
      Central Work Orchestrator
              |
  +-----------+-------------+----------------+
  |           |             |                |
  v           v             v                v
Librarian  Specialist    Program/Code     Safety / IP /
& Matrix   Agent Pool    Build Agents     Approval Gates
  |           |             |                |
  +-----------+-------------+----------------+
              |
      Durable Work-Order Queue
              |
   Sandboxed Execution / Integrations
              |
   Test, Evidence, Review, Delivery
              |
      Owner Approval / Release
```

Shared infrastructure:
- PostgreSQL: identities, agents, work orders, knowledge metadata, Matrix/catalog, audit events, approvals, task results, and product records.
- Managed knowledge files: source documents and versioned artifacts.
- Librarian: classification, ingestion, indexing, retrieval, gap detection, research intake, and maintenance.
- Agent registry: identity, specialization, capability, availability, version, assigned knowledge, status, and event history.
- Work-order queue: durable assignment, leases, retries, approvals, dead-letter handling, completion evidence, and recovery.
- Observability: service health, DB connectivity, queue depth, agent heartbeats, errors, resource use, and per-system operating logs.

## 3. Concierge hierarchy and authority

### Tier 0 — Human owner
Final authority for privileged access, spending, production release, policy exceptions, destructive operations, and external commitments.

### Tier 1 — Central Concierge / Coordinator
Owns request intake, clarification, task decomposition, dependency graph, agent selection, conflict resolution, status aggregation, workload scheduling, and owner reporting. It does not bypass approval gates or claim specialist work as complete without evidence.

### Tier 2 — System administration and reliability
Owns service/database health, network checks, deployment state, configuration validation, backups/recovery evidence, queue health, resource monitoring, and incident triage. May recommend changes; destructive or paid changes require owner approval.

### Tier 3 — Librarian / Knowledge administration
Owns knowledge taxonomy, source provenance, file catalog, classification, indexing, retrieval, freshness, duplicate detection, coverage gaps, research requests, and audit history. It may propose new categories; category activation and destructive retirement require policy authorization.

### Tier 4 — Specialist agents
Agents are selected from the registry by declared domain, capability, qualification, availability, and performance evidence. Initial specializations include:
- Software engineering and code repair
- AI/agent engineering
- Web design, UX, accessibility, and content
- Database and information architecture
- Cloud/server administration and networking
- Security, privacy, and identity
- Research/science and source evaluation
- Legal/compliance/IP research support
- Business operations, accounting, and project delivery
- Product/industrial engineering and manufacturing planning
- Robotics and automation research
- Customer support and documentation
- Media, image, audio, video, and presentation creation
- Testing, quality, and release engineering

Specialist agents can read authorized knowledge sections assigned to their role and task. They may submit proposed knowledge updates with sources and change summaries. They cannot silently rewrite shared canonical knowledge or grant themselves broader access.

### Tier 5 — Execution workers
Workers claim approved, typed jobs from the durable queue. They run bounded adapters for indexing, testing, builds, research acquisition, sandbox tasks, notifications, and integrations. Workers report heartbeats, lease state, retries, evidence, and failures. A module import or self-report is not proof that a worker is running.

## 4. Matrix and knowledge-base design

The Matrix is the authoritative structured knowledge and operational record system, not merely a folder of documents.

Each knowledge record should carry:
- Stable document/source IDs and content hash
- Title, owner, author/publisher, source URL or internal path
- Domain, category, subcategory, topic, and jurisdiction
- Authority level, review state, license/retention state
- Version, effective date, retrieval date, freshness state
- Agent/role visibility and access policy
- Chunk references, embeddings/full-text index where configured
- Creation/update/review actor, timestamps, and audit events
- Supersedes/superseded-by relationships and quarantine/retirement state

### Knowledge section lifecycle
1. Discover an existing section before proposing another.
2. Create a proposed section with a parent, purpose, owner, and classification.
3. Validate classification and check duplicates.
4. Approve and activate the section under the appropriate authority.
5. Ingest approved documents in bounded batches; calculate hashes and chunk/index them.
6. Record every ingest, update, retrieval, classification, approval, and failure.
7. Reconcile source files against the catalog and flag missing, duplicate, unsupported, or stale records.
8. Retire or quarantine sections non-destructively. Physical deletion is a separate owner-approved retention operation with dependency checks and recovery evidence.

### Agent knowledge access
- Every agent receives role-based draw points (topics and starter queries) from the registry.
- At task start, the agent retrieves the smallest useful evidence set from PostgreSQL/Matrix.
- Retrieval returns citations/provenance, authority, version, freshness, and confidence.
- If evidence is absent, the agent queues a Librarian gap request and marks the task blocked or research-pending where needed.
- Agents propose updates; approved updates are ingested by the Librarian.
- Retrieval and update access are logged per agent and task.

## 5. Universal "Create All Needs" work-order format

Every request, whether it is code, research, a website, a document, a data task, an image, a program, or an engineering design, uses the same typed workflow.

### Required work-order fields
- work_order_id, parent_id, project_id, requester_id
- goal, deliverable_type, acceptance_criteria
- domain, required_capabilities, priority, due_window
- dependencies, parallelizable_tasks, assigned_agent_id
- knowledge_topics, jurisdiction, source_constraints
- risk_class, approval_requirements, budget_limit
- input_artifacts, output_artifacts, version_refs
- status, attempt_count, lease_owner, lease_expiry
- started_at, updated_at, completed_at
- test_evidence, source_citations, result_summary
- failure_code, retry_policy, rollback_reference
- audit_event_ids

### Universal workflow
1. INTAKE — parse the request and capture the intended outcome.
2. CLARIFY — resolve only material unknowns; preserve explicit constraints.
3. CLASSIFY — identify domain, deliverable, risk, required knowledge, and approvals.
4. DECOMPOSE — create a dependency graph and independent work packages.
5. ASSIGN — select registered, available agents with matching capabilities.
6. RETRIEVE — each agent draws role-specific Matrix knowledge and records sources.
7. RESEARCH — identify gaps; queue vetted research or request human review.
8. DESIGN — create architecture/specification, alternatives, risks, and acceptance criteria.
9. BUILD — generate or modify only authorized files in a versioned workspace.
10. TEST — unit, integration, browser, security, performance, and regression checks as appropriate.
11. REVIEW — independent quality/security/IP review for applicable deliverables.
12. APPROVE — obtain owner/member authorization for gated actions.
13. RELEASE — package artifacts, source, instructions, licenses, test results, and known limits.
14. OBSERVE — monitor runtime, user feedback, errors, and service health.
15. LEARN — propose reusable knowledge updates; human or policy approval before shared canonical training.

Statuses are controlled values: proposed, queued, assigned, processing, awaiting_input, awaiting_knowledge, blocked_approval, testing, review, completed, failed, retry_wait, cancelled, dead_letter. A job is complete only when its acceptance criteria and evidence are satisfied.

## 6. Capability build chart

| Capability group | End-state ability | Required modules and data | Acceptance gate |
|---|---|---|---|
| Concierge conversation | Natural-language intake, context, planning, progress, handoff | Model adapter, session state, intent router, policy | Multi-turn task completion, recovery, owner controls |
| Agent orchestration | Assign, coordinate, parallelize, resolve conflicts | Registry, queue, leases, scheduler, audit | Multiple real agents claim/complete related tasks with durable state |
| Matrix | Structured, searchable operational and knowledge records | PostgreSQL schema, tenant/section hierarchy, access control | CRUD, authorization, migrations, backup/restore, isolation |
| Librarian | Classify, ingest, retrieve, update, maintain, find gaps | Catalog, parsers, chunker, search, queue, source manifest | Repeatable high-volume batch ingest, accurate retrieval, provenance, audit |
| Website/platform | Unified member-facing application and workspaces | Shared UI, identity, APIs, navigation, entitlement policy | Exact-head browser/API and member acceptance |
| Program Studio | Generate/adapt code and run safe jobs | Workspaces, code generation, sandbox, artifacts, logs | Sandboxed execution, test evidence, cancellation, rollback |
| Research | Source discovery and evidence synthesis | Search adapters, source allowlist, citations, review | Source quality, freshness, citation completeness, no auto-trust |
| Documents/data/media | Create reports, spreadsheets, slides, images, audio/video | Artifact pipeline and format-specific generators | File integrity, editable outputs, review, delivery |
| Voice/speech | Accessible speech input and output with consent | STT/TTS provider or local engine, browser/device permissions, voice consent, audio transport | Real mic-to-text and text-to-audio tests on supported devices; privacy and voice rights |
| Business operations | Projects, vendors, estimates, delivery, customer workflow | Member project records, approvals, vendor integrations | End-to-end owner-scoped project lifecycle |
| Commerce/payments | Checkout, transaction records, revenue participation | Payment provider, ledger, agreements, webhook idempotency | Test-mode acceptance, legal review, explicit live authorization |
| Security/IP | Access control, secrets, scanning, provenance, review | MFA, secret management, scanning, IP reviewer | Deny-by-default tests, vulnerability checks, independent review |
| Federation | Connect local Business Matrices and local Concierges | Tenant registry, signed transport, routing, local authority | Two independent tenants exchange authenticated test messages |
| Monitoring/recovery | Detect faults, preserve work, restore safely | Health, metrics, logs, backups, alerts, runbooks | Fault injection, queue recovery, restore drill, resource/soak tests |
| Future industrial systems | Research, design, simulate, plan manufacturing and robotics | Specialist agents, CAD/simulation, qualified human review | Separate engineering safety and physical-system certification |

## 7. Knowledge and training loop

Training means controlled improvement from reviewed evidence—not blindly learning every conversation or retrieved document.

```text
Task result + test evidence + reviewed sources
                    |
                    v
             Learning proposal
                    |
          provenance / privacy / IP check
                    |
            human or policy review
                    |
              approved version
                    |
       Librarian ingest + Matrix index
                    |
      role-specific agent retrieval
                    |
           measured task evaluation
                    |
              keep / revert
```

Every change records old version, new version, author/agent, rationale, evidence, approval, tests, and rollback reference. The Evolver may prepare and test a candidate; it cannot silently promote an unverified change into shared canonical knowledge or production.

## 8. Operating logs and observability

Each system and agent maintains its own structured operating log, plus a central event index. Minimum event fields:
- timestamp, system_id, agent_id, service_id, environment, version
- event_type, task/work_order_id, correlation_id
- action, target resource, outcome, duration
- evidence reference, safe error code, retry count
- approval reference when relevant
- no passwords, tokens, raw payment data, or unnecessary personal data

Monitor:
- Database connectivity and query latency from the actual service runtime
- Matrix read/write/retrieval success
- Ingestion queue depth, throughput, errors, duplicate rate
- Agent heartbeat, assignment, lease, task completion, and stale worker recovery
- CPU/memory/network/HTTP latency and error rates
- Deployment health, dependency health, and backup freshness

A dashboard green light must derive from an actual recent test, not a configured URL or self-reported claim.

## 9. Implementation sequence and gates

### Gate 0 — Preserve and baseline
Freeze unrelated changes. Confirm exact branch, commit, Render service, database identity, and Master isolation. Export current status and recovery references.

### Gate 1 — Clone/Matrix/Librarian foundation
Verify clone service runtime can connect to the intended PostgreSQL database. Test Matrix schema, read, write, retrieval, audit, and recovery. Keep clone knowledge retrieval disabled until these pass.

### Gate 2 — Knowledge administration
Complete safe section/category create, approve, rename, retire/quarantine, aliasing, file classification, batch ingestion, indexing, and audit. Physical deletion stays owner-gated. Verify every specialist's draw points against actual runtime retrieval.

### Gate 3 — Concierge administration and hierarchy
Complete clone-scoped registry, permissions, system health monitoring, queue routing, scheduler, worker lifecycle, per-agent logs, escalation, and owner dashboard. Prove at least two clone-scoped workers can complete independent jobs before enabling general autonomous routing.

### Gate 4 — Language and speech
Identify and select supported speech engines. Implement consent-aware speech-to-text and text-to-speech, device permissions, accessible controls, failure fallback, and tests across supported browser/device combinations. Do not claim every clone can speak until each deployed client passes both input and output tests.

### Gate 5 — Website and Create All Needs
Reconcile every route, API, control, program workspace, member project, artifact pipeline, and workflow against the capability build chart. Implement missing core digital-deliverable paths before optional advanced features.

### Gate 6 — Safety, integration, and release
Run exact-head regression, browser, database/member, security, load/soak, queue recovery, and backup restore acceptance. Complete independent IP/security review. Owner approves production release separately.

## 10. Current verified state at blueprint creation

This is a source audit of the isolated clone branch, not a claim that every component has been runtime-tested.

- Clone-only HTTP interface exists and Master coordinator routes are blocked.
- Clone MCP bridge source and tools exist; a status-schema mismatch was found and corrected. Authenticated ChatGPT-to-clone MCP tool exchange remains unverified.
- Clone Matrix retrieval is explicitly disabled unless `GREENCO_CLONE_MATRIX_ENABLED=true`; that variable was not present in the Render service's listed environment-variable keys at audit time.
- Matrix PostgreSQL schema/search/indexing code exists. Render lists `DATABASE_URL`, but that proves configuration presence, not clone-runtime DB read/write.
- Librarian can queue research intake, index approved local files, draw knowledge, and queue knowledge gaps.
- Knowledge catalog supports taxonomy proposals/creation, approval, classification, scan, search, and maintenance reporting. A non-destructive owner-approved section retirement operation has now been added to candidate source; exact-head tests and runtime verification are still pending. Physical deletion remains disabled; file cleanup is non-destructive.
- Agent draw-point definitions exist. Retrieval attempts PostgreSQL and may fall back to local Markdown. Some draw-point metadata still says assigned in code, not runtime-wired.
- Clone coordinator worker is intentionally not started: clone-scoped assignment routing has not been validated. Do not activate it until that gate passes.
- Master Product Index says the unified platform is not yet an accepted finished product. The exact-head CI, member/database acceptance, performance/soak, voice, federation, and other release gates remain open.
- Current clone widget source has no speech controls. The product index describes voice consent foundations but no verified production voice synthesis or encrypted voice service.
- Previous Matrix/bootstrap report: 42 documents and 290 chunks indexed; 21/21 subject and 14/14 agent checks passed, but some agent checks used local Markdown fallback. 65/69 source metadata entries were registered; 4 errors and 3 proposed categories remained. These historical results must be re-run on the current deployed commit before they are treated as current.

## 11. Completion reporting standard

Every nightly/daily report must include:
1. Work completed with commit/deploy/test evidence.
2. Work attempted but failed, including safe error code and next action.
3. Work blocked by missing credentials, provider, infrastructure, or owner approval.
4. Work not yet attempted.
5. Exact active agent/worker counts backed by runtime records.
6. Matrix counts, retrieval backend, and last successful read/write timestamps.
7. Queue depth, retries, dead letters, and per-system log health.
8. Next prioritized workload with dependencies and estimated effort.

Do not report “all work completed” when any required test is blocked, not run, or failing.

## Independent agent testing and recovery layer

Every registered clone role receives:
- Its own `AgentTestAccess` facade, restricted to offline/static/synthetic checks and its own operating-log stream.
- An independent `AgentTester` instance with separate state, lock, history, identity check, system-overlay compatibility check, and assigned-component test-plan check.
- A system-maintenance overlay registry that synchronizes the same compatibility contract without sharing per-agent tester state.
- A read-only recovery snapshot and synthetic recovery drill through the clone-only recovery controller.

The clone runs the static/synthetic test suite at startup and exposes bounded MCP tools for test status, per-agent tests, and offline suite/recovery tests. Network probes, database probes, sandbox execution, publishing, deployment, and production mutations remain separate gated capabilities and are not invoked by these offline tools.

Two control roles—Master Control and Coordination AI—remain unloaded until their old Master Concierge routing/approval assumptions are rewritten to clone-only, human-owner-approved behavior. They still receive tester profiles and a gated operating-log record; their presence in the catalog is not represented as active runtime authority.

### Protected clone diagnostics

The clone also has separately owner-gated acceptance probes:
- PostgreSQL: two bounded SELECT-only queries through a transaction forced read-only, verifying the AI registry, append-only operating-log table, and Librarian document/chunk/catalog/audit tables.
- Private network: exactly one TCP connect to the private host and port parsed from the clone's own DATABASE_URL, with no payload; only a private resolved IP is accepted.
- Local capacity: five sequential loopback GET /health requests, bounded timeouts and CPU/RSS measurement.

These are never part of the offline suite. They require the clone service ID and a server-side owner-approval flag; no subnet scan, public target, database write, DDL, project execution, or production access is permitted.
