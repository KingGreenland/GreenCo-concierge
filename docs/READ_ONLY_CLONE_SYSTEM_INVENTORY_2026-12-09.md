# GreenCo Clone read-only system inventory — 2026-12-09

**Scope:** read-only snapshot for issue #120.  
**Runtime inspected:** Render service `srv-dc9j8jou01pc73a9sa10` (Clone test service).  
**Source branch actually configured on that service:** `fix/librarian-retrieval-observability-and-gap-gating`.  
**Source commit observed live:** `3eabcf51a3fb4c38f86e16e41f1634a424376e60` (startup audit syntax fix).  
**This report is not a claim that `feature/clone-capability-integration` is deployed.**  
**Method:** Render service/database metadata, environment-variable key names only, service events, deploy history, and application logs. No secret values were read. No Master service was resumed or contacted. No SQL was issued by this inventory. No queue, Matrix, environment, service, or database state was changed. No tests or probes were initiated by this inventory; the test/diagnostic events below were already present in application logs.

## 1. Runtime and deployment

| Item | Observed state | Confidence |
|---|---|---|
| Clone service | `feature/concierge-evolution-coordinator`, service ID `srv-dc9j8jou01pc73a9sa10`, Ohio, free plan, one instance, URL `https://greenco-concierge-evolution-test.onrender.com` | High — Render metadata |
| Configured source branch | `fix/librarian-retrieval-observability-and-gap-gating`; not the draft feature branch currently receiving architecture-model commits | High — Render metadata |
| Auto deploy | Off | High — Render metadata |
| Latest observed live deploy | `dep-dccamrom7kps73esem90`, succeeded 2026-12-09 01:15:06 UTC, commit `3eabcf51a3fb4c38f86e16e41f1634a424376e60` | High — Render deploy/event history |
| Earlier failed deploy | `dep-dccad83m8hqs739tr2ng`, update_failed 2026-12-09 00:54:32 UTC, non-zero exit; a later deploy succeeded | High — Render event history |
| Health | Existing app logs repeatedly show local `GET /health` returning 200 | High — app logs; not a new probe |
| Public ingress | Render metadata reports `0.0.0.0/0` | High — Render metadata; security hardening remains open |
| Master | `greenco-concierge`, service ID `srv-dc83l9tg1s2s738k9cfg`, branch `main`, user-suspended | High — metadata only; no resume/contact |
| Database resource | One Render PostgreSQL 18 Free resource, `greenco-concierge-db`, ID `dpg-dc8464h5efls73a8u210-a`, Ohio, available, empty external IP allowlist, expiry 2027-01-01 16:10:58 UTC | High — Render metadata |
| Database isolation | NOT PROVEN. Both services expose a `DATABASE_URL` key name; values were not read. Only one Postgres resource is listed. | High — evidence of uncertainty, not of shared connection |

Environment-variable key names were inspected only. Clone service names include `DATABASE_URL`, Clone/Matrix flags, owner-approval flag, Program Evolution enable/interval, worker flags, and sandbox enable flag. Master key names include `DATABASE_URL` and Master owner/session settings. Environment-group-inherited keys may not appear in the key-name listing. No values were accessed.

## 2. Agent, tester, and component inventory

Latest existing startup internal-test audit (2026-12-09 01:16:12 UTC):
- 127 source modules discovered and parsed.
- 12 service-level testers initialized and ready; 0 tester failures.
- Offline suite: 5 passed, 0 failed; no project code executed; no DB or network access in that suite.
- Recovery drill status reported `passed`, but overall recovery state was `degraded`.
- 32 source modules remained unclassified by the component inventory. Names: `advancement_classification.py`, `advancement_reviews.py`, `automation_capabilities.py`, `bidding_engine.py`, `browser_automation.py`, `business_operations.py`, `character_customization.py`, `conversational_personality.py`, `critical_event_detection.py`, `cross_specialization.py`, `custom_voice_consent.py`, `finance_data.py`, `greenco_clone_interface_client.py`, `greenco_conversation_blend.py`, `greenco_language_intelligence.py`, `greenco_logic_system.py`, `greenco_master_control.py`, `internal_test_system.py`, `member_accounts.py`, `member_commercial.py`, `member_emergency_profile.py`, `member_projects.py`, `piggyback_command.py`, `plant_marketplace.py`, `revenue_share.py`, `scripts/__init__.py`, `scripts/generate_owner_secret_file.py`, `self_improvement.py`, `signal_command_contract.py`, `signal_finder.py`, `social_marketplace.py`, `workforce_role_adapter.py`.
- The latest knowledge draw-point smoke log (2026-12-09 01:18:12 UTC) lists 12 identities, all passing retrieval: `greenco-program-evolution-ai`, `greenco-fix-coding-ai`, `greenco-program-creation-ai`, `greenco-librarian`, `greenco-concierge-evolution-test`, `greenco-conversation-ai`, `greenco-reasoning-core`, `greenco-conversation-blend`, `greenco-clone-control`, `greenco-creator-agent`, `greenco-video-evolution-ai`, `greenco-integration-deployment-ai`. This is a retrieval smoke result, not proof each agent is independently executing customer work.
- Exact registry-wide identities, worker process IDs, individual heartbeats, current work orders, retry/dead-letter counts, leases, and all agent operational states were not available in these bounded logs. Mark unverified, not offline or complete.

## 3. Knowledge Matrix and Librarian

Latest existing bootstrap log (2026-12-09 01:18:12 UTC):
- Matrix: 150 documents, 1,037 chunks, 199 sources, 130 approved sources, 69 pending sources.
- Research task queue: 21 tasks queued, 0 created in that bootstrap, worker status `not_deployed`.
- External ingestion: `not_enabled`.
- Catalog: 56 files, 0 duplicates, 0 missing files, 0 unsupported files, 3 proposed categories requiring review.
- Subject retrieval smoke: 21/21 cases passed across the 20-domain taxonomy.
- Agent draw-point smoke: 12/12 passed.
- Indexing step: 56 documents, 360 chunks added, 0 indexing errors.
- Bootstrap stages reported database ready, Matrix schema ready, catalog schema ready, source metadata registered, research tasks registered, and library indexed.

Important boundary: these are logs from the running Clone application. The bootstrap has performed database/schema/index activity as part of the existing deployed service lifecycle; this inventory did not initiate it. Because database isolation from Master is not independently proven, do not infer that the current database is safe for further ingestion, migrations, or worker writes. Research worker remains not deployed; the queued 21 items must not be drained until issue #156 gates pass.

## 4. Operating logs and audit integrity

- Earlier log audit (2026-12-08 03:18 UTC) reported 13 streams found, 13 chains verified, no missing streams, no chain failures, Master stream excluded, and 0 pending self-reports.
- Later audits on 2026-12-08 reported 13 streams/chains valid but 7 pending self-reports; a 2026-12-09 00:55 audit reported 8 pending.
- Latest startup audit events at 2026-12-09 01:13:57 and 01:15:43 report `status=unavailable`, `error_code=ProgrammingError`. This is a current operational defect and the audit cannot be considered healthy until root cause and recovery are verified.
- No Master stream was included in the reported Clone audit results.

## 5. Security, governance, and execution boundaries

| Capability | Observed state |
|---|---|
| Clone-only service identity | Configured service ID matches the Clone service |
| Master access exclusion | Prior audit reported Master ID request 403 and Master stream excluded; not a fresh test |
| DB write gate | Source requires Clone service ID, `GREENCO_CLONE_DB_ISOLATED=true`, exact expected DB name and host; actual DB equality with Master remains unproven |
| Protected diagnostics | Existing log shows two read-only DB checks, five loopback health requests, and one explicitly configured private TCP connection; writes/DDL/Matrix changes reported false |
| Knowledge ingestion | External source ingestion disabled; local bootstrap/indexing already logged |
| Research worker | Not deployed |
| Coordinator worker | No clone-specific worker flag appeared in the direct Clone env key list; environment groups may supply additional values; worker execution not proven |
| Sandbox | Source adapter is deny-all and owner/per-run gated; live sandbox execution not verified |
| Provider/model usage | Owner/budget gate exists in source; provider-backed generation not verified by this inventory |
| Founder stop/hold | Requirements and source governance exist; end-to-end runtime enforcement not independently proven |
| Payment/finance | No finance simulation runner or live payment workflow evidence was found in this bounded service inventory; no real-money action authorized |
| Customer-facing product creation | Specialist source modules exist; authenticated customer request-to-delivery acceptance is not established by these logs |
| Video Evolution | Separate video test service exists; this inventory does not establish rendering or full motion-generation capability |

## 6. Immediate defects and blockers

1. Database isolation and backup/restore are unresolved; this blocks Matrix ingestion, research worker, durable log writes, and other DB-mutating work.
2. Operating-log audit fails with `ProgrammingError` on the latest startup observations.
3. Recovery state is explicitly `degraded`, despite a limited offline recovery drill reporting pass.
4. 32 source modules remain unclassified in the runtime test audit.
5. Research worker is not deployed; 21 tasks remain queued; external ingestion is off.
6. 69 source records are pending approval; 3 categories are proposed for review.
7. Public ingress on the Clone test service is currently `0.0.0.0/0`; restriction requires a reviewed owner-approved configuration change.
8. Runtime service branch differs from the isolated feature branch currently receiving development commits.
9. Full queue state, dead letters, work-order ownership, leases, and worker heartbeats remain unverified.
10. No full authenticated customer product lifecycle, Evolution cycle, or end-to-end independent acceptance is evidenced by this inventory.

## 7. Inventory conclusion

This is a read-only evidence snapshot, not a full green bill of health. It verifies a live Clone service, successful recent build/deploy, local health responses, offline static tests, a 12-agent knowledge retrieval smoke test, and Matrix catalog/index counts. It also identifies degraded recovery state, an operational-log audit exception, unclassified modules, pending knowledge review, an undeployed research worker, broad service ingress, and unresolved database isolation.

**Issue #120 remains open** until the full agent registry/heartbeat and queue inventory is evidenced, the operating-log defect is resolved, all unclassified modules are assigned or explicitly excluded, and each remaining unknown is reconciled against the actual Clone runtime. No test or production environment was modified by this inventory.


## 8. Branch-head versus deployed-commit divergence

A later GitHub branch lookup confirms that the Render-configured Clone branch currently points to `86bed3e6e838806db16dfc93667526c278e3e20d`, while Render's latest observed live deploy is still commit `3eabcf51a3fb4c38f86e16e41f1634a424376e60`. The Render service has auto-deploy disabled. Therefore the deployed Clone is **not running the current head of its configured branch**; there is a code revision gap between the branch source and runtime.

This is a material release/reconciliation blocker. Do not assume that files on the current branch are live, and do not trigger a deploy merely to synchronize them. First review the intervening commits, migration/configuration changes, tests, and rollback plan; then obtain owner approval for any controlled Clone deployment.
