# GreenCo Clone Filing and Knowledge System

## Architecture decision

The Clone has one authoritative filing and knowledge backend: `greenco_knowledge_matrix.py`, registered as `greenco-filing-system-clone`.

The former `greenco_filing_system.py` facade was only a wrapper. It delegated status, task listing, indexing, and request submission to the existing Matrix and Librarian modules. It did not own storage, schema, records, or an independent catalog. It has been removed after redirecting its callers.

## Responsibilities

- **Authoritative backend — `greenco_knowledge_matrix.py`:** PostgreSQL knowledge records, documents, chunks, source provenance, research tasks, proposals, indexing, retrieval, worker adapter, health status, and Clone ownership enforcement.
- **Request orchestration — `librarian_orchestrator.py`:** subordinate planner and bounded research-intake workflow. It does not own a second filing database.
- **Catalog — `greenco_knowledge_catalog.py`:** taxonomy, category/subcategory nodes, file registry, classification, duplicate detection, and maintenance events. It extends the Matrix schema and is not an independent replacement database.
- **Local retrieval — `greenco_knowledge_retrieval.py`:** bounded lexical retrieval over checked-in developer Markdown; a supplementary offline reference path, not the authoritative persistent store.
- **Monitoring:** the existing per-agent tester and operating-log identity remains `greenco-filing-system-clone`; the system status endpoint is served from the authoritative Matrix backend. Runtime health must distinguish schema availability, database isolation, catalog health, retrieval tests, and worker state.

## Ownership and safety

The authoritative Matrix backend enforces Clone-only Render service ownership before schema/database operations. Librarian request planning and worker execution re-check the same guard. Local unit-test execution without a Render service ID remains supported.

The Master service ID is denied. This is a code-level boundary only; it does not prove PostgreSQL target separation or database-role ACL separation.

## Callers redirected

- Clone agent module registration points to `greenco_knowledge_matrix.py`.
- Admin status, task-list, and local-library indexing endpoints call the Matrix directly.
- Admin request submission calls `librarian_orchestrator.py` directly.
- Agent knowledge draws continue through the orchestrator, which is now a subordinate module guarded by the authoritative backend.
- The runtime manifest no longer includes the redundant facade.

## Data preservation

No database, table, record, source document, credential, or external storage object was deleted or migrated. Only the redundant Python wrapper was removed. The Matrix backend and its dependent catalog/orchestration modules remain.

## Verification gates

1. Run ownership, app route, knowledge client, Librarian, catalog, and Matrix tests.
2. Run the full regression suite and address all remaining failures before release.
3. Verify database target identity and schema/role isolation using approved private read-only checks; do not expose PostgreSQL publicly.
4. Keep Master suspended and Clone worker disabled until database separation and runtime ownership are proven.
5. Deploy only after the above checks pass, then verify live agent draws, indexing, request intake, monitoring, and rollback.

## Verification result — 2026-12-09

- Python compilation passed.
- Full regression suite passed: 1,591 tests, 39 skipped.
- Component auto-connect regression workflow passed.
- Filing ownership tests, admin Matrix status/request routes, Coordinator adapter routing, knowledge draws, catalog/Matrix tests, and Clone agent tester roster passed.
- Portable source-bundle integrity and transitive-import checks passed after correcting the verifier's `.github` path policy and adding all missing Clone dependencies. The conditional Master-only import remains excluded from the Clone bundle.
- No Render deployment or PostgreSQL data mutation was performed.
- The Render SQL inspection remains blocked by the empty external IP allowlist. The database target and PostgreSQL role/schema separation between Master and Clone remain unverified.

Current status: source consolidation and repository CI verification complete. Runtime/database isolation acceptance remains blocked. Keep Master suspended and the Clone coordinator worker disabled; do not deploy until the database target and access boundary are verified.
