# English Language Volume 1 — Operations Log

This is the volume's append-only development and acceptance record. Add a new dated entry for each change, catalog run, ingestion, retrieval test, or rollback. Never record credentials or secret values.

## 2026-12-08 — Volume 1 created

- Added `knowledge/developer/english-language-volume-1.md` to branch `feature/language-ai-foundation`.
- Added a first-party reference for English reading comprehension, parts of speech, sentence construction, grammar, punctuation, spelling, shared vocabulary, technical terminology, and agent writing standards.
- Added explicit rules for separating reference knowledge from instructions and for distinguishing proposed, approved, in-progress, passed, failed, blocked, unverified, and complete states.
- Added a volume manifest identifying the Project Gutenberg Webster 1913 dictionary as a separate candidate source, not as an already acquired or ingested resource.
- GitHub commit: `a0d9084ac2f3999a7bf53cefd1cdfb4292deaad8`.
- Source branch: `feature/language-ai-foundation`; associated draft work: PR #115.
- Static repository write succeeded. File has not yet been cataloged or indexed in the live Knowledge Matrix.
- Live ingestion is blocked: the Render workspace exposes one PostgreSQL instance, so Clone/Master database separation is not proven; the Render SQL connector cannot connect while the database IP allowlist is empty. No database write, schema mutation, import, or deployment was attempted.
- Existing Clone startup evidence: 13/13 registered agent knowledge draw-point smoke checks passed against the currently indexed Matrix. This does not yet prove retrieval of this new volume.
- Next acceptance steps: verify a dedicated Clone database/schema; run the approved local catalog/bootstrap; verify volume hash and chunks; run source-scoped retrieval; verify all 13 agent draw points; inspect Librarian and per-agent logs; record the exact results here.


## 2026-12-08 — Ported to active Clone/Librarian development line

- Copied the original first-party volume, provenance manifest, and operations log from the earlier language foundation branch into `feature/english-language-volume-integration-2026-12-08`.
- Active integration PR: #150, targeting `fix/librarian-retrieval-observability-and-gap-gating`.
- The active Knowledge Matrix recursively catalogs `knowledge/`; this path is eligible for indexing after merge and approved deployment.
- Current state remains `staged_not_live_indexed`. No database write, import, schema change, or deployment was performed.
- Live indexing remains blocked until Clone/Master database identity and isolation are confirmed. The external SQL connector remains blocked by the empty database IP allowlist.


## 2026-12-10 — Ported into writing/language integration branch

- Copied the first-party volume, provenance manifest, and this operations log into PR #162 so the language capability and its common English reference travel together.
- Updated the manifest to identify the target branch and integration PR #162.
- The volume remains staged only. It has not been live-indexed or retrieved from Matrix. Indexing remains blocked pending verified dedicated reader/writer roles and explicit owner-approved bootstrap/migration.
- The volume is first-party instructional material. Webster 1913 remains a metadata-only external candidate and was not downloaded or ingested.

## 2026-12-10 — Runtime safety gates added to the integration branch

- Added a database-role verification gate that requires the configured `greenco_matrix_reader` role and rejects effective schema-create, table-write, sequence-write, database-create, role-create, or superuser privileges before Matrix reads.
- Added a separate writer gate requiring the Clone service identity, explicit writer enablement, the configured `greenco_matrix_writer` role, and a narrow Matrix table/sequence grant allowlist. No writer was enabled and no credentials were created.
- Changed schema detection to use SELECT-only metadata checks first; runtime schema bootstrap is disabled unless explicitly approved. Normal reads no longer trigger schema DDL when the schema already exists.
- Gated Librarian catalog reads through the verified reader role.
- Disabled the HTTP Matrix ownership-claim mutation and removed it from the runtime smoke test. Ownership changes must be handled by a reviewed, owner-approved migration, not by a smoke test.
- Added unit tests for reader/writer privilege gates, bootstrap deferral, and catalog read blocking. Exact-head CI has not run yet; these tests are not claimed as passed.
- The volume remains staged and has not been live-indexed, retrieved, or written to the Matrix.
