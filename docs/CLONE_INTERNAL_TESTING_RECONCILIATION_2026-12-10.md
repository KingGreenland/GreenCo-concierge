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


## Follow-up verification — 2026-12-10 01:12 UTC

### Deployment state corrected
- Render service inspection confirms Clone service `srv-dc9j8jou01pc73a9sa10` is on branch `fix/librarian-retrieval-observability-and-gap-gating`, with automatic deployment disabled.
- Deployment `dep-dccvl9navr4c73a1i3jg` is **live**, and its deployed commit is `7733553934f77fbee862a4e186ae03669a4e5d3f` (the reconciliation-document update).
- The deployment's health endpoint returned repeated HTTP 200 responses in the latest available application logs.
- The previous wording that the corrected mapping deployment was still pending is superseded by this live deployment evidence.

### Database isolation configuration diagnosis
- Render's Clone environment-variable inventory contains `DATABASE_URL`, but does **not** contain `GREENCO_CLONE_DB_ISOLATED`, `GREENCO_CLONE_DATABASE_NAME`, `GREENCO_CLONE_DATABASE_HOST`, or `GREENCO_CLONE_DATABASE_SERVICE_ID`.
- The source code requires all four values for the database and Librarian Connection Checker isolation checks. The database name and host must exactly match the connection URL; the database service ID is separately required by the Librarian gate.
- Render lists one available PostgreSQL resource in the workspace: `greenco-concierge-db`, database name `greenco_concierge_db`, resource ID `dpg-dc8464h5efls73a8u210-a`, region Ohio. This establishes the candidate resource metadata, **not** proof that the Clone's current `DATABASE_URL` points to it.
- The Render read-only SQL connector could not connect because the database external IP allowlist is empty. No allowlist entry was added. Same-region Render services should use the database's internal connection route; obtain/attest the internal host through the Render-managed connection configuration, not by opening external access.
- No environment variables or credentials were changed. No database writes, schema changes, Matrix writes, or Connection Checker gate activation occurred.

### Current completion evidence and remaining work
- **Completed:** corrected tester component mapping is present in the live Clone deployment; deployment status is live; health endpoint is returning HTTP 200; prior CI regression, disposable PostgreSQL acceptance, and component auto-connect runs passed.
- **Still open:** live execution of all 13 service-level testers; verified mapping of Clone `DATABASE_URL` to the candidate PostgreSQL resource; explicit four-part database identity attestation; persistent registry write/readback; private ClamAV scanner configuration and EICAR self-test; bounded Connection Checker test with verified session closure.
- Do not mark the live database/registry, scanner, or Connection Checker steps complete until their own evidence is recorded.


## Follow-up reliability fix — 2026-12-10 01:16 UTC

### Concurrent connection-history schema setup
- The latest disposable PostgreSQL acceptance run passed its assertions, but its server log exposed repeated concurrent attempts to create the same greenco_network_connection_log table/index. Under concurrent startup traffic, PostgreSQL reported lock waits, statement timeouts, and deadlocks. The telemetry writer correctly failed open for the application connection and retained queued events, but this noise is a reliability defect and is not being dismissed.
- Corrected component_autoconnect.py to initialize the telemetry table/index once per worker under a process lock and serialize first-use DDL across workers with a PostgreSQL transaction advisory lock. The telemetry statement timeout is now bounded at 10 seconds for this one-time setup. The normal application connection still remains usable if best-effort telemetry fails; failed history events remain queued.
- Added test_connection_history_schema_is_initialized_once_per_worker to assert one table/index initialization, advisory lock ordering, and the bounded timeout.
- Source commit: 4634b231bd7e2e4ddfdfe2975cb3233979887806.
- Regression-test commit: 1194d8c9df6cdec5bf62d9209ac7715054c86368.
- Component auto-connect, security/regression, and disposable PostgreSQL workflows are running against the new revision. Their results are not yet claimed here.
- The independent outside smoke workflow was explicitly triggered by this reconciliation commit. It remains read-only and targets the isolated Clone URL only. Its result will be recorded separately.
- No Render settings were applied, no live Clone deployment was initiated, no Master resources were touched, and no database allowlist, DB-write gate, Matrix gate, or ClamAV safeguard was changed.

### Current testing boundary
- CI/disposable database: latest earlier revision passed; the concurrency correction awaits fresh CI confirmation.
- Live Clone service: remains on its previously verified healthy deployment. The new concurrency correction is source-only until separately authorized and deployed.
- Live DB identity/registry persistence and ClamAV remain blocked by the previously recorded prerequisites. The temporary Connection Checker gate has not been activated.


## Final CI and outside-smoke evidence — 2026-12-10 01:18 UTC

### Connection-history reliability correction verified
- The first corrected revision passed the full regression suite (1,635 tests, 40 skipped, zero failures), including the new single-initialization test, and passed component auto-connect and disposable PostgreSQL acceptance.
- Review of transaction behavior found one additional durability edge case: a caller rollback could undo the first-use DDL after the worker cached the schema as ready. The schema setup now commits its own one-time DDL transaction before setting the readiness flag. The fake connection test asserts that commit occurs exactly once.
- Final source/test revision: 0f093dacb1b60bb13f5f571651b12a71596eca6a.
- Final regression run 48446999825: **success**, 1,635 tests run, 40 skipped, zero failures; the new concurrency/readiness test is explicitly `ok`.
- Final component auto-connect run 48447097467: **success**.
- Final disposable PostgreSQL acceptance run 48447097348: **success**; all six test groups completed successfully (10 + 3 + 5 + 5 + 4 + 2 tests). Its PostgreSQL logs contain no matching deadlock-detected or statement-timeout messages from the connection-history DDL path.
- The KJV acceptance job was skipped because this is the Clone fix branch, not the KJV feature branch.

### Independent outside smoke result
- Explicitly triggered outside smoke run 48446999691 against the live Clone URL.
- Core outside liveness checks all passed: homepage HTTP 200, Clone readiness, local conversation engine, admin API unauthenticated 401, and Connection Checker unauthenticated access blocked with 401.
- The smoke correctly reports Clone readiness label `degraded`, not fully ready. It does not attest the database because the database ping is suppressed until database isolation is verified.
- The run failed the gate-readiness assertion for one specific blocker: **ClamAV scanner must be configured and reachable before gate activation**. No gate session was opened. This is a genuine external test result, not a skipped run.

### Updated status
- Component mapping correction: source fixed; deployed on the previously verified Clone build; CI remains green.
- Telemetry DDL concurrency/readiness: source and regression fix complete; latest full CI and disposable PostgreSQL acceptance green; not yet deployed to live Clone.
- Independent outside liveness: passed; Connection Checker gate readiness: blocked by missing private ClamAV scanner.
- Live Clone database identity, registry persistence, and 13-agent live tester rerun remain unverified because the exact database isolation configuration has not been applied/attested and the internal bearer-authenticated route cannot be invoked from the available Render inspection tools without its credential. No secret was retrieved or exposed.
- Render Blueprint plan exe-dccvp6jl550s73deqjbg remains pending owner approval. It proposes only four environment variables on the existing Clone service, keeps GREENCO_CLONE_DB_ISOLATED=false, and does not touch Master or enable database writes. It has not been applied.
- No Master changes, paid infrastructure, database allowlist changes, DB writes, Matrix writes, external ingestion, or Connection Checker gate activation occurred.

## Remaining items that cannot be marked complete
1. Owner approval to apply the reviewed Clone-only Render configuration plan, followed by deployment and read-only identity attestation.
2. Safe authenticated rerun of all 13 live Clone agent testers and persistent registry verification after separate database-write authorization.
3. Private ClamAV scanner provisioning/configuration and EICAR self-test; this must not be bypassed and no paid service may be created without explicit spending approval.
4. Librarian-owned bounded Connection Checker gate test only after the database and scanner prerequisites pass; verify transfer completion, registration/audit, automatic sealing, and closed session.
