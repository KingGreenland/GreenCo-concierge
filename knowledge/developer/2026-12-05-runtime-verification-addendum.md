# GreenCo Global — December 5 Runtime Verification Addendum

**Checkpoint:** 2026-12-05, after owner authorized continuation of all previously listed work.
**Render workspace:** My Workspace (`tea-dc82m7mtlv9c73c8utug`), owner-confirmed for read-only inspection.
**Isolated test service:** `greenco-concierge-evolution-test` (`srv-dc9j8jou01pc73a9sa10`).
**Main service:** `greenco-concierge` (`srv-dc83l9tg1s2s738k9cfg`).
**Static site:** `greenco-ghost-space` (`srv-dca2okek1f9s738iqbeg`).

## Confirmed Render state

- The isolated test service is configured on `feature/concierge-evolution-coordinator`, Free plan, auto-deploy off, health path `/health`, and is not suspended.
- The most recent listed test deploy is live: `dep-dca9upbm8hqs73ao4jp0`, commit `00c627fb7dc156f1c563069c72ff3e97b9ee3d5f`.
- Render application logs show successful process startup, AI self-registration completion, coordinator control-loop startup, Concierge v0.8.11 listening on port 10000, and the service reporting live.
- Render logs contain successful `GET /health` requests with HTTP 200.
- The main `greenco-concierge` service remains on `main`; its most recent listed live deploy is from 2026-12-03. No main-service deploy was initiated in this continuation.
- The static `greenco-ghost-space` site is live on its separate static service. Its most recent listed deploy succeeded on 2026-12-05.
- No Render service settings, environment variables, IP allowlists, DNS, paid plans, or deployment commands were changed.

## Knowledge bootstrap evidence from isolated test logs

A successful `GREENCO_KNOWLEDGE_BOOTSTRAP` log record on the isolated test service reports:

- Taxonomy: 20 domains, 80 categories, 160 subcategories.
- Catalog scan: 30 files, 0 missing, 0 unsupported, 0 duplicates, 0 uncategorized documents.
- This bootstrap run: 29 documents added and 171 chunks added, with 0 indexing errors.
- Matrix status at that time: 45 documents, 287 chunks, 82 sources (29 approved, 53 pending), 21 research tasks, schema initialized.
- External source metadata: 53 records registered, all pending/link-only; external content ingestion explicitly `not_enabled`.
- Agent drawpoint smoke: all 7 registered AI IDs passed; retrieval modes included local Markdown fallback and PostgreSQL full-text search.
- Subject retrieval smoke: all 21 subject checks passed.
- Research-task queue: 21 existing tasks, all queued; worker status `not_deployed`.

These are runtime log observations from the isolated service, not proof that every item on PR #108's current head was deployed. The Render test service tracks the coordinator branch; PR #108 is a separate head branch.

## CI status

- On commit `00c627fb7dc156f1c563069c72ff3e97b9ee3d5f`, GitHub Actions push and pull-request checks report success for:
  - GreenCo security/regression tests,
  - GreenCo conversation AI tests,
  - disposable member acceptance,
  - browser smoke tests,
  - CodeQL analysis.
- The disposable member acceptance job included PostgreSQL persistence tests for projects, coordinator network, complaint evidence, member artifacts, coordinator governance, AI registry persistence, work-order capability, and member acceptance scenarios; all steps completed successfully.
- This commit is not PR #108's head. PR #108 current head is `84ed4e797c520c51bec0de84540b13c4b6ef638f`; no workflow runs or combined status checks were returned for that exact head.
- PR #108 remains open, unmerged, and GitHub reports `mergeable=false`; its base/head history is diverged. Do not merge until reconciled and exact-head CI passes.
- PR #82 remains a draft and unmerged. Its latest reported CI on the coordinator branch includes successful regression/security, conversation, browser, CodeQL, and disposable member acceptance jobs, but the PR body still lists a prior seven-high-severity CodeQL result. Review current CodeQL alert state explicitly before considering merge.

## Critical open items

1. Research ingestion still has an authorization weakness: the knowledge matrix currently validates a non-empty `approval_ref` string, not a cryptographically/transactionally verified owner-approved work order. The worker adapter calls this function directly. Do not enable research-content ingestion until an authenticated approval record is validated against the live work-order record and owner audit trail.
2. The coordinator control loop starts in the test service, but the research-task worker is not deployed/active. Do not enable it until queued work is inspected and each work-order type/capability is verified.
3. Direct Render-hosted Postgres SQL inspection is blocked because the database IP allowlist is empty. The hosted Render connector cannot connect. No allowlist change was made. App-side bootstrap logs demonstrate that the application could access its configured database, but they are not a substitute for direct database inspection.
4. Member chat has not been verified end-to-end with an authenticated owner/member browser session. The test logs prove health and startup, not chat success.
5. Owner status dashboard authentication and all seven live status records have not been independently inspected. Startup log says self-registration completed; do not equate that with seven independent agents.
6. Automatic research web crawling/fetching remains unimplemented and disabled. External sources are metadata-only pending review.
7. No continuous interruption monitor/checkpoint writer is running; only repository continuity files exist.

## Owner approval interpretation

Owner authorized continuation of the listed work. This does not constitute blanket approval to store third-party content whose license/terms have not been individually checked, expose a database to all IPs, spend beyond the existing $300 ceiling, or enable external paid providers. Existing safety gates remain in force until the exact action and its consequences are established.

## Next actions

- Inspect and patch the approval chain so content ingestion requires a verifiable owner-approved work-order ID and audit record.
- Add negative tests for fake IDs, unapproved work orders, wrong work-order operation, and non-owner approval; add positive tests for an authenticated approval.
- Reconcile PR #108 with its target branch without merging and run CI on its exact head.
- Fix/verify PR #82 and check current CodeQL alert count.
- Review queued research tasks before deploying/activating any worker.
- Verify the member chat with an authorized test account and the owner status page without changing production credentials.
- Keep production main branch untouched until isolated acceptance is complete and the owner explicitly approves a promotion plan.

## No changes made

No purchases, paid upgrades, external source-body ingestion, external IP allowlist edits, secret/env-var changes, coordinator worker activation, production merges, production deploys, or payment/trading actions were performed.
