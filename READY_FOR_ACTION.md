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
