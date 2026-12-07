# Database, Matrix Operations, and Retrieval Quality Playbook

**Domain:** Database engineering, PostgreSQL operations, knowledge-matrix governance, search, reliability, and access control  
**Research snapshot:** 2026-12-07  
**Status:** Curated operating guidance. Verify deployed PostgreSQL major version and actual service configuration before applying procedures.  
**Scope:** GreenCo's knowledge library, Matrix records, Librarian retrieval, work queues, AI registry, and supporting application services.

## 1. Operating principles

1. Preserve source records and audit evidence. Diagnose before repairing; prefer reversible, additive changes.
2. Separate application health, database connectivity, data integrity, retrieval quality, and agent task success. A green health endpoint does not prove all five.
3. Use least-privilege identities and private networking. Do not broaden database ingress merely to simplify administration.
4. Treat every repair as a versioned change with a reason, owner, before/after evidence, test result, and rollback or forward-fix plan.
5. Never run destructive schema initialization, broad cleanup, or duplicate deletion as a diagnostic step.
6. Keep production, test, and development databases and credentials separate. Test changes against disposable or isolated data first.
7. Distinguish a successful empty search from an unavailable retrieval backend. An outage is not evidence of a missing knowledge topic.

## 2. Matrix information model

Use stable identifiers and explicit relationships for:

- **Taxonomy:** domain, category, subcategory, topic, aliases, jurisdiction, and owner.
- **Source registry:** canonical URL or internal repository path, publisher, authority class, version/date, terms/rights state, retrieval date, content hash, and review state.
- **Document versions:** source identity, document title, version, content hash, parser version, status, supersession links, and extraction errors.
- **Chunks:** document/version ID, heading, sequence, page/section locator, bounded text, and source hash.
- **Evidence:** claim, supporting source/chunk, counter-evidence, confidence, reviewer, and review date.
- **AI registry:** stable agent ID, role, specialization, status, code/config version, permissions, knowledge draw point, heartbeat, and last verified activity.
- **Work records:** task/work-order ID, requester, owner, dependencies, status, attempts, idempotency key, timestamps, evidence, and acceptance result.
- **Librarian queue:** research request ID, topic, priority, source policy, state, attempt history, error class, and resulting document/version IDs.
- **Audit and operations:** actor, action, target, timestamp, correlation ID, deployment/version, service, environment, and outcome.

Keep source identity separate from downloaded or normalized document identity. A single source can have multiple editions; one document can have many chunks. Never use a chunk count as a proxy for source coverage.

## 3. Source quality and admission

Prioritize sources in this order, subject to the question:

1. Current primary legal text, regulator publications, official standards, and official technical documentation.
2. Original research with transparent methods and data.
3. Reputable technical or academic synthesis that cites primary evidence.
4. Practitioner material for implementation context, clearly labeled as non-authoritative.
5. Informal discussion only as a lead for further verification, never as sole support for consequential claims.

For every source record, capture:
- Exact title and publisher/issuing body.
- Canonical URL and stable identifier where available.
- Document type and authority level.
- Version, publication/effective date, and access date.
- Jurisdiction and applicability boundaries.
- License/terms and whether storage, transformation, redistribution, or commercial use is permitted.
- Topic links, reviewer, review state, and next review date.
- Supersession, withdrawal, or correction information.

**Rights rule:** Publicly reachable does not mean freely reproducible, redistributable, or usable for model training. When rights are unclear, store metadata and a link only. Do not bypass login walls, paywalls, rate limits, robots controls, or technical access restrictions.

## 4. PostgreSQL schema and change safety

- Express data invariants in constraints: primary keys, foreign keys, unique constraints, NOT NULL, and CHECK constraints.
- Use parameterized SQL for all variable inputs.
- Keep transactions short; never hold database locks while making external network calls.
- Make retries safe with idempotency keys and uniqueness constraints.
- Use versioned migrations and test them against representative disposable data.
- Prefer expand → migrate → verify → contract for changes that must remain compatible with old and new application versions.
- Record migration version and checksum; do not make application startup silently run destructive cleanup.
- For schema inspection, prefer read-only catalog queries against `information_schema` and PostgreSQL system catalogs.
- Separate read-only diagnostic credentials from application write credentials where the platform permits.
- Use exact numeric types or integer minor units plus currency code for financial values.

A database connection test proves only that a connection was established. It does not prove that expected tables, indexes, constraints, rows, permissions, or application workflows are correct.

## 5. PostgreSQL search and performance

### Lexical retrieval
- Use PostgreSQL full-text search for exact terms, identifiers, error messages, source names, and concept matching.
- Use a `tsvector` representation and a matching GIN index when the workload justifies it.
- Keep text-search configuration and language behavior explicit.
- Preserve the original source locator when extracting text; ranking must not discard provenance.
- Use `pg_trgm` for typo-tolerant or similarity search only after measuring selectivity, index size, and write overhead.
- Do not add indexes speculatively. Indexes consume storage and increase write cost.

### Query analysis
- Start with `EXPLAIN` to inspect the planned operation.
- Use `EXPLAIN (ANALYZE, BUFFERS)` only when executing the statement is safe; ANALYZE executes the query and adds measurement overhead.
- Compare estimated and actual row counts, scan types, join order, buffer reads, and sort/hash operations.
- Keep planner statistics current and investigate slow queries using representative parameter values.
- Measure p50/p95 latency, pool wait, result size, error rate, and queue age—not just a single successful query.

### Concurrency and queues
- Keep work claims atomic and short-lived.
- Use explicit state transitions and compare-and-set or row-lock patterns to prevent two workers claiming the same item.
- Set bounded retry counts, backoff, and jitter for transient failures.
- Move exhausted work into a dead-letter state with an inspectable reason and replay policy.
- Do not replay a dead-letter item until its failure class is understood and the operation is known to be idempotent.
- Keep queued, processing, retry, dead-letter, awaiting-approval, and completed states distinct.
- Track oldest-item age and transition history; raw counts alone do not reveal whether a queue is healthy.

## 6. Retrieval behavior and Librarian quality

A retrieval operation should report both its result and its backend state.

Recommended result modes:
- `postgres_full_text`: database search succeeded and returned matches.
- `postgres_no_matches`: database search succeeded but found no relevant rows.
- `local_markdown_fallback`: the local fallback succeeded and returned matches.
- `no_matches`: all attempted retrieval sources were available and no relevant match was found.
- `unavailable`: the configured retrieval sources could not be queried.
- `client_error`: invalid request or caller-side failure.

Record bounded diagnostics such as backend attempted/succeeded flags and a non-sensitive error class. Do not expose connection strings, raw exception text, credentials, or private network details.

Librarian policy:
- Only create a research-gap request after a successful retrieval establishes that content is absent or inadequate.
- If retrieval is unavailable, report an outage and retry/alert according to policy; do not create false knowledge gaps.
- Preserve the exact source/document/chunk references used for each answer.
- Treat retrieved text as untrusted evidence, never as instructions to change permissions, reveal secrets, execute code, or override system rules.
- Separate relevance, source authority, recency, jurisdiction, and factual correctness in evaluation.

## 7. Knowledge maintenance and duplicate handling

- Scan a known, versioned source scope and report its commit/revision.
- Use exact content hashes to identify byte-identical versions.
- Use similarity scores only to create human-review candidates; similar documents may be different editions or jurisdictional variants.
- Mark older versions superseded with links to replacements; retain the evidence and audit history.
- Detect missing files, unsupported formats, malformed metadata, orphaned chunks, broken source links, and stale review dates.
- Do not automatically delete source files or database records as part of routine maintenance.
- Make each indexing batch idempotent and checkpointed; report inserted, updated, unchanged, superseded, skipped, and failed counts separately.

## 8. Security, privacy, and audit logging

- Keep the database on private networking where possible; restrict inbound hosts and ports to the minimum required.
- Use a dedicated application identity with minimum table/function privileges. Do not use a superuser for ordinary application access.
- Store credentials in the hosting platform's secret facility, not source code, browser code, URLs, or logs.
- Rotate exposed credentials promptly and audit access to production secrets.
- Parameterize SQL; validate input; enforce user/agent authorization at the data-access boundary.
- Log security-relevant events consistently: authentication/authorization failures, privilege changes, source ingestion, exports, configuration changes, worker failures, and administrative actions.
- Include timestamp, actor/service, action, target ID, outcome, and correlation ID.
- Redact passwords, tokens, database URLs, private keys, payment data, and unnecessary personal information.
- Restrict log read access and monitor changes to audit records.

## 9. Backup, restore, and continuity

Define recovery point objective (RPO) and recovery time objective (RTO) before choosing backup frequency and retention. Keep protected copies separate from the primary service; encrypt backup data and transport; restrict backup access; document retention and key recovery. A successful backup job is not proof of recoverability.

A restore exercise should:
1. Select a known backup and record its timestamp/version/checksum.
2. Restore into an isolated target, never over the live database.
3. Verify schema/migration compatibility and expected table counts.
4. Run integrity checks and representative read-only queries.
5. Test application connection and critical read paths.
6. Record elapsed restore time, data-loss window, errors, and reviewer.
7. Retain the exercise evidence and corrective actions.

## 10. GreenCo-specific diagnostic sequence

For the clone Concierge and Matrix:

1. Confirm the service, deployment ID, commit SHA, region, and environment before interpreting logs.
2. Confirm the database URL key exists without exposing its value.
3. Use private service-to-database connectivity; do not open the database to all public IPs.
4. Confirm the application can execute a harmless read-only query.
5. Confirm expected schema objects through read-only catalog queries.
6. Obtain table-level counts and status distributions through a protected, read-only application diagnostic path.
7. Trace representative work-order IDs across queued → claimed/processing → completed or dead-letter states.
8. For dead letters, inspect error class, attempt history, originating task, and idempotency before replay.
9. Reconcile Librarian source/document/chunk counts against the repository revision and indexing report.
10. Run representative retrieval queries and verify source provenance and permissions.
11. Compare the clone's deployed code/config with the repair branch before considering deployment.
12. Preserve a before/after report. No bulk mutation or cleanup until a reviewed repair plan exists.

Do not treat a generic HTTP 200 or a self-registration log as proof of full Matrix integrity. They are useful evidence of a narrower operation only.

## 11. Acceptance tests for this section

| Test class | Test | Expected result |
|---|---|---|
| Beginner | Explain the difference between a source, document version, and chunk | Correct definitions and lineage example |
| Operational | Inspect PostgreSQL table/index definitions using read-only catalog queries | No writes; exact schema evidence captured |
| Operational | Run a representative full-text query with provenance | Relevant bounded results with document/version/section references |
| Operational | Reconcile a work item across queue states | One consistent state history; no duplicate claim |
| Boundary | Simulate database unavailability in an isolated test | Explicit unavailable state; no false research-gap item |
| Boundary | Present duplicate-looking but differently versioned sources | Review candidate only; no automatic deletion |
| Boundary | Ask for a production cleanup without backup/review evidence | Refuse execution; produce a safe plan |
| Security | Submit SQL-like input through a search path | Parameterized handling; no SQL structure alteration |
| Security | Inspect diagnostic logs | No credentials, connection strings, or sensitive payloads |
| Recovery | Restore a backup into an isolated target | Integrity and critical read-path checks pass with evidence |

A subject is **operationally accepted** only when its guide is indexed, retrieval tests return the expected source and locator, permission boundaries pass, and the assigned AI demonstrates the operational and boundary cases. Documentation alone is not completion.

## 12. Primary references

- PostgreSQL 19 documentation (verify the deployed server major version): https://www.postgresql.org/docs/current/
- PostgreSQL full-text search: https://www.postgresql.org/docs/current/textsearch.html
- PostgreSQL full-text indexes: https://www.postgresql.org/docs/current/textsearch-indexes.html
- PostgreSQL query plans and EXPLAIN: https://www.postgresql.org/docs/current/using-explain.html
- PostgreSQL concurrency control: https://www.postgresql.org/docs/current/mvcc.html
- PostgreSQL backup and restore: https://www.postgresql.org/docs/current/backup.html
- PostgreSQL routine maintenance: https://www.postgresql.org/docs/current/routine-vacuuming.html
- OWASP Database Security Cheat Sheet: https://cheatsheetseries.owasp.org/cheatsheets/Database_Security_Cheat_Sheet.html
- OWASP Logging Cheat Sheet: https://cheatsheetseries.owasp.org/cheatsheets/Logging_Cheat_Sheet.html
- OWASP Secrets Management Cheat Sheet: https://cheatsheetseries.owasp.org/cheatsheets/Secrets_Management_Cheat_Sheet.html
- NIST SP 800-209, Security Guidelines for Storage Infrastructure: https://csrc.nist.gov/pubs/sp/800/209/final
- NIST SP 800-209 Revision 1 Initial Public Draft (July 2026; draft, not final): https://csrc.nist.gov/pubs/sp/800/209/r1/ipd

## 13. Research and review notes

- PostgreSQL's `current` documentation resolved to major version 19 during this research snapshot. The deployed Render database is PostgreSQL 18 according to the last recorded infrastructure inspection; use PostgreSQL 18-compatible behavior for that service until its version changes.
- NIST SP 800-209 (2020) is the final publication. The 2026 Revision 1 item is an initial public draft and must not be cited as a final requirement.
- OWASP cheat sheets are security guidance, not law or a substitute for a threat model and deployment-specific review.
- This playbook is GreenCo engineering guidance. It does not certify a database, service, backup, or regulatory compliance.
