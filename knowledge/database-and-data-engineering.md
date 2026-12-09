# Database and Data Engineering
**Volume:** K-014 · **Version:** 1.0 · **Language:** English · **Provenance:** Original GreenCo-authored curriculum

## Data modeling
Identify entities, ownership, lifecycle, cardinality, uniqueness, nullability and invariants. Normalize transactional data to avoid update anomalies; denormalize only for measured read needs. Use explicit foreign keys and constraints for critical integrity rules.

## SQL and transactions
Understand SELECT, INSERT, UPDATE, DELETE, joins, grouping, CTEs, window functions, constraints, indexes, views and migrations. Use parameterized queries. Group related changes in transactions. Choose isolation levels based on consistency needs and test concurrent behavior.

## PostgreSQL principles
Use UUIDs or stable business identifiers where appropriate, JSONB for bounded flexible attributes, relational columns for core queryable facts, and indexes that match measured access patterns. Inspect query plans before optimizing. Keep connection pools bounded and set statement, lock and connection timeouts.

## Migrations
Migrations must be ordered, repeatable where feasible, reviewed and backed up. Prefer additive changes, backfill in bounded batches, verify data, then remove obsolete structures in a later approved release. Never run destructive migrations against production without explicit owner approval and a tested rollback/restore plan.

## Data pipelines
Define source, destination, schema, validation, transformation, deduplication key, retry policy, checkpoint, lineage, freshness and error quarantine. Preserve raw source evidence separately from normalized interpretation. Make ingestion restart-safe and idempotent.

## Quality controls
Test uniqueness, referential integrity, allowed values, completeness, freshness, duplicates, anomalies and cross-source conflicts. Record rejected rows and reasons. Do not silently discard contradictory evidence.

## Security
Use least-privilege database roles, private network connections, secret managers, encrypted transport, backups and audited administrative actions. Separate read-only retrieval credentials from write/migration credentials. Never print connection strings.

## Recovery
Define recovery point and recovery time objectives. Verify backup integrity and perform restore drills. Replication is not a backup. Confirm that restored data and application schema versions are compatible.

## Review questions
Can the data be traced to its source? Can an interrupted job safely resume? Can a mistaken write be reversed? Are queries bounded? Are ownership and retention explicit?
