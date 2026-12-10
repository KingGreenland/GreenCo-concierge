# Clone Matrix Storage Compression and Archive Policy

**Status:** Architecture decision recorded; implementation and runtime verification remain open.  
**Scope:** Isolated Clone only. This document does not authorize Master changes, deployment, live Matrix writes, external acquisition, or spending.

## Decision

The Clone Matrix and the Librarian will share the existing `greenco_librarian_archive.py` archive engine. Compression is a common storage capability, not a Librarian-only feature.

The Matrix remains the authoritative catalog and filing index. The archive engine is a storage/transport layer for approved, versioned file volumes. It does not replace the Matrix catalog, source registry, rights controls, or retrieval authorization.

## What may be archived

- Approved, immutable knowledge-document versions that are cold or superseded.
- Completed ingestion batches after indexing and read-after-write verification.
- Retained historical editions and superseded volumes.
- Eligible completed maintenance/export packages and verified backup sets.
- Other approved file collections with stable document IDs, version IDs, source IDs, and retention classes.

## What stays directly accessible

- Live Matrix database tables, indexes, catalog nodes, aliases, and active routing metadata.
- Frequently accessed active documents where archive retrieval would impair service.
- Quarantine content, pending/rejected sources, and material with unresolved rights.
- Customer-created assets until the separate Customer Identity, Ownership & Asset Rights Matrix authorizes the exact operation and preserves creator/owner/license history.
- Secrets, encryption keys, credentials, and environment-specific configuration.

Do not compress or replace live database tables as files. Do not store customer assets in Librarian archives merely because they are present in the Matrix.

## Archive/catalog relationship

The Matrix catalog must retain a searchable archive record and member mapping. At minimum, each archive record needs:

- Stable archive ID and format/version.
- Archive storage locator and storage state.
- SHA-256 of the encrypted archive envelope.
- Compression and encryption algorithms.
- Managed key reference only; never key material.
- Creation time, creator/service identity, Clone scope, and operation/run ID.
- Member count and total uncompressed/encrypted byte counts.
- Per-member document ID, immutable version ID, source ID, relative member path, content hash, size, and retention class.
- Archive status: staged, verified, active, restore-tested, superseded, quarantined, or retired.
- Links to the original Matrix catalog records and provenance.

The Matrix catalog remains authoritative for search and authorization. An archive is not considered active or eligible for cleanup until its catalog mapping is committed and independently verified. The existing core reader retains its exact nine-table allowlist and URL; archive reads use a separate reader URL and role with SELECT on exactly those nine tables plus the two archive registry tables. The two roles must not be combined, because doing so would broaden the core reader's access. The archive service packages the actual Matrix document body and chunk payloads (plus their IDs, hashes and metadata), not merely the local file mirror. The original database text remains intact after archive creation; this stage provides verified compressed copies and recoverability, not yet database-space reclamation.

## Safe lifecycle

1. Select only approved, rights-cleared, immutable versions using an explicit retention/archive policy.
2. Confirm the Clone service identity and Matrix writer authorization before any catalog mutation. Until those are verified, run only offline/synthetic tests.
3. Build a bounded batch. The current archive engine limits a member to 20 MiB, total uncompressed content to 100 MiB, and encrypted archive size to 128 MiB. Split larger volumes into deterministic, independently verifiable batches; do not silently raise limits.
4. Pack with the shared archive engine, using a managed key provider supplied by the runtime. The archive module must not persist key material.
5. Verify the archive envelope, manifest, every member hash, expected member set, and catalog mapping.
6. Perform a staged restore test to a new destination. Never overwrite the last known-good source or restore.
7. Only after successful verification may the Matrix mark the archive active and, under a separate approved policy, mark source copies as retained-archived. Do not physically delete source files in this workflow.
8. Retrieval checks normal Matrix permissions first, then authenticates and verifies the complete archive before returning the requested member.
9. Retention cleanup is a separate governed workflow. Preserve audit events, source/version provenance, ownership evidence, and at least one verified recoverable copy.

## Storage pressure and prioritization

Use measured bytes and access patterns, not age alone. Report:
- active vs archived bytes;
- archive compression ratio and savings;
- archive verification/restore status;
- cold candidates and last-access evidence;
- duplicate candidates separately from distinct editions;
- failed, oversized, or rights-blocked candidates.

Do not archive a document solely because it is old, and do not delete a document because another file appears similar. Exact duplicate handling still requires hash, byte-length, and byte-for-byte comparison; distinct editions and conflicting sources remain separate.

## Required integration work

- Add a Matrix archive registry and member mapping using a migration reviewed against the verified Clone schema.
- Add catalog APIs for archive listing, member lookup, archive-state transitions, and retrieval authorization.
- Add a Matrix-owned archive worker that calls the shared archive engine; keep Librarian as the request/orchestration interface.
- Add idempotency, bounded batch sizing, concurrency control, resumability, and failure recovery.
- Add metrics and maintenance reports for live Matrix document/chunk bytes, file-registry bytes, archive bytes, archive health, restore tests, and backlog. Do not label copied bytes as reclaimed storage.
- Test synthetic Matrix-to-archive-to-Matrix round trips, wrong-key/tamper rejection, partial failures, retries, interrupted publication, authorization denials, and rollback.
- Prove Clone database identity and exact reader/writer grants before any live Matrix integration or write. The core reader and archive reader use distinct credentials and exact nine-table/eleven-table allowlists.

## Acceptance criteria

The feature is complete only when the Matrix can archive an approved test volume, register all mappings, retrieve individual members with provenance, restore the full volume to a new location, survive retry/interruption tests, reject unauthorized or tampered access, and demonstrate that the original known-good data remains intact. Exact-head CI and static checks are required; live Clone tests remain a separate gate.

## Current implementation boundary

The shared archive engine exists in `greenco_librarian_archive.py`. The Matrix archive registry and immutable member mapping are declared in `greenco_knowledge_matrix.py`; `greenco_matrix_archive.py` provides bounded candidate preview, owner-approved archive creation, post-pack member verification, rights-checked member retrieval, storage reporting, and owner-approved restore to a new directory. Librarian worker operations expose preview, metrics, archive creation, retrieval, and restore. This is source implementation only: the managed key-provider adapter is not yet supplied, the archive reader requires exact SELECT grants on the two archive tables in addition to the existing nine-table reader scope, persistent archive/restore paths must be configured, the schema has not been migrated in a live Clone database, and no live Matrix operation has been run.
