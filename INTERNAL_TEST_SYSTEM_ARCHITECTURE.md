# GreenCo Internal Testing System — Architecture and Build Plan

Status: Integrated development-branch foundation with owner-authenticated inventory and offline test endpoints; not yet deployed to the clone.
Target: active evolution-test clone only. The old Master Concierge remains suspended.
Baseline: 3903bca8553875d276629a109eccc7f18ed5fb91.

## Purpose

Create one coherent internal verification system for GreenCo and its connected specialists. It must verify components individually and as an integrated system without weakening the protected network boundary or changing production state.

The installed development-branch foundation is deliberately offline and side-effect free:
- internal_test_system.py maintains the critical component registry, discovers repository Python modules, classifies modules by test domain, and enforces test-mode policy.
- build_system_assessment() produces a repository inventory report. The source inventory must classify every discovered Python module into an explicit test domain; unknown modules block the assessment and offline suite until reviewed. Registered component dependency paths are also checked for existence, so a present top-level module cannot conceal missing required dependencies.
- run_offline_suite() parses discovered Python source with the AST parser, checks synthetic policy invariants, and runs internal_test_simulator.py against deterministic fake adapters. The simulator tests idempotent queue intake, lease ownership/recovery, evidence-gated completion, retry/dead-letter, bounded concurrency/backpressure, protected Matrix gates, default-deny egress, sandbox review-only behavior, and Concierge/Librarian/specialist handoffs. It imports only the test harness; it does not import or execute production GreenCo modules, contact PostgreSQL, open sockets, call a model provider, invoke live agents, or write the Matrix.
- app.py exposes owner-authenticated GET endpoints at /api/admin/internal-testing/assessment and /api/admin/internal-testing/run-offline.
- owner-console.html provides the Internal Testing panel with inventory refresh and offline test execution controls.
- tests/test_internal_test_system.py, tests/test_app.py, and tests/test_owner_app.py cover the registry, policy gates, endpoint authorization, side-effect boundaries, and console integration.
- tests/test_greenco_program_workbench.py covers the existing source workbench's read-only access, secret/path protections, static review, and hash-pinned proposal behavior.

This is an operational offline plus fake-adapter simulation tier in development code, not yet a deployed clone-local runtime service or a complete network/AI/Matrix test suite. The source-coverage gate covers discovered Python source only; it does not prove route, database-table, worker-schedule, runtime, or external-integration coverage.

## Research basis

Use these as design references, not certification claims:
- NIST SP 800-218 SSDF: integrate secure development and verification throughout the lifecycle.
- OWASP ASVS 5.0: verifiable application controls for architecture, authentication, authorization, data protection, APIs, configuration, and logging.
- OWASP AISVS 1.0: testable AI controls for data integrity, input validation, model lifecycle, AI identity, supply chain, output control, memory/vector stores, agent orchestration, MCP, adversarial robustness, monitoring, and audit.
- Google SRE testing guidance: controlled stress and canary practices. Fault injection must be isolated, reversible, bounded, and approved.

## System coverage

Initial registry covers:
1. Clone concierge and web application.
2. Network access governance and member grants.
3. Network/system monitoring and explicit-target connectivity.
4. Infrastructure capacity recommendations and cost ceilings.
5. Connectivity, relay, and signed service communications.
6. Matrix/database and knowledge/business-matrix interfaces.
7. Coordinator, work orders, assignment governance, and runtime leases.
8. AI registry, workforce, identity, and self-reporting.
9. Master-control logic and concierge conversation/coordination specialists.
10. Program Creation AI and model gateway.
11. Evolver, evolution governance, and competency curriculum.
12. Coder/fix-review and artifact security.
13. Librarian, retrieval, knowledge admission, and provenance.
14. Shared logic and AI competency training.
15. Sandbox configuration and execution gate.
16. Recovery, incident response, and critical-event detection.

This is an initial critical-path inventory, not a complete source inventory. Reconcile every module, route, worker, database table, and scheduled process against MASTER_PRODUCT_INDEX.md before declaring coverage complete.

## Test layers

| Layer | Purpose | Allowed resources | Prohibited |
|---|---|---|---|
| Static | Parse, lint, dependency and policy checks | Repository files | Network, DB, side-effectful imports |
| Synthetic | Deterministic inputs and fake dependencies | In-memory fixtures | Real accounts, records, external calls |
| Integration simulation | Exercise handoffs with stubs/fakes | Test-only event bus and fake adapters | Matrix writes, real worker dispatch |
| Protected read-only | Verify clone-local health and read-only invariants | Explicitly allowlisted interfaces, SELECT-only role | Internet egress, DDL/DML, secrets |
| Isolated execution | Execute generated artifacts | Verified disposable sandbox, deny-all egress, strict quotas | Production credentials, host mounts, Matrix access |
| Release acceptance | Verify a candidate before promotion | Owner-approved clone candidate | Automatic production deployment |

GitHub may host source and code review, but it is not the authority for protected-network runtime tests. No external test runner receives a route into the Matrix.

## Required test families

### Network and security
- Default-deny access; explicit grant scope, expiry, revocation, and audit.
- No subnet discovery or unrestricted port scans.
- No implicit DNS, proxy, outbound HTTP, or egress fallback.
- Identity binding, service authentication, replay protection, and nonce expiry.
- Network partition and reconnect simulations using fakes.
- Tests cannot change firewall, access policy, secrets, or route tables.

### Matrix and data integrity
- Read-only role and SELECT-only contract.
- Tenant isolation and cross-tenant negative tests.
- Schema compatibility and backup/restore against disposable fixtures.
- Idempotency, duplicate work-order prevention, transaction rollback, and stale lease handling.
- Never run destructive tests against the shared live Matrix.

### Concierge and orchestration
- Request validation, identity/role routing, specialist selection, and handoff contracts.
- Timeouts, retries, cancellation, duplicate delivery, dead-letter handling, and recovery.
- Preserve user intent and approvals through every handoff.
- A specialist cannot escalate its own permissions or bypass the coordinator.

### AI, Program Creation, Coder, and Evolver
- Prompt injection and untrusted retrieval content treated as data, not instructions.
- Source provenance, license/review state, and traceability.
- Output schema validation, guardrail behavior, deterministic competency scenarios.
- Coder static review never executes code.
- Evolver produces evidence-backed proposals; it does not silently patch/deploy or claim foundation-model weight training.
- Independent tests evaluate proposed changes; the proposing AI cannot approve its own work.

### Librarian and knowledge
- Source allowlists, provenance, timestamps, license/review metadata, and retrieval relevance.
- Poisoned documents, prompt injection in retrieved text, malformed content, and stale evidence.
- Tenant and confidentiality boundaries; no secret or private-record leakage.

### Reliability and capacity
- Bounded concurrency, queue backpressure, timeouts, retries, heartbeat staleness, and graceful degradation.
- CPU/memory/load simulations using synthetic snapshots.
- Cost ceilings and no automatic paid scaling.
- Fault injection only in a disposable environment with explicit scope, abort threshold, and rollback.

### Recovery and audit
Each test run must record a unique run ID, code revision, environment identity, test profile, timestamps, outcome, and evidence digest. States are passed, failed, blocked, not_run, or inconclusive. Missing evidence is never a pass. Logs redact secrets and personal data.

## Route, database, and worker surface inventory

`internal_runtime_surface_inventory.py` statically parses the Clone HTTP
handler methods, SQL table declarations in Python/SQL source, and worker-like
modules/entry points. It scans test files for candidate references and returns
explicit route, table, and worker mapping gaps. It is available through
`GET /api/clone-interface/internal-testing/surface-inventory` and the
Clone MCP tool `runtime_surface_inventory`.

A static string reference is only a candidate test mapping; it is not proof
that the corresponding behavior is tested or that the test ran. The
site-acceptance suite therefore reports the mapping check separately and does
not equate inventory discovery with runtime acceptance. The inventory parser
does not import application code, connect to a database, execute SQL, start
workers, access the network, or modify the repository.

## Internal test result evidence ledger

`internal_test_result_ledger.py` creates a compact, hash-bound index for each
site, agent, offline, or protected-diagnostic test run. It records the run ID,
run kind, code revision when supplied, service identity, test counts, bounded
test identifiers/statuses, and a SHA-256 digest. It does not store raw source,
full logs, credentials, or private exception text. Each active agent facade can
append its own result event to its own operating-log stream.

The ledger labels every entry `reported_not_independently_verified`; a hash
proves the compact record's integrity, not that the reported tests actually ran.
Independent verification and artifact execution remain separate acceptance
steps. The ledger uses the existing append-only, hash-chained operational log:
- When the exact Clone database-write gate is verified and PostgreSQL logging
  succeeds, the record reports `postgresql_append_only` and `durable=true`.
- When the gate is closed or the database write fails, it falls back to the
  existing local hash-chained file and explicitly reports
  `local_ephemeral_hash_chained` and `durable=false`.
- A local fallback is not treated as durable persistence. No database write
  or schema initialization is attempted by the ledger itself.

## Permissions and safety gates

Automated test identities are read-only by default and never inherit owner privileges.

Hard prohibitions:
- Opening Internet egress or weakening the protected network.
- Reading/exporting secret values.
- Writing/deleting production Matrix data.
- Changing access policy, firewall, DNS, or identity configuration.
- Sending external messages, moving funds, trading, or controlling physical equipment.
- Deploying or purchasing/scaling paid infrastructure.
- Resuming the suspended old Master Concierge.

Protected read-only tests require owner approval and confirmation of the active clone environment. Sandbox execution additionally requires independently verified isolation, deny-all egress, bounded runtime/output, no provider key in the guest, and per-run approval. Approval to test does not itself authorize execution or deployment.

## Orchestration and result model

Future test runs use a manifest containing run ID, commit SHA, service ID, environment class, profile, component IDs, dependencies, preconditions, expected invariants, timeout/resource ceilings, and approval reference.

Per-test states: passed, failed, blocked, not_run, inconclusive.
Overall readiness is fail-closed:
- blocked if identity/environment cannot be verified or a safety invariant is unknown;
- failed if a required test fails;
- inconclusive if required evidence is unavailable;
- ready_for_owner_review only when required tests pass and no critical/high issue remains;
- released is a separate human-authorized decision.

## Rollout sequence

1. Inventory foundation (current): registry, source-presence checks, mode policy, unit tests.
2. Static suite: compile/AST/dependency/security checks, import-side-effect audit, route/worker/table reconciliation.
3. Synthetic contracts: shared fixtures for network, identity, Matrix, coordinator, concierge, AI, Coder, Evolver, Librarian, and recovery.
4. Integration simulator: fake event bus, fake Matrix adapter, deterministic work-order queue, and fault injection.
5. Clone-local diagnostics: owner-protected, read-only invocation inside the clone; no Render control-plane testing and no outside-in probe.
6. Isolated execution: only after sandbox isolation is proven and a specific run is approved.
7. AI-assisted triage: specialists summarize evidence and propose patches; independent tests and owner review gate changes.
8. Release acceptance: clone candidate only; deployment remains disabled unless separately authorized.

## Acceptance criteria for operational status

- Full source/module/route/worker/table inventory reconciled.
- Every critical component has unit, negative, integration-contract, and recovery tests.
- Cross-component scenarios cover normal, degraded, malicious-input, timeout, cancellation, and recovery paths.
- Protected read-only identity and database role verified inside the clone.
- External egress denied by policy and independently tested.
- Sandbox isolation proven with a harmless canary before untrusted code testing.
- Reports are durable, redacted, traceable, and fail-closed.
- No test can deploy, spend, alter access, or mutate production data.
- Required evidence passes on the exact candidate revision.
- Human owner approves promotion or deployment.

## Clone program-creation/evolution qualification campaign

The 100-case qualification catalog is tracked in
`docs/CLONE_PROGRAM_CREATION_EVOLUTION_100_CASE_QUALIFICATION.md`.
`clone_qualification_campaign.py` parses and validates all 100 ordered case
IDs, exposes a read-only preflight, and rejects mocked/host-subprocess evidence
as end-to-end qualification. The Clone internal-testing status response now
includes this preflight report.

This addition is a catalog and evidence gate, not an execution runtime:
- The current `sandbox_runner.py` reports `render_sandboxes`, not a
  Clone-owned runner. Therefore the campaign remains blocked at Gate 0.
- The preflight does not execute generated code, open network access, access
  the database, mutate source, or deploy.
- A future qualifying run must attest deny-all egress, enforced resource
  limits, cancellation, cleanup, immutable artifacts, and auditable records.
- A verified isolation attestation only makes the gate ready for a specific
  owner approval; it never authorizes execution by itself. Every run requires
  its own owner-approval reference.
- Every case requires the exact artifact hash, independent oracle hash,
  evidence reference, independent review, and separate final owner acceptance.
  A validated evidence envelope remains `awaiting_independent_review`; it
  cannot mark a case passed or persist a result by itself.
- No 100-case end-to-end execution has occurred. Current verified campaign
  result remains 0/100 executed and 0/100 passed.

The agent test-access facade also exposes
`submit_program_change_proposal()`. It creates a hash-pinned workbench
proposal and passes it to `greenco_program_proposal_store.py`, which stores
the diff as a Clone-scoped `software` work order with
`requires_approval=true`. Persistence is refused unless the exact Clone
service scope and existing Clone database-write isolation gate are both
verified. The queue payload is size-bounded and path/hash validated. This
adapter does not initialize schemas, apply source changes, execute programs,
commit, or deploy. With the current database gate closed, submissions return
a blocked status and do not touch the database.

The authenticated Clone test gateway also exposes
`GET /api/clone-interface/internal-testing/qualification` and
`POST /api/clone-interface/internal-testing/run-site-acceptance`. Site
acceptance now checks that both the qualification catalog and proposal-store
components are present in the reviewed component registry, and that the
qualification preflight reports 100 cases without authorizing execution. The
MCP bridge exposes `qualification_campaign_preflight` and
`submit_program_change_proposal` as Clone-identity-checked tools. It is
Clone-only, HTTPS-only, bearer-token protected, rate-limited, accepts only an
empty JSON object, and returns HTTP 503 when the independent site-acceptance
report is not accepted. It does not enable deployment, network probes,
database probes, or generated-code execution.


## Domain-specific Clone agent profile checks

Each of the 13 registered Clone service-level testers now receives an `agent_profile_contract` check in addition to tester identity and its assigned component test-plan check. The checks exercise the owning agent's deterministic domain contract with synthetic inputs:

- Program Evolution: known-good/incomplete evidence assessment and supervised-upgrade gates.
- Fix Coding: syntax-defect detection without source modification or execution.
- Program Creation: review-only program plan with execution/deployment disabled.
- Filing/Librarian: English reference retrieval, writing-category classification, and proposal-only knowledge write policy.
- Concierge: baseline response plus Clone Control handoff; Master remains excluded.
- Conversation AI, Reasoning Core, and Conversation Blend: response, structured reasoning, and additive blend contracts.
- Clone Control: Clone ownership and no Master invocation.
- Creator Agent and Video Evolution: bounded planning with rendering/execution/deployment disabled.
- Integration/Deployment: release manifest validation without running tests or deploying.
- Knowledge Research Worker: pure fail-closed checks for Clone identity, Matrix isolation, and database write gates.

The site-level acceptance run now synchronizes overlays once, executes all 13 independent agent testers, and fails if any profile contract fails or any overlay upgrade is pending. Each profile check writes bounded evidence to that agent's operational log. These checks may perform read-only Matrix retrieval when the Clone Matrix gate is verified; they do not write knowledge, enqueue work, call external model providers, execute generated source, deploy, or modify Master.

A profile-contract pass is not a live worker heartbeat or a substitute for the 100-case program execution campaign. The latter remains blocked until the Clone-owned sandbox isolation controls and durable evidence path are independently verified.
