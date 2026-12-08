| #148 | Additive structured REST command gateway | Closed as redundant after discovery of the existing deployed MCP bridge; no code from this PR was deployed. |
| #149 | Expand regression workflow to all development branches | Open, ready for validation; full test and CodeQL runs queued. Merge only after checks pass. |
| #150 | Stage English Language Volume 1 on active Clone knowledge path | Open, ready for validation; authored volume, provenance/operations records, and static acceptance tests staged, not live-indexed. |
| #151 | Complete source-domain classification and monthly maintenance automation | Open draft; 31 explicit module mappings, regression test, scheduled ephemeral-DB maintenance workflow; CI pending. |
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
- Live Render deploy `dep-dcbnngc9v7es73bv2m60` is commit `3191a9f61a5015090359d7814e07685e148710ef`; active branch head is `4009065f004503c7d48378057c1e27c969363c2d` (9 commits ahead). Service branch is `fix/librarian-retrieval-observability-and-gap-gating`, auto-deploy is off, plan is Free; a manual deploy is required after exact-head CI and release gates pass.
- Current live deploy `dep-dcbnngc9v7es73bv2m60` status: live; app process started. No new deployment has been triggered for the 9 commits ahead.
- Exact-head GitHub checks for active base commit `4009065f004503c7d48378057c1e27c969363c2d` remain queued/pending: regression runs `47980923967` (PR) and `47980917758` (push), CodeQL `47980924007`, component-autoconnect `47980924035`/`47980917771`, and disposable PostgreSQL acceptance `47980924006`. Do not call them passed until completed.
- Clone-only authenticated MCP bridge is present in the live commit at `POST /mcp`; Render environment inventory confirms the names `GREENCO_MCP_BRIDGE_TOKEN` and `GREENCO_CLONE_INTERFACE_TOKEN` are configured (values were not read). Prior REST smoke tests verified HTTP 200 status/widget, 401 unauthenticated rejection, authenticated command acceptance, clone identity, and Master isolation. No `clone_mcp_audit` events show a connected MCP client call yet. ChatGPT-originated initialize/tools/list/call and `concierge_message` round-trip remain unverified.
- Render service has `DATABASE_URL`, both bridge-token keys, and relevant feature flags configured (key names only inspected; secret values not read or logged). The workspace lists only one Render PostgreSQL resource (`greenco-concierge-db`, Free, 1 GB, expires `2027-01-01T16:10:58Z`, no backups, empty external IP allowlist); both the Clone and suspended Master services have a `DATABASE_URL` key. Their actual targets are unverified, so database isolation is NOT proven. Render documents a 14-day post-expiry grace period before deletion (approximately 2027-01-15). Issue #156 tracks identity, logical separation, and data preservation. `GREENCO_CLONE_MATRIX_ENABLED` is true; prior retrieval tests passed 13/13 draw-points and 21/21 subjects, but a post-latest-deploy acceptance run is still required.
- Render-hosted SQL inspection is blocked because the Matrix database external IP allowlist is empty. Keep it closed; the hosted management connection cannot be allowlisted as currently configured.

## Assignment register

| ID | Requested job | Current state | Acceptance evidence / remaining work |
|---|---|---|---|
| G-001 | Keep development on isolated clone; never fall back to Master | VERIFIED | Clone service ID `srv-dc9j8jou01pc73a9sa10`, branch and hostname checked; no Master route permitted. Recheck identity on each bridge session. |
| G-002 | Restore clone hosting and runtime | VERIFIED (hosting only) | Render deployment live on commit above; health/startup checks still require continued observation. |
| G-003 | PostgreSQL/Matrix integration and Librarian retrieval | PARTIAL—RETRIEVAL WORKS; DATABASE IDENTITY/ISOLATION NOT PROVEN | Pre-latest-deploy diagnostic at 2026-12-08T03:36:29Z passed PostgreSQL full-text retrieval (one result, postgres_succeeded=true, local_fallback_used=false) and Matrix SELECT 1; protected read-only acceptance confirmed six required tables. The workspace has one Render Postgres resource and both Clone and suspended Master services expose a `DATABASE_URL` key; secret values were not read, so whether they share the same database is unknown. External SQL is blocked by the empty IP allowlist. Issue #156 tracks identity/isolation and the database's 2027-01-01 expiry. Do not enable new indexing, worker writes, or migrations until resolved. |
| G-004 | Build/verify Librarian taxonomy lifecycle, high-capacity ingestion, logging | IMPLEMENTED—NOT VERIFIED | Proposal/create/approve/classify/search/maintenance foundations exist. Soft retirement now requires matching approved work-order audit; tests added. Need exact-head CI pass, live approval/retirement tests, throughput/latency/queue/duplicate/restart measurements, and audit-event verification. No physical delete. |
| G-005 | Enable agent access to assigned knowledge bases | VERIFIED—13/13 CLONE DRAW-POINTS; ROUTING HARDENING PENDING DEPLOY | Live bootstrap on prior clone deployment reports 13/13 agent draw-point checks passed; every agent used postgres_full_text, postgres_succeeded=true, and no local fallback. Subject retrieval passed 21/21. Subsequent source commits remove Master Concierge fallback from knowledge client, conversation blend, and Librarian completion draw; those latest changes still need deployment and regression checks. Agent-authored knowledge update proposals remain G-006. |
| G-006 | Allow agents to propose knowledge updates safely | NOT STARTED / PARTIAL | Librarian remains intended canonical writer. Implement proposal-only agent writes, permission checks, owner/Librarian approval, deduplication, audit, and rejection tests. |
| G-007 | Per-agent and per-system operating logs | PRE-LATEST-DEPLOY AUDIT PASS; POST-DEPLOY RECHECK REQUIRED; 7 REPORTS TRACKED | Audit at 2026-12-08T03:36:43Z passed 13/13 expected streams and 13/13 hash chains, with zero missing streams and zero chain failures; API smoke: unauthenticated 401, Master Concierge ID 403, inventory/read 200, Librarian chain verified, Master excluded. This audit predates the latest deploy finishing at 03:39:19Z. Seven queued self-report items remain in issue #152; preserve them until queue owner and DB target are proven. |
| G-008 | Clone systems administration and hierarchy | PARTIAL / DEFERRED BY CONTROL | Registry/heartbeat foundations exist. Coordinator worker intentionally not started. Verify hierarchy, capability matching, owner permissions, leases, heartbeat, retry, dead-letter, dependency scheduling, and escalation. Enable only after clone-scoped dispatch acceptance. |
| G-009 | Unified work-order and task workflow | IMPLEMENTED IN DESIGN; RUNTIME PARTIAL | Blueprint defines intake→classify→decompose→retrieve→design→implement→test→verify→approve→deploy→observe→learn. Implement/verify actual persisted work-order state machine, approval audit, retries, evidence and per-system log binding. |
| G-010 | Direct secure ChatGPT-to-clone bridge | SERVER IMPLEMENTED/DEPLOYED; CHATGPT CONNECTION BLOCKED BY ACCOUNT CAPABILITY | Live Clone service exposes `POST /mcp` with 10 allowlisted tools including `concierge_message`, status, per-agent logs, tests, diagnostics, and approved document reads. Both dedicated token variable names are present in Render; no secret values were accessed. No MCP calls are recorded. ChatGPT Free does not support custom MCP connections; Pro is read/fetch only; full tool access requires Business or Enterprise/Edu. Issue #153 tracks connection acceptance; PR #154 hardens redirect/token/rate controls. No subscription change authorized. |
| G-011 | Clone self-reporting, monitoring, network/server load tests | PARTIAL | Self-reporting exists; run low-rate/read-only health, concurrency, saturation, queue and recovery tests. Do not overload free-tier instance. No fabricated performance claims. |
| G-012 | Integration & Deployment specialization | NOT STARTED / DEFERRED | User asked to build this function in isolated clone first. Historical inventory found zero actual parked AI instances; do not fabricate reserve workers. Implement as a tested capability/module, then assign a real available agent only after inventory proves one exists. |
| G-013 | Numbered reserve AI 1–9 | BLOCKED / NOT VERIFIED | Prior inventory found zero parked AI instances/assigned reserve slots. Maintain reserve specification and ready-for-action registry; do not invent active worker headcount. Reconcile actual registry before labeling 1–9. |
| G-014 | Language and speech capability | ENGLISH TEXT VOLUME STAGED; LIVE INDEX PENDING; SPEECH NOT STARTED | GreenCo-authored English Language Volume 1 (reading, grammar, spelling, punctuation, vocabulary, technical terms, and standardized agent terminology) is staged in PR #150 with provenance and operations records. The active Matrix recursively catalogs `knowledge/`; live indexing awaits PR acceptance, a safe deploy, and database identity checks. Webster 1913 remains an external candidate only. No STT/TTS pipeline is verified; speech remains a separate gated project. |
| G-015 | Unified product/site capability build plan | VERIFIED AS DOCUMENTED | `docs/MASTER_CAPABILITY_BUILD_BLUEPRINT.md` and `docs/TONIGHT_CONTROLLED_WORKLOAD.md` created and exposed via bridge allowlist. Runtime product is not yet accepted as complete. |
| G-016 | Full regression/security/database/browser/soak/recovery test suite | IN PROGRESS—EXACT-HEAD CI QUEUED | Active base commit `4009065` is 9 commits ahead of live deploy `3191a9f`; its regression, CodeQL, component-autoconnect, and disposable PostgreSQL checks are queued/pending. PR #149 expands CI to all `feature/**`, `fix/**`, and `integration/**` branches; its own regression/CodeQL runs are queued. Do not deploy or mark acceptance until exact-head runs complete. |
| G-017 | Historical work-order reconstruction from clone creation forward | IN PROGRESS—REPOSITORY INVENTORY EXPANDED | Added PR/issue reconciliation queue covering PRs #48–#147 and issues #90–#120. The repository inventory is not yet a full transcript-level reconstruction of every chat request. Continue reconciling each user assignment with branch/PR/commit/runtime evidence. |
| G-018 | Temporary clone chat interface (no admin controls) | PARTIAL / NEEDS AUDIT | Prior requirement: separate clone token, browser-tab history, clone coordinator only, no admin controls, no paid AI/provider usage. Audit current widget/API implementation against each requirement and test. |
| G-019 | Site/library access and full website workflow | DEFERRED UNTIL CORE STABLE | User wants to reach the library and build the site collaboratively. Verify site inventory, library section routing and document reader; do not divert into payment/website expansion before Matrix, bridge and core workflows are sound. |
| G-020 | Recovery/testing framework, backups and rollback | SYNTHETIC RECOVERY PASS; BACKUP/RESTORE ACCEPTANCE OPEN | The live startup internal-test audit reported 13/13 testers ready and offline suite/recovery checks passed; protected diagnostics passed read-only DB, private TCP, and five loopback health checks. PR #151 stages the 31-module inventory fix and a monthly maintenance workflow using an ephemeral GitHub Actions PostgreSQL database. Backup/restore and real service recovery remain unverified. |
| G-021 | Research queue and research worker | BLOCKED / DEFERRED BY COST AND DB GATES | Latest runtime reports 21 research tasks queued, worker not deployed, external ingestion disabled. Issue #155 tracks worker deployment, exact cost assessment, database isolation, idempotent retries, and source-admission prerequisites. No paid worker or external ingestion was enabled. |
| G-022 | Payment/monetization | DEFERRED BY CONTROL | Stripe first, possible Bitcoin later, 5% per-transaction revenue share was requested for future product. No live billing, paid provider or financial commitment until explicit approval and security/legal acceptance. Not a prerequisite to clone core completion. |
| G-023 | General agent autonomy and external actions | DEFERRED BY CONTROL | User wants agents to coordinate and evolve programs. Start advisory/approval-gated; no unapproved purchases, external commitments, production changes, credential rotation, or external permissions. |

| G-028 | Shared English language volume for all agents | IMPLEMENTED IN SOURCE; LIVE INDEX PENDING | English Language Volume 1 is staged in PR #150 under `knowledge/developer/`, with source/provenance manifest and volume operations log. The active Knowledge Matrix recursively catalogs `knowledge/`; after merge and approved deploy, verify every authorized Clone agent can retrieve it from PostgreSQL without local fallback. |
| G-029 | Regression CI coverage for all development branches | IMPLEMENTED IN WORKFLOW PR; VALIDATION PENDING | PR #149 expands push and pull-request coverage to `feature/**`, `fix/**`, and `integration/**`, with ephemeral PostgreSQL, compileall, and full unittest discovery. Merge only after its own checks pass. |
| G-030 | Zero-unclassified source inventory and monthly maintenance automation | IMPLEMENTED IN SOURCE PR; VALIDATION PENDING | PR #151 maps all 31 previously unclassified modules, adds a zero-unclassified regression test, and stages a monthly GitHub Actions maintenance workflow using ephemeral PostgreSQL and a report artifact. |
| G-031 | Harden the ChatGPT-facing Clone MCP bridge | IMPLEMENTED IN SOURCE PR; VALIDATION PENDING | PR #154 rejects redirects, requires 32-character minimum bearer tokens, rate-limits the `/mcp` route, and tests JSON-RPC initialize/tools-list/tools-call. Live authenticated MCP client acceptance remains blocked by ChatGPT account capability. |
| G-032 | Prove Clone/Master database isolation and preserve free PostgreSQL data | BLOCKED—IDENTITY UNKNOWN; EXPIRY 2027-01-01 | Only one Render Postgres resource is listed; Clone and suspended Master services both have `DATABASE_URL` keys, but their values were not read. External IP allowlist is empty. Issue #156 tracks identity proof, logical separation, private export/restore, and expiry preservation. Free Postgres has no managed backups; no DDL/DML or paid upgrade without approval. |
| G-033 | Bound disposable PostgreSQL acceptance CI and prevent indefinite runs | IMPLEMENTED IN PR #157; EXISTING RUNS STILL IN PROGRESS | Five PostgreSQL acceptance runs remained in progress for 13+ hours; coordinator tests and KJV ingestion were still active. PR #157 adds job/step timeouts and per-branch concurrency for future runs. Existing runs were not cancelled and must not be marked passed. |
| G-034 | Reconcile additional internal-test simulator, ledger, scheduler, and bootstrap modules | SELECTIVE REVIEW REQUIRED; NO ACTIVATION | PR #142 contains unique modules absent from the active branch. The fake-adapter simulator may add non-duplicative offline tests; the test ledger requires DB schema work, the scheduler writes periodically, and the bootstrap changes service startup. Issue #158 tracks selective porting. No DDL, scheduler activation, or start-command change before DB isolation and disposable-service acceptance. |
## Historical context requiring reconciliation
- Prior clone-only branch work was reported merged at commit `5041815` with 1,141 tests/CodeQL/etc. passing, but this is historical evidence only; it does not validate the current feature branch/head.
- Earlier recovery work reported a 1,188 regression-test pass and smaller focused acceptance suites on an older commit. Never reuse these counts as current-head test evidence.
- A prior Matrix bootstrap had 42 docs/290 chunks; later startup summaries reported 94 docs/677 chunks, 143 knowledge sources, 20 domains, 80 categories and 160 subcategories. Counts are snapshots, not proof of healthy live retrieval.
- Historical issues included 16 dead-letter tasks, registry/heartbeat failures, and 13 AI routes requiring unified 12-stage validation. Recheck current state rather than assuming they remain or were fixed.
- Research task queue historically held 21 items; recheck before dispatch.
- No parked AI instances were found in a prior inventory. Do not fabricate agents.

## Immediate execution order
1. Complete the queued exact-head CI checks for active base commit `4009065f004503c7d48378057c1e27c969363c2d` and PR #149. Validate PR #157's bounded PostgreSQL acceptance workflow; the five pre-existing 13-hour jobs remain in progress and are not evidence of a pass. Merge CI workflow changes only after their checks pass.
2. Complete regression/security validation for PR #150 (English volume), PR #151 (source classification/monthly maintenance), and PR #154 (MCP hardening). Do not merge draft PRs or call tests passed while jobs remain queued.
3. Integrate accepted changes into `fix/librarian-retrieval-observability-and-gap-gating`; preserve the last live commit `3191a9f61a5015090359d7814e07685e148710ef` as the rollback point until acceptance.
4. Resolve the seven pending self-report items under issue #152. Identify the queue owner and stable IDs first; do not clear, delete, or retry records until idempotency and database identity are proven.
5. Urgently resolve issue #156: prove the Render Matrix database identity/isolation from the suspended Master and preserve data before the Free Postgres expiry on 2027-01-01 (14-day grace, then deletion). Keep the external IP allowlist closed and do not alter database credentials or schemas without approval.
6. Only after exact-head CI and database gates pass, manually deploy the accepted active branch to the Free Clone service (auto-deploy is off). Verify startup, 13/13 tester readiness, 13/13 log chains, zero missing streams, zero chain failures, and zero unclassified modules.
7. Verify English Language Volume 1 is cataloged in the live Matrix and retrieve representative grammar, spelling, and vocabulary passages from PostgreSQL for every authorized Clone agent with no local fallback. Keep Webster 1913 external ingestion disabled until source admission is accepted.
8. Verify the hardened MCP bridge with a supported authenticated MCP client: `initialize`, `tools/list`, `tools/call`, `clone_status`, and one `concierge_message` round-trip. ChatGPT Free cannot connect custom MCP servers; do not change plans or purchase anything without explicit approval.
9. Keep the research worker and 21 queued tasks blocked under issue #155 until database isolation, source admission, and any recurring Render cost are explicitly approved. Do not create a paid worker or enable external ingestion.
10. Complete Librarian taxonomy/retirement, bounded ingestion, per-agent retrieval, and controlled knowledge-update proposals with approval/audit evidence.
11. Validate clone hierarchy, coordinator leases/heartbeats/retries, Integration & Deployment specialization, and actual reserve-agent inventory before enabling dispatch. Do not fabricate parked agents.
12. Complete speech/STT/TTS only as a separately consented and cost-gated feature; text-language volume does not imply voice capability.
13. Finish site/library workflow, backup/restore, low-rate load/soak, browser/security acceptance, and the remaining historical assignment reconstruction.
14. Reconcile PR #142's unique internal-test modules under issue #158; keep DB ledger schema, scheduler, and listener-first bootstrap gated until database isolation and disposable-service tests pass.
15. Only mark project completion when every in-scope assignment is verified or explicitly transferred to the Clone with a logged owner, evidence, and acceptance test. No blanket completion claim.
## Evidence rule
Each ledger update must identify the exact commit/deploy/test/run/log IDs and distinguish source implementation, successful build, live deployment, runtime smoke test, and full acceptance. Record blocked items with the specific missing capability and the next safe action. Never put credentials or raw DATABASE_URL values in this file.


## Historical PR / issue reconciliation queue (repository audit 2026-12-08)

These are real repository work packages discovered while reconstructing the user's assignments. They are not all merged into the deployed clone. Review each against this ledger; do not infer completion from an open/closed PR state alone.

| PR / issue | Work package | Current disposition |
|---|---|---|
| #157 | Bound disposable PostgreSQL acceptance workflow runtimes | Open, ready for validation; 25/35-minute job limits, per-step timeouts, and per-branch concurrency added. Existing 13-hour runs remain in progress. |
| #154 | Harden the deployed Clone MCP bridge: redirect rejection, token minimum, rate limit, JSON-RPC protocol tests | Open, ready for validation; exact-head CI pending; authenticated live MCP handshake still blocked. |
| #153 | ChatGPT custom MCP connector acceptance for the existing Clone bridge | Open issue; blocked by account capability and authenticated client handshake. Free cannot connect custom MCP; Pro is read/fetch only. |
| #152 | Investigate seven pending self-report items after the 13/13 log-chain audit | Open issue; preserve all queue items and do not retry/clear until queue owner and database target are proven. |
| #155 | Activate Clone knowledge research worker and process 21 queued tasks | Open issue; no worker service exists, external ingestion disabled, and any paid resource requires explicit approval after database/source gates. |
| #156 | Prove Clone/Master database isolation and preserve the free PostgreSQL database before expiry | Open issue; only one Render Postgres resource exists, both services have `DATABASE_URL` keys, target identity unknown, and the free DB expires 2027-01-01. No secrets or database values were read. |
| #151 | Complete source-domain classification and monthly maintenance automation | Open, ready for validation; 31 explicit module mappings, zero-unclassified regression test, monthly ephemeral-Postgres maintenance workflow/docs, and reconciled completion ledger; CI pending. |
| #150 | Stage English Language Volume 1 in the active Clone knowledge library | Open, ready for validation; authored volume, provenance/operations records, and static acceptance tests staged, not live-indexed. |
| #149 | Expand regression workflow to all development branches | Open, ready for validation; regression/CodeQL runs queued. Merge only after checks pass. |
| #148 | Additive structured REST command gateway | Closed as redundant after discovery of the existing deployed MCP bridge; no code from this PR was deployed. |
| #147 | Older Clone-only command gateway/app snapshot | Closed as superseded; it conflicted with newer active app routes and would risk replacing current operating-log/internal-testing features. |
| #146 | Durable per-system/per-agent append-only operating logs, redaction, hash chain, recovery references | Closed as superseded; active branch contains the same operational-log module and live 13/13 chain audit passed. Seven queued reports are tracked in issue #152. |
| #145 | Librarian admission/ingestion safety, bounded research queue, clone/runtime-independent feature gating | Open; earlier run #47936437544 failed (1,348 tests: 1 failure, 2 errors, 37 skipped). The missing patch import, Matrix fixture mismatch, and stale sandbox expectation were patched on the PR branch; exact-head CI remains pending. |
| #143 | Independent service-level AI testers, per-agent facades, internal recovery controller, monthly maintenance | Closed as superseded by newer active tester/recovery code; source classification and monthly workflow were ported to PR #151. |
| #142 | Shared internal testing service, simulator, test access, scheduler and internal test ledger | Open; active Clone already has newer core tester modules. Unique ledger/scheduler/simulator/bootstrap pieces are under selective review in issue #158; do not merge the older app/database snapshot wholesale. |
| #140 | Temporary Connection Checker with safe pinned-IP quarantine and scoped break-glass diagnostics | Open, based on coordinator branch; scanner approval intentionally unavailable and secret not configured. Review before integration; not activated. |
| #138 | Read-only network mapper for DB/Matrix/registry/Librarian/coordinator topology | Open; draft, no deployment/network changes. Review and integrate only after tests. |
| #139 | Librarian retrieval observability and false-gap gating | Open, this working branch; current live clone retrieval NameError fix is in subsequent commits. Exact-head tests pending. |
| #129, #128 | Clone reconciliation and Librarian/Matrix routing reconciliation | Open, draft integration candidates. Historical release gates require exact-head CI and database identity verification; do not merge wholesale without diff review. |
| #127 | Universal 12-stage logic, specialist packages, Find Me directory, per-AI work tables | Open; review dependencies and tests before integration. |
| #125 | Librarian routing and Matrix filing reconciliation | Open; prior tested code head had 1,122 passing/27 skipped and 52 disposable DB acceptance tests, but current PR head differs and must be revalidated. |
| #124, #122, #123 | Dead-letter evidence oversight, owner console oversight, business/KJV knowledge | Closed PRs; inspect whether changes are in active clone branch and verify runtime; closure alone is not deployment evidence. |
| #121 | Adaptive per-AI workspaces and telemetry-governed capacity | Open; branch-only, no deployment; integrate only after DB identity and capacity safety acceptance. |
| #120 | Overnight read-only system inventory | Open; inventory report must be reconciled against live registry, queues, logs, and heartbeat. |
| #118, #117 | Evolver night-service safety gates, recovery, performance and morning checklist | Open; earlier release blockers included test DB identity proof, ingress restriction, regression failures, queued/retry/dead-letter load. Recheck all. |
| #116, #109 | Portable Librarian knowledge routing and language/conversation programming guide | Open; verify against active Matrix branch; no voice/speech capability implied. |
| #115 | Language AI vocabulary/identification resources | Closed as superseded for the English-volume objective by PR #150; old Matrix snapshot not merged. Webster/fastText external ingestion remains deferred. |
| #108, #107, #106, #105–#101, #100, #99, #98 | Knowledge matrix population, 20-domain coverage, subject acceptance cases, source register, agent draw points, resumable research work log | Several closed or open; current live bootstrap has 20 domains/80 categories/160 subcategories, 21 subject checks, 13 clone agent checks pending final log confirmation. Source ingestion remains rights-gated; external crawling disabled. |
| #97 | Owner control console | Closed; audit current clone routes/UI before declaring available. |
| #96, #95 | Standalone GreenCo Chat v2 and Digital Commons control-plane | Open on separate branches; not automatically part of current clone scope. Review whether requested as part of this clone; preserve no-paid/no-production gates. |
| #94, #93 | Finance audit dispatch and 24-hour market-funding simulation | Open; no live financial action or paid provider use. Simulation evidence and user approval boundaries required. |
| #92, #91, #90 | Isolated Video Evolution Engine, startup/oversight, real-live-action baseline and reverse comparison sequence | Open on separate video branches; treat as assigned project packages requiring isolated validation, source rights, and no paid media usage. |
| #89–#82 | Fault injection, GreenCo AI Coder, modular core, Master orchestration, security interface, autonomous maintenance, Fix Coding AI, Coordinator | Separate integration branches; do not use Master runtime as clone execution path. Reconcile clone-safe reusable parts individually. |
| #81–#48 | Unified product candidate, recovery, identity, billing, artifact library, sandbox, research connectors, provider-neutral gateway, member workspaces | Large staged product work on separate branches; not all are clone-core tasks. Review scope and current user priorities before bringing any paid/provider/billing/external capability online. |

### Confirmed defect correction — 2026-12-08
- Live logs from deployment dep-dcbn017lk1mc73f0pf6g identified NameError in greenco_ai_knowledge_draw_points.py when bounded PostgreSQL token retry ran.
- Commit 91d88cf08853e32987d56822281fe5255f050696 added import re and removed the Master Concierge draw point from the clone-specific agent registry.
- Commit ad0f64904b73ff4c70d41bc06f5731487486dfce deployed the correction; clone-side Evolver diagnostic reported PostgreSQL full-text retrieval success and Matrix SELECT 1 success.
- Commit 8b3234553fbc1d9e3fa00da6873849a33185ae66 added a regression test for the token retry path and is live as deploy dep-dcbn0betlv9c73fuuatg.
- Current CI runs are queued/pending. The 13-agent full bootstrap summary is still awaiting log confirmation; do not mark G-005 fully verified yet.

### Additional clone-only routing correction — 2026-12-08
- Verified the full bootstrap after commit ad0f649: 13/13 clone agent draw-point checks passed using PostgreSQL full-text retrieval; no agent used local fallback. All 21 subject retrieval cases passed. Matrix snapshot: 20 domains, 80 categories, 160 subcategories, 94 documents, 677 chunks; 45 local files indexed with zero errors; 3 proposed categories remain review-only; 21 research tasks queued and worker not deployed.
- Removed the Master Concierge identity from the clone draw-point registry, the shared knowledge client's domain defaults/fallback, the conversation blend's default identity, and Librarian completion-draw default. Added regression tests for these clone-only boundaries.
- Commit 8739607abd4c188db3cf5efa7383e83ca0ba3a39 deployed the authenticated bridge's completion_ledger document key; the ledger is now exposed through the allowlisted read_site_document tool.
- PR #145 regression failures were repaired on its own stacked branch: added the missing unittest.mock.patch import; updated the Matrix source fixture to match provenance-aware SELECT fields; changed the stale default-sandbox-group test to assert explicit-group fail-closed behavior. Commits ccb9d1b, 203740c, and b75b0e4; new workflow evidence is still pending.
- The clone Matrix retrieval feature flag GREENCO_CLONE_MATRIX_ENABLED is now eligible for enablement because the live read-only PostgreSQL and 13-agent/21-subject retrieval gates passed. This flag enables retrieval only; it does not start the coordinator or research worker.

### Latest clone-only knowledge-routing hardening — pending deployment
- Commit c2240bbc removes Master Concierge from all domain defaults and unknown-domain fallback in greenco_knowledge_client.py.
- Commit bcddd611 makes greenco_conversation_blend.py default to the clone identity even when Render service identity is absent; tests in e8102ef5 verify this.
- Commit a4154d86 changes Librarian completion-draw default to greenco-concierge-evolution-test; tests in ac2633ed verify the default.
- Static audit of greenco_ai_knowledge_draw_points.py, greenco_knowledge_client.py, greenco_conversation_blend.py and librarian_orchestrator.py found no remaining greenco-master-concierge identifier in those clone knowledge-routing modules.
- These source commits are newer than the currently live Render deploy 812cdaf5; trigger and verify a fresh clone deploy before calling this correction live.
- Render environment key GREENCO_CLONE_MATRIX_ENABLED has been set to true; deployment 812cdaf5 includes the flag. It enables clone conversation knowledge retrieval only; coordinator/research workers remain disabled.

### Clone operating-log implementation — pending deployment and acceptance
- Current clone branch uses greenco_operational_log.py with append-only PostgreSQL event rows, per-system hash chains, UPDATE/DELETE/TRUNCATE rejection triggers, recursive secret-key redaction, bearer/credentialed-URL redaction, metadata size limits, scoped read APIs, and bounded chain verification.
- greenco_ai_self_reporting._submit_sync now appends agent.self_reported to that agent's stream. Clone's bounded report worker keeps DB work off request/import paths; failure to write a log never blocks the actual agent task.
- app.py now records clone Concierge startup, Librarian bootstrap completion/errors, and non-health HTTP write/failure events. Existing agent self-report/activity decorators create their own streams when used.
- GET /api/clone-interface/operating-logs is bearer-authenticated, clone-mode-only, allowlists 15 clone agent/system IDs, excludes Master Concierge, caps reads at 10 events, and supports before_event_id pagination.
- MCP bridge adds operating_log_inventory and read_operating_log tools, validates clone identity before each read, and rejects non-allowlisted IDs. Tests cover the bridge allowlist, bounds, and self-report log failure behavior.
- Commits d128dc6, 7a13102, 0115138, 977f00e, c438836, 993c29e, c44ab14, and 41870fb implement this work; latest branch head is now newer than the last live deployment. Deploy, verify table creation and actual per-agent events, exercise hash-chain read, and test Master-ID rejection before marking complete.

### Operating-log API hardening — pending latest deployment
- Commit d892f29 adds strict bearer-token-only authorization and HTTPS enforcement for operating-log reads; same-origin browser fallback is not accepted for this endpoint.
- Commit 7d8bc47 fixes the inventory default page size to 10 and keeps log reads bounded to 10 records per request.
- Bridge tool commits 993c29e and c44ab14 expose operating_log_inventory/read_operating_log with fixed clone identity checks and fixed stream allowlist.
- The prior deployment dep-dcbn79rrjlhs73c1q5t0 (commit de005249) is live, but does not yet include the strict-auth/page-default fixes. Deploy current branch head and test both authorized and unauthorized requests before accepting.

### Startup operating-log acceptance audit added
- Commits d418fff, 94a430f, 5c070d7, and 31145f4 centralize the fixed clone stream allowlist and add a post-registration, read-only audit.
- The audit waits for the clone self-report queue to drain, checks all 13 core agent/system streams, verifies each recent hash chain, and then exercises the HTTPS+bearer log API locally.
- Expected API smoke outcomes: no-token request 401; allowlisted inventory 200; Master Concierge system ID 403; Librarian stream read 200; recent chain verified; inventory reports Master excluded.
- This is source implementation only until the next Render deployment's startup log reports GREENCO_CLONE_OPERATIONAL_LOG_AUDIT with passed=true and no missing core streams.

### Latest operating-log safeguards
- Commit 5682ad4 adds hash-chain tamper-detection tests to tests/test_operational_log.py.
- Commits d08180b, 55a8d45, 1e4b212, and 83b0aee reduce the bridge and endpoint page size to five events to stay below the bridge response-size cap; pagination remains available.
- Commit 25d8c12 replaces an unbounded queue.join() in the startup audit with an eight-second bounded wait and records any pending self-report count. This avoids blocking audit completion forever if a report worker stalls.
- The latest clone branch head is newer than live deployment dep-dcbn8hom7kps73cpvngg. Deploy the latest head and inspect GREENCO_CLONE_OPERATIONAL_LOG_AUDIT; do not infer log durability from the presence of code alone.

| G-024 | Deploy independent Video Evolution program clone separate from Concierge | PARTIAL—SEPARATE FREE WORKER LIVE; BOTH SMOKE TESTS PASS; STORAGE EPHEMERAL | Created Render service greenco-video-evolution-test (srv-dcbnas6tlv9c738087kg) on free plan in Ohio, branch feature/video-evolution-isolated-development, using Dockerfile.video-worker. Its own HMAC-authenticated FFmpeg startup smoke passed. Live Concierge-to-worker smoke also passed: signed HTTPS request/response, FFmpeg render, quality gate passed, unpublished result. Original synthetic PPM assets bundled. Worker output is ephemeral (/tmp); persistent artifact storage/download is not implemented. |
| G-025 | Keep Video Evolution separate from Concierge and use Concierge for oversight/delegation | PARTIAL | Video renderer now runs in its own isolated Render service; Concierge retains a planning specialist and signed HTTPS client only. Do not merge renderer into Concierge process. The current planner route still returns a production plan; a durable video work order and cross-service adapter completion need acceptance. Keep public publishing disabled. |

### Independent Video Evolution worker clone — 2026-12-08
- Render service created: greenco-video-evolution-test, service ID srv-dcbnas6tlv9c738087kg, free plan, Ohio, branch feature/video-evolution-isolated-development, Dockerfile.video-worker. Auto-deploy is off.
- Secret is stored only in the worker Render environment under GREENCO_VIDEO_WORKER_SECRET; the same value is to be stored only in the clone Concierge Render environment. Never commit or print it.
- Worker environment uses /app/video-assets for staged assets and /tmp/video-output for ephemeral results. No paid persistent disk or additional account was created.
- Two original synthetic PPM gradient assets under video-assets/clone-smoke are bundled for acceptance. They are not third-party footage.
- Worker deployment dep-dcbnaui2unsc73engb9g is live. Runtime log at 2026-12-08T03:12:56Z reports GREENCO_VIDEO_WORKER_SMOKE_TEST: PASS (HMAC request/response, FFmpeg render, quality gate, unpublished).
- A prior manual deploy dep-dcbnasmtlv9c738088b0 failed during initial service setup before the environment-backed deployment succeeded; final active deployment is the latter live deploy.
- The worker's GET /health endpoint exists. Render's create-service MCP does not expose healthCheckPath configuration, so service metadata currently has no explicit health check path. The service is live and the startup render smoke passed.
- Next: configure the same HMAC secret and HTTPS worker URL in the clone Concierge, run the cross-service smoke helper (static disposable work-order ID; no queue dispatch), verify the response signature and quality report, then add artifact retrieval/persistence without purchasing storage. Do not enable coordinator worker until clone-scoped dispatch is independently accepted.

### Operating-log queue repair — pending deployment
- Live audit on the first implementation returned 9 of 13 expected streams and 15 queued self-reports; API authentication and Master exclusion already passed.
- Commit 2635a5b caches the registry schema setup in the self-report worker, avoiding repeated DDL/initialization on every queued agent status.
- Commit db95d3c extends the audit wait to two bounded 30-second windows and queues an explicit clone-only self-report for any expected agent stream still missing after the first window. The audit now requires 13/13 streams, zero pending reports, all chains valid, and the strict API smoke pass before it emits passed=true.
- Latest live clone deploy includes the Video worker HMAC round-trip. The queue repair is newer than that deployment and still needs to be deployed and verified.

| G-026 | Independent internal testing, agent tester access, and recovery controller | PRE-LATEST-DEPLOY TESTER/RECOVERY PASS; POST-DEPLOY RECHECK REQUIRED | The internal-test audit at 03:36 reported 13/13 testers ready and offline synthetic checks passed, but it predates the latest deployment finishing at 03:39:19Z. The runtime previously reported 31 Python source modules unclassified; PR #151 ports explicit domains and a zero-unclassified regression test. Monthly maintenance automation is staged in PR #151; exact-head CI and post-deploy audit remain required. |

### Internal testing and recovery integration — pending deployment
- Clone branch now includes internal_test_access.py, greenco_agent_tester.py, greenco_system_maintenance.py, internal_recovery_controller.py, and scripts/monthly_system_maintenance.py, plus focused tests.
- The app creates 13 independent testers and 13 dedicated access facades. Each tester gets identity, assigned-component static/synthetic plan, and synchronized overlay checks. Each module receives its own facade/tester where loaded; the Evolver and clone Concierge receive dedicated instances.
- The test inventory now includes video_worker_client, operational_log_store, internal_test_access, independent_agent_testers, and clone_mcp_bridge as explicit components.
- Startup internal-test audit runs agent testers, offline AST/policy suite, and a synthetic recovery drill. It must not access network, database, sandbox, project code, or production state.
- Clone MCP now offers clone_internal_test_status, run_clone_agent_tests, and run_clone_offline_tests, each protected by HTTPS, strict clone bearer auth, clone identity verification, and Master isolation.
- Master Control and Coordination AI remain disabled in runtime because their current code still contains Master Concierge routing/approval assumptions. They have independent test profiles and gated log streams; they are not counted as active agents until those assumptions are refactored.
- Monthly maintenance script is present but not scheduled as a paid Render cron; no additional recurring cost has been authorized.

| G-027 | Protected network, database, and local-capacity diagnostics | PRE-LATEST-DEPLOY PASS; POST-DEPLOY RECHECK REQUIRED | Protected diagnostic at 2026-12-08T03:39:12Z passed two SELECT-only queries, six required tables, one private TCP connect with no payload, and five loopback `/health` requests (all HTTP 200, total 0.0063 seconds, CPU 0.007 seconds). This diagnostic began before the latest deployment finished at 03:39:19Z. Re-run after the next approved deployment; it does not prove Clone/Master database isolation. |

### Protected diagnostic implementation
- Added database.read_only_connection() using psycopg with connect_timeout=5, default_transaction_read_only=on, statement_timeout=3000ms, lock_timeout=1000ms, and SET TRANSACTION READ ONLY.
- internal_test_database checks greenco_operational_events, greenco_ai_registry, knowledge_documents, knowledge_chunks, knowledge_access_audit, and knowledge_catalog_nodes with SELECT only.
- internal_test_network permits one connect only to the exact DATABASE_URL hostname/port after DNS resolves to a private non-loopback IP; no payload is sent.
- internal_test_capacity performs at most five sequential GET /health calls to 127.0.0.1 with 1.5-second request timeout and 8-second total budget.
- No database external IP allowlist was changed; diagnostics run from inside the clone service over the private database route.
- Set the clone-only GREENCO_CLONE_INTERNAL_TEST_OWNER_APPROVED flag, deploy the latest branch, and inspect GREENCO_CLONE_PROTECTED_DIAGNOSTICS. Require all three probes passed before marking complete.

## 2026-12-08 — Current reconciliation checkpoint

### Runtime and deployment facts
- Render service `srv-dc9j8jou01pc73a9sa10` is the Free web service at `https://greenco-concierge-evolution-test.onrender.com`, configured to branch `fix/librarian-retrieval-observability-and-gap-gating`; auto-deploy is off. No paid Render resource was created.
- Latest live deploy is `dep-dcbnngc9v7es73bv2m60`, commit `3191a9f61a5015090359d7814e07685e148710ef`. Active branch head is `4009065f004503c7d48378057c1e27c969363c2d`, nine commits ahead. A manual deployment is required after exact-head CI and release gates pass.
- Latest active-base checks remain queued/pending: regression `47980923967` and `47980917758`; CodeQL `47980924007`; component-autoconnect `47980924035` and `47980917771`; disposable PostgreSQL acceptance `47980924006`. Do not mark these passed until final conclusions are reported.

### Active pull requests
- PR #149 — CI branch coverage expansion; ready for validation, regression/CodeQL queued.
- PR #150 — English Language Volume 1 staged in `knowledge/developer/`; ready for validation; static acceptance tests added; not live-indexed.
- PR #151 — 31-module source classification repair, zero-unclassified regression test, monthly maintenance workflow/docs, and updated completion ledger; ready for validation; exact-head CI pending.
- PR #154 — harden the existing MCP bridge; ready for validation; exact-head CI and live MCP client handshake pending.
- PR #145 remains open for Librarian/research queue safety; previous test failures were patched on its branch, but exact-head CI and worker activation remain outstanding.

### Closed as superseded, not merged
- PR #115: older Language AI/Matrix snapshot; English volume ported separately to PR #150.
- PR #143: older tester/recovery app snapshot; source classification and monthly maintenance ported to PR #151; active tester implementation is newer.
- PR #146: older operating-log snapshot; active branch already contains the same log module and live 13/13 chain audit.
- PR #147 and PR #148: duplicate/older command gateway proposals; the existing deployed MCP bridge is the intended ChatGPT-facing interface.

### New issue register
- Issue #152: investigate seven pending self-report items; preserve all records until queue owner and DB target are known.
- Issue #153: connect ChatGPT to the existing Clone MCP bridge; the server and token variable names are present, but no MCP client calls are recorded. ChatGPT Free cannot add custom MCP servers; Pro is read/fetch only; full tool access requires Business or Enterprise/Edu. No plan change or purchase was made.
- Issue #155: deploy the research worker and process 21 queued tasks only after DB isolation, source admission, and any resource cost are explicitly approved.
- Issue #156: prove Clone/Master database identity/isolation and export/restore the Free PostgreSQL data before its 2027-01-01 expiry; Render provides no Free Postgres backups and deletes data after the 14-day grace period. No secret values were read.
- Issue #158: selectively reconcile PR #142's unique internal-test ledger, scheduler, simulator, and listener-first bootstrap modules without replacing the newer active Clone implementation.

### Language-volume status
- English Language Volume 1 is staged in PR #150. The active Matrix catalog recursively scans `knowledge/` and supports Markdown/YAML sources, so it will be discoverable after merge and approved deployment. It is not yet in the live Matrix.
- Webster 1913 is a candidate external dictionary only; it was not downloaded or ingested. External ingestion remains disabled.

### Backout and evidence rule
- All new code remains in isolated feature branches/PRs. No new Render deployment, secret rotation, database DDL/DML, external ingestion, paid service, or production billing action was performed in this reconciliation.
- Back out an accepted change by reverting its exact PR merge commit or the listed branch commit; never delete operational-log or knowledge records to simulate rollback. Preserve the prior live commit `3191a9f` as the last known-good deployment until the new exact-head suite passes.
- Direct ChatGPT-to-Clone work is not complete until a supported MCP client performs `initialize`, `tools/list`, `tools/call`, and one `concierge_message` round-trip with verified Clone identity and no Master routing.
