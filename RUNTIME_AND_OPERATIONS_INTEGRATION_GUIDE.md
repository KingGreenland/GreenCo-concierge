# GreenCo runtime and operations integration guide

**Checkpoint:** 2026-12-04  
**Implementation branch:** `feature/runtime-artifact-and-operations-readiness`  
**Production service:** `greenco-concierge` on Render  
**Production URL:** https://greenco-concierge.onrender.com

## What this branch adds

- A bounded OpenAI Responses API gateway for supervised source generation. It reads `OPENAI_API_KEY` and `OPENAI_MODEL` only from protected environment variables, sends requests only to the fixed OpenAI HTTPS endpoint, and requires explicit per-request approval for external provider processing. It accepts only `public` briefs; internal, confidential, regulated, and unknown classifications are rejected. It does not run or deploy generated source.
- An owner-authenticated `POST /api/programs/generate` endpoint. Generated source is stored in Postgres with an owner association, SHA-256 checksum, and 30-day expiry. A private `GET /api/programs/artifacts/{artifact_id}` endpoint checks ownership, expiry, filename safety and checksum before download.
- Program Studio sandbox tests are queued asynchronously with a durable run record, owner-scoped status polling and a same-origin cancellation endpoint. Cancellation is persisted before the runner polls it; the runner cancels the guest execution task and enters its termination cleanup path. These behaviors are covered by mocked CI tests only until a live sandbox is explicitly approved and configured.
- A disposable Render Sandboxes adapter for Python tests. It uses SDK 1.5.0, creates each microVM with `network_policy="deny-all"`, uploads only the requested source file, runs a fixed bounded command, collects bounded output, and attempts termination in a `finally` path. It never forwards the Render API key to the guest. Execution is disabled by default.
- Health readiness semantics: `/health` reports `503 degraded` if a configured database is unreachable; `/api/status` remains a diagnostic endpoint. Disconnected-client write errors are handled without noisy tracebacks.

## Configuration still required before activation

### Model provider

Set these in the Render service's protected Environment page; never commit them or send them in chat:

- `OPENAI_API_KEY`
- `OPENAI_MODEL`
- `MODEL_USAGE_ENABLED=true` — only after explicit approval of paid model usage

Model calls can incur usage charges. The generation route is owner-authenticated and requires `provider_processing_approved=true` in each request, plus `data_sensitivity` of `public` only. The Program Studio now exposes this consent gate, a source download and a separate Python sandbox-test action; without consent, the browser sends no generation request. No key was supplied or installed in this development session, the usage flag remains off, and no paid API call was made. Provider connectivity and generated output quality have not been live-tested.

### Isolated program execution

Set these only after the owner reviews and approves sandbox usage costs:

- `RENDER_API_KEY` — protected secret; never pass it to the sandbox guest
- `RENDER_WORKSPACE_ID` — the selected GreenCo Render workspace
- `RENDER_SANDBOX_GROUP_ID` — the explicitly selected sandbox group
- `PROGRAM_SANDBOX_ENABLED=true` — explicit feature flag

The Render Sandboxes SDK is pinned at `render==1.13.0` (Python 3.11+). Render Sandboxes is beta and has no private networking to other Render services/datastores; the guest receives no database or platform credentials. Sandboxes are billable resources; this branch does not create or run one automatically. A live run must be approved for cost first. The code is tested with mocked SDK events only until credentials and approval are supplied. The endpoint is a short synchronous smoke test, not a long-running job worker; the persisted run record provides the sandbox ID/status for recovery if the request is interrupted. Owner approval is the server-side `PROGRAM_SANDBOX_ENABLED=true` flag; each test also requires a separate user approval in the Program Studio.

### Malware scanning

Evidence upload remains fail-closed. The scanner module requires a reachable ClamAV daemon:

- `CLAMD_HOST`
- `CLAMD_PORT` (defaults to 3310)

No ClamAV daemon has been provisioned or connected. Do not set a public, unauthenticated ClamAV endpoint. A private scanner service or another authenticated, owner-approved scanning service must be provisioned in the same approved environment. Until then, evidence uploads correctly remain blocked.

### Payment settlement

Payment collection, webhook processing, application fees, refunds, and payouts remain disabled. No Stripe secret, Connect account configuration, webhook secret, automatic-tax configuration, signed vendor agreements, or payment-provider approval was available in this session. Do not set `payments=true` or accept live funds until those dependencies and end-to-end reconciliation tests are completed. The existing 5% participation ledger is a calculation/recording foundation, not proof of settlement.

## Render operations findings

- The current Render web service remains on the Free plan, auto-deploying from GitHub `main`.
- The configured Render health-check path is blank. The application exposes `/health`, but Render is not currently configured to use it. Set the health-check path to `/health` in the Render Dashboard after the correct production commit is deployed.

### Encrypted database export and restore helper

The repository now includes `scripts/postgres_backup.py`. It creates a custom-format `pg_dump`, verifies it with `pg_restore --list`, encrypts the archive using AES-256-GCM, and writes a local file with owner-only permissions. The restore command requires an explicit non-production confirmation, checks the archive checksum, uses a single transaction, and never uses `pg_restore --clean`. It will not restore into the same source database.

The helper has unit tests, but **no production backup or restore has been run**. To use it, a trusted workstation needs `pg_dump` and `pg_restore`, the external database URL, the workstation's own IP added to the Render Postgres allowlist (never `0.0.0.0/0`), and a separately stored 32-byte URL-safe base64 encryption key. Keep the encrypted file in durable storage separate from Render's ephemeral service filesystem. The script does not alter allowlists or create a restore database.

- The production URL could not be reached from the available inspection network during this checkpoint. Render request logs contained no requests to `/health` or `/api/status`, consistent with the blank health-check path and no observed external test traffic. Do not claim production routes are verified.
- Render Postgres is currently available on the Free plan and shows expiry `2027-01-01T16:10:58Z`. Render documents daily automatic snapshots, but retention depends on plan. Verify the available snapshots and retention in the database Backups page and perform a restore test to a non-production database. No manual `pg_dump` export or restore was completed.
- Direct SQL inspection through the Render MCP connection remains blocked because the database external IP allowlist is empty. Do not open the database to all IPs. Same-region Render services should use the internal database URL.
- The database must be migrated to durable, owner-approved storage before the Free database expires. Any paid upgrade, storage, sandbox, API usage, or additional service requires explicit owner approval under the existing budget rule.

## Release safety

This branch has not been merged to `main` or deployed. Do not mark the features active based on source code or mocked tests. Required final checks are:

1. CI passes on the exact integration commit, including regression tests, browser smoke tests and CodeQL.
2. Render environment secrets are configured by the owner; provider connectivity is tested without exposing keys.
3. A paid Render Sandbox test is explicitly approved, run with deny-all egress, and cleanup is confirmed.
4. ClamAV is provisioned privately and a clean/malware/scanner-unavailable test is run against the live scanner.
5. Stripe Connect and webhook tests are completed in test mode, including fee calculation, refunds, duplicate delivery, reconciliation and payout visibility.
6. Database backup retention is verified and a non-production restore succeeds.
7. Render health check is set to `/health`, and production routes are checked after an approved deployment.
8. No production deployment, payment activation, purchase, trading, plant control, or irreversible action occurs without separate authorization.
