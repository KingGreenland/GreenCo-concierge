# Librarian Section Operations

This document is a focused section-operation reference. The Librarian's full role, permissions, indexing, source governance, duplicate comparison, retrieval, and acceptance model is maintained in [CLONE_LIBRARIAN_OPERATING_MODEL.md](CLONE_LIBRARIAN_OPERATING_MODEL.md).

## Browse and open

- `catalog_tree` lists active sections. Use `include_proposed=true` when reviewing proposed additions.
- `open_section` opens an active section and reads its active descendants.
- `find_subcategories` searches category titles, slugs, descriptions, and aliases.
- These browsing operations use the dedicated read-only Matrix connection and do not initialize schemas or write to the database.
- Returned documents must have active document state, approved source review, and `approved_storage`, `public_domain`, or `internal` license state. Each result carries its canonical source URL and provenance metadata.

## Governed changes

- `create_category` creates a proposed section by default. Activation requires an owner-approved work-order audit record.
- `retire_category` is non-destructive, requires owner approval, refuses domain roots and active child sections, and preserves all source files and records.
- Physical deletion is not an exposed Librarian operation.
- Indexing, classification, and file maintenance use the Clone write connection only after the Clone database identity and isolation gates pass.

## Operational acceptance

1. The Clone read-only connection passes the strict role check for the exact allowlist in the complete operating model.
2. The catalog schema is present and every registered Clone agent passes its authorized read test.
3. The Library index run completes with no unresolved ingestion errors.
4. Each knowledge volume can be retrieved by a targeted query and opened through its correct section.
5. Unauthorized writes, section activation/retirement, source approval, and administrative actions are denied.
6. Source hashes, citations, ingestion run IDs, and maintenance records are preserved.

**Current state:** section browse/open code is implemented; live Matrix access and all-agent runtime verification remain gated by database identity and read-only role attestation.
