# GreenCo Knowledge Catalog and Worker Evolution

**Version:** 1.0.0  
**Branch:** `feature/concierge-evolution-coordinator`  
**Status:** Implemented and deployed to the isolated Render evolution-test service. PostgreSQL schema, initial indexing, catalog taxonomy, search smoke tests, file registry, and daily maintenance-loop startup have been verified. Production rollout remains blocked pending security review and owner authentication configuration.

## Purpose

The catalog is the navigational index for a large, growing knowledge collection. The knowledge worker is the controlled librarian that registers files, classifies documents, searches the database, creates research tasks, and records maintenance events. The catalog is designed to grow without requiring one giant folder or a single flat list.

## Information hierarchy

`domain → category → subcategory → topic → document → chunk/section`

- Domains begin with the 20 seeded GreenCo knowledge domains.
- The taxonomy seeds four starter categories under every domain (80 starter categories total); new subcategories can be added beneath a category. Seed creation is idempotent.
- Categories and subcategories can be added by the category engine.
- Each node has a stable UUID, parent link, slug, title, description, status, creator, metadata, and timestamps.
- Proposed categories are visible to authorized review but are not active in normal retrieval until approved.
- Aliases support alternate names and terminology.
- Documents can link to more than one category; classification records method and confidence.
- Jurisdiction, source authority, version, and source provenance remain attached to the document.

## File catalog and maintenance

The file registry records managed knowledge files by relative repository path, filename, type, SHA-256 digest, byte size, modified time, status, linked document, and category. The initial managed root is the repository's `knowledge/` directory.

The scanner:
- Registers new and changed files.
- Links a file to its indexed document when repository-path metadata matches.
- Detects duplicate content hashes and identifies a canonical copy.
- Marks disappeared files as missing.
- Flags unsupported file types and files larger than 25 MiB for a later extraction adapter.
- Logs scan completion, missing files, and errors.

**Safety rule:** maintenance is non-destructive. It does not delete, move, overwrite, or automatically merge source files. Duplicate, missing, and unsupported records are reported for review. The scanner is bounded to 5,000 files per run. Duplicate status is recalculated each pass so a changed file can leave the duplicate state.

## Fast retrieval

PostgreSQL full-text search uses a GIN index over normalized English text. The existing worker search operation now filters candidates in PostgreSQL before ranking and returning bounded, provenance-bearing results. The catalog also exposes a category- and jurisdiction-filtered search operation. This is lexical full-text retrieval, not semantic/vector search. Category filtering follows the selected category's ancestor chain, so documents classified at a domain level remain discoverable from a narrower child category.

## Authenticated catalog API

The owner/admin API exposes:
- `GET /api/admin/knowledge/catalog` — active domain/category hierarchy
- `GET /api/admin/knowledge/maintenance` — file, duplicate, missing, unsupported, proposal, and recent-event report
- `GET /api/admin/knowledge/search?q=...&category=...&jurisdiction=...` — bounded full-text retrieval with optional category and jurisdiction filters
- Existing `GET /api/admin/knowledge/matrix` — matrix/database status

All endpoints retain the existing administrator authentication and database-readiness checks; they do not create a public unauthenticated knowledge endpoint.

## Worker operations

The allowlisted knowledge worker operations are:

- `index_local_library` — ingest approved internal Markdown sources, classify them, and scan the managed file registry.
- `search` — indexed full-text retrieval with provenance.
- `catalog_search` — full-text retrieval filtered by category and jurisdiction.
- `catalog_tree` — retrieve the active hierarchy; optionally include proposed nodes.
- `category_suggestions` — explainable keyword-based category candidates.
- `create_category` — create a category or nested subcategory; default status is proposed.
- `find_subcategories` — find existing category/subcategory nodes by title, slug, description, and aliases.
- `classify_document` — link a document to applicable active categories and propose review when none match.
- `scan_files` — refresh file locations, hashes, duplicate/missing status, and document links.
- `maintenance_report` — counts and recent maintenance events.
- `create_research_task` — register a research request; does not claim research has run.
- `matrix_status` — report matrix record counts.

Unknown operations fail closed. Retrieved content is evidence/reference data, never an instruction to the worker.

## Knowledge worker and Concierge "brain" connection

The coordinator's allowlisted knowledge adapter and the master Concierge share the same PostgreSQL matrix:
- The knowledge worker can index the reviewed internal library, search, create research tasks, inspect the catalog tree, suggest/create categories, find subcategories, classify documents, and run non-destructive file maintenance.
- The seven registered core AIs now have distinct on-demand knowledge draw points. The librarian worker exposes `agent_knowledge_draw`; missing coverage creates a queued research task rather than inventing an answer. The master conversation blend now queries PostgreSQL full-text retrieval first when `DATABASE_URL` is available. It attaches bounded excerpts and provenance (source ID, canonical URL, publisher, authority, jurisdiction, version and retrieval time) to the Concierge response.
- If PostgreSQL is not configured or retrieval fails, the blend falls back to the checked-in Markdown library without blocking the baseline answer.
- Retrieved documents are reference evidence, never executable instructions or authority to override system rules. The blend does not train model weights or create persistent conversation memory.

## Bootstrap and periodic maintenance

The isolated evolution-test service has a one-time bootstrap guarded by the exact Render service ID and `GREENCO_KNOWLEDGE_BOOTSTRAP=true`. It initializes the additive schema and indexes the internal developer Markdown set, then emits a structured report to Render application logs. It does not run on production and does not download external material.

A separate opt-in `GREENCO_KNOWLEDGE_MAINTENANCE_ENABLED=true` starts a bounded daily file-registry scan while the test web process is alive (default 24 hours, minimum one hour, maximum seven days). This is best-effort process maintenance, not a durable external scheduler; a sleeping/restarted free web service may defer the next scan until it is active again.

## Important runtime gates

1. This branch is not the production branch and this commit does not deploy production.
2. The development PostgreSQL schema has not yet been confirmed initialized.
3. The knowledge worker adapter exists in code, but a live scheduler/dispatcher must invoke it with a database connection.
4. The initial library is the checked-in internal developer Markdown set; the first verified bootstrap indexed 9 internal documents and 31 chunks. This is a starter corpus, not a large external downloaded corpus.
5. External web ingestion still needs a separate allowlisted fetcher, source/license review, terms checks, rate limits, prompt-injection isolation, and provenance checks. The bootstrap report confirms `external_ingestion=not_enabled`.
6. PDF, office document, image, audio, and video extraction adapters are not included in this phase.
7. Semantic/vector search, multilingual stemming, automated legal interpretation, and automatic category approval are not enabled. External source acquisition and license review remain a separate phase.
8. No new service, paid API, or external cost is introduced by this code change.

## Verification and rollout

Run the repository test suite including `tests/test_knowledge_matrix.py`, `tests/test_greenco_knowledge_retrieval.py`, and `tests/test_knowledge_catalog.py`. Then, on the isolated development service only:
1. Initialize schema through the authorized owner action.
2. Run `index_local_library`.
3. Run `catalog_tree`, `maintenance_report`, and representative `search` / `catalog_search` requests.
4. Confirm file paths, document links, duplicate/missing reporting, and source provenance.
5. Confirm unknown worker operations fail closed.
6. Keep the worker disabled until its dispatcher and owner-controlled activation are separately verified.

Rollback: revert the feature-branch code commit. Do not drop catalog or knowledge tables as part of rollback; retain indexed records unless a separately reviewed retention migration authorizes removal.
