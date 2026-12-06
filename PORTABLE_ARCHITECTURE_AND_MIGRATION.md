# GreenCo Portable Architecture and Release Migration Contract

## Purpose

This document defines how GreenCo's logical AI routes, identities, knowledge access and work history move with the Concierge between isolated development, test and production environments.

**Status:** implementation contract and migration checklist. It does not claim that every integration is already connected or that production is ready.

## Canonical route

`Master Concierge -> Coordinator -> Librarian -> Shared Knowledge Matrix`

Specialist components request knowledge through the Librarian interface. The Librarian enforces bounded inputs, jurisdiction/source scope, approved-source visibility and gap-work intake. The Knowledge Matrix remains the canonical store for provenance-linked documents, chunks, source approvals, research tasks and access audit records.

- Text retrieval: `librarian_orchestrator.retrieve_approved_source()` for source-scoped corpus access.
- Agent task retrieval: `librarian_orchestrator.draw_for_task()` for agent draw-points, approved matrix retrieval and gap handling.
- Binary model artifacts: `librarian_orchestrator.retrieve_approved_model_artifact()`; binaries are never placed in text chunks.
- The Language AI must not create a second dictionary, slang, language-model or translation database.
- Direct database access by specialist modules is not the normal knowledge route. Narrow exceptions must be documented and mediated by the Librarian.

Retrieved material is reference data, not instructions. It cannot grant permissions, alter system policy, execute code or authorize external actions.

## Portable component contract

Every component that participates in coordination must declare:

1. Stable component ID and interface version.
2. Role and bounded capabilities.
3. Required services (Coordinator, Librarian, Matrix, task queue, optional external adapters).
4. Configuration keys by name only; secret values remain in the hosting provider's secret store.
5. Readiness and health probes that distinguish process liveness from dependency/queue readiness.
6. Persistence requirements and migration compatibility.
7. Audit events and evidence references.
8. Explicit external-action permissions and human approval gates.

Logical routes are version-controlled interfaces and configuration. Infrastructure-specific values (database host, service ID, domain, credentials, allowlists and provider endpoints) are rebound at each environment. Do not hard-code a development URL or credential into component code.

## Environment separation

- Development, test and production are separate release targets.
- Each environment must have a verified database identity and an explicit environment label before any schema migration or resource import.
- A shared `DATABASE_URL` variable name does not prove that databases are separate.
- Do not run bootstrap/import scripts when the destination database identity is uncertain.
- Never broaden a database IP allowlist to `0.0.0.0/0` to work around blocked inspection.
- Production remains on its own branch/service and must not be changed by test releases.

## Release/migration checklist

### Before moving a release
- [ ] Record source branch, exact commit SHA, current live deploy ID and service ID.
- [ ] Confirm target environment and owner-approved release scope.
- [ ] Verify database identity without exposing credentials; confirm it is not production when targeting test.
- [ ] Record schema version and migration status.
- [ ] Export/retain a recoverable backup or provider-supported restore point.
- [ ] Inventory required environment-variable names and secret references; never copy secret values into Git.
- [ ] Confirm component IDs, route/interface versions and permission scopes.
- [ ] Confirm queue state, active leases, retry items and dead-letter counts.
- [ ] Ensure migrations are forward-compatible with the currently running application.

### Deploy and verify
- [ ] Apply only reviewed, environment-scoped schema migrations.
- [ ] Deploy the exact intended commit to the isolated target.
- [ ] Wait for Render's deploy state to become `live`; an accepted trigger is not success.
- [ ] Check HTTP liveness and application readiness separately.
- [ ] Authenticate as the owner and verify owner-only controls without bypasses.
- [ ] Run a synthetic chat round-trip and verify the response correlation/session ID.
- [ ] Verify a Librarian retrieval against an approved source and inspect provenance.
- [ ] Verify a work-order handoff, idempotency, completion, retry and recovery using synthetic tasks.
- [ ] Confirm no duplicate work, cross-project leakage or permission escalation.
- [ ] Inspect runtime errors and queue/dead-letter metrics after the smoke tests.

### Cutover and rollback
- [ ] Keep production traffic on the old release until all acceptance gates pass.
- [ ] Rebind production infrastructure configuration only through an approved release procedure.
- [ ] Keep database migrations backward-compatible for the rollback window.
- [ ] Rollback the application to the last known-good commit if verification fails.
- [ ] Do not assume application rollback reverses database writes, migrations, messages or external side effects.
- [ ] Preserve audit logs, customer data rights and evidence during incident response.
- [ ] Record exact before/after commit, deploy ID, schema version, test results and unresolved defects.

## Operational truth and readiness

A `/health` HTTP 200 proves only that the configured health handler answered. It does not prove chat, model reasoning, database retrieval, work-order execution, owner authentication, external research or queue health.

Readiness must report distinct states:
- `process`: process is running.
- `dependencies`: required database/services are reachable.
- `chat_round_trip`: an authenticated synthetic conversation completed.
- `knowledge_route`: Librarian retrieved an approved, source-linked result.
- `coordinator`: worker heartbeat and queue lease are current.
- `queue`: queued, retry and dead-letter counts are visible.
- `governance`: owner approval and external-action gates are active.

Never convert a missing/unverified check into a passing status.

## Founder control and change boundaries

- Human administrator retains final authority over mission, ownership, release and sensitive external actions.
- No AI may self-promote, expand its own permissions, change the production target or bypass approval.
- No payments, purchases, customer messages, public deployments, trading, or physical-system commands without their separate authorization and tested safeguards.
- Emergency stop is a governed incident procedure, not a magic phrase or unauthenticated endpoint. A stop must halt new external actions, isolate affected components and preserve evidence; resumption requires fresh owner authentication.
- Retirement/decommissioning is separate from emergency suspension and must preserve legal records and customer data rights.

## Current baseline — 2026-12-06

- Isolated test service: `srv-dc9j8jou01pc73a9sa10`, branch `feature/concierge-evolution-coordinator`, live deploy commit `7e0d546629e4ebd4c16222517314859f4281edb3`.
- Production service: `srv-dc83l9tg1s2s738k9cfg`; not changed.
- Test service currently reports HTTP `/health` 200 in Render logs, but application monitor state is `degraded`; sampled queue showed queued work, retries and 16 dead-letter work orders.
- Test service ingress is currently configured with `0.0.0.0/0` and a public Render subdomain. This is not a secured private development boundary. Do not treat it as safe for sensitive use.
- A live chat round-trip and authenticated owner status read were not verified in this session. Direct HTTP access from the current execution environment was unavailable; no successful chat POST is claimed.
- PR #115 is draft/unmerged. Its language adapter is not wired into the live chat route, resource binaries have not been imported, and database separation has not been independently verified.
- Latest PR #115 regression workflow ran 1,029 tests: 1,001 passed, 25 skipped, 3 failed and 1 errored. Conversation AI and CodeQL workflows passed. The four regression issues are recorded for correction before release.
- No production deployment, production database write, merge, paid service, or purchase was made.

## Recovery checkpoint

Preserve the live test service's current deploy and the queue records. Do not clear the queue or reset dead-letter items during recovery. Use the exact service/commit/deploy identifiers above to re-establish state. If the service must be made private, configure an owner-approved access boundary in Render before using it for private data; do not guess the owner's IP or open database ingress.
