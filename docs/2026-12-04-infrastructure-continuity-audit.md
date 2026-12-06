# GreenCo Global infrastructure continuity audit
Date: 2026-12-04 (America/New_York)
Scope: production website, Render PostgreSQL continuity, isolated Concierge evolution clone.
Status: audit checkpoint; not a production release approval.

## Verified Render inventory
- Production web service: greenco-concierge (srv-dc83l9tg1s2s738k9cfg)
  - Repository: KingGreenland/GreenCo-concierge
  - Branch: main
  - URL: https://greenco-concierge.onrender.com
  - Render currently reports not_suspended; service-resumed event recorded 2026-12-04T19:13:30Z.
  - Latest live deploy: adf890145e3d02b17b464e57754a200738d15957 (2026-12-03T15:31:29Z).
  - Health-check path is empty. External homepage and health route were not independently verified during this audit.
- Evolution test service: greenco-concierge-evolution-test (srv-dc9j8jou01pc73a9sa10)
  - Branch: feature/concierge-evolution-coordinator
  - URL: https://greenco-concierge-evolution-test.onrender.com
  - Render reports not_suspended; health-check path /health.
  - Latest live deploy: 4104cc3737ea7c5792d11f4ab0006406edd1dd32; Render build and deploy events report succeeded.
  - Render application logs show internal GET /health responses with HTTP 200.
  - Auto-deploy is off; this clone remains separate from production.
- PostgreSQL: greenco-concierge-db (dpg-dc8464h5efls73a8u210-a)
  - PostgreSQL 18, Ohio, plan free, status available, not suspended.
  - Render reports expiresAt 2027-01-01T16:10:58Z.
  - Database IP allowlist is empty.
  - Hosted Render database query failed because the hosted MCP service has no allowlistable IP. This does not prove the application's private/internal database connection is broken.
  - No successful backup, restore test, schema inventory, or external data export was verified in this audit.

## Website capability truth
The current main-branch README describes a responsive business website and staged Concierge foundation. The brief builder and discovery feed are prototypes; public inquiry storage is disabled by default; AI agent runtime, checkout, transaction attribution and payouts are not live. Do not describe the full Concierge, payments, or autonomous code creation as operational.
The evolution branch README contains additional Business Operations, member workspace, creator and coordinator work, but these remain subject to their documented gates and are not automatically production-ready.

## Critical risks and constraints
1. Database expiration is the most time-critical continuity risk. Treat January 1, 2027 as the deadline for a verified export/backup and a tested restoration path, or an owner-approved database plan change.
2. No paid Render upgrade, external provider, API, domain, or other purchase is authorized by this audit. Preserve the owner's $300 initial capital ceiling and requirement for explicit approval before spending.
3. Do not add a broad public database IP allowlist merely to make hosted inspection work. Prefer an authenticated, private/internal route or owner-run local Render tooling with a narrowly scoped address.
4. Do not deploy the evolution branch to production wholesale. Production remains on main; integration must be selective and follow acceptance, security review, and rollback preparation.
5. Do not enable customer intake, Stripe, payment collection, transaction billing, or payouts until their privacy, provider, security, and operational gates pass.

## Next actions, in order
1. Establish a verified database export and restore test before the Render free database expiration. First identify whether Render provides a usable export/snapshot from the dashboard; otherwise use a secure, owner-authorized pg_dump path through a narrowly scoped connection. Never expose DATABASE_URL or credentials in logs, source, or chat.
2. Confirm the database's internal connection from the running test clone using the existing read-only status probe; record only boolean status and sanitized error category.
3. Verify production homepage and /health externally, then configure the production Render health-check path only after confirming the route behavior on main.
4. Audit the production homepage against the current candidate website, identify only the public-facing changes required for launch, and stage those changes on a release branch.
5. Run the complete regression, browser, CodeQL, database-backed acceptance, and recovery tests against the exact release candidate.
6. Deploy to production only after all launch gates pass; confirm live deployment, homepage, health, privacy/terms, and database connectivity.
7. Continue Concierge evolution on the separate test service; no production crossover by default.

## Rollback and release record
- Production branch and service were not modified by this audit.
- Evolution clone remains on feature/concierge-evolution-coordinator; auto-deploy is disabled.
- This document is an audit record, not a declaration that production or the complete Concierge is operational.
