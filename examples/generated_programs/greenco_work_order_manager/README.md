# GreenCo Work Order Manager — generated demonstration

A self-contained Python 3.12 / SQLite work-order system created as a capability proof for GreenCo Program Creation AI. It is local-only and uses synthetic test data.

## Versions
- v1.0.0: create, assign, transition, list, and audit work orders. Idempotency keys prevent duplicate submissions. Status transitions are constrained and event history is append-only through the public API.
- v1.1.0: backward-compatible SQLite migration adds due dates and tags, records a schema-upgrade event, supports overdue queries, and preserves v1 APIs and existing records.

## Run tests from repository root
    python -m unittest tests.test_generated_work_order_manager -v
    python -m unittest tests.test_generated_work_order_upgrade -v

## Safety and limits
- Standard library only; SQLite database path is supplied by the caller.
- Tests use temporary local databases and synthetic records.
- No network, external account, email, payment, device control, or deployment integration.
- No user authentication or multi-tenant isolation is implemented; do not expose this demonstration as a public service.
- v2 migration is transactional and idempotent for the tested v1 schema; production migration still requires backup, migration rehearsal, concurrency analysis, and owner review.
- The demonstration source is deterministic template-based code created after invoking the existing GreenCo requirements analyzer. It is not a live LLM/provider-generated artifact.
