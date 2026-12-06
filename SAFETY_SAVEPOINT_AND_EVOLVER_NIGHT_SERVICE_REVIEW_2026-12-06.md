# GreenCo Safety Savepoint and Evolver Night-Service Review — 2026-12-06

## Purpose
This is a source-code recovery point and a release decision record. It is not a database backup, a tested disaster-recovery system, or an operational emergency-stop implementation.

## Immutable-by-convention source savepoints
- Development candidate snapshot: branch `safety/savepoint-2026-12-06-e9b24ac`, created from commit `e9b24ac8b69b26a48a7855711b47f6b94c057328` (PR #116 head).
- Currently deployed Evolver/test-runtime snapshot: branch `safety/deployed-evolver-runtime-2026-12-06-7e0d546`, created from commit `7e0d546629e4ebd4c16222517314859f4281edb3`.
- Neither snapshot changes `main`, production, Render configuration, or the running service.
- Do not delete or force-move either safety branch. Create a new savepoint before any future major evolution.

## What these savepoints protect
They preserve the Git source tree and history at the two named commits. To recover source, check out the appropriate safety branch or use its exact commit SHA as the base for a new recovery branch. To restore a Render service, first review the target service and choose the matching saved commit/branch in Render's deployment controls; verify the service's configured environment and health after deployment. Do not change production as part of a test recovery.

## What they do not protect
- PostgreSQL data, work orders, Librarian records, uploaded files, environment variables/secrets, Render settings, or third-party state.
- A Git branch is not immutable against an account with repository administration rights.
- No database backup was taken in this task. The repository contains `scripts/postgres_backup.py`, an encrypted backup/restore helper, but it has not been run against either Render database. The Render SQL inspection interface is read-only and database identity separation has not been independently verified.
- A restore must target a separately verified, empty, non-production database. The helper refuses destructive clean/drop, but its restore path does not independently prove the target is empty; verify emptiness out-of-band before using it.

## Evolver code review
Reviewed `program_evolution_ai.py`, `greenco_system_monitor.py`, `evolution_governance.py`, the associated tests, the checkpoint documents, current Render service metadata/logs, and PR #116 CI.

### Existing safety boundaries in source
- Program Evolution is opt-in and checks both `GREENCO_PROGRAM_EVOLUTION_ENABLED=true` and exact development service ID `srv-dc9j8jou01pc73a9sa10`, plus database availability.
- Its five-minute default cycle is synchronous: a cycle finishes before the loop waits for the next interval (bounded 60–3600 seconds).
- It observes work orders, heartbeats, Concierge tasks, Librarian backlog, performance and runtime errors.
- It records durable observations and informational funding reports marked `not_authorized`.
- It can queue bounded/idempotent internal Librarian follow-ups, diagnostic requests and Master Concierge advisory handoffs. These are database/work-queue writes, not purely read-only monitoring.
- Coding diagnosis does not modify source or execute generated code. Patch application, deployment, permissions and purchases are not authorized by the Evolver.
- Network probes are disabled unless explicit host:port targets are configured; there is no subnet scanning.
- Upgrade proposals are review records with execution/deployment authorization false.
- The cross-sector learning/campaign batch statically inspects registered source files and matching test candidates; behavioral tests remain CI-controlled.

### Observed runtime evidence
- Render test service `srv-dc9j8jou01pc73a9sa10` was running commit `7e0d546629e4ebd4c16222517314859f4281edb3` on branch `feature/concierge-evolution-coordinator`; its most recent listed deploy was live.
- Logs recorded a completed Evolver cycle at 2026-12-06 05:49 UTC and system-monitor samples at roughly one-minute intervals through 05:53 UTC.
- That cycle reported 30 queued, 2 retry-wait, 16 dead-letter, 7 approval-blocked, and 2 processing work orders; 7 worker records with 0 stale; 378 queued Librarian research tasks; degraded health; database latency about 506 ms; p95 processing about 635 seconds; 5 coding-assistance requests; 3 Librarian follow-ups; and 3 approval-gated Master escalations.
- A later monitor sample reported 27 queued, 2 retry-wait, 16 dead-letter, 2 processing, p95 processing about 634 seconds and degraded health.
- These observations demonstrate that the deployed process was running and writing/reading internal state at those timestamps. They do not prove uninterrupted overnight availability or successful completion of all queued work.

### Release blockers found
1. The test service ingress allows `0.0.0.0/0`; it is not a secured private development boundary.
2. Test-vs-production database separation is not verified. Do not run importers, migrations, destructive maintenance, or restore operations until verified.
3. PR #116 is draft/unmerged and its latest regression run failed: 1,032 tests ran, with 4 failures, 1 error and 25 skipped. The exact failures were:
   - `test_librarian_outage_is_recorded_without_blocking_specialist_task`: `payload_context` was `None`.
   - `test_conversation_language_curriculum_is_queued_with_priority`: expected 2 calls, observed 3.
   - `test_evolution_ai_and_master_control_receive_specialist_logic_curricula`: expected self-assessment subject absent.
   - `test_bootstrap_runs_only_after_database_readiness`: expected 7 drawpoints, observed 13.
   - `test_model_artifact_retrieval_is_provenance_and_license_gated`: test expected a SQL substring with no spaces, while query uses whitespace around `=`; investigate test contract and query intent rather than blindly changing either.
4. Six runtime error/paused worker records were observed; five diagnostic requests were queued. Inspect each before any retry or reassignment.
5. Sixteen dead-letter work orders remain. Do not bulk retry or clear them.
6. Librarian backlog remains high (378 queued in the recorded cycle); Evolver currently does not enforce a global backlog circuit breaker before adding its bounded follow-ups.
7. The monitor marks health degraded whenever dead-letter count is non-zero, so the degraded state is a real release signal but not necessarily a new failure.
8. Free Render service may sleep/restart; this is not a guaranteed always-on night worker.
9. Founder emergency stop/retirement is documented but not implemented as a verified, independent runtime control.

## Night-service decision
**NO-GO for expanded or unsupervised evolution.** Do not enable new flags, change worker execution, merge PR #116, deploy its candidate, change ingress, run database imports, retry dead letters, provision external services, spend money, or permit source self-modification.

The already-running development Evolver may remain in its current bounded mode only if the owner accepts that it performs internal database/work-queue writes and that the test/production database separation and public ingress remain unresolved. Its allowed scope must remain:
- observe and record evidence;
- run the existing bounded static source/test-candidate review;
- create limited, idempotent internal research/diagnostic/advisory work orders;
- preserve all existing ownership, leases and dead-letter records;
- report blockers and degraded health.

It must not claim to repair, train model weights, execute arbitrary code, or complete tasks merely because a cycle ran. No broader night-service green light is issued by this review.

## Recommended upgrades before a future approval
1. Add a hard circuit breaker for degraded health, dead-letter count, oldest queue age, Librarian backlog and database latency; stop creating new follow-ups when thresholds are exceeded.
2. Separate observation from queue-writing with a dedicated default-off flag. Allow only bounded, idempotent queue writes after explicit test-database identity verification.
3. Add per-cycle and daily write quotas, deduplication metrics, and a maximum backlog budget.
4. Add singleton/leader protection so multiple app instances or repeated startup calls cannot run duplicate Evolver loops.
5. Add a durable stop/hold state checked before every cycle and every queue write; require fresh owner authentication to resume. This must be independent of ordinary orchestration.
6. Add database identity fingerprints that disclose only a non-secret hash of host/database identity and fail closed if the test database matches production.
7. Add PostgreSQL integration tests for observation upserts, proposal idempotency, work-order intake, and recovery; test backup restoration into a disposable database.
8. Fix the five latest CI failures/errors and require full regression, conversation tests, CodeQL, and an isolated end-to-end acceptance run.
9. Restrict ingress to an owner-approved private boundary, verify owner authentication, and verify the live chat path before any sensitive use.
10. Add cycle duration, missed-cycle, backlog growth, queue-write, and stop-state telemetry. Alert rather than automatically increasing concurrency.

## Change log and non-actions
- Created the two safety branches above.
- No source code was changed by this review.
- No PR was merged; no Render deployment or environment variable was changed.
- No database backup or restore was run; no database write was made through the read-only SQL interface.
- No service was suspended or restarted.
