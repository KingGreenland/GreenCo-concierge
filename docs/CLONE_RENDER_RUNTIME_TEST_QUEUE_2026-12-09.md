# Clone Render Runtime Test Queue — 2026-12-09

**Purpose:** identify completed/implemented Clone work that is waiting for operational verification on the existing Render Clone service. This is NOT the Connection Checker test plan.

## Target and safety boundary

- Render workspace: `tea-dc82m7mtlv9c73c8utug`
- Clone service: `srv-dc9j8jou01pc73a9sa10`
- Render service slug: `greenco-concierge-evolution-test`
- Render dashboard name: `feature/concierge-evolution-coordinator`
- Source branch configured on Render: `fix/librarian-retrieval-observability-and-gap-gating`
- Deployed revision at inspection: `3eabcf51a3fb4c38f86e16e41f1634a424376e60`
- Live deploy: `dep-dccamrom7kps73esem90`
- Auto-deploy: OFF. No deployment was triggered.
- Master service `srv-dc83l9tg1s2s738k9cfg` is excluded and must remain untouched.
- Separate video worker service: `srv-dcbnas6tlv9c738087kg`, branch `feature/video-evolution-isolated-development`, auto-deploy OFF.
- Render environment variable names were inspected only. Secret values were not read. No service settings, DB allowlist, database, queues, or data were changed.

## Evidence already present on Render

These are historical observations from the current deployed service logs, not fresh test executions in this preparation step:

1. **Clone interface smoke:** PASS at 2026-12-08. Widget/status/auth/command, Clone identity and Master isolation checks passed.
2. **Protected read-only diagnostics:** PASS at 2026-12-09 01:18Z. Five loopback health checks returned 200; PostgreSQL connection plus two read-only queries passed; six required audit/catalog tables were present; no DDL, DML, Matrix mutation or external network scan.
3. **Knowledge bootstrap/retrieval:** PASS at 2026-12-09 01:18Z. 12/12 current service-level drawpoint probes passed using PostgreSQL full-text retrieval with no local fallback; 21/21 subject retrieval probes passed. Current snapshot: 150 Matrix documents, 1,037 chunks, 199 sources, 130 approved sources, 69 pending sources, 21 research tasks queued, research worker not deployed, external ingestion disabled, zero Matrix test cases. Retrieval smoke success is not proof of source-rights completeness, all-volume quality, or read/write acceptance.
4. **Internal offline suite and synthetic recovery:** latest audit at 2026-12-09 01:16Z reported 5/5 offline checks and synthetic recovery drill passed, no project code execution, no network, no database access and no Matrix mutation. The recovery state was still `degraded`; 127 source modules were discovered and 31 remained unclassified. The tester roster was 12/12 ready on this run.
5. **Operating-log audit:** previously passed 13/13 chains and API authorization/isolation checks on 2026-12-09 00:55Z. The next startup audits at 01:13Z and 01:15Z failed with `ProgrammingError` and reported the audit unavailable. This is a current regression/blocker, not a pass.
6. **Video worker connection smoke:** PASS at 2026-12-09 01:15Z. Isolated synthetic render completed, technical quality passed, and `published=false`. This proves the smoke render path only, not full user-project queue execution or publishing.
7. **Coordinator:** Render logs say the Clone coordinator worker was not started because Clone-scoped assignment routing still needed verification. The service's inspected environment-variable names include the generic `GREENCO_COORDINATOR_WORKER_ENABLED` but not the Clone-specific `GREENCO_CLONE_COORDINATOR_WORKER_ENABLED`. Do not turn on the generic flag or dispatch work.

## Ordered Render test queue

### RQ-01 — Clone identity, health and interface
**State:** prior smoke passed; fresh confirmation pending.  
**Run:** read-only health/readiness and authenticated Clone interface status. Verify service ID, deployed SHA, clone identifier, expected page/widget/status, auth denial without token, and no Master fallback.  
**Pass:** service identity matches the Clone; expected routes respond; unauthenticated requests deny; Master IDs are excluded/denied.  
**No-go:** any unexpected service identity or Master reference.

### RQ-02 — Internal testing system (offline and synthetic)
**State:** implemented and deployed; prior 5/5 offline checks passed; coverage incomplete.  
**Run:** authenticated assessment and offline-suite endpoints:
- `GET /api/admin/internal-testing/assessment`
- `POST /api/clone-interface/internal-testing/run-offline`
- `POST /api/clone-interface/internal-testing/run-agent-tests`
Use the existing protected Clone token only through the authorized test client; never print or retrieve its value. POST bodies must be empty JSON objects.  
**Pass:** static/synthetic checks pass; no network, DB, Matrix writes, project-code execution or deployment; assessment lists all discovered source modules.  
**Known gap:** current inventory reported 127 modules and 31 unclassified. Resolve classifications and prove each module maps to a real test profile. Per-agent tester checks must be behavior-specific; a tester identity check alone is not agent capability acceptance.

### RQ-03 — Protected Clone diagnostics
**State:** implemented; prior read-only pass; fresh run pending.  
**Run:** `POST /api/clone-interface/internal-testing/run-protected-diagnostics` only if the existing owner-approval flag is already true and Clone identity is re-confirmed.  
**Pass:** DB read-only queries and required table checks pass; local loopback capacity check passes; no DDL/DML, Matrix writes, external scan, allowlist change or secret access.  
**No-go:** database identity or service identity is ambiguous. Do not use Render's external SQL console; the database external IP allowlist is intentionally empty.

### RQ-04 — Matrix and Librarian read/retrieval
**State:** implemented; 12/12 agent drawpoint and 21/21 subject smoke checks passed; deeper acceptance pending.  
**Run:** per-agent PostgreSQL-only retrieval, English-language volume retrieval, source/chunk provenance, relevance, duplicate-result handling, permission boundaries, and missing-volume behavior. Verify no local/Markdown fallback is silently counted as PostgreSQL success.  
**Pass:** every authorized Clone agent retrieves the correct assigned material with source references and permission boundaries; no Master route; read-only checks do not mutate the Matrix.  
**No-go:** no write, ingest, retirement, category approval, or external acquisition until DB identity/isolation, backup/restore, rights and Librarian approval gates are proven. English volume read access is testable; write access is not accepted by these read-only tests.

### RQ-05 — Operating logs and audit chain
**State:** REGRESSION / BLOCKED.  
**Run:** diagnose the current `ProgrammingError` from the 01:13Z and 01:15Z startup audit failures. After the source defect is repaired and deployed in a separately approved Clone-only update, rerun:
- expected Clone role stream inventory and exact roster parity;
- append-only/hash-chain verification;
- unauthorized request returns 401;
- Master, Master Control and legacy Coordination IDs return 403;
- Clone inventory and Librarian stream reads return 200;
- no Master stream appears in Clone results.
**Pass:** all expected Clone streams present, every chain verified, API checks pass, zero Master inclusion. Do not treat the older 13/13 pass as current after the later ProgrammingError.

### RQ-06 — Agent tester roster and per-role behavior
**State:** tester framework implemented; latest internal audit reported 12/12 ready, but profile parity and behavioral coverage remain open.  
**Run:** one independent tester per the 12 current Clone service-level profiles; test reading, writing-format construction, role-specific decisions, work-order boundaries, retrieval permissions, refusal/approval gates, error recovery and evidence reporting. Confirm the separate site-level tester exists and is not counted as a service-level agent.  
**Pass:** exact source/runtime/tester roster match; each profile runs role-specific assertions; failures remain visible and cannot self-approve.  
**No-go:** do not include Master Control or legacy Coordination as active Clone agents; do not claim model-weight training.

### RQ-07 — Coordinator and work-order lifecycle
**State:** code/queue foundation implemented; live worker intentionally disabled.  
**Run now:** read-only queue inventory, Clone scope validation, status/lease/dead-letter inspection, adapter allowlist and negative permission tests.  
**Blocked:** claim/dispatch/execute a real work order until the Clone-specific worker flag, exact Clone DB identity, queue isolation, worker heartbeat, idempotency and harmless test adapter are independently accepted. Do not set any environment variable or turn on the generic coordinator flag as part of this test queue.

### RQ-08 — Clone ↔ ChatGPT MCP bridge
**State:** basic bridge smoke has historical internal evidence; full authenticated MCP client round-trip remains unverified.  
**Run:** with the existing protected token in the approved client, verify initialize → tools/list → one read-only tool call → bounded result → audit event. Verify fixed Clone host, strict bearer auth, TLS, allowlisted tools, Master-ID denial and redaction.  
**Pass:** actual supported MCP client completes the round-trip against the Clone, not merely a local HTTP command smoke.  
**No-go:** do not disable authentication or expose token values. If no supported MCP client is available in the current test harness, mark blocked rather than simulating a pass.

### RQ-09 — Video worker integration
**State:** latest deployed smoke render passed at 01:15Z; deeper workflow verification pending.  
**Run:** preserve the existing synthetic preview-only test. Verify worker signature, returned work-order ID, artifact reference/hash, metadata and quality report; verify no publishing. Then test a synthetic staged project through the approved job adapter only if it does not require paid resources or user content.  
**Pass:** verified artifact and matching hash/metadata, quality passed, published=false.  
**No-go:** no external publishing, paid rendering, or arbitrary user asset processing without separate approval.

### RQ-10 — Language and speech
**State:** English reference volumes and language module exist; general speech pipeline is not implemented/verified.  
**Run now:** text-only English reading/comprehension/writing-format tests using the existing English foundation, vocabulary and slang/idiom volumes; verify citations and uncertainty handling.  
**Blocked:** microphone capture, STT, TTS, provider calls and cross-device speech tests until a real consent-based pipeline and no-cost/provider gates are implemented and approved.

### RQ-11 — Program creation, Coder, Evolver and sandbox
**State:** planning/static-review foundations exist; actual isolated generated-program execution is NOT accepted.  
**Run now:** requirements/schema validation, static code review, proposal/evidence validation, and negative tests proving no execution, source write, deployment or self-approval.  
**Blocked:** generated code execution, 100-case execution campaign, model-provider generation, or Evolver source modification until a verified hardened sandbox exists (deny-all egress, no secrets, quotas, cleanup, artifact hash and independent oracle). Current recorded execution campaign is 0/100.

### RQ-12 — Recovery, rollback and capacity
**State:** synthetic recovery drill passed; real backup/restore and rollback acceptance unverified.  
**Run now:** synthetic failure-state tests, stale lease/replay checks, and low-rate health/latency/memory observation only.  
**Blocked:** real DB restore, migration, destructive fault injection, high-load/soak test, or service restart until a separate disposable DB/restore and rollback procedure is proven. Render metrics currently returned empty data; do not infer capacity from an empty metrics response.

### RQ-13 — Research queue and external acquisition
**State:** 21 research tasks queued; worker not deployed; external ingestion disabled.  
**Run now:** read-only queue inspection and task schema/provenance validation.  
**Blocked:** worker activation, external web fetches, source registration, download, Matrix ingestion or task dispatch until the Connection Checker gate, Clone-only DB identity, source-rights and Librarian admission are accepted. This queue is not the Connection Checker test itself.

## Execution order for the next Render window

1. RQ-01 Clone identity/health.
2. RQ-02 offline/synthetic internal suite.
3. RQ-03 protected read-only diagnostics.
4. RQ-04 Matrix/Librarian/English retrieval.
5. RQ-05 operating-log regression diagnosis and repair.
6. RQ-06 per-agent behavior and tester roster.
7. RQ-07 coordinator read-only queue and routing.
8. RQ-08 MCP round-trip.
9. RQ-09 video artifact verification.
10. RQ-10 text-language tests.
11. RQ-11 safe static/proposal checks only.
12. RQ-12 synthetic recovery and low-rate observation.
13. RQ-13 read-only research queue.

For each test record exact deployed SHA, run timestamp, profile, status (passed/failed/blocked/not_run/inconclusive), evidence, failures, remediation, retest result and rollback reference. Do not close an item because the source exists or a prior deployment passed.

## Window status

**PREPARED — NOT EXECUTED by this document.** The existing Render service remains as found. Auto-deploy stays off; no deployment, service-setting change, env-var change, database write/migration, queue dispatch, external ingestion, paid action, or Master action was performed while preparing this queue.
