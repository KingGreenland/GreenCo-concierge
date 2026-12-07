# Founder runtime control — FINALIZED PENDING ISOLATED TESTING

## Purpose

This change connects the founder-governance declaration to the coordinator's durable work-claim path and the Program Evolution AI. The database control record is fail-closed: if the control table, row, or database is missing/unavailable, work execution is denied.

## State model

- `hold`: default state. New coordinator claims and new Program Evolution cycles are blocked.
- `running`: execution may proceed, but only under the existing service feature flags, adapter allowlists, and approval gates.
- `retirement_requested`: non-destructive terminal hold in this interface. It does not delete data, revoke credentials, or shut down infrastructure. Manual retirement review is required.

Already-running adapter work may finish. A hold is checked before each new claim; this is not a hard process kill and cannot safely interrupt arbitrary code already executing. This implementation is not a global kill switch: it does not yet block every direct HTTP action endpoint, revoke credentials, suspend Render, or stop every application process. If the Evolver was held at application startup, changing state to RUNNING does not automatically start its maintenance thread; a controlled process restart is required.

## Founder identity and authentication

The application must authenticate the request through the existing Google OIDC owner session. A state change is then accepted only when that verified session email exactly matches the separately configured `GREENCO_FOUNDER_EMAIL` environment variable. Resume and retirement requests additionally require a recently issued signed session (10-minute age limit); the Google authorization request asks the identity provider to enforce a maximum authentication age of five minutes. Legacy sessions without a signed issue time cannot authorize those sensitive transitions.

The founder email is deliberately not hard-coded in source. The setting is not configured by this change. Until the owner confirms the intended Google account and an operator configures the exact email in the isolated test service, mutations are denied. The configured address must also be permitted by the existing `OWNER_EMAILS` allowlist.

The phrases below are confirmation text only, never credentials or authentication:
- Hold: `GREENCO: FOUNDER EMERGENCY STOP`
- Retirement request: `GREENCO: FOUNDER AUTHORIZED SYSTEM RETIREMENT`
- Resume: `RESUME GREENCO`

## HTTP control interface

All routes require same-origin requests and a valid owner session.

- `GET /api/admin/founder-control`: current state and whether founder identity is configured.
- `POST /api/admin/founder-control` with `{"action":"hold","reason":"...","confirmation":"GREENCO: FOUNDER EMERGENCY STOP"}`: record HOLD.
- `POST /api/admin/founder-control` with `{"action":"resume","reason":"...","confirmation":"RESUME GREENCO"}`: resume only from HOLD.
- `POST /api/admin/founder-control` with `{"action":"retirement_request","reason":"...","confirmation":"GREENCO: FOUNDER AUTHORIZED SYSTEM RETIREMENT"}`: record a non-destructive retirement hold.

The mutation handler independently checks the exact founder email; ordinary admin access alone is insufficient. Every state transition appends an audit record. Retirement requests cannot be reversed through this endpoint.

## Execution enforcement

- The Postgres-backed coordinator worker checks the founder state before a batch and before each individual claim.
- Program Evolution AI checks the founder state before startup curriculum intake and before every evolution cycle.
- Missing control state or database errors deny execution.
- This does not authorize deployments, payments, purchases, external messages, source self-modification, permission changes, or arbitrary shell execution.

## Required configuration and validation before runtime use

1. Confirm the founder's exact Google account email.
2. Verify that the test service uses a database separate from production. Do not infer this from service names or environment-variable names.
3. Configure `GREENCO_FOUNDER_EMAIL` on the isolated test service only, after confirming that email is already included in `OWNER_EMAILS`.
4. Verify Google OIDC callback, owner session, same-origin protection, and database audit writes.
5. Test HOLD, blocked coordinator claim, blocked Evolver startup/cycle, authorized resume, rejected non-founder mutation, and retirement terminal behavior.
6. Confirm a database backup and restore into a disposable test database before any migration or import.
7. Keep this change unmerged and undeployed until CI passes and the test database boundary is independently confirmed.

## CI evidence — 2026-12-06

On head commit `206d8aaee919d271ffe2a73f8642962d30093d4d`, Python compilation passed. The full suite ran 1,043 tests: all founder-control tests passed, but the suite overall failed with four failures and one error already present in the earlier portable-knowledge baseline:
- Librarian outage payload context was `None`.
- Conversation language curriculum queued 3 calls rather than 2.
- Specialist logic curriculum did not include the expected self-assessment subject.
- Knowledge bootstrap returned 13 drawpoints rather than 7.
- Model artifact retrieval test expected a whitespace-insensitive SQL substring; current query includes spaces around `=`.

CodeQL completed successfully on the source implementation commit `81de21d90c9c4ab3496a50741a1b35c5dc11e9d5`. These results do not constitute a green full regression suite.

## Current status — FINALIZED PENDING ISOLATED TESTING

The development-source implementation and unit tests are finalized for the current scope and staged on a draft safety PR. No production deployment, test-service deployment, database migration, live founder identity configuration, or live stop/resume action has been performed by this change. Git branches protect source history only; they are not database backups. The live service therefore does not yet have this runtime control. The separate test database has not yet been provisioned or verified; Render currently lists one PostgreSQL database in the workspace, and both services expose a DATABASE_URL variable whose value was not read. Do not treat the existing database as isolated. Do not rely on this source change as an overnight live safety mechanism until isolated database identity is verified, founder identity is configured, and the code is deployed and exercised in the isolated test service.
