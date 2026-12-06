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


### 2026-12-06 — Adaptive resource provisioning prototype
- Created branch `feature/governed-resource-provisioning` from `main`; no production branch or Render service was changed.
- Added `resource_provisioner.py`: a provider-neutral planning module that prefers compatible resource reuse, checks tenant and isolation boundaries, detects duplicate request IDs, and emits approval gates for costs, providers, production changes, external exposure, destructive actions, and unsupported resource types.
- Added `test_resource_provisioner.py` with eight unit tests and `ADAPTIVE_RESOURCE_PROVISIONING.md` describing the lifecycle, governance, and outstanding implementation gates.
- Ran a local logic check covering seven core behaviors; all seven checks passed. This was not a run of the complete committed test file or the repository-wide regression suite. CI validation remains pending.
- Opened draft pull request #114: https://github.com/KingGreenland/GreenCo-concierge/pull/114.
- The prototype is planning-only: it does not create cloud resources, call Render provisioning APIs, change permissions, expose services, spend money, or authorize execution. No paid resources were created.
- Next steps: run the committed test file and full regression suite in CI; review the draft; only then consider merge. Persistent inventory, Coordinator integration, authenticated approvals, telemetry, provider adapters, and staging provisioning remain unimplemented.

### 2026-12-06 — Adaptive Librarian, Coordinator and worker orchestration milestone
- Expanded the resource-provisioning PR with a PostgreSQL-backed registry for resources, workers, tasks, task events and component heartbeats.
- Added `librarian.py` as the registry facade and connected Concierge registry/history endpoints through it.
- Added `orchestration.py` with tenant-scoped task creation, capability matching, least-loaded capacity-aware dispatch, task-specific worker claims, completion/failure recording, expiring leases, bounded retry recovery, stale-worker monitoring and heartbeats.
- Added owner-authenticated API routes for resource/worker registration, task creation, dispatch, worker claim/finish, heartbeat, registry overview and task history. Added a coordinator supervisor loop, enabled only when `ORCHESTRATION_ENABLED=true`.
- The resource API permits only isolated, internal, zero-cost logical resources. No cloud resources, paid services, external providers, public exposure or production deployment were created or changed.
- Added pure policy/concurrency/recovery tests in `tests/test_orchestration.py`, API security/feature-flag tests in `tests/test_app.py`, and `tests/__init__.py` so unittest discovery includes the package.
- Updated `ADAPTIVE_RESOURCE_PROVISIONING.md` and README with scope, API contracts, boundaries and release gates.
- **Not yet verified:** GitHub Actions has not yet returned a passing result for the latest PR head. PostgreSQL integration, multi-project DB stress, crash/restart staging tests and code execution adapters remain outstanding.
- `ORCHESTRATION_ENABLED` remains off by default. No Render environment variables, production service, main branch, paid resource or deployment were changed. The existing free PostgreSQL expiry and migration requirement remain.
- Next: inspect exact PR diff, wait for CI on latest head, correct any failures, and request owner review. Do not merge or deploy under this milestone.


### 2026-12-06 — Verification and PostgreSQL integration expansion
- Added `tests/test_orchestration_db.py` and a dedicated GitHub Actions job using disposable PostgreSQL 16. The database tests exercise schema initialization, isolated worker workspace creation, resource capacity reservation, capability-based routing, project task event history, tenant isolation, concurrent dispatch capacity, bounded lease recovery and stale-worker heartbeat recovery.
- The PostgreSQL integration job passed on candidate commit `42b1c215`: 7 tests, all passing. The general unit/regression suite passed on candidate `341784e1`: 137 tests, all passing.
- The first regression runs exposed stale legacy homepage/status/route assertions and a test-discovery issue. Updated tests to reflect the current GreenCo homepage and status contract, restored the Hugging Face shortcut, and marked DB-only tests to skip outside the disposable-PostgreSQL job.
- Worker registrations now begin as `registered` with `executor_enabled=false`. The SQL dispatcher excludes them until a separately reviewed/tested execution adapter is enabled. This prevents logical worker records from being mistaken for running AI agents.
- The latest candidate at this log update is `f7684cc4`; its general tests and PostgreSQL integration tests are running. CodeQL is also running. Do not mark the final candidate fully TESTED until those exact-head checks finish.
- Draft PR #114 remains open and unmerged: https://github.com/KingGreenland/GreenCo-concierge/pull/114.
- No merge, Render environment change, public deployment, paid provisioning, or external service commitment was made. `ORCHESTRATION_ENABLED` remains off by default.
- Remaining operational work: real worker runtime and authenticated machine identity; model/tool/sandbox adapters; owner admin UI; backup/restore and migration plan before the existing free PostgreSQL database expiry; staging end-to-end and restart tests; owner release approval.


### 2026-12-06 — Final candidate verification
- Exact candidate commit `8e9ec244`: GitHub Actions regression suite passed — 144 discovered tests, 7 PostgreSQL-only tests skipped in the unit job as intended.
- Exact candidate commit `8e9ec244`: disposable PostgreSQL 16 integration job passed — 7 tests, all passing.
- Exact candidate commit `8e9ec244`: CodeQL analysis passed.
- The PostgreSQL tests exercised actual SQL schema and transactions, including worker workspace registration, capacity reservation, capability routing, task history, tenant isolation, concurrent dispatch and capacity limits, lease retries, and worker heartbeat recovery.
- The test results verify the development implementation, not live Render operation. No production deployment, merge, feature-flag activation, or worker execution adapter was enabled.
- PR #114 remains draft/open/unmerged. Owner review is still required before merge or any runtime activation.


### 2026-12-06 — Founder Safeguard established as a foundational release blocker
- Added `FOUNDER_SAFEGUARD.md` on `feature/governed-resource-provisioning` to record the founder's final internal governance authority, anti-self-promotion rules, separation of credentials, tamper-evident audit requirements, staged emergency containment, service retirement, and customer/collaborator data-rights protections.
- Linked the safeguard directly into `ADAPTIVE_RESOURCE_PROVISIONING.md` as a prerequisite for every future worker executor, scheduler, payment rail, autonomous deployment, and external-action integration.
- Explicitly documented that the existing founder command endpoint only records authenticated commands; it does not yet enforce runtime shutdown or revoke credentials. This avoids representing a queued command as an operational emergency stop.
- The safeguard is a documented architectural requirement and release blocker, not yet an operational control. Durable fail-closed enforcement, independent emergency access, adapter-level checks, staging tests, and a runbook remain future engineering work.
- No secret/backdoor, credential, environment setting, production database, Render configuration, deployment, or destructive deletion mechanism was created or changed. No merge, public deployment, spending, or runtime activation occurred.
