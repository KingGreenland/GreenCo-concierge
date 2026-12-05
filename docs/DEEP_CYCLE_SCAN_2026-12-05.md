# GreenCo deep-cycle connection and communication scan — 2026-12-05

## Scope and release boundary

- Repository: `KingGreenland/GreenCo-concierge`
- Development branch: `feature/concierge-evolution-coordinator`
- Development Render service: `greenco-concierge-evolution-test`
- Development URL: https://greenco-concierge-evolution-test.onrender.com
- Verified deployed code commit: `b397fb4cdaf8f256fbd403f165cca977967e65ef`
- Production service remains on `main`; this scan did not deploy or modify production.

## Findings corrected

| Area | Finding | Correction and verification |
|---|---|---|
| AI registry database | Every activity report repeated registry DDL and replaced the event constraint | Schema setup is cached per database URL, guarded by a process lock and transaction-scoped PostgreSQL advisory lock. Failed setup remains retryable. Unit and disposable-PostgreSQL tests added. |
| AI self-report | `working_as` was saved in report history but not the current registry row | `report_self_status` now updates both the current registry column and status payload. Disposable-PostgreSQL round-trip test verifies it. |
| Registry migration | The dollar-quoted migration block was not accepted by the psycopg execution path | Replaced with a parameter-free constraint lookup and conditional ALTER statements. PostgreSQL tests verify legacy constraint upgrade and idempotence. |
| Service readiness | A live web process could be reported ready without verifying registry persistence | `/health` now requires database connectivity, a readable Master Concierge registry row, and a successful registry self-report write when a database is configured. Render's configured `/health` check passed for the deployed release. |
| Work-order dispatch | Domain-only claims could send unsupported jobs to narrow software/video adapters | Queue claims now require a non-empty declared capability set, a full adapter-capability match, and the adapter's minimum required capabilities. Unsupported jobs remain queued for Master review. PostgreSQL integration tests verify this behavior. |
| Adapter configuration | Software-training and video adapters could be advertised/claimed without their real configuration | Software adapter is registered only when training is enabled; video adapter only when an HTTPS endpoint and server-side secret are configured. Capability status reports actual configured adapters. |
| Federation worker | A transient database or peer error could terminate its polling loop | The loop now catches cycle failures, reinitializes, and retries. Unit test verifies recovery. The worker itself is not deployed or enabled in the current Render workspace. |
| Local chat status | Local conversation readiness was incorrectly tied to external model-provider configuration | Status now reports local conversation readiness separately from external model runtime. |
| Member chat | The UI read `data.reply`, while the backend returns `data.message`; it also asked for external-provider and cost approval although this route uses the local engine | UI now reads the actual message field, retains the public/non-sensitive acknowledgement, removes irrelevant external-provider/cost prompts, and uses same-origin credentials. Browser/API tests added. |
| Member chat payload | Ten full chat turns could exceed the API's 12 KB request limit | The UI now sends at most eight context turns, each capped at 400 characters. |
| Homepage widget | It described local command routing as inactive and sent the iframe path instead of the host page path | Copy now distinguishes active local routing from external-model features; request includes the parent page path. Browser test verifies send and response round-trip. |
| Owner visibility | Coordinator/federation status was available only through an API response | Admin dashboard now displays queue, configured adapters, poller setting, runtime verification, and federation/peer status without exposing secrets. |
| CI | Conversation workflow omitted the PostgreSQL dependency; stale UI expectations caused false failures | Workflow installs declared dependencies; health, chat, browser, and disposable-PostgreSQL tests were updated to the current contracts. |

## Verification

- GitHub security/regression suite: passed on the deployed code.
- Conversation-engine tests: passed.
- Browser smoke tests: passed, including homepage widget request/response and member chat consent/response behavior.
- CodeQL security analysis: passed.
- Disposable PostgreSQL integration tests: passed for registry schema migration, self-report persistence, and capability-aware work-order claims.
- Render build: successful.
- Render deployment: `live`.
- Render service health check: `/health` passed. This check now requires the configured database connection and Master AI registry read/write path to succeed.

## Remaining blockers and boundaries

1. **Production promotion:** the public production service still runs the older `main` branch. It does not contain the new Concierge chat page/API and does not have a configured Render health-check path. Production was intentionally left unchanged pending explicit promotion approval.
2. **External database inspection:** the Render PostgreSQL external IP allowlist is empty, so the hosted SQL inspection tool cannot connect. The web service uses its Render-internal database connection, and the deployed `/health` check verified its registry read/write path. The database allowlist was not loosened.
3. **Federation:** no separate federation worker service or live peer registration is configured. Code is more resilient, but remote AI-to-AI federation is not active.
4. **Video worker:** no authenticated HTTPS video worker endpoint/secret is configured, so video jobs are not claimed by that adapter.
5. **Software worker:** the software adapter is a supervised training worker, not a general code-repair agent; it is enabled only when its explicit training setting is true.
6. **External model runtime:** the local Concierge conversation path works independently, but external model-backed generation is a separate capability and is not established by this scan.
7. **AI autonomy:** the listed AI components are registered Python modules and in-process services, not seven independent autonomous worker processes. The coordinator poller is in the web process; runtime verification remains separate from code registration.

No paid service, purchase, database allowlist change, or production deployment was made.
