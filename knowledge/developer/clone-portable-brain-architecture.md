# Clone Portable Brain Architecture

**Architecture owner:** GreenCo Clone Concierge
**Governing rule:** The Concierge is the brain. The website is a client/branch of the brain, not its source of intelligence or authority.
**Scope:** Clone-owned program only. The Master remains excluded.

## 1. System boundary

The portable Clone package owns:
- Application and orchestration logic, agent definitions, roles, permissions, work orders and handoff contracts.
- The Librarian/Matrix interfaces, knowledge taxonomy, language packages, source provenance and retrieval rules.
- Internal progress, agent operating logs, audit events, recovery checkpoints and migration records.
- Program creation, testing, code artifact management and integration adapters.
- User and website interface contracts, without requiring the public website to host the brain.

The website is one connected application. It calls the Concierge through authenticated, versioned interfaces. Other clients (mobile, desktop, future business interfaces) use the same interfaces rather than duplicating the brain.

## 2. Replaceable infrastructure

Hosting, database, file/object storage, model providers, speech services, payment services and external APIs are replaceable adapters. Provider-specific startup behavior must be isolated in an adapter and must not define the Clone's identity or business logic.

The program must never require a Render service ID to recognize itself as the Clone. A migrated host must use the explicit Clone identity variables documented in `greenco_runtime_identity.py`. The known Master service identity always overrides Clone flags.

Model providers are capabilities, not the Concierge itself. The Concierge owns routing, policy, context assembly, evidence handling, memory, permissions and fallback behavior. A provider outage may reduce model-assisted capabilities, but must not erase the program, knowledge, logs or user interface contracts. Do not claim local model inference unless a model is actually bundled and tested.

## 3. Portable package contents

A migration unit includes:
1. Complete version-controlled source tree and pinned runtime dependencies.
2. Knowledge and language source files with provenance, licensing state, hashes and index/rebuild instructions.
3. Database schema/migration definitions plus a Clone-only database export; never include Master records.
4. Internal progress and per-agent operating-log exports with integrity verification.
5. User-uploaded files and other managed assets, with checksums and a restore manifest.
6. Environment-variable *names* and configuration templates; secret values are transferred separately through a secure secret manager.
7. Provider adapter configuration and endpoint contracts, not provider-specific assumptions embedded throughout the program.
8. A startup, health, backup, restore, rollback and acceptance-test procedure.

A Git branch alone is not a complete migration. It does not contain hosted database contents, provider secrets, object storage, or proof that a restored service works.

## 4. Data ownership

The Clone is the owner of its own Matrix and operational records. The Matrix is the structured knowledge system, not merely a database URL. Its portable representation must preserve document/source identity, category relationships, subcategories, chunks, provenance, rights/review state, language-package versions, agent access rules and indexes/rebuild metadata.

The database adapter must fail closed if the target database cannot be positively identified as Clone-owned. No schema creation, writes, migration or language-volume indexing is allowed while Master/Clone database isolation is unproven.

The internal JSONL progress ledger is a provider-independent record, but its default application-directory location may be ephemeral. Migration-grade operation requires a verified persistent mount or a verified export-and-restore process. Never report persistence based only on a successful local file write.

## 5. Agent ownership and lifecycle

Every Clone agent must have:
- A stable Clone-owned identity (no Master identity aliases).
- Its own readable operating log and shared append-only system progress record.
- Role, capabilities, permission boundary, dependencies and Matrix access scope.
- Startup/health check, task acknowledgement and competency acceptance tests.
- Exportable configuration and a restart/recovery procedure.

A registered agent is not automatically a running agent. A self-report is not proof of competency. Each agent must pass its own test suite and acknowledge its restored identity and knowledge access after migration.

## 6. Website and client branches

The website branch owns presentation, public pages, authentication entry points and user interaction. It must not own the only copy of the Concierge's logic, knowledge, work orders or progress history.

The website connects through authenticated, versioned APIs. If the website is offline, the Concierge's internal agents, logs, Matrix maintenance and recovery tools remain operable where their required infrastructure is available. If the Concierge is offline, the website must fail safely and explain that the service is unavailable rather than impersonating the brain.

## 7. Migration acceptance sequence

1. Freeze new work claims and record a Clone checkpoint.
2. Inventory source files, runtime versions, dependencies, agent identities, provider adapters, database schemas, knowledge assets and managed files.
3. Prove database ownership/isolation and create a Clone-only export.
4. Export and hash-verify Matrix data, internal ledger, agent logs and managed assets.
5. Transfer secrets through a secure channel; never put secret values in Git or progress logs.
6. Restore the package and data on the new host with explicit Clone identity.
7. Run compile, unit, security, API, database-isolation, Matrix retrieval, per-agent and browser/speech tests.
8. Verify backups and perform a restore test; verify rollback to the previous Clone checkpoint.
9. Reconnect the website and other client branches; verify all API permissions and failure handling.
10. Only after all gates pass, authorize cutover. Keep the Master suspended and untouched.

## 8. Current implementation status

Implemented in the isolated candidate:
- Provider-independent Clone runtime identity with a Master override.
- Matrix mutation guard now uses the same portable Clone identity plus the explicit `GREENCO_MATRIX_OWNER=clone` owner flag; non-owner schema checks are read-only and fail closed if the schema is absent.
- Clone-local append-only progress ledger with redaction, hash-chain verification and export.
- Agent self-report hook into the local ledger.
- Owner-protected HTTPS endpoint for progress summary, events, verification and export.
- Read-only portability inventory module and owner-protected `/api/clone-interface/portability` endpoint; reports source/config gaps without returning secret values or claiming migration readiness.
- In-program audit/migration control register.

Not yet accepted:
- Automated CI on the corrected candidate head.
- Running-Clone endpoint and persistence verification.
- Complete provider/service-ID assumption audit.
- Positive proof of Clone database isolation.
- Reconciliation of the language/writing branch with portable identity and Matrix ownership.
- Durable Matrix-backed language registry, agent delivery and competency acceptance.
- Verified data backup/restore and clean-host startup.
- Full migration and website reconnection test.

No migration, database write, deployment, paid infrastructure change or Master modification is authorized by this architecture document.


## Current physical deployment boundary

The architecture is logically separated, but the physical split is not complete yet: the current `app.py` still serves both the Clone API and some website pages. The HTML assets are client surfaces and must not become the source of agent intelligence, Matrix state or operating authority. A later cutover can host the website separately and reconnect it through the documented Clone API. Until that separate-host test passes, the website/core split is an architectural contract, not a completed deployment change.

Legacy Master-only modules remain in the shared source checkout for compatibility. They are not part of the active Clone agent roster; Clone reporting, coordination, work orders and Matrix ownership reject Master-bound identities and routes.


## Operational gates and current readiness

- The portability manifest enumerates the critical runtime files, language catalog, knowledge roots, website client assets, provider adapter and legacy compatibility modules. A full Git checkout is the canonical source package; copying only the website files is not a valid Clone export.
- Clone database access is blocked until the Clone identity and `GREENCO_CLONE_MATRIX_ISOLATED=true` are both explicit. Matrix mutation additionally requires `GREENCO_MATRIX_OWNER=clone`. A configuration flag is an attestation, not independent proof of database isolation.
- Before database isolation, the Clone's operating logs and agent progress use the internal JSONL ledger. The default is container-local. It is not called durable until a persistent mount is declared and a write/restart/read-back test is verified.
- The English Language Volume 1 and multilingual language catalog are source files in the package. Matrix indexing, retrieval acceptance and individual agent acknowledgements remain pending; source presence is not evidence of successful indexing.
- Model-assisted writing requires per-request provider-processing and model-cost approval. Browser-native speech remains optional and must retain typed input as a fallback.


The runtime now loads the repository-owned 36-profile catalog (29 human-language and 7 technical profiles) into a shared in-memory language registry and registers 15 Clone writing-capable identities: 11 specialist agents plus 4 system components. Every allow-listed specialist agent and system component can read its language profile and bounded sections of English Language Volume 1 through the shared communication contract. These are reference reads only: packages remain drafts, no rollout/installation is claimed, and Matrix persistence remains unverified.


## 9. Standalone website client branch — implementation checkpoint

The candidate now contains a separate `website/` static client package:
- `website/index.html`, `website/site.css`, and `website/site.js` are presentation and client-navigation assets only.
- `website/config.js` contains the public Clone URL only. It must never contain the interface bearer token, database URL, or other secret.
- The website embeds the Clone's `/concierge-widget` page in an iframe. The widget remains served by the Concierge and sends all commands to its own same-origin Clone API.
- The Clone widget accepts framing only from exact HTTPS origins listed in `GREENCO_CLONE_ALLOWED_ORIGINS`. When no origin is configured, it remains same-origin only. Redirects and arbitrary postMessage origins are not trusted.
- Navigation messages are accepted by the website only when they originate from the configured Clone origin and resolve back to that same origin.
- The candidate Render Blueprint defines a separate free static-site service and a separate Clone database resource. The database isolation flag is deliberately set to false. This Blueprint has not been applied, no service has been created, and no deployment has occurred.

**Scope limitation:** This is the first independent website client shell, not the complete migration of every existing GreenCo site page and backend route. Existing business, member, marketplace, account, and program pages still need their own API/client separation before the entire website can move independently. The Concierge brain and its core language/agent/Matrix ownership remain in the Clone program.

## 10. Acceptance still required

- Run the exact-head Python, CodeQL, and browser workflows.
- Verify the iframe headers and widget navigation in a real browser.
- Provision a distinct Clone database only after reviewing and approving the infrastructure plan; prove its resource identity before opening the isolation gate.
- Configure persistent storage and pass write/restart/read-back or export/restore acceptance.
- Restore the Matrix, language package records, and agent operating logs on the new Clone database.
- Port remaining website routes to authenticated, versioned client APIs; do not move server-side secrets into static JavaScript.
- Verify the website-to-Clone connection from a clean browser and the eventual target host.


## 11. Source export utility

`greenco_clone_export.py` creates a secret-safe ZIP of the Clone's manifest-listed runtime source, knowledge volumes, website client assets, deployment configuration, tests, docs, and the local progress ledger when that ledger is within the package root.

Run it from an explicitly identified Clone runtime:

```bash
python greenco_clone_export.py --output /safe/external/path/greenco-clone-source.zip
```

The archive includes an `EXPORT-MANIFEST.json` with SHA-256 checksums. It excludes secret files and values, does not connect to a database, and explicitly marks database/Matrix data as not included. It includes the legacy Master compatibility source modules still imported by the shared app, but marks them separately; no Master runtime records or service state are exported. Remove those compatibility modules only after the shared app is fully separated. It is a source-package handoff, not a complete migration. A separate Clone-only database/Matrix export and restore must be completed after database ownership is independently proven.


## 12. Complete writing-capable identity roster

The communication contract retains the 11 specialist-agent IDs in `CLONE_AGENT_IDS` and adds four Clone-owned system components in `CLONE_SYSTEM_COMPONENT_IDS`: Clone Control, System Maintenance, Knowledge Research Worker, and Coordinator Worker. The combined `CLONE_WRITING_CAPABLE_IDS` roster is 15 identities. All 15 are registered in the in-memory language service, receive the same plain-language writing contract, and have an independent tester profile/component assignment. This does not mean the agents are running or trained; each tester must pass and each component must acknowledge its runtime identity after the database and deployment gates are cleared.


## 13. Database identity gate — strengthened

The Clone database boundary now has two independent checks:
1. `GREENCO_CLONE_MATRIX_ISOLATED=true` must be explicitly configured.
2. `GREENCO_CLONE_DATABASE_NAME` must identify the dedicated Clone database. Every ordinary and read-only connection checks PostgreSQL `current_database()` before any application query. A mismatch closes the connection immediately and is not retried.

The candidate Render Blueprint points to the distinct `greenco_concierge_clone_db` resource and sets the expected name to that exact value. Its isolation flag remains `false`, so no database connection is attempted. This configuration has not been applied; the existing running service has not been switched to the new database.


## 14. Pre-database language and tester initialization

Clone startup now initializes the 15 in-memory tester facades and runs a local English/writing-contract audit before any database-backed startup. It records one readable progress event per identity plus a summary, with explicit metadata that the audit makes zero external-provider calls and zero database queries. Database-backed tester suites, provider/network tests, and registry acceptance remain deferred until the dedicated database identity and owner-approval gates pass.
