# Production release reconciliation checklist

**Status: HOLD — production cutover is not approved or ready.**  
Audit date: 2026-12-04. This document records observed state; it does not authorize a merge, deployment, payment activation, provider activation or infrastructure change.

## Observed Render state

- Public service: `greenco-concierge`
- Repository/branch: `KingGreenland/GreenCo-concierge` / `main`
- Auto-deploy: enabled on commits to `main`
- Plan/region/instances: free / Ohio / one
- Live deployment commit: `adf890145e3d02b17b464e57754a200738d15957`
- Live deployment ID: `dep-dc8om6s0916s738t9mqg`
- Latest observed successful deployment: 2026-12-03 15:31 UTC
- Render's configured HTTP health-check path is blank. The deployed source at the live commit contains the `/health` route, but the service setting has not been changed.
- The latest visible deployment events report successful build and deploy. Historical logs include an older BrokenPipeError; it is not evidence of a current outage. No recent request/metric samples were available in the inspected query window, so live endpoint readiness has not been independently established.

## Source/deployment gap

- GitHub `main` head at audit: `7a426065820a6cd5f4fe6917f014da4a7e55004b`.
- Comparing live commit to `main` reports 42 commits ahead and no commits behind.
- The diff spans runtime code, authentication/data-security, complaints, program creation, social marketplace, infrastructure management, IP review, public pages, workflows and documentation. It is not a single isolated feature.
- Main's stale terms-page regression assertion is addressed by draft PR #60. Its reported regression and CodeQL checks passed on the test-only branch; PR #60 remains unmerged because merging to auto-deploying `main` would expose the full 42-commit delta to production.

## Active staged development chain

1. PR #52 — scholarly research connectors.
2. PR #55 — isolated code testing and durable job queue.
3. PR #56 — private versioned project artifacts.
4. PR #63 — delivery manifests, clean-scan/hash-gated delivery and fail-closed IP release endpoint.
5. PR #64 — Creator Studio schematic preview and JavaScript syntax regression check.

All remain draft/unmerged. Exact-head checks must pass on the final head of each active PR before advancing the stack. PR #59 is a superseded parallel integration branch; its Creator Studio changes are carried forward in PR #64.

## Database access boundary

- Render PostgreSQL reports status available on the free plan.
- The external IP allowlist is empty. The hosted inspection connector cannot reach it while that allowlist is empty.
- Do not open PostgreSQL to `0.0.0.0/0` or weaken network restrictions. If direct SQL inspection becomes necessary, use an approved private/local Render connection or a narrowly scoped, temporary trusted address and remove it after use.
- No schema changes or production database writes were performed during this audit.

## Required cutover gates

- [ ] Confirm the full ordered PR chain and final exact-head test, PostgreSQL integration and CodeQL results.
- [ ] Reconcile all main-to-live commits and review every runtime/configuration change, not just the feature PRs.
- [ ] Resolve the stale terms test through its reviewed test-only PR without accidentally deploying unreviewed changes.
- [ ] Verify database schema migrations, backups, restore path and production data compatibility.
- [ ] Verify `/health` directly against the deployed service and configure the Render health-check path only after confirming expected behavior.
- [ ] Run authenticated smoke tests for signup/login, member project isolation, uploads/downloads, artifact scanning, delivery acceptance, IP gate and payment-disabled behavior.
- [ ] Verify worker services remain disabled until their private endpoints, secrets, owner approvals, cost ceilings and monitoring are ready.
- [ ] Confirm rollback target and rollback procedure.
- [ ] Obtain explicit owner approval for merge/deployment and any production setting changes.

## Explicitly not activated

- No production merge or deployment.
- No Render health-check setting change.
- No database allowlist expansion or SQL write.
- No malware scanner, sandbox worker, independent IP reviewer or external model provider deployed/activated.
- No patent search, filing, purchase, license, legal opinion or IP clearance is represented as complete.
- No payment processing, automated trading, vendor payout or manufacturing/plant write access enabled.
- No new paid infrastructure or provider spend.
