# GreenCo Concierge — Development Log

This file is the durable project handoff record. Add a dated entry whenever code, configuration, testing, or deployment work is performed. Distinguish verified results from pending checks.

## Project access

- GitHub repository: https://github.com/KingGreenland/GreenCo-concierge
- Primary branch: `main`
- Render service: `greenco-concierge`
- Live service URL: https://greenco-concierge.onrender.com
- Render dashboard: https://dashboard.render.com/web/srv-dc83l9tg1s2s738k9cfg
- Render service ID: `srv-dc83l9tg1s2s738k9cfg`
- Render workspace ID: `tea-dc82m7mtlv9c73c8utug`
- Hosting: Render Free, Ohio
- Runtime: Python
- Build command: `pip install -r requirements.txt`
- Start command: `python app.py`
- Auto-deploy: enabled for commits to `main`

## Operating constraints

- Initial capital ceiling: $300. Do not incur charges, create paid resources, or make external financial commitments without explicit user approval.
- Do not represent a feature as working unless it has been implemented and tested.
- Human decision authority remains final for consequential decisions.
- The dashboard is public. Do not enter confidential information until authentication and appropriate security controls are implemented.
- Render Free's local filesystem must not be treated as durable persistent storage across restarts/redeploys.

## Current implementation inventory

### Implemented in source
- Python standard-library HTTP server in `app.py`.
- Dashboard routes: `/` and `/index.html`.
- Health route: `/health`.
- Status route: `/api/status`.
- Status response includes software version, process uptime, and capability flags.
- Dashboard requests `/api/status` and refreshes the process status every 30 seconds.
- Unknown routes return HTTP 404.

### Not implemented
- User accounts or authentication.
- Database or persistent task/notes storage.
- AI Concierge agent or model integration.
- Task creation, assignment, workflow routing, or progress management.
- Durable audit/activity history.
- Role-based permissions or administrative controls.
- Confidential-data protections.

## Work history

### 2026-12-02 — Initial Render deployment
- Confirmed GitHub repository `KingGreenland/GreenCo-concierge`, branch `main`, public visibility.
- Confirmed Render service `greenco-concierge` configuration: Python runtime, Free plan, Ohio region, GitHub auto-deploy enabled.
- Confirmed deployment `dep-dc83ladg1s2s738k9du0` reached status `live`.
- Render build/start logs reported successful clone, build, application startup, and “Your service is live”.
- Deployed source commit: `f405a55d3c7406c8b6aec7bd93724f801232d8d3`.
- Source inspection confirmed the initial dashboard and `/health` route.
- External HTTP verification from the available test environment was unsuccessful because that environment could not resolve/reach the host. This was not evidence that the service itself was down.
- Accuracy review found that the first dashboard overstated functionality: “SYSTEM ONLINE”, “Operational”, “Active workspaces”, and copy implying task routing/progress features were hardcoded and not backed by working systems.
- Security review: service allowed public access; no authentication or persistent storage was present. Do not use it for confidential information.

### 2026-12-02 — Foundation release 0.2.0
- Updated `app.py` and committed as `b05a7a987c01ac91f2c7d9f7f3bc2b8eb20c9999`.
- Added version constant `0.2.0`.
- Added `/api/status`, returning service name, version, process uptime, and explicit capability flags for dashboard, health, authentication, persistent storage, AI agent, and task management.
- Updated `/health` to include the version.
- Updated the dashboard to fetch live process status and refresh it every 30 seconds.
- Replaced misleading claims with clear descriptions of planning areas and unimplemented functionality.
- Added a visible warning not to enter confidential information.
- Confirmed GitHub source update by fetching `app.py`; fetched blob SHA: `135e195d577aad08bc070be56713428537d4762e`.
- Render service configuration still reports auto-deploy on commit to `main`.
- At the time of the follow-up deployment check, Render's deploy list still showed only the earlier deployment for commit `f405a55...`; deployment of `b05a7a9...` was therefore **pending/unverified**. Do not claim release 0.2.0 is live until a matching Render deployment reaches `live` and endpoints are tested.

### 2026-12-02 — Durable project log
- Added this `DEVELOPMENT_LOG.md` to preserve repository access details, architecture inventory, operating constraints, verified work, and outstanding checks.
- This log is committed to the same GitHub repository so it can be retrieved in future sessions.

## Next steps — ordered

1. Check Render deploy history for commit `b05a7a987c01ac91f2c7d9f7f3bc2b8eb20c9999`; wait for status `live`.
2. Verify live HTTP responses for `/`, `/health`, and `/api/status`. Record actual status codes and response content. If the test route is inaccessible, record the limitation rather than guessing.
3. Plan the first real Concierge workflow: task record, owner/assignee, priority, status, timestamps, and event history.
4. Before storing user data, select and configure durable storage and implement authentication/authorization. Verify costs and obtain explicit approval before any paid resource or spend.
5. Implement one workflow at a time; add automated tests; update this log after each code or deployment change.

## Session handoff rule

At the start of future GreenCo Concierge development sessions:
1. Read this file and the current `app.py`.
2. Check the latest GitHub commit and Render deployment status.
3. Resume from the first incomplete item above.
4. Update this log with code commit IDs, deployment IDs/status, tests run, results, and remaining blockers.


### 2026-12-02 — Engineering safeguards and regression protection
- Created recovery branch `recovery/baseline-before-safeguards-2026-12-02` from `main` before adding guardrails. This preserves a named baseline pointer; it does not replace Git commit history.
- Added `tests/test_app.py` with five HTTP regression tests covering `/health`, `/api/status` capability flags, homepage safety wording/status script, `/index.html`, and unknown-route 404 behavior.
- Added `.github/workflows/tests.yml` to run Python unittest discovery on pushes and pull requests targeting `main`.
- Added `ENGINEERING_GUARDRAILS.md` documenting checkpointing, change review, CI quality gates, deployment verification, security rules, human approvals, and safe rollback procedure.
- GitHub commit after workflow creation: `8561b799af846564c4f77573d6fbda06f3eafd44`.
- Queried GitHub Actions runs for that commit with push event; no workflow run was returned at the time of checking. CI execution is therefore **not yet verified**. Investigate Actions availability/workflow detection before treating CI as operational.
- The tests have been authored but have **not yet been executed in this environment**. Do not report them as passing.
- These changes are documentation/tests/workflow only; application runtime code was not modified by this safeguards pass. Render auto-deploy may still be triggered by commits to `main`; verify the deployment history separately.
- Guardrail policy now requires a known-good commit before risky changes, small reversible changes, automated regression tests, deployment verification, no force-pushes, explicit approval before spending, and no confidential data on the unauthenticated public service.


### 2026-12-02 — Program evolution: connected-site directory
- Added a Connected GreenCo Sites section to the Concierge dashboard.
- Added a direct link to the Render Concierge service and the known Hugging Face Open Discovery Initiative Space (KingGreenland/OpenDiscoveryInitiative).
- Added a Hugging Face account link for the existing GreenCo Global Space because its exact Space slug could not be verified from available records; this is a discovery link, not confirmation of a direct integration.
- Site links are navigation only. No cross-site API, shared authentication, shared database, or data synchronization has been implemented.
- No external site was modified. No credentials, secrets, or personal data were added.
- Current Render deploy history at start of this evolution cycle showed only the original deployment from commit f405a55d3c7406c8b6aec7bd93724f801232d8d3; deployment of the updated dashboard is pending automatic deployment and live verification.
- The automated GitHub Actions workflow had no recorded run for the safeguards commit; CI remains unverified. Regression tests remain authored but not yet executed.


### 2026-12-02 — Hugging Face direct Concierge route
- Added the internal shortcut `/huggingface` to the Concierge service. It issues an HTTP 302 redirect to the user-confirmed Hugging Face profile URL: https://huggingface.co/KingGreenland.
- Updated the GreenCo Global card to use the internal shortcut, so the workspace link is part of the Concierge navigation flow and can be reused consistently.
- Bumped application version to `0.2.1`.
- Added a regression test checking the redirect status, destination, and no-store header.
- Application source commit: `ac6b19015a7b6a8a33ca452f2ab5b2ceb72b0330`.
- Test commit: `ca43ecfb3c102a506b62ac1f3df6449369852658`.
- Tests have not yet been run in this environment. Render deployment and live redirect verification are pending; a GitHub commit alone does not mean the live site has changed.
- This is a navigation shortcut only. It does not authenticate to Hugging Face, synchronize data, or establish an API integration.


### 2026-12-02 — Deployment audit and release-label correction
- Rechecked Render service configuration: service `greenco-concierge` remains on the Free plan in Ohio, is not suspended, and auto-deploy is enabled for `main`.
- Confirmed current live deployment `dep-dc842c3rjlhs73djsah0` references commit `43379e9b31e5be0c857ef3cd6b6ee76968f53cdb` and has status `live`. Render event history records successful build and deploy completion.
- Confirmed startup logs for that deployment show `python app.py` running and Render reporting “Your service is live”. These are platform/startup checks, not proof that every HTTP route has been externally exercised.
- Inspected current source and found two stale dashboard labels still displaying release 0.2.0 even though the application version constant is 0.2.1.
- Corrected those dashboard labels in `app.py`; commit: `e00caecbd7e14feb8256b8b76e26d481117abdeb`. This commit is now on `main`; deployment and CI for this correction are pending verification.
- Current implementation remains a public, read-only dashboard with health/status endpoints and navigation links. Authentication, durable storage, task management, and AI agent execution are not implemented.
- Next safe engineering priority: verify CI and deployment for the label correction, then design authentication and durable storage before enabling any user-created task records. No paid services or spending were authorized or initiated.


### 2026-12-02 — Prototype database provisioning and integration blocker
- Created Render PostgreSQL instance `greenco-concierge-db` in Ohio using the Free plan, instance ID `dpg-dc8464h5efls73a8u210-a`.
- Render reports the free database expiration date as `2027-01-01T16:10:58Z`. This is temporary prototype capacity, not a permanent production data guarantee.
- The database was still in `creating` state at the last status check.
- The available Render database retrieval tool returns instance metadata but does not expose a connection URI or password. The available SQL query tool is explicitly read-only. Therefore the app cannot yet be securely wired to this database using the available authorized interfaces.
- No database credentials were guessed, exposed, or committed. No schema was initialized and no task data was written.
- The public Concierge remains read-only; authentication, durable task storage, and live agent orchestration remain unimplemented.
- Next integration requirement: obtain/attach the database's internal connection string through Render's supported service/database linking mechanism or a user-controlled secret entry, then add authenticated session handling, CSRF protection, input validation, task CRUD, audit events, and end-to-end tests before enabling writes.
- The temporary free database must be migrated or replaced before its expiry; do not treat it as durable production storage.


### 2026-12-06 — Nine-role staffing consolidation and reserve roster
- Added AI_STAFFING_AND_RESERVE_ROSTER.md defining nine retained target responsibilities and nine numbered Ready for Action reserve slots.
- Consolidated overlapping architecture functions: concierge/project direction; operations control/routing; research/information; requirements/planning; architecture/API discovery; programming/product creation; independent QA/security/compliance; integration/deployment; delivery/customer support.
- Cross-checked the repository's current release audit and Render service inventory. The release audit says the specialist-agent runtime is not implemented/verified; Render lists web/static application services, not nine independent AI workers.
- Therefore this pass records the target staffing structure but does not claim that any actual agent instance was deactivated or moved. No Render service was suspended, no running process was stopped, and no database records were changed.
- Nine reserve slots are created as unassigned placeholders. No agent IDs or code versions were available to assign safely.
- Next gate: implement/inspect a persistent agent registry and runtime inventory; identify real instance IDs, active tasks, dependencies, permissions, work tables and rollback versions; only then move confirmed redundant instances to reserve and verify the result.


### 2026-12-06 — Clarified parked spares and elastic reserve
- Updated AI_STAFFING_AND_RESERVE_ROSTER.md: reserve agents are parked, out-of-service spares, not additional active staff. Nine is a maximum label capacity, not a quota; Ready 8 and Ready 9 may remain empty.
- Defined parked behavior: no customer-task assignment, no normal queue consumption, no continuous model inference or external actions; preserve version, configuration metadata, specialization history, work-table references, tests and rollback references. Secrets remain in managed secret storage.
- Added proposed bounded scale-up behavior: use queue depth, oldest-task wait, concurrency saturation, errors and latency with sustained thresholds, cooldown/hysteresis, per-agent and system resource/budget caps, health checks, task leases, graceful drain and return to standby.
- Clarified that parked agents improve burst capacity/recovery but do not guarantee uptime and are not backups for persistent data or source/configuration.
- This is a documented target policy only. No verified agent runtime/registry is currently available to park, activate or load-test real agents; no live worker or service was changed.



### 2026-12-06 — Two-stage cross-specialization preparation module
- Added `cross_specialization.py` to implement the requested two-serving workflow as a deterministic, fail-closed preparation step: (1) validate a tested Librarian capability package and compatibility; (2) compare it with the target specialist's current evolved capability baseline and produce a candidate overlay.
- The plan preserves the primary specialty and existing capabilities, identifies only missing capability IDs, records source package version/digest and the evolved baseline version, and marks the result `validated_candidate_not_promoted`.
- Package schema rejects unrecognized fields and does not accept executable payloads. It cannot alter identity, permissions, secrets, approval rules or system policy. No package code is downloaded/executed and no model/provider call is made.
- Added `tests/test_cross_specialization.py` covering successful alignment, compatibility checks, tested-package requirement, policy/permission injection rejection, duplicate capability rejection and audit digest serialization.
- This is a source-level preparation module, not an active Librarian download pipeline or live AI cross-training service. The verified release audit still reports no specialist-agent runtime/registry. No live agent was changed, no Render service was modified, and no paid resource was used.
- Next gate: exact-head CI test and CodeQL results; then connect this preparation contract to persistent Librarian package storage and the real specialist registry, with a short task-specific validation suite before a candidate can be promoted.


### 2026-12-06 — Persistent cross-specialization staging bridge
- Added PostgreSQL tables for registered specialist profiles, Librarian capability packages with explicit pending/approved/rejected state, and immutable candidate history.
- Added `cross_specialization_store.py`: package registration defaults to pending; owner/reviewer approval is an explicit separate action; staging retrieves only approved package versions, requires an active registered specialist, verifies SHA-256 integrity, aligns package capabilities with the specialist's current evolved version, and persists a candidate record.
- Added store tests. The full regression workflow passed on exact source commit `73ab4ed2252b8b02593caa4ba3f2a66c33bb2169`. CodeQL was still running at the last status check.
- No specialist profile was fabricated or seeded because no real agent IDs/runtime inventory are verified. No candidate was promoted; no live model was trained; no Render deployment or paid resource was initiated.
- Remaining gate: complete CodeQL; connect a real Librarian ingestion/source and protected approval surface; register verified runtime IDs; then add model-specific short validation tasks and only promote candidates after passing those checks.


### 2026-12-07 — all-floor workforce foundation

- Added `ai_workforce.py` with the nine-role catalog, seven proposed logical floors, universal worker logic and role-specific specialization logic.
- Added `ai_workforce_store.py` with worker registration, automatic per-worker work-table creation, heartbeat registration, bounded task routing, task transitions, work-note storage and expired-lease recovery.
- Added PostgreSQL schema for floors, workers, individual work tables/notes, runtime heartbeats, task queue and routing audit events.
- Expanded the founder-only `/api/founder/ai-floors` inventory to report all registered workers, floor counts, fresh heartbeat verification, work-table counts, queued task states and cross-specialization/Librarian records.
- New tests cover catalog integrity, universal/specialized logic, stale and missing heartbeats, least-loaded routing, fail-closed behavior, input validation, schema presence and unauthenticated endpoint denial.
- Commits in this workstream: `b36bb219` (catalog), `53280047` (catalog tests), `f6417958` (schema), `b23e3ba9` (store), `57b1b2ec` and `b5760e33` (bounded concurrency and query correction), `8a180b3f` (inventory endpoint), `4e357eb5` (endpoint auth test), `64da3296` and `6c43b078` / `b2ead5b1` (store/schema tests), `a51f92e9` (roster documentation).
- No runtime worker processes or model provider are connected. No real worker IDs have been registered, no live tasks routed, and no DB migration executed against Render.
- Render remains suspended at the owner's request; no deployment, restart, database allowlist change, paid resource or external service activation was performed.
- Exact-head CI and CodeQL results are pending. The uptime workflow may fail because the service is intentionally suspended; that does not substitute for or invalidate the code test workflow.
- Rollback target remains the last known-good source checkpoint before this workforce workstream: `04a32abd862764e312619774f995350c1de1614f`. Revert commits in dependency order if the new workforce implementation fails validation.

- Follow-up within the workforce workstream: added `ai_information_matrix_entries`; every per-worker work note and task transition now writes to the central Matrix in the same transaction. Added bounded internal Matrix retrieval, project-scoped labeling, heartbeat/lease policy constants, floor status synchronization, and Matrix/routing counts in the founder inventory.
- Added tests for Matrix schema presence and bounded retrieval input validation. CI/CodeQL on the exact latest documentation commit are still being checked; the prior source checkpoint's regression suite passed, but it does not verify the later Matrix additions.
- Verification upgrade: `.github/workflows/tests.yml` now starts a disposable PostgreSQL 16 service and discovers both root and `tests/` package tests. Added end-to-end PostgreSQL integration tests and an authenticated founder inventory route test. This exposed and corrected stale package tests that had not been run by the previous workflow.
- Exact commit `88f3d698215d2c31b002b425726ff4c9cff6c741` passed 150 tests, including real PostgreSQL schema initialization/idempotency, persisted worker logic contracts, individual work tables, heartbeat-gated task routing, concurrency limits, standby exclusion, lease recovery, Matrix reporting, and the founder floor inventory endpoint.
- Exact-head CodeQL was still running when this note was appended. Render remains suspended and no production database migration or worker activation has occurred.
- Added a synthetic local HTTP load check: 60 `/health` requests at 12 concurrent clients all returned HTTP 200. This is a bounded CI smoke test against the in-process test server, not a live Render load test.
- Exact commit `99cc7a5dd1221b651ee72c3f508c558fbb790466` passed **151 tests** against the disposable PostgreSQL 16 CI service, including the bounded HTTP concurrency check, and CodeQL completed successfully. The PostgreSQL workforce integration and founder inventory endpoint tests also passed.
- Added `READY_FOR_ACTION.md` as the dedicated reserve-pool file. It contains nine empty slot labels; no production standby agents are claimed or fabricated.
- Workforce concurrency and lifecycle hardening: added auditable lifecycle events and a safe `transition_worker_lifecycle` operation. Parking/disabling is blocked until assigned/running work is drained; reactivation returns a worker to `registered`, clears the previous runtime instance ID, and still requires a new heartbeat before it can receive tasks.
- Corrected task-router concurrency by locking each candidate worker and rechecking heartbeat freshness plus active task count after acquiring the lock. A six-way concurrent PostgreSQL test confirms the worker cap remains three assignments.
- Bounded per-worker heartbeat history to the newest 100 records. Added test isolation by truncating only workforce tables in the ephemeral CI database between integration cases.
- The public uptime monitor now skips live Render checks unless `GREENCO_LIVE_MONITOR_ENABLED=true` or a manual dispatch explicitly opts in. This avoids treating the owner's intentional Render suspension as an app outage.
- Exact commit `a16d53abe33b4faee23e392349ca792efabbfa4b` passed 154 tests against disposable PostgreSQL 16; CodeQL run `47723433183` passed. The test run includes the 60-request/12-client local HTTP health smoke test. Render remains suspended and no production DB migration or agent launch occurred.
- Follow-up inventory and migration verification: the founder-only floor inventory now includes each worker's persisted `work_contract` and the lifecycle-event count. Added a PostgreSQL migration test that drops the additive `work_contract` column in the disposable CI database, reruns schema initialization, and verifies the column is restored. Exact commit `d8fee2b0bc9c147623598229bd2fc8d8a3a2bffe` passed 155 tests and CodeQL.
- Added blocked-task requeue: a blocked task remains attached to its worker until Master Control explicitly requeues it with a reason; the action clears assignment, records routing history and appends a Matrix note. Standby/disable now rejects workers with blocked, assigned or running tasks.
- Extended Matrix reporting so task assignment, every task transition and expired-lease recovery are recorded in the worker's individual work table and central Matrix; project references are preserved. Added routing actor identifier validation. Exact commit `8f380161dfda4d5ac451f5b5fadb51761b62a57f` passed **157 PostgreSQL 16-backed tests** and exact-head CodeQL run `47724552995` passed. Render production was not changed.