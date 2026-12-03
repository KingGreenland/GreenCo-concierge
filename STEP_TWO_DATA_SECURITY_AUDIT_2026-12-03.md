# Step Two — Database and Data Security Audit

**Date:** 2026-12-03  
**Repository:** `KingGreenland/GreenCo-concierge`  
**Production service:** https://greenco-concierge.onrender.com

## Scope

Step Two covers verification of PostgreSQL connectivity and protection of repository and customer data. This is an audit and hardening checkpoint, not authorization to activate customer intake, payments, or AI services.

## Verified from repository source

- `.gitignore` excludes `.env`, `.env.*`, virtual environments, Python bytecode and test artifacts; `.env.example` is explicitly allowed.
- Application secrets are read from environment variables: `DATABASE_URL`, `ADMIN_TOKEN`, and `IP_GUARD_TOKEN`. No secret values are written into this audit.
- Database connections use Psycopg with a 5-second connection timeout and parameterized SQL for data values.
- Database health probe runs only `SELECT 1`, returns a boolean, and suppresses connection errors/credentials from public output.
- Admin APIs require a Bearer token checked with constant-time `hmac.compare_digest`; missing tokens fail closed.
- Independent IP reviewer endpoint uses a separate token and cannot write administrator-owned evidence fields.
- Customer inquiry intake and participation registration are disabled by default. Payments, customer accounts and AI runtime remain inactive.
- HTTP responses include `nosniff`, frame denial, a restrictive content security policy, referrer policy, permissions policy, and no-store for JSON/private pages.
- Existing tests cover health status honesty, disabled intake, admin authentication, and several input validation paths.
- Public repository visibility is intentional per owner direction. Public source code must never contain secrets or customer records.

## Connectivity result — application connection verified

The GitHub Actions public uptime monitor completed successfully on 2026-12-03 (run #2). Its application/PostgreSQL check passed for both `/health` and `/api/status`, including `database_connected: true`. The monitor also passed all listed public routes and confirmed the unauthenticated admin API remains private. This verifies the deployed application's connection to PostgreSQL at the time of the run.

The Render database's external IP allowlist remains empty. The hosted Render management connection is therefore blocked from querying PostgreSQL directly. Preserve this restriction; it is not evidence of an application connectivity failure. Do not add a broad public IP allowlist.

Do not add a broad public IP allowlist. If direct administrative database access is later required, use a narrowly scoped, temporary trusted IP and remove it after the task. Prefer the application's internal connection and health probe for routine verification.

## Security automation added

- CodeQL static analysis for Python on pushes, pull requests, weekly schedule and manual dispatch.
- Dependabot weekly update checks for Python packages and GitHub Actions.

First successful results verified 2026-12-03: CodeQL Python analysis run #7 completed successfully; the public uptime monitor run #2 completed successfully; regression test run #319 completed successfully. CodeQL job success confirms analysis completed, but the available connector did not expose the repository's alert list, so do not interpret job success alone as proof that there are zero findings. Dependabot configuration is committed; alert/update status still needs review.

## Remaining controls before customer data is enabled

1. Confirm live `database_connected: true` from `/health` and the scheduled monitor.
2. Confirm Render environment variables are set as secrets and contain no credentials copied into GitHub files, issues or logs. Never paste secret values into chat.
3. Review GitHub Actions CodeQL results and Dependabot alerts; resolve or document findings before customer intake.
4. Enable/verify repository secret scanning and push protection in GitHub settings if available for this public repository; scan repository history and rotate any credential ever committed.
5. Verify database backup configuration and perform a restore test. Confirm retention and access to backups.
6. Confirm the database application role has only the permissions needed by the app; inspect roles/grants using a trusted, authorized database session.
7. Before intake activation, define a privacy contact and retention/deletion process for inquiry and participation records. The current inquiry retention policy is 365 days; participation/agreement records need their own published schedule.
8. Consider field-level encryption for sensitive customer-submitted content before storing confidential project materials. Do not accept passwords, payment credentials, API keys or private keys in inquiry fields.
9. Use a long random administrator token, store it only in Render secrets, and rotate it if exposure is suspected.

## Current risk notes

- The database connectivity and schema/role state cannot be independently queried by the hosted management connection because the database blocks external IPs. This remains an owner/authorized-session verification task.
- The current rate limiter is process-local memory and will reset on restart; it is not a distributed abuse-control layer.
- Customer inquiry messages are stored as ordinary database text when intake is enabled. Do not enable intake for confidential or sensitive project data until the privacy and data-protection controls are reviewed.
- The repository's public visibility increases the importance of history-wide secret scanning. The ignore file prevents normal future additions of `.env` files but does not remove secrets previously committed.
- No customer intake, payment collection, or payout activation is approved by this audit.

## Step Two status

**Partially completed — repository hardening automation committed.** Database connectivity, repository history scanning, backup restoration, database role permissions, and owner-side Render/GitHub settings still require verification.

No server migration, paid service, external IP allowlist change, or customer-data activation was performed. The $300 initial capital ceiling and explicit approval requirement remain in force.


## CI results after hardening commits

- Regression suite completed successfully in GitHub Actions run #317 on commit `c3ad6587992ccfb4d254c925192d73e6717d8db1`.
- CodeQL Python analysis run #5 was still in progress at the time of this update; findings are not yet known.
- Dependabot configuration is committed; no dependency update result has yet been reviewed.
- The uptime monitor now also has a `push` trigger for `main`, in addition to its 15-minute schedule and manual trigger. No monitor run result was available during this audit, so the production database connection remains unverified.


## Verification update — 2026-12-03

- **Application-to-PostgreSQL:** verified by successful public monitor run #2; `/health` and `/api/status` both reported healthy application status and `database_connected: true`.
- **Public routes and access boundary:** all routes in the monitor passed; unauthenticated admin API remained private.
- **Regression tests:** run #319 passed.
- **CodeQL:** run #7 completed successfully. Alert inventory remains unverified.
- **Render deployment:** latest inspected deployment is live; the Render service is on the free plan, one instance, Ohio region. The Render health-check path remains unset in service configuration.
- **Database management query:** still blocked for the hosted management connector by the empty external IP allowlist. No allowlist change was made.
- **Remaining owner/security checks:** GitHub secret-scanning and push-protection settings; full Git history secret scan and any required credential rotation; Dependabot alert review; backup retention and restore test; database role/grant least-privilege review; privacy contact and separate participation-record retention schedule; field-level encryption assessment before confidential client materials are accepted.
- **Operational limitation:** the application rate limiter is process-local and resets on restart; this is not a distributed abuse-control layer. Do not enable confidential customer intake until the remaining privacy/data-protection controls are addressed.

**Step Two remains open.** Application connectivity and the initial CI/security-monitor runs are now verified, but the remaining checks above have not been completed. No payment, customer intake, paid infrastructure, or database network exposure was enabled.
