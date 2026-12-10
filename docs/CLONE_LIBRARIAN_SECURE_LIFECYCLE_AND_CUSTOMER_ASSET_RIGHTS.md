# Clone Librarian Secure Lifecycle, Compression and Customer Asset Rights

**Status:** Architecture specification committed to an isolated Clone feature branch. This is not a claim that the runtime, database schema, archive service, scanner, or rights enforcement is live.
**Scope:** Clone only. Master, production data and public services are excluded.

## 1. Keep two ownership domains separate

### Librarian knowledge and file governance
Controls reference-library sources and files: provenance, publisher, license/rights state, jurisdiction, versions, hashes, quarantine, scan evidence, duplicate relationships, archive state and retention.

### Customer Identity, Ownership and Asset Rights Matrix
Controls customer-created assets: people and organizations, account membership and delegated authority, stable asset IDs, creators, legal owners, joint owners, licensees, administrators, rights and scopes, version/fork/derivative lineage, authorization evidence, transfers and audit history.

Creator, legal owner, licensee and account administrator are distinct roles. Editing, paying for hosting, forking, or belonging to an account does not itself transfer ownership. Customer assets and private business materials are tenant-scoped and are not copied into general knowledge volumes by default. Librarian may ask the rights service whether an item can be indexed; it cannot decide ownership or transfer rights.

## 2. Proposed data contracts

- customer_identity, customer_membership, customer_authority
- created_asset, asset_party_right, asset_version, asset_lineage
- rights_evidence, rights_event (append-only), asset_export_receipt
- knowledge_source, knowledge_document, knowledge_version, quarantine_receipt
- acquisition_request, admission_review, duplicate_link, archive_manifest, retention_decision

Use stable opaque IDs, tenant-scoped foreign keys, constrained state transitions, least-privilege roles and append-only audit events. Keep secrets and unnecessary identity documents out of ordinary catalog rows; protect sensitive evidence and backups separately.

## 3. AI information request and controlled acquisition

1. Authenticate the requesting Clone agent; check role, tenant, purpose and requested scope.
2. Search approved Matrix knowledge first. Return source, version, freshness and review history when available.
3. If evidence is missing or stale, create a deduplicated acquisition request with reason, source class, required version/freshness and size/time limits.
4. Librarian policy authorizes the source. All network access goes through the controlled Connection Checker, with HTTPS, DNS/IP and redirect revalidation, bounded time/bytes/MIME/file count.
5. Store downloaded bytes in isolated quarantine with generated object ID, source URL, fetch time, immutable receipt and SHA-256. Never execute downloaded content.
6. Scan the exact stored bytes. Missing, failed, timed-out or indeterminate scanner results fail closed. Inspect signatures, parser limits, archive traversal, symlinks, active content and decompression-bomb indicators.
7. Independently review provenance, publisher, rights/license, jurisdiction, version/date, completeness and quality. A clean malware scan does not prove accuracy or legality.
8. Admit and index only after all required reviews and approvals. Preserve original bytes, review evidence and source/version links. Pending, quarantined, rejected or held content is never retrievable as trusted knowledge.

Agent requests are proposals, not permission to fetch freely. Agents cannot approve their own acquisitions or bypass the Librarian.

## 4. Compression and archive service — explicit requirement

Compression is a first-class Librarian storage capability, not an incidental file option. It must support:

- Pack approved files, logs and eligible knowledge-volume members into bounded, versioned archives.
- Compress and encrypt archives at rest using managed keys. Key material must never appear in manifests, source code, user-visible output or logs.
- Store a manifest containing archive ID, format and format version, member paths, original sizes, compressed sizes, per-member SHA-256, archive SHA-256, source/document/version IDs, encryption key reference, pack time and retention class.
- Reject path traversal, absolute paths, duplicate member paths, symlinks, special files, oversized members, excessive expansion ratios and malformed archives.
- Support on-demand retrieval of one member or an entire volume without requiring the requesting AI to understand archive internals.
- Unpack only into a temporary isolated location; validate paths, member count, sizes and every hash before atomically publishing restored files.
- Preserve logical document IDs, source provenance, version history and rights metadata across pack/unpack cycles.
- Recover safely from interrupted packing/restoring; incomplete archives remain untrusted and are never advertised as available.
- Verify periodic restore samples and record results. Compression ratio is a metric, not proof of success; byte-for-byte restore fidelity is the acceptance criterion.

Never remove the original or last-known-good copy merely because a compressed archive exists. Source cleanup is a separate retention decision requiring verified backup/restore evidence and authorization.

## 5. Versioning and duplicate protection

- Keep immutable source versions and hashes. A new download never overwrites the last approved version.
- Track latest_seen separately from last_approved; newest does not mean trusted.
- Store publisher version labels, publication date, retrieval time, review status and content hash.
- Hash matches nominate duplicate candidates only. Confirm byte length and byte-for-byte equality before declaring an exact duplicate.
- Similarity, revised editions and translations are review candidates, never automatic deletion candidates.
- Link exact duplicates while preserving every receipt, original and provenance record.
- If an update fails review, retain the prior approved version as retrievable and record the failed attempt.

## 6. Retention and log maintenance

Classify data as protected (rights evidence, approvals, transfers, provenance, security events, deletion decisions and audit history), transient (cache, temporary work files, bounded diagnostics), or knowledge lifecycle (superseded/unused content).

Maintenance first reports candidates. Then archive or quarantine, verify backup and restore, observe the configured retention window, and permit deletion only through a separate authorization. Keep tombstones and deletion receipts. Never auto-delete the only copy, last approved version, customer asset, ownership evidence or protected audit event. Diagnostic logs may rotate only while the protected audit trail remains intact.

## 7. Permission boundaries

- Clone agents: request and retrieve authorized evidence; propose additions. No raw database access, direct Internet fetch, self-approval or rights changes by default.
- Librarian: catalog, verify, quarantine, index and maintain approved knowledge. No customer ownership determination or rights transfer.
- Connection Checker: bounded policy-authorized acquisition only. No rights or truth approval.
- Customer: manage own assets and explicitly delegated rights; no cross-tenant access.
- Organization administrator: manage delegated workspace permissions; no override of legal ownership without authority evidence.
- Owner/reviewer: approve policy-defined high-impact actions with an auditable evidence reference.

Use deny-by-default authorization, explicit service identities, short-lived scoped grants and separate reader/writer credentials. The Librarian read role must not gain access to customer asset tables merely because both domains use Matrix.

## 8. Acceptance tests

- Admission state machine: every invalid transition fails closed; quarantine/pending/rejected items cannot be searched, retrieved, indexed or executed.
- Scanner missing/error/timeout and harmless synthetic malicious fixtures; URL redirect/DNS/IP policy, limits, MIME, path traversal, symlink and archive-bomb rejection.
- Provenance, rights, freshness, completeness, quality, uncertainty and conflicting-source handling.
- Failed version update leaves last approved version available.
- Exact duplicate verification including same-hash/different-bytes simulation; similarity is review-only.
- Compression round trip is byte-identical; tampered archive/member, wrong key, missing member, interrupted pack/restore and crash recovery fail safely.
- Retention dry-run, approval, legal hold, backup verification, tombstone and audit immutability.
- Cross-tenant denial; creator is not assumed to be owner; licensee/admin is not assumed to be owner; edit/fork/payment does not transfer rights; transfer requires evidence and authorized approval.
- Export/import preserves asset IDs, versions, lineage, rights metadata and integrity receipts.
- Every registered Clone agent can request and retrieve only permitted evidence, with source/version IDs recorded.

## 9. Implementation order and hard gates

1. Reconcile current branch ancestry and open Librarian/Connection Checker PRs; reuse existing code rather than duplicating it.
2. Define migration-neutral interfaces, state machines, tenant keys and permission contracts.
3. Implement immutable version/provenance and admission transitions using verified existing quarantine/scanner mechanisms.
4. Implement the archive manifest, pack, on-demand member retrieval, isolated unpack and restore verification.
5. Implement the separate customer identity, asset and rights model and authorization service.
6. Add retention dry-run, archive, restore and approval-gated deletion.
7. Run unit and disposable PostgreSQL integration tests with synthetic data; verify Clone-vs-Master identity, grants, tenant isolation and backup/restore independently.
8. Only after independent isolation proof and owner approval may live Clone migrations, Matrix writes or outbound acquisition be considered.

Until those gates pass, live Matrix writes/migrations, unrestricted Internet access, scanner bypass, automatic deletion, rights transfer, public sharing, production/Master changes, deployment and paid actions remain disabled.

## 10. Current evidence boundary

Previously reviewed source showed a knowledge catalog, source/rights filters, exact-duplicate confirmation, non-destructive section retirement and a quarantined file status. Separate open review work covers Librarian admission and Connection Checker acquisition. These are not proof that the complete lifecycle or production malware scanning is active. The task register also records an unresolved Clone-vs-Master database identity warning. No live database access or write is authorized by this specification.

## Implementation checkpoint — 2026-12-10

The Clone integration candidate now includes `customer_asset_rights.py` (restored from the dedicated lifecycle/rights feature branch) alongside the updated database connection boundary and Librarian admission integration. The rights service remains a source candidate only: its exact-head regression, CodeQL, disposable-PostgreSQL, tenant-isolation and adversarial authorization acceptance must pass before merge. No managed database schema has been applied and no customer records have been created or migrated.


## Exact-head acceptance record — 2026-12-10

Candidate branch `fix/clone-archive-rights-acceptance-2026-12-10`, source commit `a24e624f10cdd05bc0c619bc8bf1f4951e770bcd`:
- Full regression/security workflow: passed.
- Disposable PostgreSQL acceptance workflow: passed.
- External hosted smoke workflow: skipped by the existing gate; no hosted behavior is claimed.
- CodeQL: pending a completed run.
- Managed database migration, Matrix write, runtime deployment and customer-data operation: not performed.
