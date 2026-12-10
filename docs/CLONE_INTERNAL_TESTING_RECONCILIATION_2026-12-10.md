# Clone internal-testing reconciliation — 2026-12-10

## Scope
- Target: isolated Clone service `srv-dc9j8jou01pc73a9sa10` only.
- Source branch: `fix/librarian-retrieval-observability-and-gap-gating`.
- Public/master concierge remains outside scope and was not changed, resumed, or deployed.
- Render Clone automatic deployment is disabled; these source commits do not deploy the service.
- No paid infrastructure, secrets, database allowlist changes, Matrix writes, or external ingestion were performed.

## Existing evidence reconciled

### Prior CI evidence
- Regression workflow run `48439703256`: 1,632 passed, zero failures, 40 skipped; compile step passed.
- Disposable PostgreSQL acceptance workflow run `48439703230`: all executed steps passed, including AI registry PostgreSQL tests and Connection Checker/Librarian lifecycle tests.
- These are CI/disposable-database results, not proof of live Clone database writes or Matrix ingestion.

### Existing outside smoke
- Independent read-only outside smoke run `48440407214` completed and failed closed.
- Passed: homepage HTTP 200; local Clone readiness; local conversation engine; unauthenticated admin endpoint returned 401; Connection Checker endpoint returned 401.
- Blocked: live Connection Checker prerequisite because ClamAV scanner was not configured/reachable.
- The outside runner's database ping was intentionally suppressed pending Clone database isolation attestation.

### Existing Clone runtime logs
- 2026-12-09 read-only Librarian/Evolver diagnostic passed: PostgreSQL full-text retrieval succeeded and Matrix read-only `SELECT 1` succeeded. No writes, work orders, or permission changes.
- Knowledge bootstrap recorded 13/13 agent drawpoint probes passing, 21 research tasks queued, 45 documents indexed, 302 chunks added, and zero indexing errors.
- 2026-12-10 operational-log audit passed all 12 Clone log chains and excluded Master identities/routes.
- Latest internal audit recorded 15/15 offline checks passing, 10/10 fake-adapter simulation cases passing, recovery drill passing, but overall status degraded because one service-level tester failed.
- Latest protected diagnostics failed the read-only database portion. The local loopback health checks and private-network TCP probe passed. No DDL, database writes, or Matrix mutation occurred.
- Repeated AI registry registration/heartbeat attempts logged `registry_operation_failed`.

## Root cause found and corrected

The filing-system tester was assigned to component ID `filing_and_cataloging`, but the internal test component registry names that component `librarian_and_knowledge`. The assigned-component-plan check therefore returned false, producing the one failed tester and the overall degraded audit.

Correction:
- `app.py`: map `greenco-filing-system-clone` to `librarian_and_knowledge`.
- Added `tests/test_clone_agent_tester_component_mapping.py` to assert every Clone tester maps to an existing registered component and specifically guard the filing/Librarian mapping.
- Code update commit: `3f96b45c9d9056982be7a8a262c91c559451c708`.
- Regression-test addition commit: `d93d48b4c6fcb48ce2d15a6be87b42dda97bbe36`.
- Source-level mapping verification after the changes: 13 mappings checked against 29 registered components; zero missing mappings; PASS.

## Remaining blockers — not waived

1. **Live database identity/isolation:** direct Clone environment-key inventory does not show the exact isolation attestation keys. The live database external allowlist is empty, and Render's external read-only query tool was denied. Do not open the allowlist or set `GREENCO_CLONE_DB_ISOLATED` merely to clear a test. Verify the actual Clone database identity and Master separation from within the approved protected Clone path first.
2. **Registry persistence:** current registry registration and heartbeat fail because the runtime database path is not verified/available. Keep the registry in a safe degraded state until the approved database identity/read-only diagnostics pass and a separate write authorization is established.
3. **ClamAV:** the Connection Checker correctly refuses gate activation until a private scanner is reachable and passes its EICAR self-test. Do not bypass or stub this in the live environment.
4. **Fresh CI run for the mapping fix:** passed on commit `d93d48b4c6fcb48ce2d15a6be87b42dda97bbe36`. Regression run `48444833940` completed successfully: 1,634 tests run, 40 skipped, zero failures; both new mapping regression tests are explicitly shown as `ok`. Disposable PostgreSQL acceptance run `48444833844` completed successfully, including the five Connection Checker/Librarian lifecycle tests and AI registry persistence tests. Component auto-connect run `48444833919` also passed. The external-smoke workflow was skipped by its commit-message condition; the prior outside smoke result remains the latest outside evidence.
5. **Filing tester live confirmation:** rerun the Clone's 13-agent tester suite after the corrected source is deployed to the Clone candidate. Render auto-deploy is disabled; no deployment was authorized or performed here.

## Next safe sequence
1. **Complete:** regression, disposable-PostgreSQL acceptance, and component auto-connect CI passed for the mapping-fix commit.
2. Use the existing Clone bearer-authenticated internal test interface to run offline, per-agent, and protected read-only diagnostics. Do not read or export the bearer token.
3. Confirm all 13 testers pass and all Clone operating-log chains verify.
4. Resolve database identity/isolation from inside the Clone without changing the external database allowlist.
5. Only after those checks, separately validate the private ClamAV service and then run the Librarian-owned bounded gate test. Seal and verify closure.
6. Keep deployment/release approval separate from test approval.

## Status
- Filing tester mapping defect: **fixed in source; 1,634-test regression CI and disposable-PostgreSQL CI passed; live-runtime confirmation pending**.
- Internal offline/fake simulation: **latest recorded run passed**.
- Per-agent suite: **12/13 latest recorded; one mapping defect fixed in source, rerun pending**.
- Protected DB diagnostics: **failed / blocked; no mutation**.
- Connection Checker live gate: **blocked by scanner prerequisite**.
- Clone release readiness: **not ready; evidence incomplete**.
