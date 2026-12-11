# Clone Concierge — Failure and Regression Register

**Scope:** isolated Clone feature branch and Clone service only. Master remains excluded.
**Rule:** Record symptom, confirmed cause, affected revision, correction, regression test, and verification state. Never erase failed attempts.

| ID | Date | Area | Failure / symptom | Confirmed cause | Correction | Regression / verification | Status |
|---|---|---|---|---|---|---|---|
| FAIL-001 | 2026-12-09 | Clone startup / syntax | Candidate deployment failed to start; Python syntax error in startup audit report. | A literal escaped newline was committed between adjacent dictionary entries in app.py, producing invalid Python syntax. | Replaced the literal escape sequence with a real source newline; commit 3eabcf51a3fb4c38f86e16e41f1634a424376e60. | Clone-only Render deployment dep-dccam33rjlhs73ehei50 subsequently reached live state. | CORRECTED; retain as regression history |
| FAIL-002 | 2026-12-09 | Clone agent registry | Clone Control registration could be rejected at runtime. | Self-report used unsupported state available; registry accepts active. | Changed self-report state and added tests/test_clone_control_self_report.py. | Exact-head CI must remain the final verification source. | SOURCE CORRECTED; CI verification tracked |
| FAIL-003 | 2026-12-09 | Knowledge retrieval ownership | Agents could silently fall back to checked-in Markdown when the Clone database had no match or was unavailable. | get_agent_knowledge used filesystem retrieval as a secondary source, contrary to the Clone database being the source of truth. | Changed agent draw retrieval to require Clone PostgreSQL Matrix; no filesystem or external fallback. | tests/test_clone_database_only_knowledge_retrieval.py added. Exact-head CI and runtime verification pending. | SOURCE CORRECTED; verification pending |
| FAIL-004 | 2026-12-09 | Internal library provenance | Internal knowledge documents were recorded with GitHub blob URLs as canonical source references. | Indexing routine treated repository URLs as internal-library identities. | New local index records use greenco://clone/library/...; Git ref is metadata only, not a runtime dependency. | Matrix URI validation tests and fresh index/read-after-write run required. | SOURCE CORRECTED; verification pending |

## Required handling for every new failure

1. Capture exact service, commit, deployment, timestamp, and failing operation.
2. Read the full exception and nearby logs; do not infer cause from symptom alone.
3. Fix source and add a regression test before declaring corrected.
4. Run exact-head CI; inspect failing job logs, not only summary status.
5. Deploy only to isolated Clone service when tests pass.
6. Verify affected operation against Clone database and record evidence.
7. Preserve original failure row and append a new row for any recurrence.

## Architecture invariant

The Clone concierge PostgreSQL database is the durable source of truth for approved knowledge and agent retrieval. The repository is a controlled development/versioning surface, not the runtime memory service. External sources are research candidates only; approved content must be ingested, provenance-recorded, and retrievable from the Clone database before agents depend on it. If the database is unavailable, agents must report retrieval failure rather than silently switching to GitHub, filesystem, or another external source.

## 2026-12-09 architecture correction checkpoint

- Agent retrieval now queries only the Clone PostgreSQL Matrix. It fails closed if the database is unavailable; filesystem and external fallback are disabled for agent draws.
- Internal library indexing now records `greenco://clone/library/...` provenance URIs. Repository branch information is retained as metadata only; runtime retrieval does not need to fetch GitHub.
- Explicit external research candidate requests now check the Clone database for the exact canonical URL before fetching. If a stored record/document exists, the existing database record and content are returned and no external fetch occurs.
- Added regression coverage for database-only agent retrieval, database outage behavior, internal URI validation, and database-first external candidate lookup.
- Exact-head CI is still running/queued on the latest feature-branch commits. Do not deploy until the security/regression suite completes successfully and failures are reviewed.
- No production or Master changes were made. External source allowlists, database network access, and protected gates were not widened.

| FAIL-005 | 2026-12-09 | Clone Matrix database identity | Latest source hardening would otherwise attempt startup bootstrap/agent access without proving the database belongs to the isolated Clone. | Render service has a `DATABASE_URL` key but lacks the required `GREENCO_CLONE_DB_ISOLATED`, `GREENCO_CLONE_DATABASE_NAME`, and `GREENCO_CLONE_DATABASE_HOST` keys. Render metadata shows a primary Free Postgres resource with no external IP allowlist; Clone-only ownership is unconfirmed. | Source now fails closed before Matrix bootstrap, agent reads/writes, maintenance, or research-worker queue access when database identity is not owner-verified. No allowlist or credentials changed. | Exact-head CI plus owner confirmation of the Clone-only database and internal runtime smoke required. | SOURCE HARDENED; RUNTIME BLOCKED |


| FAIL-006 | 2026-12-09 | PR #166 disposable PostgreSQL acceptance | The draft coordinator/program-library candidate's PostgreSQL acceptance workflows failed. | Job logs show repeated statement timeouts while creating index greenco_network_connection_log_time_idx on greenco_network_connection_log(service_id, component, occurred_at DESC); the same DDL timed out in the knowledge acceptance and coordinator PostgreSQL jobs. This is observed on PR #166 head 4248907aa4e971a97635d0f91b692245dec069f7, not the canonical Clone head. | No source change made on the canonical branch. Keep PR #166 draft/unmerged; profile the disposable-PostgreSQL test fixture, lock contention and migration/index strategy on its own branch before reconsideration. | Job logs fetched for run 48214335360, jobs 147998191146 and 147998191630. | OPEN — candidate-branch failure; canonical branch not affected/verified by this finding |
| FAIL-007 | 2026-12-09 | PR #166 conversation-AI contract drift | The candidate's conversation suite does not agree with the database-only Matrix retrieval contract. | Job 147998191027 ran 154 tests and failed with 8 failures and 6 errors. Captured assertions expected local Markdown fallback, queue_gaps=True, and an unavailable state, while the implementation returned no fallback and matrix_access_not_verified; at least three visible failures explicitly contradict the current no-filesystem-fallback policy. | Do not restore filesystem fallback to satisfy stale tests. Reconcile the tests and API contract with the canonical database-only retrieval policy; add explicit tests for fail-closed behavior, gap reporting when allowed, and baseline response behavior when Matrix is unavailable. | Job log fetched for run 48214335361, job 147998191027. | OPEN — candidate-branch failure; no canonical source fix or rerun claimed |


| FAIL-008 | 2026-12-11 | Gate override simulation could not complete | Owner panel could submit an override but offered no path to submit the controller's simulator-only feedback; pending commands could not reach a completed simulated state. | API dispatched only window, override, and release actions; simulator feedback method existed in the module but was not reachable from the panel. | Added owner-authenticated record_simulated_feedback action, panel feedback controls clearly marked simulator-only, POST-only method enforcement, associated-program identity requirement for handback, and regression coverage. | Full Clone CI rerun pending on this branch head; no physical feedback or actuator operation. | SOURCE CORRECTED; CI PENDING |

| FAIL-009 | 2026-12-11 | Outside gate falsely appeared verified closed | Initial simulation record set observed_state=CLOSED and permitted final test-window opening without verified close feedback/interlocks. | Default intent was conflated with an observed physical state; no independent sensor feedback existed. | Initial observed state is now UNKNOWN while desired/default remains CLOSED; OPEN requests require verified interlocks; final window requires verified CLOSED state and interlocks; expired window cannot reopen before verified close feedback. | Regression tests added for unknown initial state, interlock hold, and expiry/reopen sequence. Full CI pending. | SOURCE CORRECTED; CI PENDING |
