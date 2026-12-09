# Connection Checker and Librarian test record — 2026-12-09

## Scope and isolation

- Working repository: `KingGreenland/GreenCo-concierge`
- Working branch: `fix/connection-checker-quarantine-only-transitions`
- Target: isolated Clone only.
- Master, production, and the deployed Render service were not modified.
- No Render deployment, restart, database query, migration, or live gate activation was performed.
- PostgreSQL integration checks used only a disposable PostgreSQL 18 container in GitHub Actions.

## Changes under test

1. Added an independent, read-only external HTTP smoke tester for the Clone.
2. Added unit coverage for the intentional `transferring -> registered` completion transition. It requires bytes and a durable Matrix registration reference and records the Librarian actor.
3. Added disposable-PostgreSQL lifecycle coverage for activation, request, start, seal, completion, auto-close, failure handling, and audit events.
4. Fixed two real database defects discovered by the PostgreSQL tests:
   - Checker session creation omitted the required `status` value.
   - Transfer request creation omitted the required `status` value.
   Both now have explicit initial values in the INSERT and safe defaults in fresh-table DDL.
5. Preserved the intentional direct registration transition. It was not removed or reclassified as a security defect.
6. Kept the external smoke workflow gated to explicit readiness checkpoints; ordinary code pushes do not repeatedly test an unchanged Render revision.

## Internal test results

### Full unit/regression suite

- Commit: `27cfa8030c86c9b20e7b09bd142d56ab110d1315`
- Result: **1,237 tests passed; 0 failures; 41 skipped**.
- The PostgreSQL-only tests are exercised separately against a disposable database.
- Run: https://github.com/KingGreenland/GreenCo-concierge/actions/runs/48434361945

### Disposable PostgreSQL acceptance

- Commit: `27cfa8030c86c9b20e7b09bd142d56ab110d1315`
- Result: **workflow passed**.
- Connection Checker lifecycle: **3/3 passed**.
- Coordinator PostgreSQL, AI registry PostgreSQL, advancement review PostgreSQL, Librarian/worker-note PostgreSQL, and member commercial PostgreSQL steps also passed.
- The KJV external-seed job was intentionally skipped on this fix branch; it downloads from public sources outside the Connection Checker workflow and is not being used as proof of Librarian gate control.
- Run: https://github.com/KingGreenland/GreenCo-concierge/actions/runs/48434361942

## Independent outside test of the currently deployed Clone

The GitHub-hosted runner reached the public Clone URL and completed the core read-only checks:

- Homepage: HTTP 200.
- `/api/status`: local Clone readiness true.
- Local conversation engine: available.
- Unauthenticated admin inquiry endpoint: HTTP 401.

The outside test did **not** give the Connection Checker a green:

- Connection Checker route: HTTP 404 on the currently deployed Render revision.
- ClamAV: not configured and not reachable.
- Gate prerequisites: **not ready**.
- Report: https://github.com/KingGreenland/GreenCo-concierge/actions/runs/48433900863

The deployed Render service is on a different branch from this working branch. The external run therefore verifies the existing Clone baseline, not the new working-branch code.

## Database and scanner safety findings

- The deployed Clone code intentionally suppresses the database health ping until the Clone database isolation gate is attested. The external `database_connected: false` value is therefore not evidence that the PostgreSQL resource itself is down.
- Render's service environment-key listing includes `DATABASE_URL`, but does not include the required `GREENCO_CLONE_DB_ISOLATED`, `GREENCO_CLONE_DATABASE_NAME`, or `GREENCO_CLONE_DATABASE_HOST` keys. No secret values were read.
- `CLAMD_HOST` is not present in the service environment-key listing. The scanner is correctly fail-closed; it must not be bypassed.
- The PostgreSQL resource is reported available, but Clone-vs-Master database identity remains unproven. No query or write was made against it.

## Current disposition

- Internal regression suite: **pass**.
- Disposable PostgreSQL Connection Checker lifecycle: **pass**.
- Existing deployed Clone core external smoke: **pass**.
- Connection Checker external readiness: **blocked** (route not deployed on that revision; ClamAV not configured).
- Librarian-to-Checker orchestration: **not yet implemented or verified**.
- Overall Clone readiness: **not ready**.

## Next required work

1. Wire the Librarian to own the bounded Checker lifecycle: open, request, acquire, scan, rights-review, Matrix-register, seal, and auto-close.
2. Add mocked and disposable-PostgreSQL tests for the full Librarian lifecycle, including failure cleanup and idempotent retry.
3. Establish a fail-closed ClamAV endpoint without authorizing paid services or weakening scanning.
4. Obtain exact Clone database identity/isolation attestation before any Render database access.
5. Only after those checks pass, deploy the isolated working branch to the Clone test service and rerun the independent outside suite. Do not touch Master.
