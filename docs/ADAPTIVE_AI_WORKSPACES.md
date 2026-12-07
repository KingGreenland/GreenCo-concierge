# Adaptive AI Workspaces and Master Concierge Capacity Control

## Purpose
Every registered AI receives a stable logical workspace for its own assignments, notes, progress, evidence references, and work history. The Master Concierge owns coordination and may create bounded temporary burst workspaces when the Evolver's fresh monitoring proves there is queued demand and sufficient site/database headroom.

## Storage model
This is a shared PostgreSQL database with row-scoped workspaces, not one physical SQL table or database per AI. The normalized tables are:
- `greenco_ai_workspaces`: one permanent workspace per registered AI plus temporary burst workspaces.
- `greenco_ai_work_items`: structured assignments and task state.
- `greenco_ai_work_notes`: append-only notes, handoffs, progress and result evidence.
- `greenco_ai_workspace_events`: lifecycle audit.
- `greenco_ai_capacity_state` and `greenco_ai_capacity_events`: Master Concierge capacity decisions.

The existing coordinator work-order queue remains the authoritative assignment/lease queue. Workspace notes supplement it; they do not replace work-order ownership or approval gates.

## Master Concierge authority
Only `greenco-master-concierge` may request capacity reconciliation. Requests are accepted only on the isolated development service, with the founder runtime guard allowing execution. The manager can create logical workspace/slot records and adjust bounded in-process concurrency. It cannot create a cloud service, spend money, change permissions, run arbitrary code, or register new AI identities.

## Telemetry and scaling policy
Scaling requires a fresh Evolver sample (maximum age 180 seconds) containing HTTP p95 request latency, database latency, queue depth, processing count, dead-letter count and health state. Missing/stale telemetry always means hold.

Scale-up: queued work >=20, average queue wait >=60 seconds, HTTP p95 <=400 ms, DB latency <=150 ms, healthy monitor state, and zero dead letters. Increase concurrency by one, up to four, and create one bounded burst workspace for the most-loaded registered AI.

Protective scale-down: if the service is degraded, has dead letters, HTTP p95 >=1500 ms, or DB latency >=500 ms, reduce concurrency by one to a floor of one and do not create burst workspaces.

Idle scale-down: only after at least 15 minutes of low load, zero processing work, HTTP p95 <=250 ms, and DB latency <=100 ms. Burst workspaces are archived, not dropped.

## Cleanup and retention
Permanent per-AI workspaces, notes, work-order history and audit events are never deleted by autoscaling. Idle burst workspaces are archived. Expired completed transient work items may be archived. Physical deletion of history is intentionally not automatic; it requires a separately reviewed retention policy and backup/data-rights checks.

## Important limitations
The HTTP request metric is collected inside the Concierge request handler and summarized over the last 1,000 in-process requests. URLs, request bodies and user content are not recorded. A p50/p95 is reported only after at least five requests; after a process restart or low traffic, the metric may be unavailable and the manager fails closed. Evolver persists the rolling request count, p50/p95 and server-error rate alongside database and queue measurements. The manager's logical burst workspace is not an independent AI process or a new cloud server. Real process/service provisioning requires a separate owner-approved architecture and cost review.

## Rollout
This change is development source only. Before schema creation, the isolated service must have `GREENCO_DATABASE_ENVIRONMENT=isolated-test` and `GREENCO_AI_WORKSPACES_EXPECTED_DATABASE` set to the exact database name of a separately provisioned disposable database. The manager executes a read-only `current_database()` check and refuses DDL unless the returned name matches exactly. Do not set these values until the separate database is provisioned and verified. Never point this feature at the existing GreenCo database.


## Librarian filing route for workspace notes
Every append-only workspace note also receives a row in `greenco_ai_knowledge_outbox`. The note remains in its owning AI workspace as the source of truth. An idempotent per-note work order invokes the Librarian's `file_agent_notes` operation. Each trigger drains the bounded pending-note batch, so no newly recorded note depends on another note arriving in the same time window. The Librarian backfills historical notes missing from the outbox, copies bounded records into the Knowledge Matrix's `knowledge_agent_note_staging` table, and marks the outbox only after receiving a Matrix storage receipt.

Matrix-staged notes default to `pending_review` and are not searchable until approved. Potential credential/secret patterns are quarantined; the sensitive body is not copied into the Matrix staging table, while the original remains in the restricted workspace for authorized review. Failed transfers remain retryable in the outbox. An indexing work order is not verified while any note transfer remains pending or failed.

This route is enabled only when the AI workspace manager's isolated-development database identity guard passes. The code change does not authorize connecting to or migrating the existing unverified Render database.
