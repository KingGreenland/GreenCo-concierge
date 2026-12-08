# GreenCo Matrix Unified Platform and Clone Ownership Plan

**Status:** design plus source-level authorization primitive; not deployed  
**Target:** isolated Clone Concierge branch only  
**Safety rule:** no database migration, ingestion, worker activation, credential change, ingress change, or Render deployment until the applicable isolation and owner-authentication gates pass.

## 1. Product boundary

Matrix is GreenCo's durable knowledge and provenance foundation. It is not a single prompt, a disposable vector index, or a directory of unreviewed files. It stores and relates knowledge, sources, creator-owned files, tested procedures, and development history. Active agents receive only the relevant authorized subset through a common retrieval interface.

The Clone Concierge is the only active development owner for this work. Master remains suspended and is not a source of runtime authority. Existing Master records must be preserved until a verified, reversible transfer plan exists.

## 2. Matrix logical layers

1. **Original source library:** original documents, source URLs, license/provenance, creator/owner, version, checksum, and storage location.
2. **Catalog and taxonomy:** topics, subtopics, jurisdictions, entities, concepts, relationships, and source-to-topic links.
3. **Working knowledge:** extracted text, language, normalized metadata, chunk boundaries, embeddings/search indexes, and citations back to originals.
4. **Tested capability knowledge:** procedures, prerequisites, environment/version, test evidence, known failures, safety limits, and last verification date.
5. **Project and operating history:** decisions, work orders, per-agent operating logs, repairs, test runs, handoffs, and recovery notes.
6. **External knowledge connections:** source metadata, publisher, authority, license, jurisdiction, freshness, retrieval date, and review status. External content is not copied until the license and source policy explicitly permit it.

Search indexes and embeddings are rebuildable derivatives. Original files, provenance, ownership, approvals, and audit records are preserved independently.

## 3. Pluggable engine architecture

Use one GreenCo-owned Matrix API and interchangeable adapters. Do not combine four upstream codebases into one undifferentiated application.

| Component | Intended responsibility | Integration boundary |
|---|---|---|
| GreenCo Matrix core | ownership, provenance, taxonomy, retention, permissions, audit, recovery, agent API | authoritative GreenCo contract |
| WeKnora evaluation | document/knowledge-base workflows and knowledge graph UX | adapter only after license, security, data model, and resource review |
| Haystack evaluation | ingestion and retrieval pipelines | pipeline adapter; GreenCo remains source of authorization |
| OpenSearch evaluation | hybrid lexical/vector search and scale | search-index adapter; derived index only |
| Wikibase evaluation | structured entities, claims, and relationships | optional graph adapter; references and provenance remain mandatory |

No upstream is yet vendored, installed, or approved for production. Before adoption, record exact upstream commit/tag, license text, notices, dependencies, vulnerabilities, deployment footprint, data export path, and rollback plan. Preserve upstream notices and isolate third-party code/dependencies.

## 4. Creator-owned file model

Every user file and every user-created artifact must carry, at minimum:

- immutable file_id
- owner_id and owner_account_id
- creator_id
- origin_concierge_id
- classification (public, internal, confidential, restricted, secret)
- explicit action permissions (read/write/share/delete/export)
- original storage reference, checksum, media type, and version
- created/updated timestamps and provenance
- retention and legal-hold metadata where applicable

A remote concierge is a device/agent endpoint, not an owner. It may access a file only using server-verified identity claims for the user and the user's account. A concierge identifier is recorded for provenance and audit, never used as a substitute for user identity.

### Authorization sequence

1. Authenticate the user and remote concierge through the trusted account/session layer.
2. Resolve the immutable file record from the server-side repository; ignore ownership claims supplied in request JSON.
3. Check account boundary, owner/creator identity, classification, and explicit ACL.
4. For confidential/restricted/secret data, require recent step-up verification tied to the same subject, account, and identity provider.
5. For non-owner write/share/delete/export, require a separate owner approval tied to the exact file and action.
6. Emit a sanitized audit event; never log file contents, tokens, passwords, keys, or session credentials.
7. Deny by default on missing provenance, unknown classification, malformed ACL, stale verification, or ambiguous identity.

The new greenco_file_access.py module is the first deterministic policy primitive. It does not authenticate users, persist records, or intercept file routes yet. It must be wired only after the current owner-auth implementation and all file endpoints are mapped and reviewed.

## 5. Agent access model

Every AI uses the same Matrix retrieval contract. The caller identity includes a service scope, agent ID, role/capabilities, and owner-authorized user context. Access is evaluated on both the agent and the underlying user/file. Agent membership alone never grants access to personal files.

Initial roles:
- Concierge: user-authorized read/write of the user's own workspace.
- Librarian: catalog, compare, classify, source-check, and manage knowledge records within assigned scope; no silent deletion or privilege escalation.
- Coder/Programmer: read approved technical references and write only to assigned project workspaces.
- Evolver: read test and development evidence; propose changes; cannot self-approve or deploy.
- Coordinator: route approved work orders and report state; cannot override file ACLs or owner approval.
- Owner: final authority for account ownership, sensitive access approvals, and destructive operations.

## 6. Clone ownership transfer

The Clone transfer is a coordinated migration, not a rename operation.

1. Inventory every service, agent, worker, scheduled job, route, queue, table, credential reference, storage bucket, webhook, and external integration.
2. Classify each as Clone-owned, Master-owned, shared infrastructure, third-party, unknown, or retired candidate.
3. For each agent, capture identity, module/version, configuration reference, capabilities, state, queue items, operating-log stream, Matrix permissions, dependencies, and health evidence.
4. Create a Clone-owned destination identity and log stream without overwriting the Master identity.
5. Reconcile open work. Only explicitly approved Clone-eligible items may be copied; never let a Clone worker claim unscoped or Master-owned queue entries.
6. Verify destination records and logs against source counts/checksums before changing routing.
7. Run isolated acceptance tests with disposable data.
8. Enable one Clone worker at a time after the database boundary and queue ownership checks pass.
9. Re-scan dependencies and confirm no runtime Master invocation.
10. Keep Master suspended and recoverable until the Clone passes all independence tests and a separate owner-approved retirement review.

## 7. Required isolation controls

The existing Clone branch uses identity suffixes for some registry/log paths and has a fail-closed Matrix bootstrap flag. These are not equivalent to database isolation.

Before any Matrix writes or coordinator workers are enabled:
- prove whether Master and Clone connection targets are separate using a trusted, owner-authenticated, read-only in-service fingerprint; do not expose connection strings;
- preferably use separate database credentials with separate database/schema grants, or separate databases, with no cross-scope read/write permissions;
- add explicit service_scope to every registry, knowledge, file metadata, operating-log, and queue record;
- scope every query, foreign key, worker claim, and audit lookup;
- add cross-scope negative tests for read, write, update, delete, search, export, and worker claims;
- preserve existing Master records and backfill only after a snapshot and reconciliation plan;
- retain empty public database allowlists; do not expose Postgres for inspection;
- enforce owner authentication and review unrestricted Clone ingress before public testing.

A suffix convention or feature flag alone is not an isolation boundary.

## 8. Data preservation and capacity

- Active working set: low-latency metadata and current project context.
- Searchable archive: preserved documents, older versions, closed work, and historical evidence.
- External repositories: large originals or licensed collections retained at their authoritative source, with stable references and checksums.
- Archive by size and age, but verify the archive and restore path before changing active state.
- Never delete a duplicate automatically. Compare content checksums, source versions, ownership, and references; record a supersession relationship.
- Treat vector indexes as rebuildable; test reconstruction from preserved originals and metadata.
- Use resumable ingestion, bounded batches, backpressure, and retry/dead-letter handling.

## 9. Acceptance gates

The project is not complete until all applicable items are evidenced:

- [ ] current Clone branch head and clean CI results recorded
- [ ] source and license register for every adopted upstream
- [ ] owner-authenticated principal contract documented and tested
- [ ] file ownership metadata persisted and immutable where required
- [ ] all file endpoints call the authorization policy before content access
- [ ] sensitive-file step-up and owner-approval flows tested end-to-end
- [ ] every agent's Matrix permissions and service scope verified
- [ ] separate database/schema grants or equivalent hard isolation proven
- [ ] cross-scope negative tests pass
- [ ] registry, Matrix, logs, queues, and file metadata are scope-filtered
- [ ] transfer inventory reconciled with independent logs and checksums
- [ ] worker claim/retry/dead-letter/recovery tests pass
- [ ] Clone-only deployment approved and deployed SHA verified
- [ ] live Clone acceptance and rollback/restore tests pass
- [ ] Master remains suspended until a separate retirement approval

## 10. Current implementation boundary

Implemented in source on the Clone branch:
- deterministic file-access policy primitive with verified-principal contract, account boundary, owner/creator/ACL checks, sensitive-data step-up, and owner approval for non-owner privileged actions;
- unit tests for the core policy.

Not yet implemented or verified:
- authentication adapter, persistent file ownership schema, file route enforcement, actual owner approval service, Matrix-wide service-scope migration, upstream engine installation, database isolation, runtime agent transfer, deployment, or live acceptance.

Do not describe this as an operational security boundary until the policy is wired into every relevant file access path and tested against the actual auth and storage layers.
