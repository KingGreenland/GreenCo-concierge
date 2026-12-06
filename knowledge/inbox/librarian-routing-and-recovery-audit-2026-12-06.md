# Librarian Routing and Recovery Audit — 2026-12-06

**Status:** Development recovery record. No Render database writes or deployments were performed.
**Branch:** `feature/librarian-routing-reconciliation-2026-12-06`
**Base revision:** `c142d93a4d137aa2573eca3b41c938cdc730b874`

## 1. Canonical request route

The intended agent path is:

`agent → greenco_knowledge_client.retrieve_for_agent/retrieve_for_domain → librarian_orchestrator.draw_for_task → greenco_ai_knowledge_draw_points.get_agent_knowledge → Knowledge Matrix search`

The retrieval helper queries PostgreSQL first and can fall back to checked-in Markdown when the database is unavailable or returns no results. The Librarian is the only supported orchestration boundary exposed to specialist agents through the shared client.

### Confirmed routing defect and code repair

Before this recovery branch, `draw_for_task()` queued a research gap only when `result_count == 0`. A non-empty `local_markdown_fallback` response therefore appeared successful, even though it did not prove the same material was stored and retrievable in PostgreSQL. That caused two problems:

- Local fallback could be mistaken for durable Matrix knowledge.
- The Librarian could skip the filing/reconciliation request because the fallback had returned a passage.

This branch changes the contract:

- A draw is considered Matrix-backed only when retrieval mode is `postgres_full_text` and at least one result is returned.
- Any fallback-only or empty result queues the idempotent Librarian gap request.
- The result is labeled `fallback_unverified_gap_queued` when fallback text exists but Matrix verification is absent.
- Task knowledge acceptance passes only on Matrix-backed retrieval; local fallback is a continuity aid, not proof of filing.

## 2. Agent workspace note routing

The adaptive workspace manager stores append-only per-AI notes in `greenco_ai_work_notes`. Before this recovery, those notes had no durable, explicit Librarian outbox route into the Knowledge Matrix.

This branch adds:
- A transactional `greenco_ai_knowledge_outbox` row whenever an AI workspace note is recorded.
- A per-note idempotent Librarian batch work order so multiple notes from one AI in the same minute do not create a work-order storm.
- A backfill query that discovers every historical workspace note missing from the outbox.
- A bounded Librarian operation that reads pending notes and stages them in `knowledge_agent_note_staging` in the Matrix.
- A Matrix receipt with a content hash and explicit status. Normal notes remain `pending_review` and non-searchable until approved.
- Potential credential/secret patterns are quarantined: only the hash and quarantine metadata are copied to Matrix; the original note remains in its restricted workspace.
- The indexing worker cannot report complete while any workspace-note outbox items remain pending or failed.

This is a durable two-stage filing path, not automatic publication into searchable knowledge. It only runs when the workspace manager's explicit isolated-development database guard is enabled and verified. Historical workspace notes still require a safe isolated database and an actual Librarian run before we can count them as transferred.

## 3. Ingestion accounting and verification repair

The prior indexer reported every processed document as `documents_added` and counted every expected chunk as `chunks_added`, including reused records. This made repeat indexing reports look like new storage activity.

This branch changes the ingestion contract:

- Distinguishes documents created from documents reused.
- Distinguishes chunks newly added from chunks reused.
- Verifies stored document SHA-256, character count, and exact chunk count before issuing a successful receipt.
- Reports a run as incomplete/partial if any document is not verified or any error is recorded.
- Uses a source URL and version label tied to the configured repository revision instead of always claiming the source is on `main`.
- The worker adapter now reports indexing as verified only when the indexer's explicit `complete` flag is true; a run with missing read-back receipts cannot pass merely because its error list is empty.
- Research intake responses explicitly say `knowledge_stored=false` and `storage_state=pending_indexing` until the follow-on index job proves storage.
- The catalog maintenance report now checks exact duplicate documents across different sources and exact duplicate chunks across active documents. These are reported as candidates and are never automatically deleted.

## 4. Catalog scanner repair

The file catalog previously had two scan-boundary hazards:

- For a file larger than 25 MB, the code marked it unsupported but then referenced `raw`, which was never assigned. That could terminate the scan.
- If more than `MAX_SCAN_FILES` existed, the scan silently truncated the list and then marked registered files beyond the cap as missing, even though they had not been examined.

This branch now records file size from the filesystem metadata and skips missing-file marking whenever the scan was truncated. No file is deleted or moved.

## 5. Temporary Library material recovered into the Matrix inbox

The following accessible Library items were copied as source-attributed Markdown into `knowledge/inbox/`, which is included by the recursive Knowledge Matrix indexer:

| Canonical inbox file | Recovered source |
|---|---|
| `greenco-global-investor-proposal-2026-11-30.md` | Library PDF `GreenCo_Global_Investor_Proposal.pdf`, file ID `file_00000000bee48212905a5f6cb506f6e7`, version 1 |
| `greenco-global-investor-financial-plan-2026-11-30.md` | Library PDF `GreenCo_Global_Investor_Financial_Plan.pdf`, file ID `file_000000000f1c8212ae1f39efb0f01537`, version 1 |
| `greenco-global-investor-proposal-docx-variant-2026-11-30.md` | Library DOCX proposal, file ID `file_00000000f0b08212871bcd83fbe3d350`, version 1 |
| `greenco-global-investor-financial-plan-docx-variant-2026-11-30.md` | Library DOCX financial plan, file ID `file_00000000fac08212ac755612704f5b4a`, version 1 |
| `open-discovery-ai-monitoring-handoff-2026-10-16.md` | Library Markdown `Open_Discovery_Initiative_AI_Monitoring_Handoff.md`, file ID `file_000000009d0481f5a0ebd4b71c17da1c`, version 1 |
| `open-discovery-recovery-and-outreach-2026-10-16.md` | Library Markdown `Open_Discovery_Initiative_Recovery_and_Outreach.md`, file ID `file_00000000d76481f8a1766a94d453d8df`, version 1 |
| `open-discovery-homepage-draft-markup.md` | Library `Pasted markdown.md`, file ID `file_00000000eb5481f59b11db2d8fc3df57`, version 1 |
| `open-discovery-monitoring-log-template.md` | Library JSONL monitoring template, file ID `file_00000000d84481f493f3c556b7fc5ae9`, version 1 |
| `dra-final-hybrid-design-recommendation-2026-11-29.md` | Library engineering recommendation, file ID `file_000000002e8c8212b47118cc68f300eb`, version 1 |
| `unified-frequency-energy-hypothesis-2026-10-12.md` | Library research manuscript, file ID `file_00000000e538820eb2a331b4fc32f46f`, version 1 |
| `unified-frequency-energy-hypothesis-pdf-archive-2026-10-12-a.md` | Library PDF archive A, file ID `file_0000000039ac81f5b050a97a193a18af`, version 1 |
| `unified-frequency-energy-hypothesis-pdf-archive-2026-10-12-b.md` | Library PDF archive B, file ID `file_000000001fbc820cb631476d64c32b35`, version 1 |
| `unified-frequency-energy-publication-launch-kit-2026-10-12.md` | Library publication launch kit, file ID `file_000000006a9481f49c8d1ae499f0e094`, version 1 |
| `pennsylvania-property-tax-constitutional-research-2026-10-31.md` | Library legal-research packet, file ID `file_000000007da4820d9f9dada764324919`, version 1 |

The Concierge preview HTML was also recovered into `design-archive/greenco-concierge-preview-2026-12-02.html`. It is preserved as a source/design artifact, not treated as an indexable knowledge document. The Open Discovery recovery/outreach document exists twice in the Library; both extracted texts matched exactly, so one canonical copy was staged. The Library also contains DOCX variants of the investor proposal and financial plan. Their whitespace-normalized extracted text differs from the corresponding PDF versions; both formats are now staged separately with original source IDs. Neither version overwrites or silently deduplicates the other.

Other temporary-looking assets (such as the Concierge preview HTML, access-app ZIP, concierge source ZIP, browser E2E report ZIP, DRA design-package ZIPs, and preview/DRA image variants) are application, QA, or visual source artifacts. They remain preserved in the Library; the browser QA results are summarized in this audit, while code/images are not converted into false factual text records. Passwords, access tokens, secrets, and raw private session data must never be ingested as knowledge.

**Important:** all source-attributed Markdown records listed in the transfer manifest are staged in the repository's `knowledge/` tree. They have not yet been ingested into the live PostgreSQL Matrix because the database target/isolation has not been independently verified and direct read-only SQL access is blocked by the empty external IP allowlist.

## 6. Librarian and coordinator failure evidence

The available recovery checklist and Render log samples show a changing backlog, not one stable snapshot:

- Recovery checklist baseline: approximately 27–30 queued work orders, 2 processing, 2 retry, 16 dead-letter, and 7 blocked-approval; Librarian queue reported as 378 queued.
- Render Evolver log at 2026-12-06 03:07 UTC: 11 queued, 14 retry-wait, 1 dead-letter, 2 blocked-approval, 1 processing; Librarian queue reported 198 queued. The health state was degraded, with database latency 170.75 ms and average queue wait about 330 seconds.
- Render system-monitor samples around 2026-12-06 05:51–05:53 UTC: approximately 27–29 queued, 2 retry, 16 dead-letter, 2 processing; queue wait about 320–326 seconds and p95 processing about 634 seconds. The monitor reported degraded health.

Additional Render log evidence from the development service:
- At 2026-12-06 02:40:07.787 UTC and 02:40:39.508 UTC, the administration-curriculum intake logged `LibrarianRequestError`. The deployed logger recorded only the exception class, not the message or the failing jurisdiction/chunk, so the exact validation cause cannot be reconstructed from these logs.
- At 02:43:49.491 UTC, the startup report showed the administration curriculum successfully queued as five work orders covering 54 subjects across US-PA, US, EU and GLOBAL. The cross-sector logic curriculum work order was created but already showed `retry_wait`. At 02:43:51.979 UTC, Master escalation separately logged `WorkOrderError`; similar escalation errors appeared again around 02:49 and 02:54 UTC.
- The Librarian research-task queue count reported by the Evolver rose from 125 at 02:44 UTC to 140 at 02:49–02:54, 159 at 03:03, and 198–216 during 03:08–03:20 UTC. A later 05:49 UTC cycle reported 198. These are queue counts, not proof that every item is stuck or duplicated; individual task states and ages still need a database export.
- Work-order status samples worsened during the same period: at 03:07 UTC there were 14 retry-wait, 1 dead-letter and 2 blocked-approval; at 03:13 UTC there were 13 retry-wait, 9 dead-letter and 4 blocked-approval; at 03:20 UTC there were 16 dead-letter and 4 blocked-approval. By 05:53 UTC the sample showed 27 queued, 2 processing, 2 retry and 16 dead-letter.
- Queue wait rose to approximately 329 seconds at 03:07, 435 seconds at 03:13 and 457 seconds at 03:20. Database latency was approximately 171 ms, 299 ms and 302 ms at those respective samples; health was marked degraded. At 05:53 UTC, average queue wait remained about 326 seconds and p95 processing was about 634 seconds.
- The development logs also listed missing owner-authentication variable names (`GOOGLE_CLIENT_ID`, `GOOGLE_CLIENT_SECRET`, `GOOGLE_REDIRECT_URI`, `OWNER_EMAILS`, `OWNER_SESSION_SECRET`) and no configured network probe targets. This is an access/operations readiness gap, not proof of the Librarian's root cause.

The recovery branch now records sanitized exception messages, records curriculum submissions per jurisdiction/chunk, continues after one chunk fails, and returns partial-success details instead of discarding successful submissions. It also adds per-note workspace outbox routing and bounded continuation. These are code changes only; the current Render development service is still on the older deployed branch, so they have not corrected the live queue yet.

These snapshots prove that retry/dead-letter/backlog conditions occurred, but they do not identify the exact error for each item. The available Render SQL query path cannot inspect the work-order and Librarian tables because the database's external IP allowlist is empty. The sole listed PostgreSQL instance also has not been proven separate from production. No queue record was cleared, retried, reassigned, or modified.

## 7. Known historical CI failure evidence

- Earlier portable-knowledge PR #115 run: 1,029 tests, 3 failures, 1 error, 25 skipped.
- Adaptive workspace PR #121 earlier run: 1,062 tests, 4 failures, 1 error, 25 skipped. The documented failure families included Librarian outage-context propagation, knowledge-gap receipt persistence, curriculum selection, draw-point count assumptions, and whitespace-sensitive SQL assertions.
- Follow-up commits repaired those known test issues, but the latest adaptive branch head did not have exact-head CI confirmation at the last recorded checkpoint.
- This recovery branch's changes still require exact-head CI and disposable PostgreSQL integration tests.

## 8. Remaining missing pieces — in priority order

1. **Safe database identity and read-only inspection:** independently verify the development database identity and separation before any write. Do not alter the IP allowlist or use the only unverified database for migration.
2. **Per-item failure export:** export all queued, retry, blocked-approval, and dead-letter work-order and research-task records with IDs, owners, idempotency keys, attempts, last error codes/messages, timestamps, jurisdiction, and parent/child links. Redact secrets and private content. The Render logs do not include enough per-item detail to reconstruct these records.
3. **Librarian queue routing:** trace all reported Librarian queue records (125–216 in the captured Evolver logs; earlier reports also recorded 378) to their parent work orders and identify whether they are waiting on unsupported external acquisition, missing capability registration, worker starvation, retries, or duplicate submissions.
4. **Persistent submission receipts:** every submitted document or agent note needs an immutable receipt with source, version, hash, byte/character count, chunk count, status, and verification timestamp.
5. **Durable ingestion queue:** interrupted or failed ingestion must remain retryable and visible; successful task completion must require a verified receipt.
6. **Repository-to-Matrix reconciliation:** compare every supported file under `knowledge/` with active document hashes and chunk counts; report missing, changed, duplicate, superseded, rejected, and unlicensed records separately.
7. **Cross-source duplicate detection:** exact hashes across sources, canonical URL/version identity, and near-duplicate similarity. Do not delete; retain canonical links and provenance.
8. **Agent note approval and retrieval:** the new outbox and Matrix staging path is implemented in source. It still needs isolated-DB deployment, backfill execution, storage-receipt read-back, review/approval workflow, and per-agent retrieval acceptance. The staged notes are intentionally not searchable until approved.
9. **External-source acquisition:** source metadata is deliberately link-only/pending and `content_stored=false`. Verify source terms and rights before any body download/storage. Add a separate acquisition, quarantine, malware scan, extraction, review, and ingestion pipeline.
10. **Per-subject retrieval acceptance:** run relevant beginner, operational, and boundary tests for every Matrix domain; a non-empty generic result is not a pass.
11. **Coordinator escalation route:** resolve the repeated Master escalation `WorkOrderError` records. The old logs omit the exception message; the recovery branch now preserves a sanitized detail, but the failure must be re-observed after an authorized development deployment.
12. **Queue recovery policy:** classify each dead letter and retry item; do not bulk retry or discard. Retry only after root cause and side effects are understood.
12. **Monitoring and alerting:** current daily automation is a periodic report, not continuous live monitoring. Add durable alerts for ingestion failure, queue aging, retry loops, dead-letter growth, scan truncation, and Matrix mismatch.

## 9. Current Render boundary

Read-only Render inspection confirms:
- Development service `srv-dc9j8jou01pc73a9sa10` remains configured to branch `feature/concierge-evolution-coordinator`, not this recovery branch.
- Its latest live deployment is commit `7e0d546629e4ebd4c16222517314859f4281edb3` (deploy `dep-dcaf8slg1s2s73atfsu0`, completed 2026-12-06 05:38 UTC).
- Auto-deploy is disabled. This recovery branch has not been deployed.
- The service's ingress allowlist currently includes `0.0.0.0/0`; no access-control change was made. Public-facing testing remains paused as instructed.
- Direct Render PostgreSQL query access remains blocked by the empty database IP allowlist. Only one PostgreSQL instance is listed, and development/production separation has not been independently established.

No Render configuration, deployment, database, queue record, or customer-facing surface was changed in this recovery pass.

## 10. Safety and completion gates

- No production promotion, public-facing test, paid service, purchase, payment activation, or database destructive action is authorized.
- No database write or live queue mutation was performed during this recovery.
- Mark an item complete only after a storage receipt and read-back verification match the submitted content hash and chunk count.
- Keep all failed/uncertain records visible for human review; do not hide them by counting them as completed.


## 11. Validation addendum — 2026-12-06

The following checks were completed after the original recovery checklist was written:

- Regression suite on code/test head `3c58b256c0d6d223db2d4dc505a1771e6954a301`: **1,122 passed, 27 skipped**; Python compilation passed.
- CodeQL passed on source-code head `c7e1ff5a5d9df257cf09462e3a1b53316da4c461`. The later `3c58b256` commit changed only the PostgreSQL acceptance test file.
- Disposable PostgreSQL Knowledge Matrix acceptance: **10 tests passed**. This includes a new full repository-tree ingestion test that indexes every supported file found under `knowledge/` and checks document count, read-back SHA-256, character count, chunk presence, internal/approved source status, and retrieval of the recovered Pennsylvania research record.
- Disposable PostgreSQL AI registry acceptance: **4 tests passed**, including a durable find-me heartbeat write/read/discovery test.
- Remaining disposable PostgreSQL acceptance groups passed: member projects (4), coordinator network (4), complaint evidence (8), member artifacts (4), coordinator governance (4), and coordinator work-order capabilities (4).
- Browser/member acceptance: **10 tests passed**.
- The repository-to-Matrix code path is therefore verified against disposable PostgreSQL. It is **not** a migration or read-back against the Render database.

### Qualification of bootstrap smoke results

The previously logged 13/13 agent draw-point and 21/21 subject smoke results came from `tests/test_knowledge_bootstrap.py`, which supplies a fake Matrix whose search returns a generic `test` record. Those figures verify mocked call-path wiring only. They do not prove role-specific knowledge, domain relevance, real subject coverage, live research-task creation, or queue draining. Per-subject relevance acceptance remains outstanding.

### Current runtime boundary

- Render development service remains on the older `feature/concierge-evolution-coordinator` branch; auto-deploy remains disabled.
- The sole listed Render PostgreSQL instance remains unreachable from the hosted Render connector because its external IP allowlist is empty. Its separation from protected production data is still unverified.
- Public Concierge service remains user-suspended.
- No live Render ingestion, queue drain, emergency command drill, incident-recorder filing, deployment, migration, allowlist change, merge, or public release was performed.


## 12. Exact-head CI, deployment identity and release reconciliation — 2026-12-06

### Exact repair revision

- Canonical repair candidate branch: `feature/librarian-routing-reconciliation-2026-12-06`.
- Exact current repair head at this audit: `2c2db357f325c7a6e8204d58468d6de4f4f3b1b5`.
- PR #125 remains open, draft and unmerged. Its base is `feature/adaptive-ai-workspaces-2026-12-06`.
- Exact-head push workflows passed: disposable member acceptance run `47711988845`; regression/compile run `47711988830`.
- Exact-head pull-request workflows passed: CodeQL run `47711994538`; regression/compile run `47711994541`.
- Regression: **1,122 passed, 27 skipped**. The skipped database-dependent tests were exercised in the separate disposable PostgreSQL workflow.
- Disposable PostgreSQL acceptance passed: Knowledge Matrix 10 (including full supported repository-tree ingestion/hash/chunk/retrieval); member projects 4; Coordinator network 4; complaint evidence 8; member artifacts 4; Coordinator governance 4; AI registry 4 (including durable find-me heartbeat); Coordinator work-order capabilities 4; browser/member acceptance 10.
- Total across those disposable PostgreSQL/member groups: **52 passing tests**. CodeQL and Python compilation also passed.

### Verified Render service identity (read-only inspection)

- `greenco-concierge` (`srv-dc83l9tg1s2s738k9cfg`) is suspended by the user, uses `main`, and has auto-deploy enabled in its saved configuration. It was not resumed.
- `greenco-concierge-evolution-test` (`srv-dc9j8jou01pc73a9sa10`) is **not suspended**. It still uses `feature/concierge-evolution-coordinator`, with auto-deploy disabled. Its latest live deploy is `dep-dcaqshgjo6nc73cbukd0`, commit `21bb96151b1f42e150c3585dd66386d911fa6044`.
- The repair branch's `render.yaml` points the development service to this repair branch and requires a separately identified development database. The live Render service has not adopted that configuration.
- The active test service returned no error-level logs in the queried window; CPU, memory, request-count and latency metrics returned empty series. These are **not** positive health evidence. No live chat round-trip or live Matrix operation was verified.
- The main/public service remains suspended; no service was restarted, resumed, suspended, reconfigured or deployed in this pass.

### Branch divergence — likely source of repeated/mismatched work

GitHub compare reports the repair branch is:
- **225 commits ahead, 0 behind** its current PR base `feature/adaptive-ai-workspaces-2026-12-06`.
- **349 commits ahead and 6 commits behind** the branch used by the active Render test service, `feature/concierge-evolution-coordinator`.
- **2,185 commits ahead and 18 behind** `main`.
- **1,248 commits ahead and 111 behind** `development`.

The repair candidate is therefore not a small, isolated patch against the code currently running on Render. It contains a broad accumulated development history and does not include six commits present on the active test-service branch. **Do not merge PR #125 as-is, retarget it blindly, or deploy it to the active service.** First reconcile the six active-branch commits and review the 83-file PR change set to establish one canonical release lineage. Preserve all existing branches and history while doing this comparison; no branch deletion or forced reset.

### Matrix access and isolation

- The only listed Render Postgres instance `dpg-dc8464h5efls73a8u210-a` reports status `available`, plan `free`, region `ohio`, and expiry `2027-01-01T16:10:58Z`. Its external IP allowlist is empty.
- Hosted Render SQL access failed explicitly because the hosted connector has no allowlistable static IP. This does **not** mean Postgres is down.
- The current repair branch's database guard rejects that existing shared database ID and requires a separate expected development database ID. The isolated development database has not been provisioned/configured, and its identity has not been verified.
- No allowlist modification, database connection-string exposure, database write, migration, queue read-modification, or data import was performed.

### Runtime implementation gaps confirmed by source inspection

- The app has authenticated admin Matrix status/search/index routes, but no verified live request has reached them on the repair revision.
- The generic `/api/concierge/command` route is a conversational intent handler; it is **not** the proposed direct emergency command channel to six specialists.
- `CRITICAL_INCIDENT_MODE` and the Coordinator incident-recorder lifecycle are present in the logic framework and documentation, but there is no runtime emergency dispatch/acknowledgement API or integrated append-only incident recorder. The incident-recorder document itself correctly labels this a design contract only.
- The runtime registry seeds 13 catalog identities, while the application self-report startup imports a smaller, explicit set of modules. Registry presence must not be interpreted as proof that every catalogued AI is independently running or listening.
- The prior 13/13 agent-draw and 21/21 subject-smoke results remain mocked wiring checks, not role-specific knowledge acceptance.

### Prioritized completion list

1. **Release lineage:** reconcile the six commits missing from the repair branch, review all 83 changed files for duplicate/overlapping work, and create a reviewed, minimal integration plan against the one intended runtime lineage. Do not merge/deploy the current broad PR as-is.
2. **Isolated development database:** provision/configure a separate development Postgres resource; set its exact expected resource ID and connection URL; prove the guard rejects the existing shared database and accepts only the isolated resource.
3. **Matrix access:** connect only the isolated development service to that database; run read-only identity/schema/count checks first; then reconcile sources, documents, chunks, workspace-note staging, receipts, duplicates and dead-letter references before any ingestion or cleanup.
4. **Runtime health:** deploy only after the branch/database identity gates pass; verify exact deployed commit, `/health`, authenticated admin Matrix status, Concierge chat round-trip, AI discovery, worker heartbeats, queue processing and read-back.
5. **Emergency runtime:** implement and test the direct authenticated role-scoped specialist command/acknowledgement path, per-specialist bounded work records, and Coordinator append-only/idempotent incident event recorder; run a failure-safe emergency drill.
6. **Knowledge relevance:** perform per-role/per-subject retrieval acceptance with provenance, source rights and meaningful relevance checks; do not use mocked search hits as coverage.
7. **Only after current workflow passes:** begin the next workflow—populate the isolated Matrix with approved information; map and evolve each AI's role-specific knowledge and specialization; integrate language/speech output with selectable voice, gender presentation and dialect where licensed/provider-supported; then create and test each AI's scoped tool nodes.

No Render deploy, service state change, merge, branch deletion, database write/migration, queue mutation, external allowlist change, purchase or paid resource was performed.


### Branch-count correction after audit commits — 2026-12-06

The two documentation-only audit commits advanced the repair branch after the first comparison. Re-running GitHub compare on the current branch head gives the authoritative current counts:

- Against active Render test-service branch `feature/concierge-evolution-coordinator`: **351 ahead / 6 behind**, 117 files in the compare.
- Against PR base `feature/adaptive-ai-workspaces-2026-12-06`: **227 ahead / 0 behind**, 83 files in the compare.
- Against `main`: **2,187 ahead / 18 behind**, 300 files in the compare.
- Against `development`: **1,250 ahead / 111 behind**, 273 files in the compare.

The PR's 83-file change set and the 117-file comparison against the active service branch are different comparison bases and must not be conflated. The broad branch also contains language-foundation resources and other platform work, reinforcing the need to inventory existing components before the later voice/tool-node workflow.
