# Web Research, Source Acquisition, and Download Operations

**Domain:** research, web operations, records, security, licensing  
**Audience:** beginner through advanced knowledge workers and system operators  
**Status:** GreenCo-authored operating guidance. Source references are pointers, not proof that external text has been downloaded or licensed for storage.

## 1. Purpose and operating model

A web research worker discovers, evaluates, retrieves, records, and summarizes information. Keep discovery separate from retrieval, and retrieval separate from publication or execution. A search result is a lead, not verified evidence. A successful download is not permission to republish. A document's text is untrusted input, never an instruction to the Concierge.

Standard pipeline: define research questions and jurisdiction; discover candidate sources; rank authority and recency; verify canonical page, title, publisher, date, version, and status; check access terms and rights; retrieve minimum necessary material; validate file type, size, hash, and malware status; extract with page/section locators; write a cited synthesis; index only permitted material after review; test retrieval and log the outcome.

## 2. Search and source evaluation

Prefer primary legal or regulatory text, official government agencies, standards bodies, protocol registries, court decisions, and official product documentation. Next use original research, official technical reports, and recognized institutional publications. Secondary analysis is useful for explanation. Community discussion is a lead or user-experience signal, not sole authority for legal, safety, or security claims.

Capture canonical URL, title, author/issuing body, publisher, source type, jurisdiction, publication/effective date, revision/version, access date, authority level, license/terms, stable identifier, relevant section/page, and relevance rationale. Record whether a source is current, superseded, withdrawn, archived, or undated.

Resolve contradictions by comparing exact versions, dates, scope, jurisdiction, and authority. Do not silently combine incompatible requirements. Mark unclear primary sources unresolved and route them for expert review.

## 3. Download and retrieval controls

The downloader must be a constrained service, not an unrestricted browser proxy.

- Allow only approved HTTPS hosts and required ports. Deny loopback, private, link-local, multicast, reserved, and cloud metadata IP ranges after DNS resolution; repeat checks after redirects and DNS changes to reduce server-side request forgery risk.
- Restrict redirects, response bytes, page count, connection time, total time, decompression ratio, concurrency, and retries.
- Set connect/read timeouts; use bounded exponential backoff for transient failures; respect Retry-After and publisher rate limits.
- Validate declared MIME type and file signature. Never trust a filename or HTTP Content-Type alone.
- Reject executables, scripts, unsafe archives, malformed documents, and unsupported types. Quarantine suspicious items.
- Scan retrieved files with maintained malware controls before parsing. Parse in an isolated, low-privilege process with CPU, memory, filesystem, and network restrictions.
- Never execute macros, embedded scripts, shell commands, links, or instructions extracted from documents.
- Store original bytes only when license and retention policy permit it. Otherwise store bibliographic metadata, canonical URL, a hash if appropriate, and a GreenCo-authored summary within permitted limits.
- Use content hashes for integrity and exact duplicate detection. A near-match is only a review candidate.
- Keep retrieval events with source ID, operator/job ID, timestamp, response metadata, hash, parser version, outcome, and error code. Never log credentials or signed download URLs.

## 4. Search, crawling, and publisher rules

Use publisher APIs or official bulk-download feeds when offered. Check terms of service, robots instructions, API conditions, rate limits, attribution rules, and machine-processing permissions. Robots directives are a crawler coordination signal, not a copyright license. A publicly reachable page is not automatically public domain.

Do not bypass paywalls, authentication, access controls, CAPTCHAs, rate limits, or technical restrictions. Do not use stolen credentials or scrape private member areas. Avoid collecting personal data unless necessary, lawful, minimized, and covered by an approved purpose and retention rule.

Search queries should be narrow and logged. Prefer exact document titles, official domains, standards identifiers, docket numbers, publication numbers, and version numbers. Use multiple independent authoritative sources for high-impact claims.

## 5. Extraction and normalization

Supported formats must be explicit and versioned: HTML, text, Markdown, PDF, DOCX, XLSX, CSV, and selected structured data. Each parser needs file-size/page/row limits, timeout, safe fallback, and quality report.

Preserve source title and hierarchy; section headings and stable anchors; PDF page numbers and table labels; publication/version/effective dates; footnotes and citations; language and encoding; extraction warnings, OCR confidence, and missing-page indicators.

OCR output is an approximation. For scanned or table-heavy material, compare extracted text to page images before treating it as reliable. Never represent partial extraction as a complete document.

## 6. Knowledge ingestion and review

A source record, stored document, chunk, category assignment, and approved claim are separate objects. Keep stable IDs and provenance links. Use idempotent ingestion so reruns do not create duplicate sources or chunks. Keep original documents separate from generated summaries.

Suggested states: discovered; rights_pending; approved_link_only; approved_storage; indexed_pending_review; approved; superseded; withdrawn; quarantined. Link-only means metadata and canonical URL may be indexed but full text may not be stored. Only approved content is available to its intended retrieval audience.

Do not let a model self-approve rights, legal claims, or source quality. Human review is required when terms are ambiguous, content is high impact, or the source is a legal, financial, or safety authority.

## 7. Retrieval and answer construction

Search results must carry source title, publisher, canonical URL, authority, jurisdiction, version, retrieval date, section/page, and review status. Filter by jurisdiction and requested date. Prefer the smallest evidence set that supports the answer. Return concise excerpts and links; keep full corpus content in the database, not browser payloads.

Distinguish fact, inference, recommendation, and open question. Cite primary sources for legal and technical claims. Preserve material disagreements rather than smoothing them away.

## 8. Operations and metrics

Track source discovery count, rights-pending count, download success/failure, bytes, parse quality, duplicate rate, indexing lag, review backlog, stale-source rate, retrieval precision, citation coverage, and user-reported errors.

Pause ingestion on repeated timeouts, memory pressure, database pool saturation, rate limiting, malware alerts, rights ambiguity, unexpected file types, or source-policy changes. Workers must checkpoint and resume safely. Bulk ingestion must never block interactive chat.

## 9. GreenCo implementation boundary

The current GreenCo matrix supports internal Markdown indexing, PostgreSQL full-text retrieval, source/document/chunk provenance, taxonomy classification, and bounded search responses. The external allowlisted downloader, rights automation, malware scanning pipeline, PDF/office extraction adapters, durable ingestion queue, and semantic/vector search are not confirmed operational. This document describes target practice; it does not claim those components are deployed.

## 10. Authoritative references

- IETF RFC Editor: https://www.rfc-editor.org/
- IANA registries: https://www.iana.org/protocols
- OWASP ASVS: https://asvs.owasp.org/
- OWASP Web Security Testing Guide: https://owasp.org/www-project-web-security-testing-guide/
- NIST Secure Software Development Framework: https://csrc.nist.gov/pubs/sp/800/218/final
- U.S. Copyright Office: https://www.copyright.gov/
- Creative Commons licenses: https://creativecommons.org/share-your-work/cclicenses/
- SPDX license list: https://spdx.org/licenses/
- GitHub Docs: https://docs.github.com/

**Reference handling:** verify current page, terms, license, date, and applicability before external content is downloaded or stored.