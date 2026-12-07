# GreenCo Internal Testing System — Architecture and Build Plan

Status: Integrated development-branch foundation with owner-authenticated inventory and offline test endpoints; not yet deployed to the clone.
Target: active evolution-test clone only. The old Master Concierge remains suspended.
Baseline: 3903bca8553875d276629a109eccc7f18ed5fb91.

## Purpose

Create one coherent internal verification system for GreenCo and its connected specialists. It must verify components individually and as an integrated system without weakening the protected network boundary or changing production state.

The installed development-branch foundation is deliberately offline and side-effect free:
- internal_test_system.py maintains the critical component registry, discovers repository Python modules, classifies modules by test domain, and enforces test-mode policy.
- The AST-only startup audit identifies high-risk database, network, subprocess, thread, and code-execution calls evaluated during module import. It skips function bodies and the guarded main entry point; findings are surfaced for startup reliability review without importing source modules.
- build_system_assessment() produces a repository inventory report.
- run_offline_suite() parses discovered Python source with the AST parser and checks synthetic policy invariants. It does not import project modules, execute project code, contact PostgreSQL, open sockets, call a model provider, invoke agents, or write the Matrix.
- app.py exposes owner-authenticated GET endpoints at /api/admin/internal-testing/assessment and /api/admin/internal-testing/run-offline.
- internal_test_ledger.py appends redacted test-run, test-event, agent-operation, and system-event records to PostgreSQL table greenco_internal_test_events. A dedicated direct ledger connection creates and writes only this audit table, bypassing the general reconnect wrapper so test logging does not create additional Matrix connection-telemetry writes; ledger reads use a session configured read-only.
- internal_test_simulator.py runs deterministic fake-adapter contracts for queue idempotency, protected Matrix read/write gates, default-deny network behavior, sandbox review-only behavior, Concierge/Librarian/specialist handoffs, retry/dead-letter, and lease recovery.
- The simulator also checks a bounded capacity-governor model: two active jobs, three queued jobs, overflow rejection, and ordered draining. This validates backpressure logic without generating real traffic.
- internal_test_scheduler.py provides a clone-local background schedule for the offline static/synthetic/integration-simulation suite. It starts only on the identified evolution-test service, after the HTTP listener binds, and records each run centrally. Default interval is six hours; no additional service or paid infrastructure is created.
- greenco_bootstrap.py binds the Render port using only standard-library imports before loading app.py in a background thread, then delegates requests to the existing Handler. The application runtime, agent logs, and test scheduler initialize after the listener is available.
- A failed scheduled suite receives one bounded automatic retest after the first failed run is durably recorded. Both outcomes remain in the ledger; an inconclusive result caused by unavailable audit storage is not retried as if it were a test failure.
- internal_test_network.py provides an owner-authenticated exact-target TCP diagnostic. It requires a configured host-and-port allowlist, verified clone identity, a private resolved IP, one connection maximum, and a two-second timeout ceiling; it sends no payload and performs no scanning.
- internal_test_capacity.py provides an owner-authenticated loopback-only capacity smoke test: at most five sequential GET /_internal/bootstrap-health requests to 127.0.0.1, 1.5-second per-request timeout, bounded total duration, and basic CPU/peak-RSS observations. It is a smoke check, not a stress test, and cannot reach external hosts.
- internal_test_database.py provides a clone-only PostgreSQL acceptance probe using a direct session configured default_transaction_read_only=on, a 3-second statement timeout, and a 1-second lock timeout. It checks connection and presence of the test ledger, worker-note, and Librarian audit tables; it does not initialize schema or perform DDL/DML. The separately appended test-run record writes only to the dedicated audit ledger.
- Owner endpoints expose these protected diagnostics only after authentication. Both require an existing ledger table for durable evidence; if evidence cannot be recorded, the result is inconclusive.
- The existing greenco_worker_notes.py path records started/completed/failed lifecycle notes for PostgreSQL-backed work orders, associates optional specialist AI IDs, and mirrors the audit event into the Librarian knowledge_access_audit table. Its summaries, evidence references, and details now use the shared secret/PII redaction functions.
- At runtime initialization, every already-loaded GreenCo Python module receives an individual system_event entry keyed by its module identity. Specialist agents, Master Concierge, and Evolver also receive their own startup entries; subsequent work-order lifecycle notes remain attributable to the worker and specialist AI.
- The admin offline runner records its result before returning success. If durable persistence fails, the endpoint returns an inconclusive/503 response rather than presenting an unrecorded run as complete.
- /api/admin/internal-testing/events provides owner-authenticated, bounded, read-only access to recent ledger entries, optionally filtered by agent ID.
- owner-console.html provides the Internal Testing panel with inventory refresh and offline test execution controls.
- tests/test_internal_test_system.py, tests/test_app.py, and tests/test_owner_app.py cover the registry, policy gates, endpoint authorization, side-effect boundaries, and console integration.

This is an operational offline test tier in development code, not yet a deployed clone-local runtime service or a complete network/AI/Matrix test suite.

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

## Shared agent-facing service (development branch)

The shared agent interface is implemented in `internal_test_access.py`. During Concierge startup, the Master application binds it to every already-loaded GreenCo Python module in the repository root (including network, database, governance, monitoring, and specialist modules) without importing additional modules. The runtime AI registration loop also binds it to specialist modules loaded later. The AI registry adds the `internal_test_access` capability to agents reporting `available`, `busy`, or `degraded` status; unknown/inactive catalog entries are not mislabeled as active users. The Master Concierge imports the interface directly. Program Evolution AI has a separate lifecycle entry point, so the Concierge binds the interface directly to its module without routing it through the generic `self_report()` hook; the Evolver also records a compact adapter snapshot in its cycle summary.

Common agent methods:
- `service_capabilities()`: reports available and unavailable operations.
- `list_components(agent_id)`: reads the shared component registry.
- `plan_agent_tests(agent_id, component_id=None)`: returns only static and synthetic profiles.
- `run_shared_offline_suite(agent_id, repository_root)`: runs the shared offline suite and attributes the request to the caller.
- `evolver_test_snapshot(repository_root)`: compact Evolver adapter over the same assessment and offline suite.

The caller-supplied agent ID is audit attribution, not authentication. Registry results are defensive copies, and all source inventory/offline-suite operations are restricted to the repository root. All agents receive the same non-privileged interface. The interface cannot grant protected read-only access, live network probing, sandbox execution, Matrix writes, secret access, permission changes, deployment, or paid infrastructure changes. Those remain separate owner-controlled gates.

Integration status: source implementation and regression tests added on the development branch. The active clone has not been deployed with this change; no live agent has yet been verified using the interface. The ledger is code-complete at source level but its PostgreSQL schema has not been applied or exercised against the clone. Per-agent records are logically partitioned by actor_id; agent modules have a shared logging method, but complete instrumentation of every agent work action remains outstanding. GitHub runner checks and clone runtime verification remain outstanding.
