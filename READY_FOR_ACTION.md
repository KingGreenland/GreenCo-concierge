# GreenCo — Ready for Action Reserve Pool

**Purpose:** Keep a clear, auditable place for verified spare specialist identities that can be reassigned as the platform grows.

**Current state:** No production AI worker instances have been verified or registered. Therefore every slot below is an empty reserve position, not an AI agent. The nine retained specialist roles are role definitions, not live instances.


**Clone reconciliation note (2026-12-06):** The isolated clone has a source-level coordinator runtime and specialist modules, but this does not verify nine separate AI workers. The nine reserve slots remain empty until individual worker identities and fresh runtime heartbeats are verified. The public production service suspension and the separate clone test-service state are distinct; this document does not authorize resuming or deploying either service.

## Reserve slots

| Slot | State | Assigned worker ID | Role | Runtime ID | Work-table reference |
|---|---|---|---|---|---|
| Ready 1 | Open | — | — | — | — |
| Ready 2 | Open | — | — | — | — |
| Ready 3 | Open | — | — | — | — |
| Ready 4 | Open | — | — | — | — |
| Ready 5 | Open | — | — | — | — |
| Ready 6 | Open | — | — | — | — |
| Ready 7 | Open | — | — | — | — |
| Ready 8 | Unused | — | — | — | — |
| Ready 9 | Unused | — | — | — | — |

**Integration & Deployment component note (2026-12-06):** The clone now contains a dedicated source component (`greenco-integration-deployment-ai`) and maps the logical role to it. This is a component definition and coordinator adapter, not proof of an independently running AI process. Ready 1 remains Open until a real worker/runtime ID and fresh heartbeat are verified; no reserve slot has been assigned.

## Requirements before assigning a slot

A reserve entry may be filled only after the instance is independently verified. Record:
- stable worker/agent ID and runtime process/instance ID;
- assigned specialist role and logical floor;
- worker code/configuration version and universal/specialized logic contract version;
- individual work-table ID and Matrix reporting path;
- latest heartbeat and health-check evidence;
- permissions/tool scopes and any model/provider references (never secrets);
- test results, rollback version and prior specialization history.

Do not create a placeholder agent, invent a runtime ID, or mark a slot assigned merely because a role is planned.

## Standby rules

- A standby worker receives no customer tasks and is excluded from ordinary task routing.
- It performs no continuous model inference and must not consume paid model usage while parked.
- Preserve its identity, approved configuration, work-table history, Matrix references, test evidence and rollback path.
- Reactivation requires an authorized lifecycle change, a fresh heartbeat, current permission review and passing role-specific regression checks.
- Prefer increasing bounded concurrency on healthy active workers first. Then use a compatible verified standby. Create a new worker only if no suitable worker exists and the approved capacity/budget limits allow it.
- Drain and checkpoint active tasks before returning a worker to standby. Never delete its work history as a space-saving measure.

## Site `main` branch reference verification record

The CI results below describe the public-site `main` branch's workforce store and temporary test workers. They do not prove that the clone has migrated or deployed those separate work-table tables.

- Production workers verified: **0**
- Production standby workers verified: **0**
- Reserve slots assigned: **0 of 9**
- Reserve-slot database migration: **not yet run on Render**
- The public-site `main` branch CI verifies its worker registry/work-table/Matrix design using temporary test workers in an isolated PostgreSQL 16 database. Those test records are not production workers and are not copied into this reserve pool. The clone currently uses its own AI registry and work-order system; dedicated per-worker notes remain a separate integration item.
- Render remains intentionally suspended; no production activation or deployment is claimed.

This file is the reserve-pool source of truth until an authenticated inventory from the production database can populate it with verified worker identities.

## Latest source verification — December 7, 2026

- Workforce code checkpoint `8f380161dfda4d5ac451f5b5fadb51761b62a57f`: 157 PostgreSQL 16-backed tests passed; CodeQL passed.
- The tests include the nine-role/seven-floor catalog, per-worker universal and specialist logic, work-table and Matrix reporting, safe standby lifecycle, concurrent assignment cap, heartbeat retention, schema upgrade behavior, and founder inventory.
- These are CI test workers only. The production reserve remains **0 verified agents assigned across 9 slots** until a real runtime process and fresh heartbeat are observed.

### Live clone check — December 7, 2026
- Test service: `greenco-concierge-evolution-test` (`srv-dc9j8jou01pc73a9sa10`), free plan, one web-service instance, auto-deploy disabled. Latest confirmed live test deployment at this check: `dep-dcb1922vcj2c73blf8c0`, commit `6d9349c557d3eaef26cf8a2a8765fdd146a3b889`. Production remains separate and suspended.
- Runtime startup diagnostics now identify `database_url_missing`. The `DATABASE_URL` key is listed in Render, but the running process reads it as empty/unset. AI registry registration and heartbeat writes therefore fail before a live worker can be verified.
- Verified independent AI worker processes: **0**. Logical specialist roles: **9**. Reserve assignments: **0 of 9**. The single Render web-service instance and its imported modules are not counted as independent AI workers.
- No idle duplicate was selected, moved to reserve, or evolved. No worker was stopped or deleted. Selection remains blocked until an actual runtime worker ID, task/queue dependencies and a fresh heartbeat can be inspected.
- The test service's CPU, memory, request and instance metrics returned no samples; no stress test was run. The test service remains one instance on the free plan.
- The homepage HEAD request now returns HTTP 200 (previously 501); this was confirmed in Render runtime logs. This verifies that request path only, not the external public URL or all application routes.
- Do not fill a reserve slot, declare a worker active, or promote an agent until database registration and live heartbeat checks succeed.
## Commercial and connectivity checkpoint — December 7, 2026

- Development branch program creation carries the adjacent-build rule and commercial policy: no customer upfront creation fee; 5% participation on eligible settled revenue attributable to a GreenCo-created or materially adapted program; collection disabled.
- Program-income attribution is a preview ledger only. It requires a settled status, settlement evidence reference and accepted-agreement reference from a trusted caller. The adapter does not itself validate provider signatures or agreement authenticity and cannot charge, collect, split, transfer or pay funds.
- Idempotency is now conflict-safe: replaying a transaction with changed program, amount, eligible revenue base, currency or metadata is rejected rather than silently returning the previous event.
- Verified CI checkpoint 1699fcfb4d719da7fe908049f598646743b25a3f: 1,182 regression tests passed (37 skipped), Python compilation passed, Conversation AI tests passed, and disposable PostgreSQL acceptance passed. The next commit b050b1f1093976bd42fa39855a6d994cfa993b18 changes only the attribution evidence-boundary docstring. CodeQL and browser-smoke checks also passed on b050b1f1093976bd42fa39855a6d994cfa993b18; its full regression workflow is still running, while the executable code checkpoint already passed the full suite.
- Live Render database remains unconnected from the test process: the database is available, but the app's DATABASE_URL is not usable. Configure the test service's DATABASE_URL from the database's Internal connection string in the Render Dashboard. Both resources are in the same workspace and Ohio region; do not open the external IP allowlist just to make the hosted inspection tool work.
- Latest confirmed live test deployment remains dep-dcb1922vcj2c73blf8c0 at commit 6d9349c557d3eaef26cf8a2a8765fdd146a3b889. Newer source changes have not been deployed to the test service. Production remains separate and suspended.
- Verified independent AI worker processes: 0. Logical specialist roles: 9. Reserve assignments: 0 of 9. CI test workers are temporary and are not production/clone workers. No worker was activated, reassigned, stopped or deleted.
- Stress testing remains blocked by the absence of live metrics and verified database-backed worker heartbeats. No stress test or load increase was attempted.
- The existing free Render PostgreSQL instance reports an expiry date of 2027-01-01. No paid upgrade or replacement resource has been authorized; preserve the data and decide on a durable database plan before that date.
## Follow-up verification — December 7, 2026

- Latest verified code checkpoint: b1d4ba3a531848432a5a5546c8b0c4531dcf96b9.
- Full regression workflow: passed, 1,185 tests passed and 37 skipped; Python compilation passed.
- Conversation AI workflow: passed.
- Disposable PostgreSQL acceptance: passed.
- Disposable member acceptance: passed.
- Program-income adapter now accepts accepted_agreement_ref, matching the program-generation contract. Preview audit metadata records accepted_agreement_ref; existing membership agreement_ref fields are unchanged.
- AI component registry-report failures now retry as before, but repeated identical failure messages are throttled to one per AI/error per five minutes. Successful reporting clears that AI's throttle state.
- CodeQL and browser-smoke checks have not been rerun on the newest code checkpoint; earlier checks passed on b050b1f1093976bd42fa39855a6d994cfa993b18.
- No new test or production deploy occurred. Live Render DATABASE_URL remains unconfigured in the running process; exact internal connection value must be set on the test service by the owner through the Render Dashboard. No worker activation, reserve assignment, production resume, or payment collection occurred.
- Verification-only PR #137 was closed after its prior CodeQL/browser-smoke checks and current feature-branch push acceptance checks; it was not merged. Production/main was not changed.


## Network Mapper — December 7, 2026

- Added a read-only Network Mapper on draft PR #138 / branch `feature/greenco-network-mapper`.
- Upgraded endpoint discovery to include custom `*_DATABASE_URL` and `*_DB_URL` variables; PostgreSQL uses a read-only query probe and Redis uses a bounded TCP probe. Credentials and hostnames are redacted.
- Initial mapper commit passed all four CI gates. Upgraded commit `c29524053c0829a5de99ca5641fcf6e33999657a`: conversation AI passed; CodeQL, regression and PostgreSQL/KJV acceptance were still running at log time.
- Test service logs still show `database_url_missing` for registry/health self-report. The direct environment-key listing shows `DATABASE_URL` but no separate Matrix/secondary database key; linked environment groups are not visible in that listing, so alternate connectivity remains unverified.
- The existing test service is configured to the baseline branch and auto-deploy is disabled. The available Render tools cannot switch its Git branch. Mapper is not yet deployed or executed in Render.
- Production remains suspended and untouched. No live DB permissions, environment values, workers, paid resources or payment functions were changed.
- Next: arrange safe isolated test-branch execution, then verify Matrix tables/records, Librarian ingestion, registry heartbeat and work-order processing before declaring any network link operational.
