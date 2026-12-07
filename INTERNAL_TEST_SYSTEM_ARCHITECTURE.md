# GreenCo Internal Testing System — Architecture and Build Plan

Status: Integrated development-branch foundation with owner-authenticated inventory and offline test endpoints; not yet deployed to the clone.
Target: active evolution-test clone only. The old Master Concierge remains suspended.
Baseline: 3903bca8553875d276629a109eccc7f18ed5fb91.

## Purpose

Create one coherent internal verification system for GreenCo and its connected specialists. It must verify components individually and as an integrated system without weakening the protected network boundary or changing production state.

The installed development-branch foundation is deliberately offline and side-effect free:
- internal_test_system.py maintains the critical component registry, discovers repository Python modules, classifies modules by test domain, and enforces test-mode policy.
- build_system_assessment() produces a repository inventory report.
- run_offline_suite() parses discovered Python source with the AST parser and checks synthetic policy invariants. It does not import project modules, execute project code, contact PostgreSQL, open sockets, call a model provider, invoke agents, or write the Matrix.
- app.py exposes owner-authenticated GET endpoints at /api/admin/internal-testing/assessment and /api/admin/internal-testing/run-offline.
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

## Shared agent-facing service and internal recovery controller (development branch)

The agent-facing service is implemented in `internal_test_access.py`. It creates a distinct `AgentTestAccess` facade for each loaded GreenCo module and each active service AI. Each facade carries its own bounded agent identity for attribution; it does not grant authority. The stateless offline service remains common underneath. The Master Concierge receives its own `greenco-master-concierge` facade, and Program Evolution AI receives a separate `greenco-program-evolution-ai` facade. The runtime registration loop assigns the exact service identity to each specialist before its independent tester runs.

The facade exposes:
- `service_capabilities()`: available and unavailable operations.
- `list_components()`: defensive copy of the component test registry.
- `plan_tests(component_id=None)`: only static and synthetic modes.
- `assess_source_inventory(repository_root)` and `read_safety_invariants(repository_root)`.
- `run_offline_suite(repository_root)`: AST and synthetic checks only.
- `recovery_snapshot(repository_root)`: local source inventory and live in-process tester registry state.
- `plan_recovery(failure_code, repository_root)`: bounded, non-mutating recovery steps.
- `run_recovery_drill(repository_root)`: synthetic failure-isolation exercise.
- `recovery_manifest(repository_root)`: non-secret source recovery pointers.

`internal_recovery_controller.py` is the hosting-independent recovery layer. It reports missing or degraded tester instances, overlay mismatches, source coverage gaps, and registry errors. Its recovery plans never read credentials, contact a database or network, change production state, or deploy. It explicitly reports that live Matrix access and runtime recovery are unverified until separate protected tests exist.

The Concierge exposes owner-authenticated GET and POST controls at `/api/admin/internal-testing`. GET returns the recovery snapshot and test-access boundaries. POST accepts only offline-suite execution, synthetic recovery drills, bounded recovery planning, or a static manifest. Both routes require same-origin and owner authentication and have rate limits. The endpoints do not require database configuration.

Every service tester has an `internal_test_access_contract` check confirming that the owning module has a facade with the correct AI identity. Domain-specific static/synthetic checks cover the conversation engine, reasoning core, conversation blend, coordination, Master Control, Coder, Program Creation, Librarian admission, Creator, Video Evolution, and Integration/Deployment. The Evolver retains its own independent tester and facade. Tester status and history return defensive copies so callers cannot mutate private evidence.

The interface remains fail-closed: no protected database queries, live network probes, sandbox execution, production Matrix mutation, secret access, permission changes, deployment, or paid infrastructure changes are exposed. The internal recovery controller is a diagnostics and planning system—not a claim that it can repair an inaccessible host or restore a live database.

Integration status: development source and regression tests are updated. Runtime behavior in the isolated Concierge process remains unverified until the exact revision's CI passes and the clone can run the owner-authenticated internal-testing endpoint.
