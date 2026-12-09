# GreenCo Knowledge Matrix — implementation notes

**Version:** 0.1.0  
**Status:** Development implementation. Live database initialization and worker execution remain unverified until deployed and exercised against the development database.

## Included
- PostgreSQL tables for sources, documents, chunks, topics, jurisdictions, claims/evidence, reviews, research tasks, ingestion runs, access audit and retrieval test cases.
- Twenty topic domains and initial global, US, Pennsylvania and EU jurisdiction keys.
- Provenance: canonical URL, publisher, authority, jurisdiction, version, retrieval time, license and review state.
- Ingestion requires an approved source and approved_storage, public_domain or internal rights. Link-only and unknown-license content cannot be copied.
- Bounded chunking, SHA-256 hashes, idempotent document identity and audit records.
- Retrieval returns provenance and filters to approved sources and active documents.
- Research-task intake records requests; it does not claim that external web research has run.
- Four allowlisted worker operations: index_local_library, search, create_research_task and matrix_status. Unknown operations fail closed.

## Boundaries
1. The checked-in source catalog is not a downloaded library of publications.
2. This first version does not crawl arbitrary websites, bypass paywalls, mirror copyrighted content, execute retrieved code or train model weights.
3. A separate web fetcher still needs domain allowlists, terms/license checks, rate limits, retrieval timestamps, content hashes and prompt-injection isolation.
4. Retrieval is lexical, not vector/semantic search.
5. Claim/evidence tables support competing evidence; automatic legal interpretation or truth adjudication is not enabled.
6. Jurisdiction and effective-date coverage is only a seed and must be expanded before legal, tax or licensing answers are decision-grade.
7. Schema DDL runs only when ensure_schema() is called. No live database was altered by this code commit.
8. Coordinator remains disabled; this branch is not deployed by this change.

## Example work order
- domain: knowledge
- required capabilities: knowledge_matrix_index, knowledge_retrieval, research_task_intake
- payload: {"operation":"index_local_library"}

A work order must still be queued, pass capability checks, have a database connection and be executed by an activated worker. A code commit or GitHub issue is not a queue acknowledgement.

## Rollout and rollback
Deploy only to the isolated development service after review and green tests. Verify the private Render database connection, initialize schema, index internal Markdown, inspect counts and provenance, and test rejection of link-only sources. Keep the worker off until separately authorized. Roll back by deploying the prior development commit; keep additive tables unless a separately reviewed data-retention migration authorizes deletion.
