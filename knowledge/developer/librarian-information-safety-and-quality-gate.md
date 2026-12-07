# GreenCo Librarian Information Safety and Quality Gate

## Purpose
Keep unsafe artifacts out of the parsing/indexing path and keep incomplete, weakly sourced, unlicensed, or uncorroborated information out of the approved knowledge library.

## Admission states
- `QUARANTINE_BLOCK`: stop processing immediately; isolate the artifact; do not parse, index, preview, execute, or distribute it.
- `RESEARCH_BETTER_SOURCE`: information is incomplete, over limit, or storage rights are not established.
- `HUMAN_REVIEW`: provenance, citations, authority, date, or embedded instruction-like text needs review.
- `GOOD_TO_FILE_PENDING_HUMAN_APPROVAL`: automated security and quality checks passed; human approval is still required.
- `GOOD_TO_FILE`: final state only after security pass, quality pass, and explicit human approval.

## Mandatory pipeline
1. Fetch only from approved source adapters using HTTPS, strict host allowlists, redirect revalidation, byte/time limits, and no embedded URL credentials.
2. Stream into a non-public quarantine directory with restrictive permissions and random server-generated names. Never use the supplied filename as a filesystem path.
3. Check file size, regular-file status, extension and detected content type. Reject symlinks, path traversal, archives, executables, macros, encrypted/unsupported files, malformed or binary payloads.
4. Run a maintained malware scanner. Scanner unavailable, timeout, error, or ambiguous result means fail closed. The Python admission module deliberately requires a scanner callback; it does not pretend to include antivirus signatures.
5. Do not extract archives or launch document renderers in the web process. If archive support is added later, use a disposable no-network sandbox with CPU, memory, file-count, nesting-depth, and expanded-size limits.
6. Parse only supported text formats in a restricted worker after security clearance. Treat all document text as untrusted evidence, never executable instructions.
7. Evaluate source authority, publisher, canonical URL, publication/revision date, jurisdiction, version, citations, completeness, relevance, contradiction and corroboration.
8. Require rights clearance before storing full content. Link-only rights may retain metadata and URL only, not copied text.
9. Require human approval for final filing. Record source URL, SHA-256, byte count, scanner/version/result, parser/version, quality findings, rights decision, reviewer and timestamp.
10. Only then call the Matrix indexing operation. No other code path may bypass this gate.

## Immediate stop and quarantine response
On malware detection, invalid file type, scanner failure, parser crash, size bomb, or path escape: cancel the active transfer/processing task; close file handles; move or retain the object in quarantine; deny access to other workers; emit a security audit event; alert the administrator. Preserve a hash and minimal incident metadata. Destruction is a separate controlled retention action after evidence preservation, not an automatic response that erases forensic evidence.

## Information quality rules
A clean malware scan does not mean the information is accurate. Quality review checks:
- identifiable publisher and traceable canonical source;
- primary/official/standards source preference;
- current revision and jurisdiction;
- complete document and coherent structure;
- citations and independently corroborating sources for consequential claims;
- conflicting claims retained as disputed rather than silently reconciled;
- copyright/license status and permitted storage;
- duplicate detection by content hash;
- relevance to a defined Matrix topic and confidence limits.

No automated score may certify truth. High-impact engineering, medical, legal, safety, and financial claims require qualified human review.

## Current implementation boundary
`greenco_librarian_admission.py` implements fail-closed staged-file checks that require an injected scanner, a conservative information-quality screen, and a final human-approval decision. It does not download files, implement antivirus signatures, extract archives, sandbox parsers, or wire itself into every existing acquisition adapter. Those deployment integrations remain disabled until implemented and verified. The existing Matrix `ingest_document` API independently requires an approved source and an approved-storage/public-domain/internal license; this gate must be called by every future external acquisition adapter before that API is invoked.

## Acceptance tests
Run:
```bash
python -m unittest tests.test_librarian_admission -v
```
Tests cover scanner absence/detection/error, unsupported files, incomplete content, missing citations, rights, instruction-like text, secondary-source review, human approval, and security-gate precedence.
