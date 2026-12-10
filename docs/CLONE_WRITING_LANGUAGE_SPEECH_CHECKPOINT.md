# Clone Writing, Language, and Speech Capability Checkpoint

Date: 2026-12-08
Work order: G-LANG-2026-12-08-001
Scope: isolated Clone Concierge only
Feature branch: `feature/clone-universal-language-writing-speech-2026-12-08`
Parent: PR #160 head `66e3a6f4c40ddbf8fff81aec24211c9848e18b33`

## Objective

Give all eleven Clone-owned agents a common foundation for readable writing, human-language reference, programming-language literacy, evidence summaries, task handoffs, and optional speech interaction. Keep the Master Concierge and its database outside scope.

## Implemented in source

- Added `greenco_agent_communication.py` with an explicit eleven-agent Clone roster, shared communication capabilities, and plain-language templates for operating notes, decision summaries, and handoffs.
- The memory-note contract stores conclusions, evidence, assumptions, confidence, unresolved questions, and next steps. It explicitly excludes private chain-of-thought and keeps source code in separate code artifacts.
- Added unit tests for all eleven Clone identities, exclusion of Master-bound identities, readable notes, handoffs, and code-fence rejection in memory-note fields.
- Integrated the communication standard into Clone self-reporting: the eleven Clone agents receive shared writing capabilities in their registry metadata, and their status/evolution notes gain a readable summary. Code-fenced reports are replaced with a plain-language fallback. Existing agent capabilities and availability are preserved when the registry profile needs a one-time capability update.
- Added a Clone-only human-readable reasoning memory summary to the reasoning core response. It records the conclusion, evidence references, assumptions, uncertainty, and next step; the reasoning core explicitly does not persist it itself.
- Expanded the curated draft catalog to 36 profiles: 29 human-language locales (including English US/UK, Spanish ES/MX, Portuguese BR/PT, Simplified/Traditional Chinese, Arabic, Hindi, Japanese, Korean, and additional languages), plus Python, JavaScript/ECMAScript, HTML, CSS, SQL/PostgreSQL, JSON, and Markdown. All remain draft-only; greeting examples require native-speaker review.
- Added an idempotent opt-in catalog loader. It creates draft packages only; it does not release packages or start rollouts.
- Added five internal library references covering writing, human language, programming languages, speech accessibility, and acceptance tests.
- Added seven official language/localization source pointers to the existing external source manifest. All remain `link_only`, `pending`, and `content_stored=false`; no external bodies were downloaded.
- Added an authenticated-by-service-boundary-free, read-only Clone capability inventory endpoint and included capability metadata in Clone command responses.
- Added optional browser-native speech input and speech output controls to the Clone widget. Recognition is one-shot, requires a user click, and leaves the text for review. Microphone permission is enabled only for the same-origin Clone widget; camera and geolocation remain disabled there. Text input/output remains available when speech is unsupported or fails.
- Extended the Clone interface smoke test to check the eleven-agent communication roster, Master-bound exclusion, speech controls, and typed fallback.

## Verification state

- Source files and tests are committed to this feature branch. The catalog contains 36 unique package IDs (29 human-language locale profiles and 7 programming/markup/data profiles); the loader limit and idempotency test were updated accordingly. These are curated reference profiles, not proof of translation fluency or runtime installation.
- Self-report integration is source-level only; registry/log writes have not been run against any database.
- GitHub Actions and browser smoke tests must run against the exact PR head. The exact-head PR #160 security/regression and CodeQL workflows are currently queued; the language feature branch still needs its own exact-head CI run after PR #160 is integrated.
- No production or Clone deployment was performed.
- No database connection string or secret was read.
- No database query, write, migration, Matrix indexing, or package rollout was performed.
- The Clone database identity remains unverified. Durable shared language-package storage, memory writes, and agent installation acknowledgements remain blocked until the Clone-only database boundary is independently proven.
- Speech behavior remains unverified on real iOS Safari and other supported browsers; unsupported browsers retain typed messaging.

## Required next acceptance steps

1. Pass exact-head regression, security, and browser checks.
2. Merge PR #160 first to establish the strict Clone-only operating-log/tester boundary.
3. Rebase or retarget this feature after PR #160 is merged; resolve conflicts without losing the Clone isolation patch.
4. Verify the Clone database resource identity without inspecting or querying the Master database.
5. Implement a durable Clone-only language registry adapter and append-only communication/memory-note write path.
6. Index the internal language library in bounded batches only after database identity is proven; verify source count, chunk count, rights status, and retrieval quality.
7. Deliver packages to the eleven Clone agents in small batches; require per-agent installation acknowledgements and role-appropriate competency tests.
8. Test speech on iOS Safari, desktop Safari, Chrome, and Firefox. Keep the typed path as the fallback.
9. Only then consider a Clone-only deployment and runtime acceptance.

## Completion rule

A source file or package existing in the repository is not proof that agents have received, installed, or learned it. Report per-agent readiness only from runtime acknowledgements and passing competency evidence.


## Follow-up findings — 2026-12-08

- Expanded the draft language catalog to 36 unique packages: 29 human-language locale profiles and 7 programming/markup/data profiles. The catalog loader cap is now 40 and the idempotency test expects 36. Static structural validation passed for all 36 package records; the Python unit tests have not yet been executed.
- Updated the language-library README and human-language foundations guide to state the locale coverage and native-speaker review requirement.
- The feature branch head is now `83ec58573f8f7f0e7757150321553b64f76a95c2`.
- Render clone service remains live on the older `fix/librarian-retrieval-observability-and-gap-gating` branch, not this language feature branch. Auto-deploy is disabled.
- Latest clone startup diagnostics showed 13/13 knowledge draw-point checks and 21/21 subject-retrieval checks passing, and indexed 45 documents / 302 chunks. The 13-agent diagnostic roster included `greenco-master-control` and `greenco-coordination-ai`; this is not proof of active Master control, but it means the live service has not yet demonstrated the strict Clone-only roster enforced by PR #160.
- PR #160 remains open; its regression/security and CodeQL workflows were queued at the last check. Do not merge or deploy the language branch until exact-head CI passes and the strict isolation changes are integrated.
- Render lists one Postgres resource named `greenco-concierge-db`. The Clone service has a `DATABASE_URL` key, but the target identity has not been independently proven separate from the suspended Master service. The existing startup indexing appears to have written to the configured Matrix; this continuation performed no database writes, migrations, language indexing, or package rollout.
- Durable language registry persistence, shared memory-note writes, agent installation acknowledgements, and per-agent competency tests remain blocked until the Clone-only database boundary is proven. Speech remains browser-native and unverified on real devices; typed messaging is the fallback.


### Locale acceptance coverage added — 2026-12-08

- Added a catalog unit test covering 29 unique human-language locale tags, native-speaker review flags, draft-only lifecycle state, and right-to-left locale coverage.
- The test exposed one inconsistent English baseline profile; it has now been updated to carry the same explicit review gate as the other human-language profiles.
- Latest language feature branch head: `f41db352b989b91fb699b86ba736d9b6adf16aea`.
- The catalog's structural invariants were rechecked after the correction. These are source-level checks only; the Python unit test suite has not been executed in a runner.
- PR #160 security/regression and CodeQL checks remain queued at the latest check. Do not merge or deploy until those exact-head checks complete successfully.


### Operational writing playbook — 2026-12-08

- Added `knowledge/languages/writing-and-language-workflows.md`, a human-readable playbook covering drafting, editing, rewriting, summarization, explanation, translation, localization, research synthesis, technical/business documents, correspondence, agent handoffs, and memory notes.
- The playbook defines intake interpretation, preservation rules, document structures, quality review, human-readable reporting, and a clear boundary between reference instructions and actual model capability.
- Added the playbook to the language-library README index.
- The Clone communication contract already defines eleven Clone-owned agent IDs and plain-language writing capabilities. It provides readable operating notes, auditable reasoning summaries (conclusion/evidence/assumptions/confidence/unresolved/next step), and task handoffs. It explicitly excludes private chain-of-thought and rejects code-fenced content in memory/report fields.
- These are committed source and knowledge assets. They are not yet installed into the running service, indexed in the live Matrix, or acknowledged by the eleven agents. No database writes or deployment were performed.
- Latest feature branch head after playbook/index updates: `95dcca8542cd1055e9a88d26ab05a2a8eb3198f0`.


### Concierge communications bridge integration — 2026-12-08

- Extended the authenticated Clone MCP bridge with a read-only `agent_communication_capabilities` tool. It verifies the Clone service identity and `master_concierge_connected=false` before retrieving the 11-agent communication contract.
- Added an allowlisted document key for `knowledge/languages/writing-and-language-workflows.md`, so the concierge interface can retrieve the actual human-readable operating playbook rather than relying on code-only status reports.
- Corrected the bridge operating-log allowlist: the Master Control and Master-bound Coordination AI identities are excluded. The allowed 13 streams are the 11 Clone agent streams plus the two Clone support streams. The agent tester count is 11, not 13.
- Added regression tests for Master-stream rejection, allowlist schema, 11-agent communication capability retrieval, and access to the writing/language playbook. The bridge test file now contains 20 test methods.
- Source commits on this feature branch: `2854ef6967a36fd6b7de6aec422d566dcefc9238` (MCP log isolation), `b0bc121025978a941cf087836c02bcabf7498c6a` (MCP isolation tests), `fc23ec399129614332f4abb53ae5cf3fece020eb` (communication capability and playbook tools), and `6d1b01d899a9a9f610548a44316351773bf1164c` (bridge tests).
- This is source-level integration only. The feature branch is not deployed; Render still serves the older operational branch with auto-deploy disabled. Exact-head CI has not yet been demonstrated as passing, and these unit tests have not been run locally in this session.
- The Clone Matrix still uses the existing shared, unscoped knowledge-table names. Render exposes one Postgres resource and does not expose the secret `DATABASE_URL` target through the available metadata. Therefore durable Matrix writes, schema changes, indexing, and package rollout remain blocked; do not mistake the new MCP reader or source files for durable Matrix installation.
- Next completion gate: prove the Clone database boundary without querying the Master service or database; then add a Clone-only durable registry and append-only memory/log write path, run exact-head regression and CodeQL checks, deploy only the Clone branch, and verify saved records by reading them back.


### Final communications hardening and CI wiring — 2026-12-08

- Tightened the MCP capability reader to verify the exact unique 11-agent roster against `greenco_agent_communication.CLONE_AGENT_IDS`, not merely the number of returned entries.
- Expanded the MCP bridge tests to cover the exact roster, Master-bound identity rejection, the 13-stream Clone log allowlist, and approved access to the writing/language workflow manual.
- Updated browser-smoke workflow pull-request filters so PRs targeting `fix/librarian-retrieval-observability-and-gap-gating` actually run the browser acceptance suite.
- Latest commits: `1d1c9934a68200da509fdbc288a0af335039dbce` (exact roster enforcement) and `d17c69103232473a18c1f467f0ae0d7ea6cc3c27` (roster regression tests). Browser workflow trigger change: `2777b23d1f5330f2197764d90ba110ed6db33959`.
- Pull request #161 now has regression, CodeQL, and browser-smoke workflows queued/pending on its prior head; the latest commits will cause another exact-head validation cycle. No passing result is claimed until the new head's checks complete.
- Communications source integration is now represented in the concierge MCP tool surface, but runtime delivery, model-backed generation, durable Matrix memory, and per-agent acknowledgements remain unverified.


### Consent-gated model writing integrated — 2026-12-08

- Added a shared `generate_agent_writing` adapter to the Clone communication module. All 11 Clone agents can request drafts, edits, rewrites, summaries, explanations, translations, localization, technical documents, and business documents through the same interface.
- Added an authenticated HTTPS-only Clone endpoint at `/api/clone-interface/writing/generate` and an MCP tool with a strict 11-agent allowlist.
- External model processing is opt-in per request. The request must identify content as public and explicitly approve both external provider processing and model usage cost. Private/sensitive content is rejected before any provider call.
- The output is non-persistent, never executed or deployed, and marked for human review. The route reports a safe unavailable response if provider credentials/model configuration are missing.
- Added unit tests covering all 11 agents, provider consent, cost consent, sensitive-data rejection, Master identity rejection, supported operations, and non-persistent output. Added MCP tests for consent gating and Clone identity checks, plus a local smoke check proving a no-consent request is rejected before provider use.
- Latest source commits: `bd5451ad48d297600cf5332eee923a306e6bf213` (writer), `7a13eea0da281a090a5817b8b6f90a157257a3eb` (authenticated endpoint), `9dc32d36d7c15827a40958941bf756f0c51fce24` (provider readiness status), `80fbfcf98a47a8a43efef94431d5b7485a0f530e` (MCP writing tool), `d60a384de60dac654ebc70f9f7cddf3314d51ce1` (MCP tests), `d4bb23080503ccf36a632b318a026ca99b2b8788` (prompt formatting), and `3d14412625dfb9d1ae45f88c65a0d0f7acf313fc` (no-consent smoke test).
- This adds a real model-backed writing path to the program source, but does not establish that provider credentials are configured on Render or that any model call has been made. No provider request or charge was made in this work.
- Model-backed writing remains conditional on owner-configured provider credentials, the owner-controlled `MODEL_USAGE_ENABLED` setting, and explicit per-request approval. The current Render environment key inventory did not show `OPENAI_API_KEY` or `OPENAI_MODEL`; linked environment-group values are not visible through the available metadata, so provider readiness remains unverified.
- The Clone chat's ordinary default path remains local and typed; the new writer is an explicit separate capability. No automatic external processing, data retention, or silent fallback to a paid model occurs.


### Bounded language-library access via Clone MCP — 2026-12-08

- Added `read_language_catalog` to the Clone MCP bridge. It returns up to 10 records per request, supports separate human-locale and technical-language groups, preserves the draft-only lifecycle status, and explicitly reports that runtime fluency is not proven.
- Added approved read-only document keys for human-language foundations, programming-language foundations, the technical-writing style guide, and the language acceptance-test catalog.
- Added regression tests for the 29 human-locale total, 7 technical profiles, bounded pagination, draft-only status, and the new document allowlist.
- This makes the full source library available to the Clone's MCP interface in small, controlled reads. It is not a substitute for indexing those assets into the durable Matrix.
- Language library access remains source-backed until the Clone Matrix write boundary is verified and the librarian performs a bounded index with read-back verification.
- New commits: `1b01cda408168888fba870b97bcf5a95843af44a` (paged library MCP tool) and `913125bb4a6c5f5b253e53bad6a3a83012198ee2` (catalog paging and document tests).


### Matrix library staging and source provenance — 2026-12-08

- Confirmed the existing Matrix indexer scans supported files recursively beneath `knowledge/`, not just `knowledge/developer/`. The language documents therefore fall within its scan scope.
- Added `knowledge/languages/catalog-overview.md` and a complete structured copy at `knowledge/languages/clone-language-catalog.json` (all 36 packages, examples, conformance tests, provenance, and compatibility fields). The README now indexes both.
- Updated Matrix source provenance generation to use the deployed `RENDER_GIT_BRANCH` and `RENDER_GIT_COMMIT` when available, instead of always linking to `main`. Added unit tests for branch/commit URLs and safe local fallback.
- Added a regression test confirming the Matrix-indexable JSON copy matches the canonical catalog exactly and remains draft-only.
- These assets are staged for the Librarian's existing Matrix indexing workflow. No Matrix write or indexing run has occurred. The live database target must be verified before the Librarian's `index_local_library` operation is allowed.
- New commits: `ed75af35bae5b8d0f4b7937f79684d4d4b1fa6ac` (catalog overview), `57aace44eef700a58b8d6813c9b3235a4f5fdfb1` (structured catalog copy), `4a7169adb1e4e2c2f4aaa13509000b5cc01508c1` (README index), `221e75f3835a0d9270c4af73d158f2e599f86616` (catalog-copy test), `9b3497a0b37570e43e2eaf246841e03854d2a3d8` (branch-aware provenance), and `42b095346364e233cdaef71499fd57c0fa5392b6` (provenance tests).


### Final Clone-only MCP boundary tightening — 2026-12-08

- Removed repository-wide and Master-specific documents from the Clone MCP read allowlist. The only readable documents are the Clone interface/acceptance material, public homepage, and Clone language/writing standards.
- Every language-catalog and document read now verifies the live service ID, Clone identity, and `master_concierge_connected=false` before returning content.
- Updated MCP initialization instructions to require exact Clone identity checks, bounded catalog paging, and explicit public-data/provider-cost consent before model-backed writing. No default model calls are permitted.
- Added tests that assert the exact Clone-owned document allowlist and reject library reads if the live status reports a Master identity.
- New commits: `6bc11540e4b7e15707685df626851787af59b159` and `c308dbc3f7711467cb19519a54f13608fa85e511` (remove Master document entries), `1fbc20bddd6a51c2526b67afcc1709bbab777e2c` (Clone-only document allowlist), `acaab97761fba1476b60256a9f02bf1fb5fd25c2` (allowlist tests), `68ade209e332abdf3fe2abb99213dc298b4eaf16` and `e021c336816b558b5a9037d763d7218b0f1dbb35` (live Clone identity checks and tests), and `25ff137a353fd57d12f7532e6f244f4c66ba0527` (MCP operating instructions).


### Clone Matrix ownership transfer and write isolation — 2026-12-08

- Live Render audit found one managed Postgres resource, `greenco-concierge-db`, in Ohio, on the free plan. The Clone and suspended Master service both have a `DATABASE_URL` key. The secret values are not exposed by Render's safe environment audit, so equality of those values is not asserted.
- The Clone's own startup logs independently confirm successful database connection, Matrix schema readiness, catalog readiness, source metadata registration, research-task registration, and a completed local library-index stage. The same startup report shows successful PostgreSQL retrieval probes for the agent draw points. A separate protected diagnostic explicitly performed read-only checks only; it did not modify Matrix data.
- Render's external read-only SQL connector cannot reach this database while its IP allowlist is empty. No allowlist changes were made and no credentials were exposed.
- Saved `GREENCO_MATRIX_OWNER=clone` on the Clone service and `GREENCO_MATRIX_OWNER=read_only` on the suspended Master service, both with deployment disabled. These settings take effect on each service's next deployment.
- Added a durable singleton `knowledge_matrix_ownership` record to the Matrix schema. On the next Clone bootstrap, the exact Clone service will claim the primary Matrix owner record and write an audit entry recording the prior and new owner service IDs.
- Added a hard writer gate requiring both the exact Clone Render service ID and `GREENCO_MATRIX_OWNER=clone`. Non-owner services may read an existing schema but cannot initialize schema or write Matrix records.
- Applied the same ownership gate to the knowledge catalog (taxonomy changes, document classification, and file registry scans), the external source metadata and research-task bootstrap, and the research queue worker. This closes alternate paths around the Matrix owner gate.
- Restricted the Clone's knowledge draw-point smoke test to the 11 Clone-owned agent IDs. The live pre-transfer bootstrap report had included the two Master-bound identities in its 13-agent draw-point roster; those identities are now excluded from Clone smoke acceptance.
- Added tests for Clone-only writer authorization, non-owner read-only schema checks, ownership transfer/audit recording, catalog write denial, bootstrap owner gating, 11-agent draw-point acceptance, and research-worker owner gating.
- The database schema ownership transfer itself will occur during the first successful Clone deployment of this source, because the Render SQL inspection tool is read-only and blocked by the empty external allowlist. No destructive migration, database deletion, credential rotation, or external allowlist change is required.


### Explicit Matrix claim and read-back interface — 2026-12-08

- Added authenticated Clone-only `POST /api/clone-interface/matrix/claim`. It accepts only an empty JSON object, requires HTTPS and the Clone bearer token, is rate-limited, and invokes the idempotent Clone-owned schema/ownership initializer. It never deletes existing library records.
- Added authenticated Clone-only `GET /api/clone-interface/matrix/status`, which reads ownership metadata without DDL or mutation.
- Added MCP tools `claim_clone_matrix_ownership` (explicit non-destructive write) and `clone_matrix_status` (read-only verification). The bridge validates exact Clone identity, service ID, Master isolation, and the durable owner row.
- The local Clone interface smoke test now claims ownership and reads it back. This provides an acceptance gate for the first deployed startup.
- Added tests for successful claims, Master-owner rejection, read-only status, and MCP identity checks.


## Resume check-in — 2026-12-08

The active assignment remains the Clone-only completion of writing, language, communication, knowledge-library access, readable memory summaries, optional speech, and independent operating logs for all 11 Clone-owned agents. PR #162 contains staged source work; it is not deployed or fully accepted. The latest exact-head CI status observed at this check-in was pending for CodeQL, browser smoke, and regression workflows. Resume by refreshing those checks, reconciling PR #160, then resolving the Clone database-identity gate before any deployment. After authorized deployment, run live acceptance for all 11 agent logs, writing/language/library retrieval, readable memory summaries, and speech/typed fallback. Master remains suspended and out of scope. Do not delete or overwrite project history, operating logs, or this checkpoint. Status: IN PROGRESS; no completion claim.


## Follow-up — 2026-12-10: Clone-only retrieval and database safety gates

- Ported English Language Volume 1, its rights/provenance manifest, operations log, and static acceptance test into this writing/language branch. The volume is staged for local retrieval; it is not live-indexed in Matrix.
- Confirmed the 36-profile language catalog remains draft-only: 29 human-language locale profiles and 7 programming/markup/data profiles. The language registry is still an in-memory prototype; no durable Matrix package registry or per-agent install acknowledgement is claimed.
- The Clone conversation blend now uses a bounded, read-only local Markdown fallback when Matrix is disabled. It reads checked-in reference files only, performs no database connection, no gap-queue write, no external model request, and no persistent memory write. Operational logs and development ledgers are excluded from local reference retrieval.
- Knowledge draw routing now accepts only the eleven Clone-owned agent IDs. Master Concierge, Master Control, and Coordinator identities were removed from the Clone knowledge draw-point catalog; domain defaults now route to Clone-owned agents only. Librarian work requests and draw operations reject Master-bound identities.
- Added separate connection credentials with no fallback to the general `DATABASE_URL`:
  - `GREENCO_MATRIX_READER_DATABASE_URL` — read-only Matrix reader.
  - `GREENCO_MATRIX_WRITER_DATABASE_URL` — narrow Matrix writer.
  - `GREENCO_CLONE_LOG_READER_DATABASE_URL` — read-only Clone operational-log reader.
  - `GREENCO_CLONE_LOG_WRITER_DATABASE_URL` — append-only Clone operational-log writer.
  - `GREENCO_APPROVAL_AUDIT_READER_DATABASE_URL` — separate read-only approval audit lookup for category retirement.
- Matrix and catalog code now use only the dedicated reader/writer connections. The reader checks effective privileges, role escalation, and visibility outside Matrix. The writer checks the exact role identity, Clone service ownership, explicit enablement, public-schema object allowlists, and append-only audit permissions. Runtime Matrix/catalog DDL and ownership transfer are disabled; schema must be provisioned by a reviewed owner-controlled migration.
- The operational log no longer creates tables, triggers, or indexes at runtime. Durable writes require a separately configured Clone log writer, explicit owner enablement, and a one-table append-only grant; reads require a separate read-only log role. Until those credentials exist, self-report events are not claimed durable.
- Research worker and maintenance startup now require both verified Matrix reader and writer roles. No worker is started merely because a feature flag is enabled.
- Category retirement now reads its approval evidence through a separate read-only approval-audit credential. The Matrix writer is not granted access to coordinator/approval tables.
- Added tests for dedicated connection non-fallback, Matrix role privilege boundaries, writer grant allowlists, role escalation, catalog read gates, local fallback scope, Clone-only routing, operational log DDL deferral, and English volume staging. These tests are committed but have not run in CI.
- No new database URL, secret, grant, schema, index, or deployment was created or changed. All new database features fail closed because the required dedicated credentials are not yet configured and the actual Clone database boundary remains unverified.


### 2026-12-10 follow-up — separate credentials and local language fallback

- Matrix now uses only `GREENCO_MATRIX_READER_DATABASE_URL` and `GREENCO_MATRIX_WRITER_DATABASE_URL`; neither path falls back to the general application `DATABASE_URL`. Reader connections start read-only; writer connections are limited by an exact role/grant check. Matrix and catalog runtime schema DDL are disabled.
- Clone operational logs use separate `GREENCO_CLONE_LOG_READER_DATABASE_URL` and `GREENCO_CLONE_LOG_WRITER_DATABASE_URL`. Runtime log DDL is disabled. The reader is read-only; the writer is append-only on the single event table; both are restricted to the eleven Clone agent IDs.
- Category retirement checks approval through `GREENCO_APPROVAL_AUDIT_READER_DATABASE_URL`, separate from the Matrix writer. Without this credential, retirement fails closed.
- The English volume and the checked-in language guide collection are available through a bounded local Markdown fallback while Matrix is unverified. It excludes operational logs and development ledgers and performs no DB, gap queue, external provider, or memory writes.
- All knowledge draw points and Librarian request paths are Clone-only. Master and Coordinator IDs are rejected.
- The 36 language profiles remain draft-only (29 human, 3 programming, 3 markup, 1 data). The language package registry is still in-memory; persistent Matrix package status and per-agent delivery acknowledgements remain open.
- The current PR head is `a4e1425eb66d536a64dd74219333c5279b11501d`; exact-head GitHub Actions returned no pull-request or push runs. Source presence was checked, but Python compilation, full regression, browser smoke, live Matrix retrieval, durable logs, and physical-device speech remain unverified.


### Durable language registry source implementation — 2026-12-10

- Added `MatrixLanguageRepository` using the dedicated Matrix reader/writer connections. It verifies pre-provisioned registry/audit tables, loads packages/agents/rollouts, verifies package and payload hashes, and writes versioned records plus append-only audit events.
- Added owner-reviewed migration draft `migrations/20261210_language_registry.sql`. It has not been applied. Runtime DDL remains disabled.
- Added batch persistence for the 36-profile draft catalog. The catalog is not automatically released or rolled out.
- Added a Clone-only roster check to the durable repository. Master/Coordinator identities are rejected.
- Added an authenticated delivery adapter protocol. A rollout remains `not_dispatched` unless an adapter returns a receipt that verifies against the target Clone agent, package, and version. Installation acknowledgements are rejected without a verified delivery receipt.
- No concrete authenticated delivery adapter is connected. No per-agent installation is claimed.
- Added adapter, hash-verification, Clone-roster, rollout-receipt, and batch-catalog tests. They are committed but not executed because exact-head Actions still return no runs.
- Current PR #162 head: `b813da8be4bb504b3e912e107e71240a417ac1c1`; base remains stale and unmergeable; no pull_request or push Actions runs returned.


### 2026-12-10 — durable registry and agent roster completion pass

- Added a batch helper to register exactly the eleven Clone-owned agents in the language registry, with human-readable, plain-language, and technical-writing capabilities. It does not dispatch packages.
- Added immutable package-version conflict protection at the Matrix database layer: an existing version can update review/rollout state only when the content hash matches; conflicting content is rejected.
- Added hash verification for persisted agent and rollout records on reload.
- Added authenticated delivery receipts to the rollout protocol and required verified delivery for acknowledgements and rollback. No concrete transport is configured, so no agent is marked delivered by default.
- Added tests for Clone roster registration, immutable version conflicts, persisted hashes, batch registration, and receipt-gated rollback. These remain unexecuted because exact-head Actions are unavailable.
- Current PR #162 head: `85df4074e43a2c07619f29f67d21fc6c1a01510e`; stale base and no exact-head CI remain unresolved.
