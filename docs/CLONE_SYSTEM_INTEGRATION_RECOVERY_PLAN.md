# Clone System Integration Recovery Plan
Date: 2026-12-10
Target: isolated Clone Concierge only
Base: fix/librarian-retrieval-observability-and-gap-gating
Integration branch: integration/clone-system-reconciliation-with-agent-messaging

## Safety boundaries
- Do not modify main, Master, or production.
- Do not deploy, merge into the deployed branch, alter Render settings/secrets, migrate databases, change credentials, or spend money without explicit owner approval.
- Preserve all source branches and commits. No force pushes or destructive branch operations.
- Do not treat a unit test, CI pass, HTTP health response, roster entry, or code presence as proof of an end-to-end working capability.
- Keep DB isolation and scanner gates intact. No bypasses.

## Evidence-based starting point
- The deployed Clone branch is the base listed above (commit c02e95d7d8da2429406bedcd7bfac2ef639725f7 at audit time).
- The current Render Clone service is srv-dc9j8jou01pc73a9sa10; it is running on the above branch with auto-deploy disabled.
- PR #210 (fix/clone-direct-agent-communication) is an open draft, eight commits ahead of the base. Its own validation notes say runtime round-trip and full CI are still required.
- PR #210 implements only three callable adapters (Conversation AI, Reasoning Core, Librarian retrieval); the wider roster contains agents without callable adapters. Unsupported agents correctly report not delivered.
- Language/writing branch feature/clone-universal-language-writing-speech-2026-12-08 is 97 commits ahead and 1,221 behind the base. It changes app.py, concierge-widget.html, bridge, knowledge matrix, reasoning core, and adds language catalog and tests. It must be selectively reconciled, not blindly merged.
- English language volume branch feature/english-language-volume-integration-2026-12-08 is 10 commits ahead and 1,221 behind. It adds the volume, source metadata, operations log, and tests.
- Librarian lifecycle branch feat/clone-librarian-lifecycle-asset-rights-2026-12-10 is 197 commits ahead and 43 behind. It changes database, matrix/catalog, orchestrator, archive and asset-rights systems, plus tests.
- Sitewide capability branch feat/clone-sitewide-capability-coverage is 90 ahead and 43 behind; it overlaps core Librarian/matrix files.
- Internal test coverage branch fix/clone-internal-testing-coverage-2026-12-09 is 141 ahead and 357 behind; it overlaps app, bridge, test access, sandbox and test system.
- Chat rebuild branch feature/greenco-chat-rebuild is 46 ahead and 3,488 behind; it adds a separate chat stack and changes app.py. It needs architectural review before adoption.
- Clone command interface branch feature/clone-only-command-interface is 12 ahead and 1,392 behind; it adds a separate command client/interface and changes app.py.
- Video/creative branches and product-acceptance branch are separately diverged and require staged subsystem review; do not pull wholesale into core until their runtime dependencies and ownership are mapped.

## Integration order and acceptance gates
1. Freeze a source inventory: enumerate branch heads, commits, changed files, dependencies, entry points, tests, and runtime manifests. Preserve original refs.
2. Establish ownership for shared files (especially app.py, greenco_clone_mcp_bridge.py, greenco_knowledge_matrix.py, greenco_knowledge_catalog.py, librarian_orchestrator.py, database.py, runtime manifest, and widget/client files).
3. Reconcile core chat/command path and agent messaging into one supported interface. Acceptance: authenticated Clone-only request reaches a real callable agent and returns a correlated readable reply; Master routing is rejected.
4. Reconcile language/writing catalog and English volume into the same runtime retrieval/writing path. Acceptance: runtime tests prove agents can read, compose, and return plain-language responses using the approved catalog.
5. Reconcile Librarian/Matrix lifecycle, section management, provenance, compression/archive and asset ownership. Acceptance: disposable DB tests plus Clone-isolated runtime checks; live gate remains closed until scanner and DB isolation are verified.
6. Add specialist adapters only where the specialist has a callable implementation and a safe, bounded contract. Never equate registry/roster membership with delivery.
7. Reconcile internal test harness, evolver, sandbox, creation/programming, video/creative and site-wide capabilities in separate bounded subsystems with their own acceptance suites.
8. Run full CI, security checks, disposable Postgres acceptance, browser smoke, and authenticated Clone runtime round-trip. Record exact commands/results and skipped tests.
9. Only after owner approval, prepare a deployment candidate; no production/Master changes are in this plan.

## Definition of done
A capability is complete only when its code is integrated on this branch, dependencies and configuration are accounted for, tests pass, runtime behavior is verified in the isolated Clone, security/isolation boundaries hold, and the evidence is recorded. Otherwise mark it BLOCKED or PARTIAL with exact evidence and next action.

## Current blockers already known
- PR #210 is not installed in the running Clone and no authenticated runtime round-trip has been performed.
- Only three of thirteen listed agents have adapters in PR #210.
- Librarian live gate is blocked pending a reachable configured ClamAV scanner with self-test and independently verified Clone DB identity/isolation. No migration is authorized.
- Two legacy knowledge seed scripts still need egress-gate review before claiming all downloads are gated.
- Clone service ingress currently permits 0.0.0.0/0; do not describe it as private.
- No connected authenticated action currently provides a direct user-to-Clone message round-trip from this assistant session.

## Verified progress — 2026-12-10
- PR #211 initial head passed all three workflows: Concierge security/regression, disposable PostgreSQL acceptance, and CodeQL. This validates that commit only; it does not validate the later commits listed below.
- The integration branch initially contained pre-existing versions of language helper files. Their blob SHAs and lengths differed from the language feature branch; they were not treated as exact imports.
- The canonical English Language Volume 1 markdown, YAML source manifest, operations log, and volume acceptance test have now been copied from feature/english-language-volume-integration-2026-12-08 into this integration branch in separate commits. The volume content is first-party GreenCo material; Webster 1913 remains metadata-only and has not been downloaded or ingested.
- The integration branch now contains the source volume, corrected staging manifest, operations log, volume acceptance test, language intelligence module, and draft language catalog. Live Matrix indexing and retrieval remain blocked by the scanner and DB-isolation prerequisites below.
- The complete language intelligence module has now been selectively restored from the language feature branch, together with its 81 KB reviewed draft catalog. The catalog loader is explicitly opt-in, stores in memory unless a durable repository is injected, does not release packages, and does not start agent rollouts. Existing integration communication helper v1.1.0 was retained because it is newer than the source branch helper; its 13-agent roster is covered by tests.
- PR #211 is still a draft integration candidate. Re-run all workflows on its latest head before treating the new volume artifacts as CI-validated.

## Status
Integration recovery branch created from deployed Clone base. No feature branches have been merged and no runtime configuration has been changed. Four canonical English-volume artifacts have been selectively integrated; runtime indexing, retrieval, and agent-wide delivery remain unverified.


## Follow-up integration and live Clone audit — 2026-12-10 23:27 UTC

### Selective integration
- Created draft PR #212: https://github.com/KingGreenland/GreenCo-concierge/pull/212
- Branch: `integration/clone-system-reconciliation-with-agent-messaging`
- Base: `fix/librarian-retrieval-observability-and-gap-gating` at `c02e95d7d8da2429406bedcd7bfac2ef639725f7`.
- Head at PR creation: `2adac95eae5d9656ba1bececeab4ec756ad93c51`.
- Selectively integrated the six changed files from PR #210 onto the language branch from PR #211. PR #210 and PR #211 remain open and unchanged. The integration branch includes the language volume/catalog plus the Clone-only message router, endpoint, MCP bridge and tests.
- PR #212 has 14 changed files, 2,484 additions and 14 deletions. Exact-head CI has not yet reported runs; do not treat source-branch CI as combined-head verification. PR remains draft, unmerged and undeployed.

### Current Render Clone evidence
- Clone service `srv-dc9j8jou01pc73a9sa10` is on `fix/librarian-retrieval-observability-and-gap-gating`, auto-deploy OFF, plan free, one instance, URL `https://greenco-concierge-evolution-test.onrender.com`. Latest observed live commit: `c02e95d7d8da2429406bedcd7bfac2ef639725f7`.
- Render ingress allowlist is `0.0.0.0/0` (publicly reachable). Do not describe this service as private; no allowlist change was made.
- Render workspace currently lists one Postgres database, `dpg-dc8464h5efls73a8u210-a`, named `greenco-concierge-db`, free plan, expires `2027-01-01T16:10:58Z`. No separate Clone database was verified.
- Latest read-only data-flow diagnostic reports the expected database host/name match but `matrix_reader_enabled=false`, `matrix_reader_url_configured=false`, `matrix_reader_role_safe=false`, `current_database_role_unprivileged=false`, and `matrix_writable_object_count=75`. It reports no writes/DDL or Matrix mutation. This is not an acceptable least-privilege isolated Matrix reader configuration.
- Evolver-to-Librarian diagnostic explicitly failed at `librarian_postgres`: `postgres_not_verified`, `matrix_access_not_verified`, and no retrieval result. No local fallback was used.
- Startup logs show AI registry persistence and per-agent activity logging deferred because the Clone database write gate is closed; coordinator worker remains disabled; knowledge research worker is disabled by feature flag. These are safe deferrals, not operational completions.
- Internal site acceptance reported 16/16 checks passed and 13/13 tester profiles ready, with no external network or DB writes. This is offline/static acceptance, not proof of live agent-to-agent messaging or durable data operations.
- Operational-log audit reported 12/12 streams present and Master excluded, but only 11/12 chains verified; `greenco-concierge-evolution-test` is the chain failure. Audit overall `passed=false`. The API smoke confirmed unauthenticated access returns 401 and Master IDs return 403.
- Five loopback health checks returned 200. A health response does not clear the DB, log-chain, ingress or agent-runtime blockers.

### Updated next actions
1. Obtain exact-head CI for PR #212; review all failures and skipped tests. Keep draft until clean.
2. Resolve Clone service ingress exposure with a reviewed, owner-approved network policy before any outside use. Do not open public testing.
3. Provision/identify a truly separate Clone Postgres resource and a least-privilege Matrix reader role. Do not reuse the listed shared database; no schema or credential change without approval.
4. Repair the missing operational-log chain for `greenco-concierge-evolution-test`; rerun audit until 12/12 chains verify.
5. Configure a verified scanner and explicit Matrix reader path; then run authenticated read-only Librarian retrieval against approved English-volume content.
6. Run an authenticated Clone-only round-trip through each actual callable adapter. Keep the remaining specialists marked unavailable until their adapters are implemented and independently verified.
7. Only after these pass, consider a deployment candidate. Auto-deploy remains off; no deployment is authorized by this audit.


## Historical PR disposition audit — 2026-12-10 23:30 UTC

The following open PRs were inspected by head, changed-file list, and available workflow evidence. They are not automatically merge instructions.

| PR | Workstream | Evidence / disposition |
|---|---|---|
| #206 | Archive + customer asset rights repair | 50 changed paths including database, Matrix, Librarian, archive, manifest and rights service. No workflow runs found for the current head. Keep separate; exact-head regression, CodeQL, disposable DB and rights acceptance required. |
| #183 | Matrix/Librarian archive foundation | Regression, CodeQL and disposable PostgreSQL workflows passed on its head. However, it is based on the site-wide capability branch, not the deployed Clone base. Archive key provider intentionally fails closed; live identity, key management, persistent archive storage and restore remain unverified. Reconcile selectively after DB isolation. |
| #182 | Site-wide capability coverage | Regression and CodeQL passed; no disposable PostgreSQL run found for the current head. Reference-only planning, not live dispatch or execution. |
| #170 | Internal testing/evidence bundle | Regression, CodeQL and disposable PostgreSQL workflows passed. PR evidence reports 1,690 regression tests, 41 DB-gated skips covered by a separate 47-case disposable PostgreSQL run, and 30 bundle smoke tests. Bundle remains `release_ready=false`; generated-program qualification remains 0/100 and live acceptance is not complete. Broad overlap with app, DB, bridge and Matrix means selective integration only. |
| #168 | Fail-closed internal testing | Regression and CodeQL runs passed on latest head; PR notes 1,677 tests with 39 skipped at code head, while later head commits are log-only. Live DB identity, durable logs, worker heartbeat, Matrix and sandbox proof remain outstanding. |
| #166 | Coordinator operating cycle + 20-volume program library | Based on main and spans 2,601 commits / 505 files. Exact-head CI pending in its own record; no live worker/DB/Matrix acceptance. Not a safe merge candidate. |
| #164 | Portable brain/language/speech integration | Exact-head regression and browser smoke failed. Regression log contains a Python syntax error in `app.py` and `tests/test_coordinator_work_orders_postgres.py`, plus additional test failures/errors. Do not integrate until repaired and retested. |
| #163 | Progress ledger | PR body says default ledger is container-local/possibly ephemeral and runtime persistence is unverified. Preserve as reference; do not claim durable ledger completion. |
| #160 | Clone-only tester isolation | Superseded according to its own record by later integration work; do not merge independently. Verify all isolation changes remain present in the selected candidate before closing as superseded. |
| #154 | MCP bridge hardening | CodeQL passed but regression workflow failed (8 failures, 5 errors, 37 skipped). Do not integrate independently until failures are fixed. PR #210 adds direct messaging to the bridge but does not substitute for passing the #154 hardening acceptance. |
| #142 | Shared internal testing foundation | Broad independent foundation branch. No current exact-head acceptance proof was established in this audit. Reconcile only through the tested #170/#168 lineage where changes are proven present. |
| #140 | Connection Checker control plane | Separate branch based on the older coordinator feature branch; no current exact-head workflow runs found. Scanner approval is intentionally unavailable until a verified scanner callback exists; break-glass token remains unconfigured and inactive. Keep closed. |
| #125 | Librarian routing / Matrix filing | Older 52-case disposable DB acceptance and CI evidence are recorded in its body, but its head is on a different adaptive-workspace base and its own report identifies major divergence from the deployed Clone branch. Preserve as source evidence; do not merge wholesale. |
| #127 | Universal logic / specialist roster | Strong historical unit/DB/CodeQL results are recorded, but live independent-worker transport and separate Find Me database are unresolved. It is not proof of independent running agents. |

### Consolidated integration order
1. PR #212: obtain exact-head regression, CodeQL and disposable PostgreSQL results; resolve all failures before advancing.
2. Apply #170's internal testing/evidence improvements only after file-level overlap review against #212, especially `app.py`, bridge, database and Matrix.
3. Review #206 and #183 archive/rights code as one lineage; preserve owner rights, encryption key fail-closed behavior, non-destructive archive and restore semantics.
4. Reconcile #182 site-wide planning after the Matrix and Librarian runtime path is stable; it is a planning layer, not an active dispatcher.
5. Repair #154 and #164 on their own source branches before considering any selected changes.
6. Keep #140 Connection Checker gate closed until a scanner is configured and its self-test is independently verified.
7. Keep #166, #125, #127 and older divergent branches as source records until a commit-level reconciliation proves which unique changes are still needed. Do not merge duplicate or superseded work merely to close the PR count.

All of these remain subject to the Clone-only, no-Master, no-public-testing, no-spending and no-unapproved-deployment boundaries.


## Specialist messaging expansion — 2026-12-10

- Router version `greenco-clone-agent-router/1.1.0` adds six bounded synchronous adapters on the integration branch: read-only Filing System search, review-only Program Creation planning, static Fix Coding review, review-only Creator planning, Video Evolution production planning only, and Integration Deployment metadata-contract validation.
- The existing Conversation AI, Reasoning Core and read-only Librarian search adapters remain.
- Eleven of twelve specialist recipient identities now have callable, bounded adapters. Conversation Blend remains unavailable because its normal enrichment path can queue knowledge gaps and writes activity records. The Clone Concierge identity remains the fixed sender, not a specialist recipient.
- The knowledge-research worker and filing-system adapters are explicitly read-only search facades; they do not start a background worker or claim to complete queued research tasks.
- Program Creation and Creator adapters return review-only plans; Fix Coding performs static review without source mutation/execution; Video Evolution returns a plan with rendering/publishing disabled; Integration Deployment validates metadata contracts only.
- Added regression tests for each new adapter, Clone identity and sender checks, Master/unknown recipient rejection, message/context bounds, and honest unavailable responses for side-effecting specialists.
- Local Python AST parsing passed for the router and test file. A bounded mocked unit run passed 13/13 tests with zero failures/errors. This used stubbed agent modules and proves router contract behavior only; it is not the full repository CI, actual module integration, HTTP/MCP test, or live Clone round-trip.
- Current integration code head before this documentation update: `4dd4606a7366bbaba4c7a330c9e981e215b09f70`. No exact-head GitHub Actions runs are available for PR #212; full regression, CodeQL and disposable PostgreSQL acceptance remain mandatory.


### Follow-up safe-adapter completion
- Program Evolution now exposes only `run_connection_diagnostic()` through messaging. This is a bounded read-only Librarian/Matrix retrieval plus `SELECT 1` diagnostic; it does not start the evolution cycle, create work orders, change permissions or record secrets. A failed diagnostic is still returned as a delivered diagnostic result, not reported as a successful connection.
- Clone Control now exposes only an advisory `coordinate_chat()` call with an empty response object. That prevents the explicit-build dispatch branch from activating; the adapter rejects any result that indicates a queued work order or execution.
- Conversation Blend remains unavailable until its activity-recording and optional research-gap side effects can be explicitly disabled for this adapter.
- The router now resolves agent modules only from `sys.modules`; it does not import a module on demand and therefore cannot trigger import-time registration or worker startup as a side effect of a message.
- Local AST parsing and the updated mocked router suite passed 15/15 tests (zero failures/errors). The tests use stubbed module interfaces and do not prove real module integration or live transport.
- Current integration code head before this documentation update: `bca4900c35c7394ceecc2f2368c418488200710c`. No exact-head CI workflow run is available for PR #212.


### Import-side-effect guard verification
- Final router adapter code now resolves each target agent and the Evolver/Clone Control dependencies only from already-loaded `sys.modules` entries. It refuses with `agent_module_not_loaded` instead of importing a module on demand, avoiding self-registration, activity tracking, or worker-start side effects during message dispatch.
- Re-ran AST parsing and the mocked suite after this guard: 15/15 passed, zero failures/errors.
- Current integration code head before this documentation update: `4e4ab04fb30c01c3c73ec59b3c03c81de5862b9f`.


## Exact combined-head CI results — 2026-12-10 23:40 UTC

Verified for PR #212 head `0feaa20574a34ac38cedafaf1ff6cafbe13f7d39` before this documentation-only update:
- Regression workflow run `48674350651`: passed. `python -m compileall -q .` and full unittest discovery completed; 1,794 tests ran, 41 skipped, zero failures/errors. The 15 Clone router adapter tests were present in this run and passed.
- Disposable PostgreSQL workflow run `48674350664`: passed. 30 acceptance tests passed across coordinator governance/work orders, AI registry, advancement reviews, Connection Checker lifecycle, worker notes, durable test-evidence ledger, and member commercial attribution. The KJV-specific job was skipped by its push/feature-branch-only condition; it is not counted as passed.
- CodeQL workflow run `48674350706`: passed. Python analysis completed and SARIF was uploaded. This records successful analysis execution, not a reviewed zero-alert claim; alert triage remains separate.
- These runs establish combined-head source CI and disposable-DB behavior only. They do not establish a live Clone HTTP/MCP round-trip, live English-volume retrieval, isolated production database identity/role, durable live Matrix read-after-write, or operational-log chain integrity.
- No Render deployment was triggered. Render Clone remains on `fix/librarian-retrieval-observability-and-gap-gating`, auto-deploy off, latest live commit `c02e95d7d8da2429406bedcd7bfac2ef639725f7`.
- The English volume remains staged, not live indexed; Webster and slang sources are not yet ingested.
- Current PR #212 state at time of this entry: open, draft, unmerged, mergeable; exact-head CI passed. Release remains blocked by live ingress/database/Matrix/logging acceptance, not by these source CI checks.
