# GreenCo Clone Concierge — Master Build Plan

**Plan ID:** CLONE-MASTER-PLAN-001  
**Scope:** Isolated Clone Concierge and Clone-owned agents only  
**Canonical source branch:** `fix/librarian-retrieval-observability-and-gap-gating`  
**Render service:** `srv-dc9j8jou01pc73a9sa10`  
**Status:** Governing plan; implementation and runtime acceptance are tracked separately  
**Master boundary:** The public/Master Concierge is excluded. Do not use it as a fallback, merge target, task source, registry owner, or deployment target.

## 1. Governing architecture

The Clone Concierge is the coordinating brain. It captures the owner's objective, preserves constraints, decomposes work, selects available specialists, coordinates dependencies, reviews evidence, and reports the result. Specialist agents provide domain work. The Librarian and Matrix provide governed shared knowledge. Evolver proposes improvements. Programs, APIs, databases, sandboxes, and integrations are tools used by the agents, not independent authorities.

Build shared capabilities once behind versioned interfaces. Each component must declare its identity, owner, version, inputs, outputs, permissions, dependencies, health checks, logs, tests, and rollback method. A document or module existing in GitHub does not prove it is installed, reachable, or active.

## 2. System boundary and operating modes

- Development and acceptance target only the Clone service and Clone-scoped data.
- Master remains suspended and untouched.
- Keep Clone auto-deploy disabled until exact-head checks and owner-approved deployment gates pass.
- Keep the coordinator worker disabled until queue ownership, database identity, registry scope, and Matrix scope are independently proven.
- Keep Matrix bootstrap, writes, and research workers fail-closed until the Clone's database and knowledge data plane are isolated.
- No paid services, plan upgrades, purchases, public releases, live payments, credential changes, broad permission changes, or destructive operations without the applicable owner approval.
- Use read-only diagnostics first. Never widen a database IP allowlist to bypass a blocked inspection path.

## 3. Canonical system layers

1. **Owner and authority layer** — authenticated owner identity, scoped approvals, stop/pause controls, immutable audit events.
2. **Clone Concierge layer** — intake, intent preservation, planning, task decomposition, delegation, dependency management, progress and final verification.
3. **Agent workforce layer** — individual specialist identities, live heartbeats, role capabilities, separate workspaces, independent testers and operating logs.
4. **Work orchestration layer** — Clone-scoped durable work orders, idempotency, priorities, dependencies, leases, bounded retries, dead-letter handling, approval gates and evidence references.
5. **Knowledge and Matrix layer** — source catalog, English language foundation, vocabulary, programming-language references, retrieval, citations, provenance, rights, versioning and governed write proposals.
6. **Program/tool layer** — document readers, code readers, language and editorial engine, translation, speech gateway, program creation, browser/API adapters, video worker and other registered tools.
7. **Verification layer** — per-agent testers, component tests, offline source/policy checks, database integration tests, security checks, interface tests, recovery drills and independent acceptance.
8. **Operations layer** — deployment controls, health, capacity, logs, metrics, backups, rollback and incident response.

## 4. Build sequence and acceptance gates

### Gate A — source-of-truth and clone isolation
- Confirm canonical branch, service ID, hostname, deployment SHA and Master suspension.
- Inventory every service, agent, idle worker, scheduled job, integration, queue, registry row, knowledge table and operating-log stream.
- Establish non-reversible database identity fingerprints for Master and Clone without exposing credentials.
- Enforce service-scope isolation for registry, Matrix/catalog/documents/chunks, work orders, operating logs, files and background jobs. Until the exact Clone database identity is proven, agent operational logs must remain local ephemeral files; database-backed log writes require `GREENCO_CLONE_DB_ISOLATED=true` and the exact Clone service ID.
- Prove both positive Clone access and negative cross-scope denial.
- Preserve Master records and data; no wholesale merge or deletion.

**Acceptance:** Clone cannot read, write, claim, heartbeat, or report under a Master-owned identity or record.

### Gate B — portable self-contained foundation
- Package the Clone's core runtime, configuration schema, adapters, tests, migrations, documentation and recovery procedure as one reproducible source system.
- Maintain a versioned `CLONE_RUNTIME_MANIFEST.json` and an offline `scripts/verify_clone_bundle.py` integrity checker plus a source-only `scripts/build_clone_bundle.py` packager; agents can call the verifier through their own workbench facade and the authenticated Clone MCP bridge.
- Separate portable core logic from provider-specific adapters and deployment configuration.
- Use environment-variable names and example placeholders only; never include secrets.
- Provide local/test mode with deterministic in-memory fakes and disposable databases.
- Provide a manifest of required files, dependencies, startup order, health checks, optional integrations and version compatibility. The required inventory must include every active Clone service-level AI module and the Clone knowledge-research worker, while excluding Master-only agent modules and Master fallback code.
- Verify a clean install/build from the manifest without relying on hidden Master resources.

**Acceptance:** bundle integrity passes; then a clean isolated environment can install, start, run offline tests, and report missing optional integrations without contacting Master or incurring charges. The clean-install and full runtime acceptance steps remain separate from source-manifest verification.

### Gate C — language and knowledge capability
- Complete the Clone English foundation: reading, interpretation, vocabulary, spelling, grammar, syntax, writing, editing, document formats and clear owner-facing explanations.
- Add reviewed dictionary/usage material, idioms and clearly labeled slang/register notes with provenance and rights status.
- Add language identification and translation with confidence and uncertainty reporting.
- Include the 48 existing `knowledge/developer/*.md` reference volumes in the portable source package so every agent can read the same curated foundation while Matrix ingestion is gated. Catalog programming languages, markup, data formats, APIs, compiler/runtime concepts and software architecture.
- Compare sources before deduplication; retain provenance, source links, rights status, content hashes and version history.
- Use approved Matrix retrieval and governed write proposals; verify every write with read-after-write retrieval.
- Do not use copyrighted dictionaries or reference works as stored training material without an appropriate license. Link-only references remain links.

**Acceptance:** each in-scope Clone agent passes reading, writing, interpretation, vocabulary retrieval, source citation and permitted write-proposal tests. Matrix-wide readiness is not declared until every in-scope agent acknowledges and passes.

### Gate D — individual testing and quality control
- One independent tester per Clone service-level AI and the Clone knowledge-research worker, each with its own checks, lock, state and bounded history.
- A separate site-level acceptance tester evaluates the complete Clone system.
- Each tester reports ready, busy, offline or degraded truthfully.
- Testers validate identity, assigned component, contracts, data boundaries, error handling, permissions, and regression cases. The program workbench is a first-class component in the independent test catalog with static and synthetic checks only.
- Batch testing synchronizes shared overlays once, uses bounded work and records results in each Clone operating stream.
- Recovery tests use synthetic state only and must prove rollback without touching production data.

**Acceptance:** exact roster parity across source, runtime, test access and operating logs; every tester passes its assigned suite; site-level acceptance passes independently.

### Gate E — controlled agent coordination
- Register each agent under a Clone-only identity and role.
- Require fresh heartbeats, live availability and declared capability compatibility before assignment.
- Route only through registered adapters and explicit operation allowlists.
- Preserve work-order IDs, idempotency keys, leases, bounded retries, worker notes and evidence references.
- No task text is interpreted as executable code.
- Keep concurrency low and use backoff; one failed agent must not block independent agents.
- Activate the Clone coordinator worker only after database and queue ownership gates pass.

**Acceptance:** synthetic Clone work orders complete end-to-end; Master, legacy-unscoped and unknown-scope work remains unclaimable.

### Gate F — interface and program creation
- Provide authenticated Clone-only interface and documented request/response contracts.
- Expose status, site inventory, approved document reading, operating logs, per-agent tests, offline acceptance and bounded Concierge collaboration.
- Give all 12 Clone service-level AI roles and the Clone knowledge-research worker their own workbench facade for allowlisted source inventory/read, static multi-file review and hash-pinned diff proposals. The two additional system-maintenance and test-audit utilities remain infrastructure, not service-level AI identities.
- Give connected AI clients equivalent Clone-identity-checked MCP tools for source inventory, source reading, project review and change proposals.
- Program creation must generate source, manifests, dependency declarations, tests, documentation and rollback instructions.
- Source changes must remain in-memory proposals until durable Clone-scoped proposal storage is verified; the future repository adapter must use protected feature branches and pull requests, never direct commits to protected/master branches.
- Programs execute only in an explicitly authorized disposable sandbox with resource limits, deny-all egress by default, no inherited secrets, and per-run approval.
- External browser/API actions require registered adapters and the relevant approval gate.

**Acceptance:** authenticated interface round-trips, source-read/path traversal/secret exclusion tests, hash-pinned stale-patch rejection, no repository mutation from proposal calls, negative authorization tests, sandbox acceptance only after explicit configuration, and no Master fallback.

### Gate G — operational readiness
- Review security, dependency vulnerabilities, secrets handling, ingress, backups, retention and recovery.
- Restrict Clone ingress to approved callers and verify owner authentication.
- Confirm deployed commit equals the accepted source SHA.
- Run bounded health/load tests, database checks, knowledge retrieval tests, worker tests and interface acceptance.
- Record a known-good rollback checkpoint and prove restoration.
- Keep public-facing release and Master removal as separate owner decisions.

**Acceptance:** all required gates pass with retrievable evidence. No source-only claim counts as runtime acceptance.

## 5. Required language and command contracts

The canonical syntax and schemas are defined in `CLONE_CONCIERGE_SYNTAX_AND_INTERFACE_CONTRACT.md`. Use that document for task, knowledge, tester, command-proposal, program-workbench, and result formats. The workbench source boundary and agent access contract are documented in `docs/CLONE_CONCIERGE_INTERFACE.md`. Version contracts; reject unknown fields or operations; do not silently reinterpret invalid requests.

## 6. Required evidence and status vocabulary

Use only these states:
- **INVENTORIED** — existence confirmed.
- **DESIGNED** — contract and acceptance criteria documented.
- **IMPLEMENTED** — source change committed.
- **TESTED** — exact commit passed the named automated tests.
- **RUNTIME-VERIFIED** — deployed Clone runtime demonstrated the behavior.
- **BLOCKED** — a specific prerequisite or access limitation prevents safe completion.
- **DEFERRED BY CONTROL** — intentionally disabled pending approval or safety gate.

Every assignment follows: identify → investigate → plan → implement → test → verify → record/close. A task remains open if any required stage is incomplete. Record exact SHA, test run, evidence link, blocker, rollback target and next action.

## 7. Current verified checkpoint (2026-12-08 review)

- Clone Render service is `srv-dc9j8jou01pc73a9sa10`, configured to branch `fix/librarian-retrieval-observability-and-gap-gating`, auto-deploy off, free plan, currently not suspended.
- Master Render service `srv-dc83l9tg1s2s738k9cfg` remains user-suspended on `main`; do not resume or delete it.
- Clone ingress is currently `0.0.0.0/0`; final isolation is not accepted until restricted and tested.
- Clone database target identity relative to Master remains unproven. The external database allowlist is empty; keep it closed.
- Clone matrix bootstrap/write gates remain disabled pending verified data-plane isolation.
- Clone coordinator worker remains disabled.
- Current Clone branch has individual tester source, language-intelligence source, English foundation, Matrix implementation and acceptance tests. These are source artifacts; current deployment and exact-head CI do not yet prove all of them operational.\n- Runtime source declares Python 3.12.10 and pins `render==1.13.0`; current official Render Python SDK documentation specifies SDK 1.10.0 or later and Python 3.11 or later for Sandboxes, so the declared version constraints are compatible. Actual installed runtime package and sandbox-group availability still require a non-mutating runtime check before execution.
- At the inspected exact head, multiple GitHub checks were queued and the CodeQL check was cancelled. No exact-head green acceptance result was available.
- No deployment or infrastructure mutation was performed during this review.

## 8. Immediate next actions

1. Obtain exact-head GitHub test and security results; resolve queued-run/runner availability.
2. Inspect the Clone startup/tester wiring and ensure source roster, test roster and runtime roster agree.
3. Complete database identity and service-scope isolation without exposing the database.
4. Restrict Clone ingress and verify owner-authenticated access.
5. Complete the portable package manifest and clean-environment test.
6. Complete language-volume ingestion only after the Matrix isolation gate passes.
7. Run per-agent and site-level acceptance, then obtain explicit deployment approval.
8. Deploy only to the Clone service and verify the deployed SHA and runtime evidence.
9. Re-audit all connections before any separate Master-removal decision.

## 9. Explicit non-goals for this plan

This plan does not authorize resuming or deleting Master, merging divergent branches wholesale, enabling production payments, purchasing infrastructure, enabling unrestricted autonomous agents, changing credentials, exposing the database, or publishing the Clone.

- Do not use the repository's legacy `render.yaml` as a Clone deployment blueprint: it points at a different historical branch and a named database. It is excluded from the portable bundle. Generate and validate a new Clone-only deployment specification only after the Clone database/service identity gates pass and the owner approves deployment.
