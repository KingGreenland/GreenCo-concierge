# GreenCo Concierge — Current Release Status

**Audit date:** 2026-12-02  
**Repository:** https://github.com/KingGreenland/GreenCo-concierge  
**Production URL:** https://greenco-concierge.onrender.com  
**Current source branch:** `main`

## Verified now

- The Render web service exists and is running on the free plan.
- Render is configured to deploy from GitHub branch `main` with automatic deploy on commit.
- The latest confirmed Render deployment is commit `90d3c78f6d594525b80582b50488b739e6ed0992`, deployment `dep-dc85q9rm8hqs73b2hm0g`, which completed successfully.
- The current GitHub source has newer commits made during this audit. They are not yet shown in Render's deployment history; do not assume the new status-reporting fix is live until Render deploys the newer branch head and the live routes are checked.
- The app exposes `/health` and `/api/status`. Render's configured health-check path is currently blank.
- Payment, billing, provider webhooks, accounts, inquiry intake and the AI-agent runtime are deliberately disabled in the application.
- The source contains a separate least-privilege IP reviewer worker, but no separate worker service is deployed in Render.
- The PostgreSQL instance is available in Render, free plan, and currently has an expiry date of **2027-01-01**.
- The 5% commission is a documented policy only; there is no live payment capture, commission collection, payment splitting or vendor payout.
- The $300 initial capital ceiling remains in force. No paid plan, subscription or provider activation is authorized by this status document.

## Source changes made during this audit

- Corrected health/status capability reporting: database connectivity no longer implies that the IP release gate is active.
- Separated reviewer-token configuration from actual independent reviewer runtime activity. The worker and production release gate report inactive until separately deployed, integrated and tested.
- Added a regression test for the corrected IP/reviewer readiness reporting.
- Repaired literal escaped newline sequences in README.md.

These source changes are on `main`, but are **not yet confirmed deployed**.

## Remaining work — ordered

### P0 — deployment and operational verification

1. Confirm Render has deployed the current `main` head. The service reports auto-deploy enabled, but the most recent deployment history checked during this audit still showed the older commit. Investigate the GitHub-to-Render webhook/connection if it does not pick up the new commits.
2. Set Render's health-check path to `/health` in the service settings.
3. Verify live HTTP responses for `/`, `/health`, `/api/status`, `/products`, `/terms`, `/privacy`, and the admin authentication boundary.
4. Verify the app-to-Postgres connection from inside the Render service. Direct external SQL inspection through the connected Render interface is blocked because the database IP allowlist is empty; do not open database network access broadly just to bypass that restriction.
5. Configure tested backups and a restore procedure. Plan a durable database migration before the free database expires on 2027-01-01.
6. Add monitoring, request/error review and a documented incident/rollback procedure.

### P1 — security and identity

1. Review repository visibility and history for secrets or confidential invention/customer material. The repository is currently accessible as a public GitHub project; confidential IP, customer data and credentials must not be committed. Keep secrets in protected service environment variables.
2. Build customer authentication and private customer workspaces before accepting or storing customer records.
3. Add a separate deployed IP reviewer service with its own token, explicit model selection, bounded API usage, health monitoring and end-to-end tests. A token alone is not proof that the worker is running.
4. Connect the reviewer and human approval controls to every production, publishing, manufacturing and vendor release path. Until integrated and tested, staff must enforce the hold manually.
5. Have qualified patent counsel review patentability, prior art, freedom to operate, ownership and filing strategy. Software workflow records are not patent protection.

### P2 — commercial transaction infrastructure

1. Reconcile the product-level participation tables and agreements with the platform-wide 5% commission policy. Per-listing agreements may support the policy, but third-party vendor terms must expressly cover the listing and qualifying transaction types.
2. Draft and approve a complete outside-vendor agreement and onboarding process.
3. Implement provider-supported connected accounts/OAuth, signed webhooks, idempotent transaction processing, tax/refund/chargeback adjustments, append-only commission ledger and compliant settlement/payouts.
4. Obtain legal, tax, accounting and payment-provider review before live payment collection.
5. Keep all payment methods and spending flags disabled until explicit owner approval and end-to-end tests.

### P3 — product capabilities and expansion

1. Implement the actual Concierge orchestration and specialist-agent runtime; the current role hierarchy is a design/prototype, not a running multi-agent system.
2. Implement investor training, customer-funded product creation, product incubation, vendor/supplier onboarding, manufacturing handoff, sales/distribution and customer-facing workspaces.
3. Connect market data only after the relevant legal, provider and risk controls are ready; no brokerage or trading execution is active.
4. Treat pioneer spacecraft, science research and other long-range initiatives as separate staged projects, not current production web features.

## Constraints and release rules

- Initial capital ceiling: **$300**.
- No spending, paid APIs, subscriptions, database upgrades, vendor commitments, payment collection or payouts without explicit owner approval.
- No new product goes to production or public release until the required IP/security evidence, independent review, counsel review where applicable and explicit human/owner approval are complete.
- AI review is advisory and fail-closed; it does not replace qualified counsel or human authority.
- Public website descriptions must distinguish planned capabilities from active, tested capabilities.
