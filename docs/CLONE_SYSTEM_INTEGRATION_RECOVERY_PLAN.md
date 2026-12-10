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
