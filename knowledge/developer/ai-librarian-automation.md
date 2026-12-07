# GreenCo AI Librarian Automation

## Current internal-development status — 2026-12-07

The active continuation branch is `feature/librarian-system-completion-2026-12-07`, tracked in draft PR #145 against the independent-agent testing foundation. This work is being verified through repository-level tests and the internal test architecture. Render is not the recovery authority and is not required for this work; no Render changes or deployments are part of this task.

The current branch hardens staged-file admission, exact-byte hash matching, source provenance, storage-rights enforcement, audited human approval/rejection, first-party local indexing, catalog file safety, and bounded research-queue retries. The application starts bootstrap, maintenance, and research workers only through explicit owner-controlled feature flags, independent of hosting-provider identity.

External source acquisition remains deliberately disabled. Candidate source registration is metadata-only; the legacy direct `urllib` fetch path is disabled. A maintained malware-scanner engine, pinned-IP/redirect-safe Connection Checker fetch adapter, quarantine storage, isolated parser sandbox, and external end-to-end acceptance are not yet connected. The admission code accepts an injected scanner and fails closed when none is supplied; it does not claim to provide antivirus signatures itself. External sources cannot be ingested or retrieved without matching scanner/rights/human-approval evidence.

The current branch has not yet passed its full regression and security workflow. Do not merge or describe the system as operational until the exact PR head passes the full suite and all remaining integration gates are evidenced.

## Historical checkpoint — 2026-12-06 (superseded)

Status: Librarian automation and the coordinator heartbeat/recovery monitor are merged into `feature/concierge-evolution-coordinator`. The monitor was deployed to the Render test service and the web process passed its internal `/health` check. The test service was then suspended because Render configuration showed public internet access (`0.0.0.0/0` and enabled public subdomain), contrary to the owner's no-public-deployment instruction. The corrected Librarian completion-handoff serialization is merged at `6fb47bc29ea3352e9c6eb04a723562f5c1ac0d18`; CI passed on that exact commit. The correction has not been deployed because the test service must first be made private.

## Latest full-system test checkpoint — 2026-12-06

### Source and CI
- Development branch head: `6fb47bc29ea3352e9c6eb04a723562f5c1ac0d18`.
- Corrected a real worker defect: Librarian enqueue results contain database timestamps, which were not JSON-serializable when embedded in a parent work-order result. The coordinator now normalizes the metadata before JSONB persistence.
- Added a PostgreSQL regression assertion that the parent work order completes and the Librarian follow-up is durably queued with a string timestamp.
- GitHub Actions on the exact development commit: 923 regression/security tests passed; Conversation AI tests passed; PostgreSQL acceptance workflow passed, including coordinator capability matching and 10 member acceptance scenarios.
- The disposable CI database also exercised the knowledge bootstrap: 7/7 AI draw-point smoke cases passed, 21/21 subject retrieval smoke cases passed, 2 synthetic documents and 4 chunks were indexed, and 21 research tasks were queued. These are CI fixtures, not proof that the live Render database contains the same knowledge corpus. External ingestion remained disabled.

### Render runtime and access boundary
- Render test service `greenco-concierge-evolution-test` deployed commit `e88ede9356794ef76cecf8b6a7857f4a8497a196` (pre-fix commit), started version 0.8.11, and received an internal `GET /health` response of 200. The health handler's readiness condition requires application-side PostgreSQL connectivity, AI registry presence, and a successful registry self-report.
- No `GreenCo coordinator runtime monitor started` log or durable worker heartbeat was observed. The control loop started, but worker runtime/heartbeat and interruption recovery are not verified. The worker-enable environment variable exists; its value is not exposed by the Render environment-name listing.
- Direct read-only SQL from the hosted management connection is blocked by the database's empty external IP allowlist. Preserve this restriction; do not open the database to all IPs. Application-side connectivity was observed through the successful health check.
- The Render test service was suspended after discovering its public IP allowlist was `0.0.0.0/0` and its public subdomain was enabled. It is no longer serving traffic. No production service was changed. The existing `greenco-concierge` and `greenco-ghost-space` resources also have public access configured and require a separate owner decision if they are to be taken offline.
- The corrected commit `6fb47bc29ea3352e9c6eb04a723562f5c1ac0d18` is merged to the development branch but is not deployed. No public deployment was made for the correction.

### Remaining verification gates
- Make the test environment private (private service or restrictive approved IP allowlist) before resuming it.
- Configure and verify owner Google OIDC settings; without the required OAuth client, redirect URI, owner allowlist and session secret, admin authentication fails closed. Do not bypass authentication for testing.
- After private deployment, verify an authenticated admin status read, coordinator heartbeat, controlled synthetic work-order completion, retry/dead-letter handling, stale-worker recovery, and Librarian indexing/retrieval against the actual Render database.
- Run a real Concierge chat round-trip and browser smoke suite against the private test deployment. CI conversation tests are not a live user chat verification.
- Keep external research, payment processing, customer intake, model spending, production deployment and money movement disabled until their independent gates pass.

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
- The coordinator worker enable flag is set on the isolated test service only; production remains untouched. Runtime heartbeat verification is still pending.
- The runtime-monitor branch records a process-specific heartbeat at least once per minute and renews active work-order leases every 30 seconds during long-running adapters. It persists completion/retry checkpoints and exposes an administrator-only status/event feed scoped to the current Render service so test and production worker records do not mix. A replacement process marks a stale worker paused and records its last checkpoint/work-order reference; unfinished leased work becomes retryable after lease expiry. These behaviors still require exact-head CI and test-service runtime verification.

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

The coordinator work-order completion path queues an asynchronous Librarian evidence draw for non-knowledge work orders; a JSON serialization defect in that handoff was fixed and its PostgreSQL acceptance test now passes. Direct chat turns and business-task completion paths outside the coordinator work-order queue are not yet proven to be wired. The coordinator worker has not been observed running or heartbeating. The test service is suspended pending private-access configuration. The authenticated runtime status endpoint and actual Render-database indexing have not been verified. The external research adapter is not implemented. Production source and service remain unchanged.
