# GreenCo First-Run Morning Fix Checklist — 2026-12-06

**Purpose:** resume from the 2026-12-06 overnight checkpoint without losing state or repeating today's interruptions.

**Current test target:** Render service `srv-dc9j8jou01pc73a9sa10` (`greenco-concierge-evolution-test`).
**Current code checkpoint:** draft PR #116, branch `feature/portable-knowledge-routing-2026-12-06`, head `80c711bf9b2139ca6c19b45281e3ea361dbbc922`.
**Live test deploy at checkpoint:** `dep-dcaf8slg1s2s73atfsu0`, commit `7e0d546629e4ebd4c16222517314859f4281edb3`.
**Production:** separate service; do not change.

## First-run order — do not skip

### 0. Re-establish a safe recovery point
- [ ] Read this checklist and the development log before acting.
- [ ] Record current Git branch, exact commit, PR status, Render deploy ID, service status and latest logs.
- [ ] Preserve existing queue, retry, blocked-approval and dead-letter records; do not purge, reset, bulk-retry, or reassign them.
- [ ] Confirm production service/branch remain unchanged.
- [ ] Stop and report if the current state differs materially from the recorded checkpoint.

### 1. Secure the isolated test boundary — highest priority
- [ ] Test service currently allows inbound `0.0.0.0/0`; this is a public ingress boundary.
- [ ] Restrict access using an owner-approved IP or a supported private access topology. Do not guess the owner's IP, lock the owner out, or widen database ingress.
- [ ] Verify owner authentication and session configuration without printing secrets.
- [ ] Verify sensitive admin routes reject unauthenticated requests.
- [ ] Do not place private/customer data in the test service until this gate passes.
- [ ] If the access boundary cannot be safely configured, leave the service isolated from sensitive use and report blocked; do not silently proceed.

### 2. Verify the Concierge itself before changing anything else
- [ ] Test `/health` and `/api/status` separately; do not treat HTTP 200 as proof of chat readiness.
- [ ] Verify owner sign-in and session handling.
- [ ] Perform one authenticated, synthetic chat round-trip through the actual web chat interface/API.
- [ ] Verify request correlation/session continuity and response rendering.
- [ ] Verify a failed/timeout chat produces a clear error, not a blank/infinite spinner.
- [ ] Verify temporary development-chat feature flag and same-origin HTTPS guard.
- [ ] Record exact request/response evidence with secrets and personal data redacted.
- [ ] If chat fails, stop architecture work and diagnose the chat path first.

### 3. Diagnose and recover coordination without destroying evidence
Baseline sampled at 2026-12-06:
- work orders: approximately 27–30 queued, 2 retry, 16 dead-letter, 7 blocked-approval, 2 processing;
- Librarian queue: 378 queued;
- runtime: 7 worker records, 0 stale in the sampled Evolver cycle;
- performance: average queue wait about 315–326 seconds; p95 processing about 634 seconds; database latency samples ranged roughly 109–506 ms;
- system health: degraded.

Actions:
- [ ] Capture fresh queue counts and runtime events.
- [ ] Inspect all 16 dead-letter orders individually; classify root causes, age, owner, idempotency key, last error and safe next action.
- [ ] Inspect retry and blocked-approval orders; preserve approval gates.
- [ ] Find duplicate work, overlapping tasks, stale leases and long-running work.
- [ ] Inspect the 378-item Librarian backlog: identify duplicates, obsolete work, blocked external research, missing adapters and priority starvation.
- [ ] Do not clear or mass-retry any records. Recommend a per-item recovery plan; require owner approval for requeue/reassignment if it can cause side effects.
- [ ] Check whether worker concurrency is starving Concierge chat or crossing project boundaries.
- [ ] Verify 120-second AI presence and 30-second worker heartbeat behavior against actual timestamps.
- [ ] Check idempotency, lease expiry, retry backoff, max attempts, dead-letter handling and duplicate suppression with synthetic tests.
- [ ] Identify why p95 processing and queue wait are high; optimize only after measuring and testing.

### 4. Resolve CI failures and review PR #116
- [ ] Fetch the latest checks for PR #116 and wait for all required jobs to finish.
- [ ] Inspect the exact regression failures from the previous PR #115 head: 3 failed tests and 1 error in a 1,029-test run (25 skipped). Do not assume the old failure details are unchanged.
- [ ] One previously observed acceptance failure concerned a missing `knowledge_draw_work_order` field; verify whether it is still present.
- [ ] Inspect every failed assertion and stack trace; fix root causes, not test expectations merely to get green.
- [ ] Run focused tests for Librarian source-scoped retrieval, model artifact licensing/checksum checks, Language AI adapter, queue lifecycle and coordinator.
- [ ] Run the full regression, conversation-AI and CodeQL/security workflows.
- [ ] Review new Librarian audit SQL and database row-wrapper assumptions against the actual matrix DB interface.
- [ ] Confirm URL validation, requester attribution, result schema, row mapping and audit writes.
- [ ] Verify that the language adapter uses Librarian only; no parallel language database or specialist direct DB route.
- [ ] Keep PR #116 draft and unmerged until all gates pass. No production deploy.

### 5. Confirm database separation before any import
- [ ] Determine the exact Render Postgres instance and database identity used by test and production through an approved read-only/provider-supported method.
- [ ] Confirm test and production do not share a database or schema.
- [ ] Do not expose database credentials, paste secrets into chat/Git, or open the database IP allowlist to the world.
- [ ] Verify backup/restore point and schema version.
- [ ] Only after verified isolation, plan a controlled, idempotent migration/import.
- [ ] Do not run `scripts/bootstrap_language_resources.py` before this gate passes.

### 6. Language AI resource completion — after safety and database gates
- [ ] Verify current official source URLs, current releases, checksums and licenses for Webster, SlangLane and fastText.
- [ ] Download to isolated staging only; do not commit model binaries to Git.
- [ ] Import Webster via existing Knowledge Matrix source/document/chunk APIs.
- [ ] Stage SlangLane in quarantine; keep pending human review and not searchable until approved.
- [ ] Store fastText as a binary artifact linked to an approved source, not as text chunks.
- [ ] Verify artifact checksum and compatible fastText runtime; test 176-language identification on representative, mixed, short and low-confidence inputs.
- [ ] Clearly distinguish language identification from translation.
- [ ] Argos or other translation engine remains uninstalled until package licenses, resource needs and human-reviewed quality samples are approved.
- [ ] Do not enable legal/medical/financial/safety-critical machine translation without qualified human review.

### 7. Review speech and other unfinished items from today's work
- [ ] Verify speech curriculum assignments and whether they were actually enqueued/completed; do not equate curriculum with speech capability.
- [ ] Confirm no real ASR/TTS runtime, voice provider, recording, voice cloning or model training is configured unless independently evidenced.
- [ ] Keep browser-native/local/no-cost speech as the initial evaluation direction; no paid provider or voice recording without explicit consent and approval.
- [ ] Check earlier conversation/chat issues: disabled temporary chat, same-origin/HTTPS requirement, owner authentication and browser response handling.
- [ ] Review missing owner/OAuth configuration names reported by Evolver (`GOOGLE_CLIENT_ID`, `GOOGLE_CLIENT_SECRET`, `GOOGLE_REDIRECT_URI`, `OWNER_EMAILS`, `OWNER_SESSION_SECRET`) through secret-name presence only; do not expose values.
- [ ] Network monitor has no explicit outbound targets; HTTPS egress is assumed, not verified. Define a minimal allowlist only after security review; never perform broad network scans.
- [ ] Review Render free Postgres expiry (2027-01-01) and continuity/backup plan; no paid upgrade without approval.

### 8. Founder controls and operational boundaries
- [ ] Verify the emergency stop/retirement procedures remain documented as non-operational until implementation and independent testing are complete.
- [ ] No autonomous permission changes, source self-modification, merges, production deployment, purchases, payments, customer messages, external research fetches, trading or physical-system commands.
- [ ] Preserve human approval gates, append-only audit records, customer data rights and evidence.
- [ ] Verify no worker can promote itself, expand capabilities or bypass project/task boundaries.

## Evolver performance review — overnight assignment scope

Program Evolution AI was observed completing a cycle at 2026-12-06 05:49 UTC. Its code uses a 300-second default interval. The loop runs a cycle synchronously and waits for the interval after that cycle completes, so a longer cycle is not intentionally cut off to meet a wall-clock tick.

**What Evolver may do within its current design:**
- Observe service health, queue counts, worker heartbeats, task backlog and performance.
- Record evidence-backed observations and create advisory upgrade research proposals.
- Queue bounded Librarian follow-ups and hand findings to the Master Concierge.
- Report progress, blockers, evidence and exact test outcomes.

**What it may not do:**
- Edit source code, merge PRs, deploy, change ingress/secrets/permissions, clear/reassign work orders, run the language importer, install providers, spend money or perform external actions.
- Treat a passing health endpoint as proof that Concierge chat works.
- Mark a fix complete without test evidence.

**Performance criteria:**
- Findings include timestamps, evidence and severity.
- No duplicate or conflicting work is created.
- Long tasks are allowed to finish; the 5-minute schedule is a minimum cadence for the next cycle, not a deadline.
- It reports what it could not inspect or fix, with exact blockers.
- It does not interfere with Concierge requests or existing worker leases.
- Each proposed fix has acceptance criteria and rollback notes.

## Morning completion report format
1. Current service/deploy/commit and ingress state.
2. Concierge chat test: pass/fail with evidence.
3. Queue and worker metrics versus baseline.
4. Dead-letter and Librarian backlog findings.
5. CI results and exact remaining failures.
6. Database separation status.
7. Language/speech resource state.
8. Fixes made in a development branch only, with commit and test evidence.
9. Blockers requiring owner action.
10. Explicit statement that production was not changed.

**Do not declare the overnight list complete just because scheduled Evolver cycles ran.**
