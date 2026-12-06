# Founder runtime control: implementation and test boundary

## Purpose

This change connects the founder-governance declaration to the coordinator's durable work-claim path and the Program Evolution AI. The database control record is fail-closed: if the control table, row, or database is missing/unavailable, work execution is denied.

## State model

- `hold`: default state. New coordinator claims and new Program Evolution cycles are blocked.
- `running`: execution may proceed, but only under the existing service feature flags, adapter allowlists, and approval gates.
- `retirement_requested`: non-destructive terminal hold in this interface. It does not delete data, revoke credentials, or shut down infrastructure. Manual retirement review is required.

Already-running adapter work may finish. A hold is checked before each new claim; this is not a hard process kill and cannot safely interrupt arbitrary code already executing.

## Founder identity and authentication

The application must authenticate the request through the existing Google OIDC owner session. A state change is then accepted only when that verified session email exactly matches the separately configured `GREENCO_FOUNDER_EMAIL` environment variable.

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

- The production Postgres-backed coordinator worker checks the founder state before a batch and before each individual claim.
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

## Current status

Source implementation and unit tests are staged on a safety branch. No production deployment, test-service deployment, database migration, live founder identity configuration, or live stop/resume action has been performed by this change. Git branches protect source history only; they are not database backups.
