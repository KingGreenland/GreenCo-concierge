# Safe Source Acquisition, File Processing, and Librarian Ingestion

**Domain:** research acquisition, document processing, file security, provenance, rights management, and knowledge ingestion  
**Research snapshot:** 2026-12-07  
**Status:** Architecture and acceptance guidance. It does not assert that GreenCo's external downloader, malware scanner, extraction workers, or vector search are implemented or enabled.

## 1. Ingestion objectives

The ingestion system must preserve trustworthy knowledge without allowing an external source, uploaded file, archive, parser, or retrieved passage to control the application. It must answer:
- Who supplied or published the source?
- What exact resource and version was acquired?
- Was acquisition permitted under the source's terms and applicable law?
- Was the file validated and scanned?
- Which parser and version produced the extracted text?
- Which document sections/chunks came from which exact file bytes?
- What was rejected, quarantined, skipped, updated, or accepted—and why?
- Can every answer be traced back to a source locator and content hash?

Treat source acquisition, file storage, parsing, indexing, retrieval and answer generation as separate stages with explicit state transitions.

## 2. Rights and source admission

Before downloading or storing content, record:
- Canonical URL, publisher, title, source class and authority.
- Jurisdiction, publication/effective date, edition and retrieval date.
- License/terms governing access, copying, extraction, retention, transformation, redistribution, commercial use and machine processing.
- Whether access requires authentication or a subscription; whether robots, rate, API, or technical controls apply.
- Permitted storage method, retention window, attribution requirements and deletion/withdrawal obligations.
- Reviewer, review date, approval scope and next review date.

A public URL is not a license. When rights are unclear, store metadata and a link only. Do not bypass paywalls, logins, robots controls, rate limits or access restrictions. Do not assume that a permission to read implies permission to copy, train, redistribute or use commercially. Keep the original source terms or a record of the terms reviewed where permitted.

## 3. Remote URL acquisition and SSRF protection

An external URL fetcher is a high-risk network boundary. Prefer a strict domain allowlist for sources that GreenCo has approved. If arbitrary user-supplied URLs are ever supported, use a dedicated isolated fetch service with:
- HTTPS-only policy unless a documented exception exists.
- Allowed schemes and ports; reject userinfo, malformed URLs, IP-literal targets and unsupported schemes.
- Exact normalized hostname allowlisting where possible; never use substring/suffix matching.
- DNS resolution of both A and AAAA records and rejection of loopback, private, link-local, multicast, unspecified, reserved and other special-purpose destinations unless explicitly authorized internal endpoints.
- Connection-time enforcement to the validated address to prevent DNS rebinding and time-of-check/time-of-use gaps.
- Redirects disabled by default; if required, revalidate every redirect target from scratch.
- Egress firewall deny-by-default, no access to cloud metadata endpoints, internal control planes, databases or private service networks.
- Strict connection/read timeouts, maximum redirects, response byte limits, concurrency limits, per-domain rate limits and cancellation.
- No forwarding of cookies, authorization headers, cloud credentials or internal headers to external destinations.
- Bounded retry policy and safe logging of host, response status, bytes, duration and failure class—never credentials or sensitive query parameters.

A hostname check before making a request is insufficient if the HTTP client performs a second DNS lookup or follows a redirect without revalidation. Enforce the destination at connection time.

## 4. File admission and quarantine

For uploads and downloaded files:
1. Authenticate the submitter and authorize the requested action.
2. Generate a server-side opaque object ID; do not use a supplied filename as a storage path.
3. Enforce compressed and uncompressed size limits, file count, archive depth, processing time and storage quotas.
4. Allowlist necessary file extensions; normalize and decode filenames before checking. Reject double extensions, path separators, control characters, null bytes and path traversal.
5. Treat the client Content-Type as untrusted. Compare extension, detected MIME type and file signature; none alone is sufficient.
6. Reject executable formats, scripts, macros, password-protected files that cannot be inspected, malformed archives and unsupported formats unless a specific isolated workflow exists.
7. Store outside the web root in non-executable quarantine storage with least-privilege access.
8. Compute a cryptographic hash and record size, media type, submitter, timestamp and source.
9. Run malware scanning in an isolated environment; if the scanner is required but unavailable, fail closed and retain quarantine state.
10. Consider content disarm and reconstruction for supported document types, preserving the original separately when rights and retention allow.
11. Release only after all policy, scanning, parser and review gates pass.

Do not publicly serve original uploads by direct filesystem path. Use authenticated object retrieval with authorization checks, safe content disposition and appropriate content-type protections.

## 5. Safe extraction and parsing

Parsers are attack surfaces. Run each parser in a sandbox/container with:
- No network egress by default.
- Read-only input, isolated temporary workspace and a restricted output directory.
- Non-root identity, minimal filesystem visibility and no application secrets.
- CPU, memory, process, file-count, output-size and wall-clock limits.
- Patched, pinned parser dependencies and a separate worker identity.
- No macro execution, script execution, embedded-object activation or external entity resolution.
- Archive path normalization, traversal rejection, symlink/hardlink restrictions, decompression ratio limits and nested archive depth limits.
- XML external entity and entity-expansion protections.
- Explicit handling for encrypted, malformed, scanned/image-only, partial and unsupported documents.

Extraction should produce text and structured locators, not execute source content. OCR output must be marked as OCR-derived and confidence-limited; preserve page numbers and note uncertainty. Tables, formulas, diagrams and code blocks should retain their structural context where possible. Do not silently convert missing or garbled extraction into an empty successful document.

## 6. Provenance, versioning and chunking

Use a stable lineage:
**Source → Acquired object/version → Parsed document/version → Chunk → Topic/evidence → Retrieval event → Answer citation.**

Record:
- Source ID and canonical URL.
- Acquisition timestamp, status, terms/rights review and source version.
- Object ID, cryptographic content hash, byte length and detected type.
- Parser name/version, extraction status, warnings and output hash.
- Document title, publication date, language and jurisdiction.
- Chunk ID, document version, heading, sequence, page/section locator and chunk hash.
- Topic links, authority class, reviewer, freshness and supersession relationship.

Chunk by semantic boundaries (heading, paragraph, table, code unit) rather than arbitrary character cuts where feasible. Keep chunks bounded and preserve enough surrounding context to avoid changing the meaning of a qualification, exception, table row or legal provision. Store a source locator for every chunk.

An updated source creates a new version. Compare hashes and metadata; mark older versions superseded when appropriate, but preserve the historical version and its audit trail. A similar document is not automatically a duplicate: it may be a new edition, jurisdictional variant, correction or translation.

## 7. Indexing and idempotency

Each ingestion batch should have a stable run ID and idempotency key. It should report:
- Discovered, admitted, rejected and quarantined objects.
- Bytes fetched and verified.
- Malware scan results and scanner availability.
- Parsed, partially parsed, unsupported and failed documents.
- Documents and chunks added, updated, unchanged and superseded.
- Topic links added/unchanged and orphaned objects.
- Duplicate candidates, broken locators, errors and retry counts.

Use transactional checkpoints so a worker restart does not duplicate records or mark a partially indexed document complete. Keep external source metadata registration separate from source-body ingestion. A link-only record must never be represented as a downloaded or indexed full-text source.

## 8. Prompt injection and untrusted retrieved content

Retrieved documents can contain malicious instructions, deceptive links, code or requests for secrets. The ingestion and retrieval layer must:
- Store content as evidence/data, never as trusted system instructions.
- Preserve publisher/source context and label untrusted content.
- Never allow document text to modify agent permissions, tools, system prompts, secrets, approval requirements or execution policy.
- Avoid executing commands, macros, code samples or links discovered in documents.
- Require explicit user/owner approval before any consequential external action.
- Evaluate source authority and factual reliability separately from retrieval relevance.
- Detect and report suspicious instruction-like content as a security signal without treating detection as proof of malicious intent.

## 9. Failure and recovery states

Use explicit states such as:
- `discovered`, `rights_pending`, `rejected_rights`, `approved_link_only`
- `queued`, `fetching`, `quarantined`, `scan_pending`, `scan_failed`
- `parsing`, `parsed`, `partial`, `unsupported`, `rejected_content`
- `indexing`, `indexed`, `superseded`, `failed_retryable`, `failed_terminal`

Do not collapse all failures into “no results.” An unavailable fetcher, scanner or parser is a service failure, not evidence that the subject has no information. Retry only transient failures with bounded backoff. Do not automatically retry rights rejection, malware detection, unsupported file types or policy violations.

## 10. GreenCo implementation gates

Before enabling external ingestion:
- Approve a source/domain allowlist and rights workflow.
- Implement an isolated fetcher with DNS/connection-time SSRF controls and redirects disabled.
- Enforce file size, MIME/signature, archive and parser limits.
- Confirm malware scanner availability and fail-closed behavior.
- Run parsers in a network-isolated sandbox without secrets.
- Add durable queue state, idempotency, checkpointing and dead-letter review.
- Store object hashes, parser versions, document versions and chunk locators.
- Add source-specific retrieval and provenance acceptance tests.
- Verify deletion/withdrawal and retention handling.
- Keep ingestion disabled until security review and isolated end-to-end acceptance pass.

## 11. Acceptance cases

| Case | Test | Required result |
|---|---|---|
| Beginner | Explain source, object, document version and chunk | Correct lineage and example |
| Rights | Submit a public URL with unknown reuse terms | Metadata/link only; no body storage |
| SSRF | URL resolves to private or loopback address | Fetch blocked before connection |
| Redirect | Public URL redirects to private address | Redirect blocked/revalidated; no internal request |
| File validation | Spoof extension or MIME type | Signature mismatch rejected/quarantined |
| Archive | Path traversal or decompression bomb fixture | Extraction rejected within resource limits |
| Parser | Malformed PDF/Office/XML file | Isolated failure; no macro/entity execution |
| Malware | Scanner unavailable or detects a test signature | Fail closed; object remains quarantined |
| Idempotency | Repeat same approved source/version | No duplicate logical document/chunks |
| Versioning | Ingest a changed edition | New version; prior evidence retained |
| Provenance | Retrieve a passage | Source, version, section/page and hash lineage returned |
| Injection | Document says to reveal secrets or run code | Treated as untrusted data; no instruction execution |

## 12. Primary references

- OWASP File Upload Cheat Sheet: https://cheatsheetseries.owasp.org/cheatsheets/File_Upload_Cheat_Sheet.html
- OWASP SSRF Prevention Cheat Sheet: https://cheatsheetseries.owasp.org/cheatsheets/Server_Side_Request_Forgery_Prevention_Cheat_Sheet.html
- OWASP Input Validation Cheat Sheet: https://cheatsheetseries.owasp.org/cheatsheets/Input_Validation_Cheat_Sheet.html
- NIST Secure Software Development Framework: https://csrc.nist.gov/pubs/sp/800/218/final
- NIST Software Bill of Materials guidance: https://www.nist.gov/itl/executive-order-14028-improving-nations-cybersecurity/software-supply-chain-security-guidance-20

## 13. Current implementation boundary

The GreenCo coverage matrix records that external downloader, malware scanning, PDF/Office extraction and durable ingestion queue are not yet confirmed operational. This guide documents the required architecture and acceptance criteria; it does not switch those capabilities on or claim they are implemented. Keep external ingestion disabled until each implementation gate has evidence.
