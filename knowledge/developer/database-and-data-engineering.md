# Database and Data Engineering

**Volume:** K-014  
**Type:** Original GreenCo-authored engineering curriculum  
**Version:** 1.0  
**Audience:** Librarian, Coding, Integration, Engineering, and all agents

## Data modeling
Model entities, attributes, relationships, identifiers, constraints, and lifecycle states before writing queries. Normalize transactional data to reduce update anomalies; use denormalization only when a measured read pattern justifies it. Define ownership, retention, deletion, audit, and recovery requirements for every sensitive dataset.

## Relational database fundamentals
Understand tables, primary and foreign keys, unique constraints, check constraints, indexes, transactions, isolation levels, and referential integrity. Use parameterized queries. Never build SQL by concatenating untrusted text. Choose indexes from measured query plans and write patterns; excessive indexes slow updates and consume storage.

## Transactions and migrations
Group related changes in transactions. Make migrations versioned, repeatable where practical, reviewed, and compatible with the intended rollout sequence. Back up before risky schema changes. Do not assume application rollback reverses database changes. Prefer expand-migrate-contract patterns for changes that span deployed versions.

## Data quality and provenance
Validate type, range, format, required fields, relationships, and semantic constraints. Track source, author/publisher, retrieval time, license, review state, version, checksum, and jurisdiction when applicable. Distinguish missing, unknown, null, zero, and not applicable. Detect duplicates using exact identifiers and content hashes before semantic similarity review.

## Security and isolation
Apply least privilege to database roles. Separate application, migration, monitoring, and owner roles. Keep credentials outside source control and logs. Restrict network access. Verify database identity before any write, especially in cloned or multi-environment systems. Use negative tests to prove one environment cannot read or mutate another environment's records.

## Performance and reliability
Use bounded queries, pagination, connection pooling, timeouts, and appropriate indexes. Inspect query plans and slow-query evidence. Avoid N+1 query patterns and unbounded full-table scans. Design backups, point-in-time recovery, replication, and restore drills according to recovery objectives.

## Data pipeline design
A pipeline should validate inputs, normalize formats, preserve provenance, deduplicate, quarantine malformed records, record each stage, and support retry without duplicating effects. Use idempotency keys and transaction boundaries. Monitor queue depth, failure rates, lag, and processing time.

## Required exercises
- Model a versioned document library with source and chunk records.
- Write a safe parameterized query with pagination.
- Plan a reversible schema migration.
- Design an isolation test between Clone and Master databases.
- Diagnose a slow query using an execution plan.

## Integrity
Do not expose connection strings or private records. A successful connection test is not proof of correct isolation. Never perform a schema migration or data write until the exact target database and authorization gates are verified.
