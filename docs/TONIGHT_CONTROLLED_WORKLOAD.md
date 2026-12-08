# GreenCo Clone — Tonight's Controlled Workload
Date: 2026-12-08
Scope: existing isolated development clone only
Priority: restore verifiable core functionality before expanding features

## Operating rules
- No Master Concierge routing or fallback.
- No purchases, paid services, external commitments, production deployment, or destructive data changes.
- Every task gets a work-order ID, owner, acceptance criteria, operating-log entry, and evidence reference.
- If a prerequisite fails, stop that dependency chain, record the failure, and continue only with independent safe work.
- "Done" means tested on the current deployed commit; source presence alone is not completion.

## Priority queue

### P0 — Finish and verify the communication bridge
- Confirm the current deployed commit contains the corrected clone identity check and allowlisted document reader.
- Verify MCP initialize, tools/list, clone_status, site_inventory, read_site_document, and concierge_message using an authenticated MCP client.
- Verify the reply comes from service ID srv-dc9j8jou01pc73a9sa10 and master_concierge_connected=false.
- Connect a supported ChatGPT custom MCP client if the account/workspace exposes that capability. Do not disable authentication as a workaround.
- Evidence: protocol exchange transcript with secrets redacted, Render audit event IDs, and clone response correlation IDs.

Current status: bridge server source exists and Render deployment is in progress after recent code changes; no authenticated MCP client exchange has yet been demonstrated.

### P1 — Restore and prove clone-to-Matrix connectivity
- Confirm the clone runtime's DATABASE_URL resolves to the intended GreenCo PostgreSQL resource without exposing its value.
- From the clone process, prove database ping, Matrix schema status, read, write, retrieval, and audit-log write.
- Confirm the Matrix data belongs to the expected clone/dev environment and does not touch Master records.
- Only after all checks pass, enable GREENCO_CLONE_MATRIX_ENABLED.
- Re-run the agent retrieval smoke suite and capture backend per agent: PostgreSQL full text versus local Markdown fallback.
- Evidence: safe connection diagnostics, before/after row counts, test IDs, and audit events.

Current status: Render lists DATABASE_URL, but clone runtime database verification is false; clone Matrix retrieval is gated off. Previous bootstrap counts (42 docs/290 chunks, 21/21 subject checks, 14/14 agent checks) are historical and some checks used local Markdown fallback.

### P2 — Finish Librarian section lifecycle and ingestion
- Verify category proposal, create, approve, classification, and retrieval against the live Matrix.
- Test the newly added owner-approved non-destructive retire operation; confirm no source files or documents are physically deleted.
- Add missing category aliases/parent disambiguation only where audit evidence identifies a real gap.
- Run a bounded batch ingest, measure files/minute, chunks/minute, DB write latency, queue depth, errors, duplicate rate, and restart recovery.
- Verify per-ingest, per-classification, per-retrieval, and per-retirement audit events.
- Evidence: ingest run IDs, catalog report, throughput sample, and tests.

Current status: candidate source supports proposed/approved taxonomy, classification, local indexing, search, maintenance reports, and now owner-approved soft retirement. High-throughput behavior and live runtime operation are not yet load-tested.

### P3 — Wire agent knowledge bases to assigned duties
- Reconcile each registered agent's draw-point topics with its actual job domain.
- For each agent, prove authorized Matrix retrieval at task start and record source IDs/chunk IDs.
- Implement controlled update proposals for agents; Librarian remains the canonical writer after review/approval.
- Verify the knowledge-gap workflow creates one deduplicated request only when retrieval works and returns no evidence.
- Evidence: per-agent retrieval and proposal records, permission-denial tests, and task evidence.

Current status: draw-point definitions and retrieval code exist. The clone conversation blend currently disables Matrix retrieval. Agent-authored updates are not yet verified as a complete permissioned workflow.

### P4 — Clone systems administration and hierarchy
- Keep the clone's central coordinator in advisory mode until clone-scoped work-order routing is validated.
- Verify agent registry, hierarchy, capability matching, owner permissions, task leases, heartbeats, retries, dead-letter handling, and per-agent operating logs.
- Prove two clone-scoped workers can complete independent approved jobs before enabling general dispatch.
- Add service/database/queue/agent health checks to one clone operations report.
- Evidence: worker runtime rows, heartbeat timestamps, completed work-order IDs, and recovery tests.

Current status: the clone coordinator worker is intentionally not started. Clone-only task assignment and execution are not yet validated. Self-reporting exists but is not proof of independent worker execution.

### P5 — Language and speech
- Audit current browser and agent speech code.
- Implement or configure speech-to-text and text-to-speech only with consent, supported browser permissions, and a documented provider/runtime.
- Test microphone capture -> transcription -> Concierge response -> audio playback on each supported clone client.
- Add clear disabled/error states where device/provider support is absent.
- Evidence: device/browser matrix and real end-to-end test recordings or redacted test logs.

Current status: clone widget has no speech controls in the audited source. Product index describes voice-consent foundations but no verified production speech synthesis pipeline or secure live voice service.

### P6 — Complete the unified website workflow
- Reconcile all routes and modules against MASTER_PRODUCT_INDEX.md and MASTER_CAPABILITY_BUILD_BLUEPRINT.md.
- Run exact-head Python regression, browser smoke, disposable PostgreSQL/member acceptance, CodeQL, load/soak, queue recovery, and backup/restore tests.
- Repair failures and rerun the exact current commit.
- Keep unfinished providers, payments, sandboxes, voice, federation, and physical-system controls disabled until their own gates pass.
- Evidence: exact commit SHA, workflow run IDs, test results, and release checklist.

Current status: the controlling product index says the unified product is not yet accepted as finished. Historical green CI is not a pass for this new commit.

## First message to the Concierge once the bridge is connected
"Read the Master Capability Build Blueprint and this Tonight's Controlled Workload. First verify your clone identity, Master isolation, database identity/connectivity, Matrix status, Librarian status, and your own agent/worker hierarchy. Do not enable any disabled coordinator or external action. Return a prioritized work-order plan with dependencies, current evidence, blockers, and one operating-log reference per system. Then begin only P0 and P1 tasks that can be executed safely and report each result with test evidence."
