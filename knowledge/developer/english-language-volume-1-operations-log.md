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


## 2026-12-10 — Rebased by clean file-level port to current Clone base

- PR #150 was found to be based on an obsolete base SHA and 1,189 commits behind the current Librarian integration line. Its branch is not merged or force-updated.
- The original first-party English volume, provenance manifest, operations record, and staging test are being ported as isolated files onto a new branch based on the current Clone Librarian head.
- Corrected a malformed hyphenated prefix example (`inter-`) discovered during review.
- This remains staged source only. No database query, write, Matrix indexing, migration, deployment, or agent rollout occurred.
- Current clean-port pull request: #188. Manifest and structural test now identify PR #188.
- Required next checks: exact-head regression/security, manifest validation, volume content test, then owner-gated Clone-only Matrix catalog/retrieval acceptance.
