# GreenCo open-issue remediation register — 2026-12-09

**Target work branch:** `feature/clone-capability-integration`  
**Render-configured Clone branch:** `fix/librarian-retrieval-observability-and-gap-gating`  
**PR #167:** draft, open, unmerged; base `feature/concierge-evolution-coordinator`.  
**Rule:** close an issue only after its acceptance criteria are met with evidence. Comments and reports are not implementation completion. Do not access/resume Master, perform unapproved DB writes, activate workers, change ingress, enable external ingestion, deploy, or spend money.

## Current issue-by-issue status

| Issue | Area | Current disposition | Verified work | Remaining acceptance / blocker |
|---|---|---|---|---|
| #156 | Clone/Master DB isolation and DB preservation | **BLOCKED — release gate** | Render metadata rechecked; one Free Postgres resource found; service IDs, branch, expiry, and environment key names (not values) recorded. | Actual Clone/Master DB identity comparison; approved separation plan if shared; private backup destination; encrypted backup and separate empty DB restore; owner approval before DDL/DML/config change. |
| #158 | Internal test foundation reconciliation | **PARTIAL — blocked by #156 and branch mismatch** | Compared Render-configured Clone branch to feature branch; identified active-only capacity/database/network/tester/operational-log modules, feature-only ledger/simulator, no scheduler in either tree. | Full contract/dependency/test comparison; choose operational log vs ledger; port only missing safe contracts; no DDL, scheduler, bootstrap, or app snapshot merge until isolation and branch lineage resolved. |
| #155 | Knowledge research worker | **BLOCKED — DB isolation prerequisite** | Confirmed worker code is local-evidence triage, not external web research; latest log has 21 queued and worker not deployed; external ingestion disabled. | Verify isolation and backup; source admission/rights/malware review; confirm resource/cost; then bounded idempotent processing and heartbeat/audit acceptance. |
| #153 | ChatGPT-to-Clone MCP gateway | **BLOCKED — connector host/user authorization** | PR #148 is closed/unmerged; Clone environment key names observed only; no authenticated ChatGPT round trip exists in this session. | Reconcile gateway source; approve host/resource; owner configures secret; connect supported custom connector; test exact Clone-only allowlist and no Master fallback. |
| #152 | Pending self-reports | **BLOCKED — data-loss defect identified** | Historical count 7 then 8; latest audit errors with ProgrammingError; two AIRegistryError events for clone-control; identified in-memory queue with no stable IDs, drop-oldest on full, and no durable retry/dead-letter. | Preserve/recover any available items; diagnose exact errors; fix durable outbox after isolation; individually reconcile every item; prove no duplicate/missing reports and verify chains. |
| #120 | Read-only system inventory | **PARTIAL — report checkpoint committed** | Added `docs/READ_ONLY_CLONE_SYSTEM_INVENTORY_2026-12-09.md` using Render metadata and existing logs only. | Full agent registry/heartbeat and queue/dead-letter inventory; fix log audit error; classify 32 unclassified modules; reconcile all runtime unknowns. |
| #118 | Evolver night-service safety/recovery | **NO-GO — acceptance incomplete** | Rechecked PR #116: 1,032 tests, 4 failures, 1 error, 25 skipped; exact failures recorded in issue comment. Clone ingress still 0.0.0.0/0; recovery state degraded. | Resolve DB isolation, ingress, PR #116 failures, inspect historical runtime errors/dead letters individually, backlog circuit breaker, singleton/quotas, founder stop/hold proof, backup/restore, repeat-cycle/normal-load acceptance. |
| #117 | Overnight performance review/recovery | **PARTIAL — evidence updated** | Latest logs: 127 modules parsed, 12/12 testers ready, 5 offline tests passed; 378 total Matrix research tasks, 21 in local queue; 12/12 agent retrieval checks passed; recovery state degraded. | Fresh approved performance metrics; inspect queue/dead letters and worker heartbeat by ID; fix log audit, isolation, ingress, recovery and stop controls. No new probes run. |
| #100 | Knowledge Matrix population | **PARTIAL — current bootstrap evidence recorded** | 20 domains, 80 categories, 160 subcategories; 150 docs, 1,037 chunks; 130 approved and 69 pending sources; 21/21 subject retrieval smoke passed. | 69 pending source reviews; 3 proposed categories; Matrix test-case count 0; 21 tasks queued; worker not deployed; complete each subject package and role-specific acceptance after isolation. |
| #98 | Knowledge Matrix and self-learning workflows | **PARTIAL — Matrix foundation present** | Bootstrap and retrieval evidence recorded; 12/12 agent drawpoint and 21/21 topic retrieval smoke passed. | Semantic/vector capability not proven; full jurisdiction/source-rights review, test cases, freshness, governed per-agent writes, retrieval leakage tests, deployed worker, and external ingestion gates remain open. |
| #93 | Finance 24-hour paper simulation | **BLOCKED — runner and approved parameters absent** | Confirmed only `finance_data.py` and its tests exist; no simulation runner/worker/cron found in current branches or Render service inventory. | Locate approved prior parameter set/run record or obtain owner-approved settings; build deterministic isolated paper simulator; prove risk controls; only then run with run ID and logs. No real-money action. |
| #91 | Video worker startup/oversight | **PARTIAL — isolated render smoke verified** | Separate free video service is live; HMAC/FFmpeg/quality-gate smoke passed, unpublished; Clone-to-worker connection smoke passed repeatedly. | Restrict/review public ingress; prove asset persistence/cleanup; perform actual reference-led evolution cycle, independent QA, and measurable improvement. |
| #90 | Real-world video benchmark | **PARTIAL — reference identity found, benchmark not run** | Wikimedia Commons record identifies ssimple, 2023-11-25, 3:29 live-action 16mm reference and lists CC BY 3.0, but also flags license review needed. | Confirm license validity; human-view and record timecodes/neutral observations; create two independent original rights-cleared attempts; synchronized full-sequence comparison; only then proceed to later media stages. |
| #165 | Unified Concierge–Matrix–Agent build order | **PENDING — final integration after prerequisites** | Governing two-tier and reliability model documented; current retrieval smoke evidence recorded. | Complete issues #156/#158/#152/#155/#153 and other subsystem gates; then reconcile roster, specialist/checker map, durable work orders, supervised knowledge cycle, and harmless end-to-end acceptance. |
| #1 | Public collaboration invitation | **NON-ENGINEERING / owner communication item** | Existing issue describes an early-stage collaboration invitation and accurately disclaims unbuilt capabilities. | Not a software defect or runtime acceptance item. Owner may retain, revise, or close it as a communications decision; do not treat it as an implemented system. |

## Confirmed cross-cutting findings

1. The Render-configured Clone service is `srv-dc9j8jou01pc73a9sa10`, currently configured to `fix/librarian-retrieval-observability-and-gap-gating`. The current development branch `feature/clone-capability-integration` is not the configured live branch.
2. The only Render PostgreSQL resource listed is `dpg-dc8464h5efls73a8u210-a`, Free, expires 2027-01-01 16:10:58 UTC. Clone and suspended Master both have a `DATABASE_URL` key name. Secret values were not read; actual DB mapping remains unknown.
3. Clone service ingress and Video service ingress both report `0.0.0.0/0`; no ingress changes were made.
4. Latest Clone operational-log audit is `ProgrammingError/unavailable`; self-report worker logs `AIRegistryError` for `greenco-clone-control`.
5. Self-report queue is currently in-memory and can drop old reports at capacity. It needs durable idempotent outbox semantics after database isolation.
6. Knowledge Matrix has useful existing foundations but research worker is not deployed and external ingestion remains off.
7. Video service has an isolated still-image FFmpeg render path, not full generative natural-motion video.
8. PR #116 remains draft/unmerged and has five test failures/errors in its last inspected 1,032-test run. PR #148 is closed/unmerged. PR #167 is draft/unmerged.

## Work order for the next execution pass

1. Resolve #156 database identity, backup, and restore gates with owner-approved non-secret evidence.
2. Resolve #152 operating-log audit and self-report queue reliability; reconcile every report item individually.
3. Complete #158 branch/module/test reconciliation without merging stale app/database snapshots.
4. Complete #155 research worker readiness and queue processing under the proven Clone-only boundary.
5. Complete #153 authenticated MCP host connection after owner authorization.
6. Complete #118/#117 reliability, stop/hold, recovery, queue, and CI failures.
7. Complete #100/#98 subject package and Matrix acceptance.
8. Complete #93 finance simulator only after approved parameters and runner exist.
9. Complete #90/#91 video benchmark and evolution cycle with rights-cleared assets and verified evidence.
10. Return to #165 for full integrated Concierge–Matrix–Agent acceptance and only then resume the broader buildout.

**Current honest status:** the issue audit and evidence register are materially advanced, but none of the database-dependent blockers above are closed. No production/master modifications, merge, public test, database write, queue retry, external ingestion, paid resource, or real-money operation occurred in this pass.


## 2026-12-09 follow-up evidence

- The Render read-only Postgres connector attempt for issue #156 was blocked before SQL execution because the resource's external IP allowlist is empty. No allowlist entry was added. The required connector IPs were not added because the issue requires a narrowly reviewed/approved access method.
- The Clone application's existing protected diagnostics reported two read-only checks passed, but the log does not expose a database identity fingerprint and does not compare the suspended Master's database target. This is not proof of separation.
- CI for documentation/report commit `b3bfbf5e40982653c9cbdbc1492ca389daf2821b` passed Conversation AI, disposable PostgreSQL acceptance, regression/security tests, and CodeQL. The newer documentation-only register commit `9b5b8288dda86be0aa5d12a4ab92b064c0cb2a9f` has Conversation AI passed; regression, disposable PostgreSQL, and CodeQL were still running at the time of this snapshot.


## Open pull-request portfolio

A separate index now records all 78 open PRs, their workstream, head branch, base branch, draft/readiness state, and last update: [docs/OPEN_PULL_REQUEST_PORTFOLIO_INDEX_2026-12-09.md](OPEN_PULL_REQUEST_PORTFOLIO_INDEX_2026-12-09.md).

This index does not close the PR audit. Each PR still needs full body/diff/review/CI/dependency analysis and a keep/port/supersede/duplicate/blocked decision before any integration. The 78 PRs are spread across many unrelated head/base branches; PR #167 is not the only candidate and must not be treated as the whole active development history.
