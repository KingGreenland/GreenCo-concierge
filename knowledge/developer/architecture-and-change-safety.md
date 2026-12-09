# Architecture and Change Safety

## Design principles
- Prefer small modules with explicit inputs, outputs, and ownership boundaries.
- Keep HTTP routing, business logic, persistence, and external integrations separate.
- Define typed contracts for module-to-module communication. Validate data at boundaries.
- Keep side effects at the edge; make core logic deterministic and unit-testable.
- Avoid hidden global state. Pass dependencies explicitly where practical.
- Record capability status accurately: implemented, configured, deployed, and verified are different states.

## Change workflow
1. Reproduce the current behavior and record a baseline.
2. Identify the smallest module and interface that should change.
3. Write acceptance criteria and regression tests before implementation.
4. Make one cohesive, reviewable change.
5. Run focused tests, then the full relevant regression suite.
6. Inspect the diff for unrelated changes, secrets, permission changes, and data exposure.
7. Deploy to an isolated development environment first.
8. Verify health and real user-facing behavior; retain a rollback path.

## Safe evolution
- Do not rewrite a working subsystem merely to make it look cleaner.
- Preserve API contracts unless a versioned migration is planned.
- Use feature flags for incomplete or risky capabilities.
- Keep production and development credentials, databases, and services separate.
- Consequential operations (payments, deletion, external publication, production deployment) require explicit authorization and audit records.
- Never infer approval to spend money or alter production from a general request to improve software.

## Useful architecture patterns
- Adapter: isolate vendor-specific APIs behind a small interface.
- Strategy: select an implementation through explicit configuration.
- Repository: isolate persistence operations from domain logic.
- Queue/worker: move slow, retryable work out of request handlers.
- Circuit breaker and bounded retries: prevent repeated calls to unhealthy dependencies.
- Idempotency key: make retrying a write safe.
- Outbox: reliably publish events after a database transaction commits.

## Review checklist
- Is the responsibility clear?
- Are inputs validated and outputs bounded?
- Are errors explicit and actionable without leaking secrets?
- Are permissions checked server-side?
- Are retries, timeouts, and idempotency appropriate?
- Can the change be tested and rolled back independently?
