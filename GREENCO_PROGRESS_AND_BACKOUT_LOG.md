# GreenCo Global — Progress and Backout Log

Updated: 2026-12-07

## Scope

This log tracks the internal testing foundation, clone startup reliability, agent/system operating logs, and the protected diagnostics added on the isolated development branch. It distinguishes source implementation from CI validation, clone deployment, and live verification.

## Branch and release boundaries

- Repository: `KingGreenland/GreenCo-concierge`
- Development branch: `feature/internal-testing-system-foundation`
- Pull request: #142 — remains draft.
- PR base at the last reconciliation: `fix/librarian-retrieval-observability-and-gap-gating`, commit `8d75f25295a7b71c42acf16c1c91fcb392302e31`.
- Development branch history was reconciled with the latest base branch using merge commit `dfcd8070aea94bb6db838dbd3ac594e7b9c8ad82`; the branch was mergeable after reconciliation.
- No Render deployment, production promotion, paid resource change, credential rotation, Matrix data mutation, or Master Concierge resume was performed by this work.
- The evolution-test Render service remains configured to a different branch with Auto-Deploy off. Source changes on this branch are not live.

## Pre-work reference points

- Initial code/checkpoint reference used when this work resumed: `b1d18841a42fd89e7d789a194d57fd945a7900fc`.
- Latest Render-configured revision observed during the investigation: `8d75f25295a7b71c42acf16c1c91fcb392302e31`. This revision is not a verified healthy rollback point: the observed deployment showed repeated no-open-port scans.
- Do not label either reference as production-ready without a successful health check and database verification.

## Implemented on the development branch

1. **Durable test ledger**
   - Added `internal_test_ledger.py` and the `greenco_internal_test_events` PostgreSQL table/indexes.
   - Records test runs, test events, system events, and agent operations with run IDs, revisions, environment IDs, profiles, evidence digests, timestamps, and bounded JSON details.
   - Redacts credential-like values, bearer tokens, emails, and phone numbers.
   - Uses a dedicated direct PostgreSQL connection for ledger writes and a read-only session for ledger inspection, bypassing the normal reconnect wrapper that writes Matrix connection telemetry.

2. **Per-system and per-agent operating logs**
   - Binds `internal_test_access` to loaded GreenCo modules.
   - Records startup entries for loaded system modules, specialist agents, Master Concierge, and Evolver.
   - Existing `greenco_worker_notes` records started/completed/failed work-order events and specialist AI attribution; its summaries, evidence references, and details now use shared redaction.
   - The Librarian audit handoff remains in place.

3. **GreenCo-native test service**
   - Added `internal_test_scheduler.py`, a clone-local six-hour scheduled runner with a 30-second initial delay.
   - Routes manual owner-triggered offline tests through the same service.
   - Requires durable ledger persistence; missing ledger persistence yields `inconclusive`, not passed.
   - Persists failure IDs and performs at most one automatic retest after a durably recorded failure.

4. **Test coverage**
   - Offline source inventory and AST parsing.
   - AST-only import-time side-effect audit for high-risk DB/network/subprocess/thread/code-execution calls.
   - Fake-adapter integration contracts for idempotency, protected Matrix read/write gates, default-deny network, sandbox review-only behavior, Concierge/Librarian/specialist handoff, retries/dead-letter, and lease recovery.
   - Owner-gated exact-target private-network probe; one TCP connect maximum, private IP only, exact host/port allowlists, two-second maximum timeout, no payload, no scanning.
   - Owner-gated PostgreSQL acceptance probe using a direct read-only session with bounded statement/lock timeouts; checks only connection and required audit-table presence.
   - Added mocked regression tests and disposable-PostgreSQL integration tests.

5. **Startup reliability**
   - Added `greenco_bootstrap.py` and an early `app.py` entry guard.
   - Binds the Render port with standard-library imports before importing the larger application graph.
   - Delegates requests to the existing `Handler` after app import; initializes agents/workers/testing in the background.
   - The previous listener-first change still imported the full app before binding; this bootstrap addresses that remaining gap.

6. **Owner console**
   - Added controls for GreenCo offline/synthetic tests, read-only database acceptance, exact-target network diagnostics, and test/agent log inspection.

7. **CI workflow coverage**
   - Added the development branch and PR base to the PostgreSQL, conversation-AI, and component auto-connect workflow triggers.
   - Added internal testing/diagnostic test discovery to disposable PostgreSQL acceptance workflow.

## Validation state at last update

- Source changes are committed to the development branch.
- GitHub Actions runs have been created for PR #142 and the push event. At the last check, jobs were queued/pending with no execution steps yet; no pass result is claimed.
- The PR is still draft and mergeable; do not merge until the exact current head passes all required checks.
- No source changes from this branch have been deployed to the evolution-test service.
- Live database/network diagnostics have not been run. The network diagnostic is blocked by default until exact private host/port allowlists exist.
- The database diagnostic is owner-authenticated and read-only; it remains unverified until run from the isolated clone with a durable ledger table present.

## Backout procedure

1. **Before deployment:** keep PR #142 draft and do not merge or promote. This is the current safety boundary.
2. **If a source change must be withdrawn:** create a separate revert branch from the current development head and revert the specific commit(s) in reverse order. Do not force-reset the shared development branch.
3. **If a future clone deployment fails:** stop promotion, retain the previous Render deployment for inspection, and use Render's rollback to a separately verified healthy deployment only. Commit `8d75f25295a7b71c42acf16c1c91fcb392302e31` is not yet certified as healthy because its observed startup did not expose an open port.
4. **Database rollback:** the test ledger is append-only and isolated to its own table. Do not drop the table or delete audit rows as part of routine rollback. Disable the test scheduler via `GREENCO_INTERNAL_TESTING_ENABLED=false` on the clone if needed; preserve the ledger.
5. **Network diagnostics:** leave target/port allowlists unset to keep the network probe blocked. Do not broaden to public hosts or ranges.
6. **Master Concierge:** keep suspended until the clone has passed the complete test gates and an explicit owner release decision is made.

## Repository hygiene note

During creation of network diagnostic files and a disposable-PostgreSQL test, three file additions were briefly committed to `main` because the branch argument was omitted. The exact files were then deleted from `main` and recreated on `feature/internal-testing-system-foundation`. Verification confirmed those three files are absent from `main` and present on the development branch. The deletion commits preserve history; there is no remaining file-content change on `main` from those additions.

## Next required gates

- Wait for and resolve queued GitHub Actions jobs; run the full suite on the exact PR head.
- Review any import-time side-effect audit findings and resolve them before deployment.
- Verify disposable PostgreSQL ledger persistence and read-only transaction enforcement.
- Only then deploy the feature branch to the evolution-test clone with Auto-Deploy still off, under an explicit deployment action.
- Verify bootstrap port availability, HTTP health, per-system/per-agent log persistence, network test default-deny, and database read-only acceptance.
- Do not promote to Master until all required clone tests pass and the owner release gate is satisfied.
