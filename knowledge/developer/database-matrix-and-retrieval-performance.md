# Modern Database, Knowledge Matrix and Retrieval Performance
**Domain:** Database architecture, data modeling, search, performance and governance
**Status:** Architecture guidance; validate against measured workload and actual PostgreSQL version.

## Data architecture
Model entities/relationships explicitly; document ownership and lifecycle. Normalize transactional data; denormalize read models only when measured benefits and reconciliation exist. Define keys, foreign keys, unique/check constraints and nullability. Use safe migrations. Store timestamps in UTC. Store money as exact numeric values plus currency codes, never binary floating point. Keep raw sources, normalized records, derived indexes and summaries distinct. Record provenance and lineage. Minimize sensitive data and define retention/deletion rules.

## GreenCo knowledge matrix
Recommended hierarchy: domain → category → subcategory → topic → source/document → section/chunk → claim/citation.

Each object needs stable ID/slug, parent links, title, description, aliases, keywords, jurisdiction/effective-date scope, owner, reviewer, status, timestamps, provenance, source version, access classification and retention policy.

Documents also need canonical URL, publisher, authority type, publication date, license/terms, download permission, content hash, file type/size, parser version, retrieval date, approval/review state, supersedes/withdrawn relationships and extraction errors. Chunks preserve document ID, section heading, page/paragraph locator, sequence, source hash/version and bounded text. Avoid splitting tables/code examples without retaining context.

## Bounded retrieval workflow
1. Normalize query; detect domain, language, jurisdiction, date and sensitivity.
2. Enforce user/agent permissions before searching.
3. Filter to approved, current, permitted sources.
4. Apply jurisdiction/effective-date filters to legal/regulatory questions.
5. Run bounded PostgreSQL full-text retrieval.
6. Optionally add semantic/vector retrieval only after model, storage, evaluation and cost controls are chosen.
7. Merge/rerank with explainable features.
8. Return a small number of excerpts with provenance and source locators.
9. Record source IDs/versions, latency and evaluation without unnecessary sensitive query text.
10. Abstain or clarify when authority, date, jurisdiction or evidence is missing.

Retrieval rank is not proof of truth. Relevance is not the same as authority or current legal effect.

## PostgreSQL performance
- Use GIN indexes for frequently searched tsvector values; ensure query expression matches index definition.
- Use B-tree for equality, ranges, joins and ordering.
- Consider pg_trgm for typo/similarity search only after measuring selectivity and write overhead.
- Use EXPLAIN ANALYZE BUFFERS on representative queries; compare estimated and actual rows.
- Keep statistics current and monitor slow queries.
- Avoid over-indexing; indexes cost storage and writes.
- Use connection pooling appropriate to hosting limits.
- Bound transactions and avoid long-lived idle transactions.
- Use keyset pagination for large changing datasets; offset is fine for small bounded result sets.
- Batch inserts/upserts with idempotency and error accounting.
- Partition only when table size, retention or query patterns justify complexity.
- Use concurrent index creation when appropriate and supported.
- Test backup restoration, not merely backup creation.
- Do not use caches/materialized views without invalidation/refresh plans.

## Scale without overwhelming mobile users or the service
Default to small API responses and short excerpts. Enforce server-side limits. Use pagination and resumable batch jobs. Separate long-running ingestion from interactive web requests. Parse files in bounded, checkpointed, idempotent batches. Queue expensive OCR/embedding/media extraction in workers rather than blocking web requests. Set per-file/batch size, CPU/time and concurrency limits. Store originals once and reference hashes. Use object storage for large permitted files when available. Monitor p50/p95 latency, response bytes, query duration, pool wait, error rate, memory, CPU and backlog.

## Lexical and semantic search
Lexical search is deterministic, explainable and inexpensive; it works well for exact terms, identifiers, statute numbers, error messages and source names. PostgreSQL GIN is a strong starting point. Semantic search helps paraphrases but adds embedding lifecycle, vector storage/index, compute, relevance evaluation, privacy/data residency, re-embedding and rollback concerns. Do not replace lexical search; evaluate hybrid retrieval against fixed test queries first.

## Matrix separation
Maintain purpose-specific matrices:
- Knowledge: domains, categories, documents, chunks, citations and source state.
- AI registry: agent ID, owner, role, status, version, location, active task, heartbeat, permissions and last report.
- Work: project/task IDs, dependencies, status, acceptance criteria, evidence and blockers.
- Operations: service, environment, health, deployment, version, incidents and resource metrics.
- Business: entities, contracts, customers, products, obligations and approvals.
- Finance: accounts, journal entries, settlements, reconciliations and approvals.
- IP/product: invention/product IDs, inventors/authors, ownership, disclosure state, filings, licenses and release status.

Use stable IDs and explicit foreign keys. Link records rather than duplicating whole records. Version schemas and audit changes.

## Backup and recovery
Define RPO/RTO. Keep encrypted backups separate from primary service. Test restores in isolation. Verify migration order and compatibility. Use expand/migrate/contract for risky schema changes. Record backup timestamp, database version, checksum, retention and restore test. Never run destructive migrations automatically at startup. Some schema changes require forward-fix rather than rollback.

## Primary references
- PostgreSQL full-text tables/indexes: https://www.postgresql.org/docs/current/textsearch-tables.html
- PostgreSQL preferred text-search indexes: https://www.postgresql.org/docs/current/textsearch-indexes.html
- PostgreSQL GIN: https://www.postgresql.org/docs/current/gin.html
- PostgreSQL trigram: https://www.postgresql.org/docs/current/pgtrgm.html
- PostgreSQL CREATE INDEX: https://www.postgresql.org/docs/current/sql-createindex.html
- PostgreSQL EXPLAIN: https://www.postgresql.org/docs/current/using-explain.html
- PostgreSQL backup/restore: https://www.postgresql.org/docs/current/backup.html
- Dublin Core metadata: https://www.dublincore.org/specifications/dublin-core/
- Schema.org: https://schema.org/

## GreenCo current-state boundary
The test branch has PostgreSQL lexical full-text catalog, taxonomy, file registry, bounded search endpoint, local Markdown fallback and an in-process daily maintenance loop. It does not yet have vector/semantic retrieval, durable external ingestion queue, large-scale extraction adapters, separate worker process or verified production rollout.


## Current PostgreSQL retrieval and performance references

PostgreSQL 19 is the current major release as of this research snapshot (2026-12-05). The official documentation covers full-text parsing and ranking, index strategies, query planning, and execution plans. Use the version appropriate to the deployed server rather than assuming that the local documentation's `current` alias matches the service's installed version.

For tuning:
- Use EXPLAIN to inspect planner choices and EXPLAIN ANALYZE only when actually executing the statement is safe; ANALYZE adds profiling overhead and executes the statement.
- Keep planner statistics current. PostgreSQL documentation notes that autovacuum normally handles routine analysis, but large data changes may justify an explicit ANALYZE.
- Benchmark real workload patterns and bound search results. Query speed, retrieval relevance, provenance, and answer correctness are separate measurements.

Official references:
- Full-text search: https://www.postgresql.org/docs/current/textsearch.html
- EXPLAIN and query plans: https://www.postgresql.org/docs/current/using-explain.html
- Indexes: https://www.postgresql.org/docs/current/indexes.html
