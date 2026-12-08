# GreenCo Clone — Master Completion Ledger

Last updated: 2026-12-08
Scope: isolated development clone `greenco-concierge-evolution-test` only.
Repository: `KingGreenland/GreenCo-concierge`
Working branch: `fix/librarian-retrieval-observability-and-gap-gating`
Render service: `srv-dc9j8jou01pc73a9sa10`
Matrix database resource: `dpg-dc8464h5efls73a8u210-a`

## Authority and non-negotiable controls
- Proceed through the user's previously approved clone-development assignments without repeatedly requesting approval.
- Do not route to, modify, restart, deploy, or use the Master/public Concierge as fallback. Keep `greenco-concierge` isolated/suspended; do not promote this clone without explicit authorization.
- Do not weaken database/network security, expose secrets, delete source/document records, or make purchases/paid-service commitments. User's initial capital ceiling is $300 and no purchase is authorized without explicit approval.
- Do not enable production billing, paid provider usage, external permission expansion, broad autonomous dispatch, or physical-system controls without their own explicit gates.
- Every job needs a work-order/log reference, owner, dependencies, acceptance criteria, evidence, and final state. Source code existing is not proof of runtime completion.
- Preserve current data; category removal is soft retirement only.

## Completion states
- VERIFIED: current deployed code/runtime evidence supports acceptance.
- IMPLEMENTED—NOT VERIFIED: code/doc exists, but current runtime or exact-head tests have not proven it.
- BLOCKED: an identified access/dependency limitation prevents safe completion.
- NOT STARTED: no verified implementation/evidence yet.
- DEFERRED BY CONTROL: deliberately disabled until prerequisites/authorization pass.

## Current deployment baseline
- Commit `4dd218deca54792cfaff7756681d5128cb7e145d` is live on the clone service.
- Render deploy `dep-dcbmqom7bikc73884feg` status: live; build succeeded; app process started.
- Latest GitHub checks at last inspection were queued (Analyze Python, test, postgres-acceptance, KJV knowledge acceptance, component-autoconnect). Do not call them passed until completed.
- Clone-only authenticated bridge source and interface docs are present. Prior internal smoke tests verified HTTP 200 status/widget, 401 unauthenticated rejection, 200 authenticated command acceptance, clone identity, and Master isolation. A ChatGPT-originated authenticated MCP initialize/tools-list/message round-trip has NOT been demonstrated.
- Render service has `DATABASE_URL`, bridge tokens and relevant feature flags configured (key names only inspected; secret values not read or logged). Matrix retrieval gate remains disabled pending end-to-end verification.
- Render-hosted SQL inspection is blocked because the Matrix database external IP allowlist is empty. Keep it closed; the hosted management connection cannot be allowlisted as currently configured.

## Assignment register

| ID | Requested job | Current state | Acceptance evidence / remaining work |
|---|---|---|---|
| G-001 | Keep development on isolated clone; never fall back to Master | VERIFIED | Clone service ID `srv-dc9j8jou01pc73a9sa10`, branch and hostname checked; no Master route permitted. Recheck identity on each bridge session. |
| G-002 | Restore clone hosting and runtime | VERIFIED (hosting only) | Render deployment live on commit above; health/startup checks still require continued observation. |
| G-003 | Restore clone-to-Matrix connection and prove DB identity, read/write/retrieval/audit | BLOCKED / PARTIAL | DATABASE_URL key exists; bootstrap reported schema readiness. Direct SQL tool blocked by empty IP allowlist. Startup diagnostic previously showed PostgreSQL retrieval unsuccessful and local fallback used. New per-agent diagnostics deployed; inspect logs after this commit and repair exact exception. Do not open Matrix gate until clone-side DB read/write/retrieval/audit pass. |
| G-004 | Build/verify Librarian taxonomy lifecycle, high-capacity ingestion, logging | IMPLEMENTED—NOT VERIFIED | Proposal/create/approve/classify/search/maintenance foundations exist. Soft retirement now requires matching approved work-order audit; tests added. Need exact-head CI pass, live approval/retirement tests, throughput/latency/queue/duplicate/restart measurements, and audit-event verification. No physical delete. |
| G-005 | Enable agent access to assigned knowledge bases | PARTIAL | Draw-point retrieval exists. Historical bootstrap: 21/21 subject checks and 14/14 agent checks passed, but agent checks used mixed PostgreSQL/local fallback. At one prior startup 7 agents used PostgreSQL and 7 local fallback. New build logs per-agent retrieval diagnostics. Need prove all agents use assigned Matrix data after DB repair. |
| G-006 | Allow agents to propose knowledge updates safely | NOT STARTED / PARTIAL | Librarian remains intended canonical writer. Implement proposal-only agent writes, permission checks, owner/Librarian approval, deduplication, audit, and rejection tests. |
| G-007 | Per-agent and per-system operating logs | PARTIAL | Self-reporting/async queue foundations and general audit mechanisms exist. Verify distinct logs for every active system/agent, durable write/read, correlation to work-order, bounded queue/backpressure, rotation/retention, restart recovery, and access control. Create missing logs only after registry inventory. |
| G-008 | Clone systems administration and hierarchy | PARTIAL / DEFERRED BY CONTROL | Registry/heartbeat foundations exist. Coordinator worker intentionally not started. Verify hierarchy, capability matching, owner permissions, leases, heartbeat, retry, dead-letter, dependency scheduling, and escalation. Enable only after clone-scoped dispatch acceptance. |
| G-009 | Unified work-order and task workflow | IMPLEMENTED IN DESIGN; RUNTIME PARTIAL | Blueprint defines intake→classify→decompose→retrieve→design→implement→test→verify→approve→deploy→observe→learn. Implement/verify actual persisted work-order state machine, approval audit, retries, evidence and per-system log binding. |
| G-010 | Direct secure ChatGPT-to-clone bridge | IMPLEMENTED—NOT VERIFIED END-TO-END | Clone-only HTTPS bridge, fixed host, bearer auth, allowlisted tools: clone_status, site_inventory, read_site_document, concierge_message. Internal smoke test passed earlier. No callable custom MCP client is exposed in this session; do not disable auth. Establish authenticated initialize/tools/list/message transcript through supported client before claiming direct control. |
| G-011 | Clone self-reporting, monitoring, network/server load tests | PARTIAL | Self-reporting exists; run low-rate/read-only health, concurrency, saturation, queue and recovery tests. Do not overload free-tier instance. No fabricated performance claims. |
| G-012 | Integration & Deployment specialization | NOT STARTED / DEFERRED | User asked to build this function in isolated clone first. Historical inventory found zero actual parked AI instances; do not fabricate reserve workers. Implement as a tested capability/module, then assign a real available agent only after inventory proves one exists. |
| G-013 | Numbered reserve AI 1–9 | BLOCKED / NOT VERIFIED | Prior inventory found zero parked AI instances/assigned reserve slots. Maintain reserve specification and ready-for-action registry; do not invent active worker headcount. Reconcile actual registry before labeling 1–9. |
| G-014 | Language and speech capability | NOT STARTED / PARTIAL | Widget audit found no speech controls; no verified production STT/TTS pipeline. Implement consent-based mic capture→transcription→response→audio playback, explicit disabled/error states, supported-browser/device tests, and provider cost/secret gates. |
| G-015 | Unified product/site capability build plan | VERIFIED AS DOCUMENTED | `docs/MASTER_CAPABILITY_BUILD_BLUEPRINT.md` and `docs/TONIGHT_CONTROLLED_WORKLOAD.md` created and exposed via bridge allowlist. Runtime product is not yet accepted as complete. |
| G-016 | Full regression/security/database/browser/soak/recovery test suite | BLOCKED / IN PROGRESS | Historical green test totals belong to older commits and cannot certify current SHA. Current SHA checks were queued at last inspection. Require exact-head regression, CodeQL, PostgreSQL acceptance, browser smoke, low-rate load/soak, queue recovery, backup/restore and rerun after fixes. |
| G-017 | Historical work-order reconstruction from clone creation forward | IN PROGRESS | This ledger starts from available conversation summaries and retrieved context. Continue scanning prior conversations/repository issues/PRs/commits; append each distinct user assignment and evidence. Do not mark this historical inventory exhaustive until source history has been reviewed. |
| G-018 | Temporary clone chat interface (no admin controls) | PARTIAL / NEEDS AUDIT | Prior requirement: separate clone token, browser-tab history, clone coordinator only, no admin controls, no paid AI/provider usage. Audit current widget/API implementation against each requirement and test. |
| G-019 | Site/library access and full website workflow | DEFERRED UNTIL CORE STABLE | User wants to reach the library and build the site collaboratively. Verify site inventory, library section routing and document reader; do not divert into payment/website expansion before Matrix, bridge and core workflows are sound. |
| G-020 | Recovery/testing framework, backups and rollback | PARTIAL | Recovery framework requested for programs, network connections and services. Inventory existing code/tests first; verify snapshots/backups, non-destructive restore, rollback to logged revision, failure injection, and recovery logs. Never test destructive initializer cleanup against live data. |
| G-021 | Research queue and research worker | BLOCKED / DEFERRED | Historical queue contained 21 tasks; research worker reported not deployed. Verify current queue; implement bounded clone-scoped worker after DB and coordinator prerequisites pass. |
| G-022 | Payment/monetization | DEFERRED BY CONTROL | Stripe first, possible Bitcoin later, 5% per-transaction revenue share was requested for future product. No live billing, paid provider or financial commitment until explicit approval and security/legal acceptance. Not a prerequisite to clone core completion. |
| G-023 | General agent autonomy and external actions | DEFERRED BY CONTROL | User wants agents to coordinate and evolve programs. Start advisory/approval-gated; no unapproved purchases, external commitments, production changes, credential rotation, or external permissions. |

## Historical context requiring reconciliation
- Prior clone-only branch work was reported merged at commit `5041815` with 1,141 tests/CodeQL/etc. passing, but this is historical evidence only; it does not validate the current feature branch/head.
- Earlier recovery work reported a 1,188 regression-test pass and smaller focused acceptance suites on an older commit. Never reuse these counts as current-head test evidence.
- A prior Matrix bootstrap had 42 docs/290 chunks; later startup summaries reported 94 docs/677 chunks, 143 knowledge sources, 20 domains, 80 categories and 160 subcategories. Counts are snapshots, not proof of healthy live retrieval.
- Historical issues included 16 dead-letter tasks, registry/heartbeat failures, and 13 AI routes requiring unified 12-stage validation. Recheck current state rather than assuming they remain or were fixed.
- Research task queue historically held 21 items; recheck before dispatch.
- No parked AI instances were found in a prior inventory. Do not fabricate agents.

## Immediate execution order
1. Verify live rollout and exact-head GitHub checks for commit `4dd218deca54792cfaff7756681d5128cb7e145d`.
2. Read clone startup logs for per-agent `retrieval_mode` and sanitized `retrieval_diagnostics`; isolate PostgreSQL exception class. Keep fallback clearly labeled.
3. Repair clone-side DB retrieval without opening external DB access or changing Master data; add focused tests and rerun exact-head CI.
4. Prove Matrix read/write/retrieval/audit from the clone process and verify database identity; only then enable the clone Matrix gate.
5. Run Librarian taxonomy/retirement and bounded ingestion acceptance.
6. Complete per-agent assigned retrieval, controlled knowledge update proposals and distinct operating logs.
7. Validate clone hierarchy and two independent clone-scoped worker jobs before enabling coordinator dispatch.
8. Build and test Integration & Deployment specialization and reconcile real reserve inventory.
9. Implement and test speech pipeline with consent and no paid usage unless approved.
10. Complete bridge authenticated MCP round-trip using a supported client; preserve auth and clone-only routing.
11. Run full site/library workflow, recovery, low-rate network/load/soak, browser and security acceptance.
12. Reconstruct every remaining historical user assignment from conversation/repository history and append each to this ledger with explicit VERIFIED / PARTIAL / BLOCKED / NOT STARTED state and evidence.
13. Only mark project completion when every in-scope assignment is verified or explicitly transferred to the clone with a logged owner, evidence, and acceptance test. No blanket completion claim.

## Evidence rule
Each ledger update must identify the exact commit/deploy/test/run/log IDs and distinguish source implementation, successful build, live deployment, runtime smoke test, and full acceptance. Record blocked items with the specific missing capability and the next safe action. Never put credentials or raw DATABASE_URL values in this file.
