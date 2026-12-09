# Data and Persistence Engineering

## Schema design
- Model entities around stable identifiers and explicit ownership.
- Add constraints for invariants: NOT NULL, unique keys, foreign keys, and check constraints.
- Store timestamps in UTC and make timezone conversion explicit at presentation boundaries.
- Represent money with integer minor units or exact decimal types plus ISO currency code; never binary floating point.
- Distinguish absent, unknown, empty, and zero values.

## Database operations
- Use parameterized queries and least-privilege database credentials.
- Use transactions for multi-step writes that must succeed or fail together.
- Keep transactions short; do not hold locks during network calls.
- Add indexes based on measured query patterns and inspect query plans.
- Make migrations versioned, repeatable where possible, and tested against a copy of representative data.
- Prefer expand-migrate-contract for changes that need zero-downtime compatibility.
- Back up before destructive migrations and test restore procedures.

## Reliability
- Use idempotency keys for retried create/payment operations.
- Use unique constraints to prevent duplicate processing.
- Apply bounded retries only to transient failures; use backoff and jitter.
- Do not retry non-idempotent writes without a deduplication strategy.
- Keep secrets and sensitive personal data out of logs and analytics.

## Data lifecycle
- Document purpose, access, retention, deletion, and export behavior.
- Enforce tenant/user ownership in every read and write query.
- Test cross-user and cross-tenant isolation explicitly.
- Keep test fixtures synthetic; do not copy production personal data into development without a documented approved process.
