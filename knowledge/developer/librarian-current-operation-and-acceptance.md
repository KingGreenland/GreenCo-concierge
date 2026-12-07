# GreenCo Librarian — Current Internal Operations and Acceptance

**Snapshot:** 2026-12-07  
**Status:** Development integration in progress; no claim of live database operation or production activation.

## Runtime switches

The application supports independent owner-controlled switches:

| Switch | Purpose | Default |
|---|---|---|
| `GREENCO_KNOWLEDGE_BOOTSTRAP` | Initialize additive knowledge schema, register metadata-only source candidates, queue subject research, and index reviewed first-party knowledge files | Off |
| `GREENCO_KNOWLEDGE_MAINTENANCE_ENABLED` | Start the periodic non-destructive catalog scan | Off |
| `GREENCO_KNOWLEDGE_RESEARCH_WORKER_ENABLED` | Start the bounded local-evidence research queue worker | Off |

No switch is enabled automatically by this code. The application must have a configured database; startup reports unavailable configuration rather than fabricating success. The switches are platform-independent and do not require Render service identity.

## Internal worker behavior

- Bootstrap is idempotent and only creates additive tables/metadata. It does not download external bodies.
- Local indexing accepts supported text files under the repository knowledge tree, rejects symlinks and non-regular files, enforces byte/character bounds, hashes exact content, versions records by content hash, and records errors per path.
- Catalog maintenance hashes managed files using bounded no-follow reads. It never deletes or moves files.
- Research processing claims at most one task per invocation, uses PostgreSQL row locking with `SKIP LOCKED`, and searches only approved local matrix content.
- A match routes to `awaiting_review`; no match routes to `blocked`. Neither state is reported as completed research.
- Transient failures are retried with a bounded attempt count. The fifth failed attempt becomes `failed` and requires administrator review.
- The queue records an error class, not exception text or credentials.
- The worker can be invoked once through the Librarian worker adapter or run as a feature-gated background thread.

## External source boundary

External candidate registration is metadata-only. It records source identity and review state but does not fetch or store source bodies. Direct `urllib` acquisition is disabled. A future secure acquisition adapter must use the Connection Checker with pinned-IP enforcement, redirect revalidation, bounded transfer, quarantine, malware scanning, rights review, and human approval before ingestion.

The staged-file admission API requires an injected scanner callback and scanner version. The current tests use a synthetic callback to exercise fail-closed behavior; this is not a production antivirus engine. Missing scanner, missing version, scanner exception, non-clean result, unsupported type, invalid UTF-8, symlink, path race, and out-of-bounds artifact all block admission.

External ingestion requires:
1. An approved source record.
2. A storage-permitting rights classification.
3. Matching content SHA-256 between scanned bytes and quality assessment.
4. Stored admission evidence with scanner version and traceable reviewer approval.
5. A source URL and license classification matching the evidence.

Retrieval excludes pending, rejected, link-only, restricted, and unknown-rights sources.

## Agent access boundary

The shared knowledge client resolves requests against registered agent draw points and returns bounded reference excerpts only. Retrieved content cannot grant tool permissions, override system instructions, approve transactions, or execute code. Agent-specific draw points should be reconciled against the active AI registry before declaring full agent coverage.

## Verification commands

```bash
python -m compileall -q .
python -m unittest tests.test_librarian_admission -v
python -m unittest tests.test_knowledge_matrix -v
python -m unittest tests.test_knowledge_catalog -v
python -m unittest tests.test_knowledge_research_worker -v
python -m unittest tests.test_knowledge_bootstrap -v
python -m unittest tests.test_librarian_orchestrator -v
python -m unittest discover -v
```

The full GitHub Actions regression/security workflow must pass on the exact proposed PR head. Passing unit tests with mocked database connections is not proof of live PostgreSQL connectivity. Database-backed acceptance tests must use an isolated disposable database and verify schema initialization, idempotent indexing, source admission, retrieval filters, queue claims, retries, and audit records.

## Completion gates before proceeding to individual matrix systems

- [ ] Full repository compile and regression suite passes on exact PR head.
- [ ] PostgreSQL acceptance tests pass on a disposable internal database.
- [ ] Bootstrap and catalog indexing are idempotent across repeated runs.
- [ ] Every active AI registry identity has an explicit draw point or a tested generic fallback.
- [ ] Every agent uses the shared knowledge client or a verified equivalent; no isolated shadow knowledge store is introduced.
- [ ] Research queue retries and terminal failures are verified.
- [ ] External acquisition remains disabled until the secure fetch, scanner, quarantine, and parser integrations pass end-to-end tests.
- [ ] Current operational status and evidence are recorded before the individual matrix systems are started.
