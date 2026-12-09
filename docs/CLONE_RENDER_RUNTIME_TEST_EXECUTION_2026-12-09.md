# Clone Render Runtime Test Execution — 2026-12-09

**Authorization:** Founder gave the green light to proceed with the prepared Clone Render test queue.  
**Target:** Clone service only; Master and production excluded.  
**Execution mode:** Read-only Render inspection and review of exact deployed-service logs.  
**No deploy/restart/configuration/database write/queue dispatch/external acquisition was performed.**

## Target verification

- Workspace: `tea-dc82m7mtlv9c73c8utug`
- Clone service: `srv-dc9j8jou01pc73a9sa10`, URL `https://greenco-concierge-evolution-test.onrender.com`
- Configured branch: `fix/librarian-retrieval-observability-and-gap-gating`
- Current live deploy observed: `dep-dccamrom7kps73esem90`
- Deployed code SHA: `3eabcf51a3fb4c38f86e16e41f1634a424376e60`
- Latest deploy state: `live`; latest build/deploy events succeeded at 2026-12-09 01:14–01:15 UTC.
- Auto-deploy remains OFF; no deployment triggered.
- Master service `srv-dc83l9tg1s2s738k9cfg` excluded.
- Separate video test service `srv-dcbnas6tlv9c738087kg` remains live, on `feature/video-evolution-isolated-development`, auto-deploy OFF.
- Only one Render PostgreSQL resource is listed: `dpg-dc8464h5efls73a8u210-a`, status available, empty external IP allowlist. The service has a `DATABASE_URL` key, but its value was not read. Clone-vs-Master database identity is not independently proven, so no direct SQL query was issued.

## Test results from deployed Render logs

These results were already executed by the deployed service during its startup checks; this session verified their logs and exact timestamps. They are **not fresh reruns**.

| Queue item | Observed result | Evidence and limitation |
|---|---|---|
| RQ-01 Clone identity/deploy health | PASS — service/deploy identity confirmed | Live Clone service, configured Clone branch, deployed SHA and successful latest deploy verified. Direct external route GET was not available through the connected test tools, so public route behavior remains untested. |
| RQ-02 Internal offline suite | PASS — 5/5 | Startup audit at 2026-12-09 01:16:12 UTC; 127 modules discovered and parsed; no project-code execution, DB access, network access or Matrix mutation. 31 source modules still unclassified. |
| RQ-03 Protected read-only diagnostics | PASS — 5/5 loopback health checks and 2 DB reads | Log at 2026-12-09 01:18:13 UTC; six required audit/catalog tables present; no DDL/DML, Matrix mutation or external scan. This is application-generated evidence, not an independently executed SQL session. |
| RQ-04 Matrix/Librarian retrieval | PASS — 12/12 agent probes and 21/21 subject probes | Log at 2026-12-09 01:18:12 UTC; PostgreSQL full-text retrieval, local fallback not attempted. Duplicate/relevance/provenance quality and all-volume read/write acceptance remain unverified. |
| RQ-05 Operating logs and audit chain | FAIL / OPEN | Latest startup audit at 2026-12-09 01:15:43 UTC reports `ProgrammingError` and status `unavailable`. This is a real current failure in deployed revision `3eabcf5`. |
| RQ-06 Agent tester roster/behavior | PARTIAL | Latest internal audit says 12/12 tester profiles initialized and ready, no tester initialization failures. This is roster readiness, not role-specific behavior acceptance. |
| RQ-07 Coordinator/work orders | BLOCKED / intentionally disabled | Startup logs say Clone coordinator worker was not started pending Clone-scoped routing verification. No queue dispatch performed. |
| RQ-08 MCP bridge | NOT VERIFIED | No actual supported MCP client round-trip evidence retrieved. |
| RQ-09 Video worker | PASS — synthetic render smoke | Worker log at 2026-12-09 01:14:17 UTC: POST /v1/render 200; HMAC request/response, FFmpeg render, quality gate passed; unpublished. Full staged-project queue workflow not tested. |
| RQ-10 English language/speech | NOT VERIFIED | Existing retrieval corpus includes writing/communication topics; no specific English comprehension/writing behavior test or speech test evidenced by these logs. |
| RQ-11 Program creation/Coder/Evolver/sandbox | BLOCKED / static-only | No safe isolated generated-code execution test evidence. Recorded campaign remains 0/100; no code executed. |
| RQ-12 Recovery/rollback/capacity | PARTIAL | Synthetic recovery drill passed in the 01:16 UTC offline audit, but recovery state reported `degraded`. Real backup/restore and rollback are unverified. Render metrics for CPU, memory, HTTP count and latency returned empty data series; no capacity conclusion is possible. |
| RQ-13 Research queue/external acquisition | BLOCKED | Snapshot at 01:18 UTC: 21 research tasks queued, worker `not_deployed`, external ingestion `not_enabled`; zero Matrix test cases. No external fetch or queue dispatch performed. |

## Operating-log failure — source comparison

- Deployed `greenco_operational_log.py` blob at deployed SHA: `4b231ed2a919e9b24cf19304e950655ab0e77ad3` (v1.0.0). Its database schema initialization and audit calls execute against the service's configured database.
- Current Clone development branch version: `fb3b2bdf7665efc8479918f5a2fa7635e87f9951` (v1.1.0). It adds a database-write gate tied to the existing database isolation approval and a local ephemeral fallback when that gate is false.
- This source difference is a candidate remediation path, not proof of a fix. The local ephemeral fallback is not durable across service restarts. The durable database path remains blocked pending Clone-vs-Master database identity and backup/restore proof. Do not deploy the newer module to Render merely to suppress the error.
- The Render log reports only exception class `ProgrammingError`, not SQLSTATE or message. Root cause remains undiagnosed; do not guess.

## Execution capability limitation

The connected Render tools expose service/deploy/event/log/metric/environment-key inspection and read-only database query, but no arbitrary authenticated HTTP POST, SSH shell, or service command runner. The public endpoint could not be reached through the available web fetch tool. The protected Clone test endpoints therefore could not be invoked directly in this session. This limitation is why the table distinguishes logged startup evidence from fresh endpoint reruns. No secret values were retrieved or exposed.

## Required next actions

1. Diagnose the exact SQLSTATE/message for the operational-log `ProgrammingError` through a safe Clone-only diagnostic path that does not expose credentials or query a database of unverified Master/Clone identity.
2. Prove the Clone database identity, isolation and recoverable backup before any durable operational-log schema change or write test.
3. Resolve the 31 unclassified source modules and upgrade tester roster readiness to per-role behavioral acceptance.
4. Add/enable a supported authenticated test runner (or use an owner-operated authenticated client) so the protected Render POST endpoints can be invoked and their logs correlated to a run ID. Do not read or print the protected token.
5. Keep coordinator, research worker, generated-code execution, speech providers, Matrix writes and external ingestion disabled until their prerequisites are accepted.
6. Repeat all blocked/partial checks after remediation, recording exact run IDs and timestamps.

**Window status:** The authorized read-only inspection phase is complete. No network gate was opened, and there was no live outbound session to close. The broader Render runtime test queue remains IN PROGRESS; only the individual evidence-backed smoke checks above are recorded as passes.
