# GreenCo Global — Owned Software Architecture

## Mission
Build GreenCo Global as an independently owned, modular software platform. GreenCo owns its orchestration logic, domain models, workflows, data contracts, policy engine, audit trail, and user experience. External commercial software is optional infrastructure or a replaceable capability provider—not the authority or source of GreenCo's core logic.

## Architectural rules
1. **Own the control plane:** GreenCo Master coordinates all programs, agents, queues, permissions, budgets, and release decisions.
2. **Own the domain logic:** business rules, customer entitlements, project state, billing calculations, and audit decisions remain in GreenCo-controlled modules.
3. **Provider independence:** connect paid/free model, search, storage, payment, email, media, and compute providers through narrow adapters. Never couple core logic to one vendor's SDK or proprietary prompt format.
4. **Standards before vendors:** use documented open protocols and formats where appropriate (HTTP/REST, OpenAPI, JSON Schema, OAuth 2.0/OIDC, SQL, PostgreSQL, OCI containers, OpenTelemetry). Treat these as interoperability guidance, not permission to copy proprietary implementation.
5. **No silent spend:** all paid calls require an explicit budget policy, per-request authorization where configured, and a recorded cost estimate/result. Default is disabled.
6. **Human authority:** no live money movement, trades, purchases, legal commitments, external device control, production releases, or destructive data changes without a specific authorization policy.
7. **Least privilege:** every agent receives a named identity, domain, scope, workload ceiling, and expiring credentials.
8. **Evidence traceability:** research outputs retain source, retrieval time, claim, confidence, and contradiction status.
9. **Safe evolution:** generated code runs in isolated test environments; tests, security scans, review, and rollback precede release.
10. **Data portability:** GreenCo-owned records use documented schemas and exportable formats.

## Program matrix
- **Master Concierge:** top-level intent intake, policy enforcement, delegation, synthesis, approvals, and status.
- **Coordination AI:** task decomposition, research staging, evidence normalization, conflict detection, and work-package preparation.
- **AI Coder:** code planning, implementation proposals, test generation, dependency review, and patch preparation. It cannot self-approve or deploy its own changes.
- **Domain coordinators:** business, science/R&D, software, media, operations/manufacturing, finance, customer support. Each has explicit scope and limits.
- **Execution workers:** stateless or bounded workers that claim authorized jobs, report results, and support retries.
- **Provider adapters:** optional connectors for model inference, web research, databases, object storage, payments, email, and compute.
- **Audit and observability:** immutable event history, metrics, traces, cost records, and incident reports.

## Request lifecycle
1. Authenticate user and identify tenant.
2. Parse intent and classify risk/domain.
3. Apply authorization, privacy, and budget policies.
4. Decompose work into typed tasks.
5. Assign eligible coordinators by scope, capacity, and health.
6. Gather evidence through approved adapters.
7. Normalize results and flag conflicts/uncertainty.
8. Execute only permitted tasks; stage restricted actions for approval.
9. Verify outputs with tests or independent checks.
10. Return a sourced result and persist an audit event.

## External commercial software integration
Maintain an adapter catalog with provider, capability, protocol, data classes, regions, retention, pricing, limits, failure modes, and exit path. Use official public documentation, SDK contracts, and API specifications as compatibility references. Do not copy proprietary source code, private prompts, undocumented internals, trademarks, or license-restricted assets. A paid product may be used only after its terms, data handling, price, and authorization are reviewed.

## Initial delivery phases
- Phase A: domain contracts, policy engine, coordinator registry, deterministic orchestration, audit events.
- Phase B: provider interfaces and mock adapters; contract tests; no paid credentials.
- Phase C: persistent queue and worker; retries, leases, idempotency, dead-letter handling.
- Phase D: AI Coder workflow; sandboxed builds, patch review, test evidence, rollback.
- Phase E: tenant accounts, customer workspaces, usage metering, payment adapter in test mode.
- Phase F: deployment hardening, monitoring, backup/restore, incident response, operational acceptance.

## Non-goals for the first release
No autonomous live trading, unapproved billing/payouts, automatic production deployment, unrestricted shell access, model training on customer data, or external hardware control.

## Acceptance criteria
A release is accepted only when unit/integration/security tests pass on the exact commit; migrations and rollback are tested; health/readiness are verified; secrets are not present in source; cost and permission limits are enforced; logs and audit events are observable; and a human release authority approves production deployment.
