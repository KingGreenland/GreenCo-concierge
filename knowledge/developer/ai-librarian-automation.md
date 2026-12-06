# GreenCo AI Librarian Automation

Status: implementation proposed on `feature/knowledge-auto-index-orchestration-v1`; not merged or deployed.

## Intended workflow

1. A Master Concierge, specialist, administrator, or AI draw submits a structured Librarian request.
2. The request is validated, bounded, deduplicated, and stored as a durable knowledge-domain work order.
3. The Librarian registers one research task per requested subject.
4. The Librarian schedules an approved local-library indexing job.
5. Indexing recursively processes supported text artifacts under `knowledge/` (`.md`, `.txt`, `.rst`, `.yaml`, `.yml`, and `.json`), preserving source provenance, document hashes, chunks, and catalog classification.
6. AI draw points retrieve approved knowledge. If no relevant material is found, a gap request is queued automatically.
7. A task-completion knowledge check returns evidence references and reports whether relevant indexed material was found. It explicitly does not certify completion of the business task.

## Auto-execution boundaries

- The worker executes only registered Python adapters and validated operations; it does not evaluate payload text.
- The automatic local indexer processes GreenCo-owned repository knowledge artifacts. It does not fetch arbitrary URLs.
- External research requests are registered in the research queue. Actual external acquisition still requires a separately implemented and tested research adapter, source allowlisting, SSRF protections, license review, provenance capture, and source approval.
- Third-party content is not automatically copied into the database.
- Source ingestion continues to require approved review and a storage-permitting license.
- Work-order approvals are persisted in an immutable audit table with authenticated administrator identity, database timestamp, and optional note; approvals without an authenticated identity are rejected.
- Restricted, paid, personal, legal, financial, or otherwise consequential actions remain subject to the existing human approval policy.
- Queue execution requires the coordinator worker to be explicitly enabled in the target environment. This change does not turn it on.
- When enabled, the coordinator records a process-specific heartbeat at least once per minute, persists work-order completion/retry checkpoints, and exposes an administrator-only runtime status/event feed. A replacement process marks an older worker paused when its heartbeat is stale and records the last checkpoint/work-order reference for recovery; leased unfinished work is retried after lease expiry.

## Integration seams

- `librarian_orchestrator.submit_request`: structured subject/objective request intake.
- Authenticated admin API `POST /api/admin/knowledge/librarian/request`: accepts a bounded objective, subject list, optional jurisdiction and priority; queues the Librarian plan without directly executing it in the HTTP request.
- `librarian_orchestrator.draw_for_task`: retrieve and automatically queue missing-knowledge requests.
- `librarian_orchestrator.complete_task_knowledge_check`: evidence coverage check for task completion workflows. The coordinator worker schedules it for every non-knowledge work-order completion; the Librarian worker performs retrieval and queues a gap request when no indexed material is found.
- `greenco_ai_knowledge_draw_points.draw_and_auto_execute`: convenience entry point for automatic AI knowledge draws.
- `coordinator_work_orders.build_default_adapters`: routes knowledge work orders through the Librarian adapter.
- `GET /api/admin/coordination/work-orders`: includes queue metrics, current worker state, last heartbeat/checkpoint, and recent durable runtime events for the authenticated administrator.

## Acceptance criteria before activation

- Unit tests cover validation, deduplication, automatic gap queueing, and the distinction between knowledge coverage and business completion.
- CI passes on the exact proposed commit.
- Test-service database indexing confirms every supported knowledge artifact is represented by a source, document, chunks, and catalog link.
- Re-indexing is idempotent and updates changed documents without duplicating active versions.
- Queue worker health, heartbeat, retry/dead-letter behavior, and approval audit are verified.
- A separate external research adapter passes URL safety, license, source-quality, and provenance tests before any automatic external acquisition is enabled.
- Authenticated application intake and task-completion callers are wired and tested before claiming end-to-end automation.

## Current known gaps

The coordinator work-order completion path now queues an asynchronous Librarian evidence draw for non-knowledge work orders. Direct chat turns and business-task completion paths outside the coordinator work-order queue are not yet proven to be wired. The coordinator worker must be running for queued operations to execute. The external research adapter is not implemented. Production remains unchanged.
