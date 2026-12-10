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


## Live deployment, data-flow and containment audit — 2026-12-10 01:27 UTC

### Current Clone deployment
- Clone deployment `dep-dccvsb0u01pc73e67nfg` is **live** on the isolated Clone service. Render recorded `deploy_ended: succeeded`; startup logs show the application routes active and repeated `/health` HTTP 200 responses.
- The runtime explicitly reports Clone-only mode: Master-directed worker and shared auto-connect are held disabled. Master remains suspended and untouched.
- The Clone service remains on the feature branch with auto-deploy disabled.
- The four reviewed Clone database identity variables are now present by name. `GREENCO_CLONE_DB_ISOLATED=false`; no database writes are enabled.

### Data-flow map and privacy findings
1. **Clone web ingress:** Render currently lists the Clone web service inbound allowlist as `0.0.0.0/0` (“everywhere”). This means the web endpoint is internet-reachable. It is not evidence that records were accessed or exported. The prior outside smoke verified unauthenticated admin and Connection Checker requests return HTTP 401. No inbound restriction was changed because a safe owner-only allowlist address/route has not been established.
2. **PostgreSQL / Matrix:** the Clone Blueprint explicitly links `DATABASE_URL` to the existing Render resource `greenco-concierge-db` (resource `dpg-dc8464h5efls73a8u210-a`, database `greenco_concierge_db`). Its external IP allowlist remains empty. The Master service also has a `DATABASE_URL` key, but Render's environment inventory exposes key names only; its value/target cannot be compared here. Therefore Master/database separation is **not proven**. No writes or external allowlist changes were made.
3. **Read-only DB identity diagnostic:** the latest protected Clone diagnostic passed. It used a bounded read-only transaction, verified the configured database hostname and `current_database()` against the owner-configured Clone host/name, confirmed the six required audit/knowledge tables, and recorded no DDL, DML, or Matrix mutation. This proves the protected diagnostic connection only; it does not grant normal Matrix access.
4. **Librarian retrieval:** the latest Evolver-to-Librarian diagnostic failed closed with `matrix_access_not_verified`; PostgreSQL retrieval was not attempted. Source inspection confirms the current knowledge draw requires both Matrix gates and `database.database_writes_enabled()`. Because the Clone DB-write/isolation flag is deliberately false, normal Matrix retrieval and proposals remain disabled. Do not flip the flag to true against the existing database until the resource is proven Clone-dedicated or a least-privilege Matrix-only read role/path is established. This is a real outstanding blocker, not a test failure to bypass.
5. **Video worker:** the Clone has a configured HTTPS/HMAC connection to a separate Render service `greenco-video-evolution-test` (`srv-dcbnas6tlv9c738087kg`), which is also internet-reachable. The client sends a bounded work-order ID, project ID, scene manifest and render profile; the worker requires a timestamped HMAC and signs its response. The latest Clone-to-worker smoke passed at 2026-12-10 01:21:38 UTC using the hard-coded synthetic `clone-smoke` sample and two bundled scene assets; result was quality-passed and `published=false`. The worker's own synthetic FFmpeg smoke also passed. No user records or user media were used in these smoke tests. This is nevertheless a separate service boundary and must be included in eventual Render retirement.
6. **External model provider:** source contains an OpenAI Responses API adapter, but it rejects non-public data and requires explicit per-request provider-processing approval and cost approval. It sets `store=false`, rejects redirects, and does not execute or deploy generated code. Clone environment-key inventory contains neither `OPENAI_API_KEY` nor `OPENAI_MODEL`, so the provider is not configured on this Clone deployment.
7. **Owner OAuth/email:** startup audit reports Google owner authentication unconfigured, zero authorized owners, and no Google client ID/secret/redirect URI or owner-session secret. No configured Google OAuth flow was evidenced.
8. **Uploads / malware scan:** Clone has no `CLAMD_HOST` or `CLAMD_PORT` key and no dedicated ClamAV service was found. Upload handling remains fail-closed; Connection Checker gate remains closed. No EICAR test can pass until a private scanner is configured.
9. **Secrets/logging:** inspected application diagnostics record only configuration-presence booleans/error codes, not secret values. No secret was retrieved or written into this reconciliation record.

### Latest test evidence
- Final source/test commit `0f093dacb1b60bb13f5f571651b12a71596eca6a`: regression workflow `48447101514` **success**; 1,635 tests, 40 skipped, zero failures. Component auto-connect workflow `48447097467` **success**. Disposable PostgreSQL acceptance `48447097348` **success** across all six test groups.
- The outside-smoke workflow for that code commit was **skipped** by the workflow condition; the previous outside smoke remains the latest independent external evidence and failed the ClamAV gate prerequisite.
- Latest Clone internal audit at 2026-12-10 01:21:15 UTC: offline suite 15/15 passed, 10/10 fake-adapter simulations passed, 139 source modules discovered and parsed, 13 service-level testers initialized/ready, and no tester failures recorded in that audit. Overall recovery remains **degraded** because 35 source modules are unclassified by the test-domain inventory. This audit is not proof that the authenticated 13-agent test endpoint was executed end-to-end.
- Latest protected read-only DB diagnostic passed as described above.
- Latest signed Clone-to-video-worker synthetic smoke passed; it did not publish.
- The knowledge bootstrap evidence from 2026-12-09 recorded 12/12 agent drawpoint probes passing, 21/21 subject retrieval checks passing, 56 catalog files, zero missing/unsupported/uncategorized files, and taxonomy counts of 80 categories, 20 domains and 160 subcategories. This predates the current DB-write-disabled deployment and must not be represented as current live Matrix retrieval.

### Security conclusion
- Reviewed test evidence shows the video-worker smoke used synthetic assets and was unpublished; the OpenAI model provider is not configured; Google owner OAuth is unconfigured; uploads are blocked without ClamAV; PostgreSQL external access remains blocked; and unauthenticated admin/Connection Checker endpoints returned 401 in the prior outside smoke.
- **No evidence of private-record export was found in the reviewed diagnostics. This is not a guarantee that no access occurred.** The Clone and video-worker web services are internet-reachable, request-log evidence was not available in the queried Render log view, and the Master/database target comparison is unresolved. Keep sensitive operations gated.

### Updated open items — must remain open
1. Establish whether the existing PostgreSQL resource is shared with Master or other services. If it is shared, create/approve a Clone-dedicated database or a least-privilege Matrix-only read role before enabling any Clone Matrix retrieval. Do not enable database writes to clear this blocker.
2. Resolve the read-only Librarian retrieval path under verified database identity/isolation; rerun agent drawpoint tests and verify each agent receives approved Matrix content with provenance.
3. Restrict public ingress for Clone and the video worker to an approved owner/internal route without locking out required testing. Do not claim the service is private while its allowlist remains `0.0.0.0/0`.
4. Execute the authenticated 13-agent live tester suite through an authorized path; initialization/readiness alone is not a completed suite.
5. Configure a private ClamAV scanner without unapproved spending; run the EICAR detection test; only then perform a bounded Librarian-owned Connection Checker lifecycle test and verify automatic sealing.
6. Classify and add meaningful coverage for the 35 unclassified source modules; do not clear the degraded status by merely relabeling them.
7. Once the internal replacement is live and independently verified, remove the temporary Render Blueprint/configuration, Clone service, video worker and temporary access. Preserve source, Matrix data, agent configurations and logs during migration.


## Expanded traceability and Matrix read-only boundary — 2026-12-10 01:40 UTC

### Source and outbound-flow tracing implemented in the feature branch
- Added `clone_data_flow_audit.py`, a static AST inventory of Python outbound integration surfaces. It records source path, line, connector call, URL host, and environment-variable **names only**. It does not read environment values, import project modules, execute source, resolve DNS, connect to services, or access databases.
- The scanner covers HTTP clients, urllib, sockets, SMTP, PostgreSQL, Redis, and related connectors. It explicitly reports limitations: static source inspection is not runtime network telemetry and can miss dynamically assembled calls.
- Integrated the scanner into `internal_test_system.build_system_assessment` and its offline suite so each assessment carries the outbound surface inventory and safety assertions.
- Added unit tests for HTTPS and SMTP sink discovery, environment-key name discovery/redaction, parse errors, excluded test sources, and no-side-effect guarantees.
- Added explicit domain mappings for every source path listed as unclassified by the latest live audit, including the Master-control boundary. These mappings are taxonomy classifications only; they do not claim that those modules have passed runtime tests.
- Registered the data-flow audit as a Clone test component.
- Source-domain classification test now asserts no source module remains unclassified. This test awaits the current regression workflow result.

### Librarian read-only access corrected in source
- Found a design defect: agent retrieval previously depended on `database_writes_enabled()`, and Matrix `search()` called `ensure_schema()`, which can run DDL. That meant read-only retrieval was coupled to the write gate.
- Added a separate `GREENCO_CLONE_MATRIX_READONLY_DATABASE_URL` connection path. It never falls back to `DATABASE_URL`.
- The dedicated reader requires Clone service identity, owner approval, both Matrix enable/isolation flags, exact configured database host/name, and a dedicated reader URL.
- Before yielding a connection, the code checks the PostgreSQL role is not superuser, database/role creator, replication, or RLS-bypass; owns no application objects; has no table write privileges; has no schema CREATE privileges; and has SELECT on exactly these four tables: `public.knowledge_sources`, `public.knowledge_documents`, `public.knowledge_chunks`, and `public.knowledge_jurisdictions`. Any extra readable table (including member/account tables) fails closed.
- Matrix `search()`, `verify_schema()` by default, and `matrix_connection_check()` now use that dedicated read-only role and do not run DDL. The Librarian draw checks the reader gate, not the database-write flag.
- The Connection Checker ingestion path explicitly requests writable schema verification and still requires `database_writes_enabled()`; it cannot use the read-only role to ingest or modify Matrix.
- `GREENCO_CLONE_DB_ISOLATED` remains false in the live Clone. No database write gate was enabled, no role or credential was created, and no new environment secret was installed.
- A live reader URL and PostgreSQL role with exactly those grants are still required before the Librarian can retrieve. The existing Render SQL tool is read-only, so it cannot create that role or grants. The existing database resource's sharing status with Master also remains unresolved; a dedicated Clone database is the stronger isolation option if the underlying data is shared.

### Current CI state
- Earlier disposable PostgreSQL acceptance exposed two expected test assumptions that needed updating after the reader separation: the bounded ingestion gate should use the verified writable disposable database, while agent retrieval should use the strict reader role. The source now explicitly separates those paths.
- Latest branch commits are undergoing regression and disposable-PostgreSQL acceptance. Do not claim these latest changes passed until the workflow runs finish.
- Latest Clone deployment remains on the prior live commit. These new code changes have **not** been deployed to Render.
- Master service remains suspended and untouched. No change to public ingress, database allowlists, credentials, external services, paid infrastructure, or gate state was made.


## Final privacy hardening and current verification — 2026-12-10 01:46 UTC

### Video-worker egress minimization
- The Clone-to-video-worker client now requires explicit per-job external-processing approval and a data-sensitivity label of `synthetic` or `public`.
- It validates the work-order/project identifiers and accepts only a minimal scene manifest with exactly `image_path`, `duration_seconds`, and `usage_rights_confirmed`. Asset names must be safe staged filenames (not paths or URLs); arbitrary metadata, free-form content, private-record fields, and unconfirmed-rights assets are rejected before network I/O.
- The synthetic connection smoke explicitly marks its data synthetic and approved. Added regression tests prove private/unapproved payloads, unsafe paths, URLs, extra record fields, and missing rights confirmation do not call the worker.
- Existing model-provider adapter still requires per-request provider-processing approval, cost approval, and public-only data. No provider credentials are configured on Clone.
- Email delivery still requires member confirmation, recipient-specific access grant, and cost approval. SMTP delivery credentials are not configured.
- Matrix retrieval now filters to `approved_storage`, `public_domain`, or `internal` source licenses in addition to active documents and approved review status.

### Verified source and test evidence
- Current source inventory: 140 Python source files; 30 registered test components; 35 explicit domain overrides; zero remaining unclassified modules. This is a source taxonomy result, not a statement that every module has an individual test.
- Full regression workflow on commit `a323d4dc665115e9931d6dfcc9b3f882c3889f5b`: **success**, 1,645 tests, 40 skipped, zero failures.
- Disposable PostgreSQL acceptance on the same commit: **success**.
- Component auto-connect on the same commit: **success**.
- External smoke workflow for that commit was skipped by its commit-message condition; a new read-only outside smoke is still required after the Clone deployment finishes.
- Portable Clone runtime manifest now includes the data-flow scanner and its tests; the bundle-import regression passed on the latest successful run.

### Deployment and live boundary
- Manual Clone-only deploy `dep-dcd093pksfps73bc8o90` was triggered for commit `a323d4dc665115e9931d6dfcc9b3f882c3889f5b`; it is still in `build_in_progress` at the time of this record. Do not claim it is live until Render records deploy success and the health/startup checks pass.
- No Master deploy, database writes, new credentials, database role creation, public database allowlist changes, or paid infrastructure were performed.
- Clone and video-worker service inbound IP allowlists still read `0.0.0.0/0`. The available Render management actions do not expose an IP-allowlist update operation. Treat both as internet-reachable until an owner-only network boundary is configured.
- The live Clone still lacks `GREENCO_CLONE_MATRIX_READONLY_DATABASE_URL`. The Librarian therefore remains fail-closed until a dedicated role/connection is provisioned and verified. The Render SQL connector is read-only and cannot create that role. Do not use the general `DATABASE_URL` as a substitute.


- Post-deployment read-only outside smoke was requested after deployment `dep-dcd093pksfps73bc8o90` went live; its workflow result will be recorded separately.


## Further egress and database-boundary hardening — 2026-12-10 02:01 UTC

### Newly found database bypass closed
- The static/runtime audit found `complaint_reporting.py` opened `DATABASE_URL` directly with `psycopg.connect`, bypassing the Clone database-write/isolation gate.
- Replaced that path with `database.connection()`, which requires the verified Clone write gate and owner-configured host/database identity. Complaint intake, evidence, and audit storage now fail closed while `GREENCO_CLONE_DB_ISOLATED=false`.
- Added a unit test proving complaint reporting cannot open a connection while the gate is closed. Updated disposable PostgreSQL persistence tests to enable the gate only for the isolated disposable test database.

### Federation egress closed by default on Clone
- The federation worker could send signed messages to owner-approved external peers. Its database queue already depended on the guarded database path, but a separate egress guard is now explicit.
- On the Clone service, `deliver_one` and `poll_peer_replies` return `clone_federation_egress_disabled` before claiming queue work or resolving peers unless both `GREENCO_CLONE_FEDERATION_EGRESS_ENABLED=true` and owner approval are present.
- Clone Render environment inventory contains no federation worker enable flag or peer-token keys. No separate federation worker service was found. Master remains suspended.
- Added tests proving Clone delivery and reply polling do not touch the queue or peer provider when egress is disabled.

### Connected service inventory
- Master web service: suspended; environment keys include its own admin/database/owner-auth configuration; no deployment or setting changed.
- Clone web service: temporary test deployment; internet-reachable inbound allowlist remains `0.0.0.0/0`.
- Video worker: separate internet-reachable service in the same Render workspace; environment keys are limited to asset/output roots and its HMAC worker secret; no database URL or federation token keys. Clone requests are now restricted to explicitly approved synthetic/public minimal manifests.
- Ghost Space: public static site with no environment variables; no server-side database or secret connection was found.
- No separate federation worker service was found.

### Other source-level egress classification
- Clone self-API/MCP bridge calls return to the Clone's own HTTPS endpoint, use the Clone interface/MCP tokens, and explicitly have no Master fallback. This is self-service traffic, not a third-party provider.
- Frankfurter is used only for reference FX rates; the outbound request contains the three-letter currency pair, not the amount or customer/account records. The commercial market-data feed remains unconfigured.
- OpenAI model gateway and IP-guard provider are not configured on Clone (credentials absent).
- Google owner OAuth is not configured; SMTP delivery is not configured; ClamAV is not configured.
- Optional system-monitor network probes are disabled because the monitor targets are not configured and the Clone database-write gate is off.
- KJV and SBA/IRS seed scripts are explicit manual commands, not application-startup tasks.

### Latest CI and deployment
- Regression workflow for commit `54edc2e93be288796675e4921bfd132fed8e24cf`: **success**, 1,651 tests run.
- Disposable PostgreSQL acceptance: **success**.
- Component auto-connect: **success**.
- Manual Clone-only deployment `dep-dcd0frvavr4c73a4r620` is building the same commit; startup data-flow report and external sensitive-route smoke are pending deployment completion.
- No database writes, new credentials, DB role creation, public DB allowlist changes, paid infrastructure, or Master changes occurred.


- Post-deployment read-only external smoke requested against live Clone deployment `dep-dcd0frvavr4c73a4r620`, including unauthenticated checks across sensitive admin, Clone-interface, and member-data routes.


- Repeat read-only external smoke requested after tightening the member-route 503 handling and adding unauthenticated POST checks; the previous run failed only because it treated the member service's generic unavailable response as an exposure.


- Third read-only external smoke requested after applying the same exact generic-unavailable response check to sensitive POST routes; no authenticated payloads or credentials are sent.


- Fourth read-only outside smoke requested after adding the exact generic task-storage 503 response to the safe fail-closed allowlist; it continues to reject any non-generic or data-bearing response.


## Runtime outbound inventory — live Clone, 2026-12-10 02:02 UTC

### Startup audit evidence
- The live Clone emitted `GREENCO_CLONE_DATA_FLOW_AUDIT` after deployment `dep-dcd0frvavr4c73a4r620`.
- Runtime scanner result: **146 Python source files**, **31 outbound integration surfaces**, source inventory complete, zero unclassified modules.
- The static scanner itself performed no network access, database access, or source execution and did not emit secret values. Separately, the owner-approved database diagnostic performed bounded catalog-only SELECTs; it performed no DDL/DML and did not read customer records.
- This report is a source/configuration trace plus a bounded database identity check; it is not a packet capture or proof that every optional code path has run.

### Runtime configuration and actual destinations
- **Clone PostgreSQL:** expected database `greenco_concierge_db`, Render resource `dpg-dc8464h5efls73a8u210-a`; URL host/name attestation passed. Normal writes remain disabled. The Matrix read-only URL is absent and Matrix reader gate is false.
- **Video worker:** configured host `greenco-video-evolution-test.onrender.com`; HMAC-protected separate service. Client now permits only explicitly approved synthetic/public minimal staged-asset manifests. The synthetic smoke job was quality-passed and unpublished.
- **Clone self API:** `greenco-concierge-evolution-test.onrender.com`; Clone interface/MCP tokens are configured, and the client explicitly has no Master fallback. This is a call back to the Clone's own service, not a third-party provider.
- **OpenAI model gateway:** credentials not configured; usage flag false.
- **IP guard/OpenAI:** not configured; usage flag false.
- **Google owner OAuth:** not configured.
- **SMTP/email:** not configured.
- **ClamAV:** not configured; upload/gate path remains closed.
- **Federation:** worker flag false, Clone federation egress false, zero federation token keys.
- **Complaint reporting:** database write gate false and encryption key absent; its direct-connection bypass has been removed.
- **System monitor:** disabled; no network targets configured.
- **Public FX reference:** `api.frankfurter.dev`; request scope is currency-pair codes only, not amounts, account details, or customer records. Commercial market-data feed is not configured.
- **Seed scripts:** KJV and SBA/IRS download scripts are manual-only and do not run at application startup.
- **Hugging Face:** the application route is a browser redirect to the project profile; it does not upload Clone records.

### Remaining network and data boundaries
- Clone and video-worker inbound IP allowlists still show `0.0.0.0/0`; sensitive routes must continue to enforce authentication. No Render allowlist mutation tool is available in this connection.
- Master is suspended and untouched. The Clone's PostgreSQL target is attested by host/name, but the available Render service metadata does not disclose whether Master uses the same database resource. Do not enable Matrix reads or writes until that sharing question is resolved and the role-privilege diagnostic passes.
- The latest code now checks the existing database login's PostgreSQL role flags, readable tables, writable privileges, object ownership, and schema CREATE rights. Its new live result will be recorded after the next Clone deployment; until then the dedicated Matrix reader remains required.


## Post-deployment external privacy smoke — 2026-12-10 02:12 UTC

- External smoke run on the live Clone: **success** as a read-only, fail-closed test.
- Passed: homepage HTTP 200, local Clone status/readiness, local conversation engine, Connection Checker unauthenticated access blocked (401), all 18 sensitive GET routes blocked/not found or returned only their exact generic unavailable error, and all 7 sensitive POST routes blocked or returned only their exact generic unavailable error.
- No authentication credentials were sent; no user/member record was returned. Member routes returned generic 503 responses because their database-backed services are unavailable behind the disabled Clone write gate. The smoke validates the exact error body and rejects any extra fields or unexpected error text.
- Connection Checker state: `blocked_fail_closed`; `gate_activated=false`; prerequisites **not** passed. Blockers remain database identity/isolation attestation for the gate and missing private ClamAV scanner. This is a passing fail-closed security test, **not** a gate-readiness pass.
- Clone readiness label remains `degraded`; do not mark the Clone release-ready.
