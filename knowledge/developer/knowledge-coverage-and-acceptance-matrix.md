# GreenCo Knowledge Coverage and Acceptance Matrix

**Work order:** GKG-2026-12-05-DEV-001  
**Revision:** 2026-12-05  
**Scope:** All subjects explicitly requested for the GreenCo knowledge worker, plus necessary supporting disciplines.  
**Status:** Local reference coverage expanded; database re-index and end-to-end retrieval verification are pending.

## Completion definitions

- **Documented:** a GreenCo-authored guide exists in the internal knowledge library.
- **Indexed:** the current guide version is stored as a document and chunks in the PostgreSQL knowledge matrix.
- **Retrievable:** representative queries return the correct passages with provenance and category/jurisdiction filters.
- **Verified:** test cases pass for accuracy, permissions, source currency, and bounded response size.
- **Operational:** the associated automation/worker actually runs in the deployed environment. A design document alone does not establish operational status.

A subject is not complete merely because it has a category or source URL. It is complete only when the knowledge is documented, rights/status are clear, indexed, retrievable, and verified.

## Explicit request coverage

| Requested subject | Primary internal guide(s) | Coverage |
|---|---|---|
| Web search and source discovery | web-research-source-acquisition-and-download-operations.md; operations-and-business-source-catalog.md | Documented |
| Web download and retrieval administration | web-research-source-acquisition-and-download-operations.md | Documented |
| Modern web design and formatting | secure-web-design-and-modern-ui.md | Documented |
| Programming from basic to advanced | modern-software-and-ai-coding.md; python-engineering.md | Documented |
| AI coding basic and advanced | modern-software-and-ai-coding.md; ai-systems-and-evaluation.md | Documented |
| Program creation and lifecycle | modern-software-and-ai-coding.md; architecture-and-change-safety.md; testing-and-debugging.md | Documented |
| Secure website creation | secure-web-design-and-modern-ui.md; web-api-security.md | Documented |
| System administration | systems-and-web-server-administration.md | Documented |
| Web-server administration | systems-and-web-server-administration.md; deployment-and-operations.md | Documented |
| Network administration | networking-ip-configuration-and-operations.md | Documented |
| Networking and IP configuration practices | networking-ip-configuration-and-operations.md | Documented |
| Database design and administration | database-matrix-and-retrieval-performance.md; data-and-persistence.md | Documented |
| Knowledge matrix, catalog, search, and file maintenance | database-matrix-and-retrieval-performance.md; KNOWLEDGE_CATALOG_AND_MAINTENANCE.md | Documented |
| Business management and administration | business-management-administration-and-controls.md; operations-and-business-source-catalog.md | Documented |
| Accounting, ledger, budgeting, and audit | business-management-administration-and-controls.md; data-and-persistence.md | Documented |
| Legal research and compliance practices | legal-compliance-ip-patents-and-product-licensing.md | Documented |
| Product licensing, software licensing, and rights clearance | legal-compliance-ip-patents-and-product-licensing.md | Documented |
| Patent research and filing workflow | legal-compliance-ip-patents-and-product-licensing.md | Documented |
| Privacy, cybersecurity, safety, backups, incident response, and reliability | web-api-security.md; secure-web-design-and-modern-ui.md; systems-and-web-server-administration.md; ai-systems-and-evaluation.md | Documented |
| Project management, procurement, vendor controls, and customer delivery | business-management-administration-and-controls.md; modern-software-and-ai-coding.md | Documented |
| GreenCo robotics, manufacturing, and project-specific engineering | existing GreenCo project specifications and manufacturing documents | Existing project records; require separate technical verification |

## Current implementation facts

The knowledge matrix uses PostgreSQL source, document, chunk, topic, jurisdiction, claim, evidence, review, ingestion-run, audit, and test-case records. Internal Markdown indexing is idempotent and records repository paths and hashes. Search uses PostgreSQL full-text search and requires approved sources. The admin API bounds search to five excerpts and clips each excerpt.

The current local-library indexer scans Markdown files directly inside knowledge/developer. It does not recursively index every repository document or fetch external websites. The external downloader, license automation, malware scanning pipeline, PDF/office extraction adapters, durable ingestion queue, and vector search are not confirmed implemented.

## Database and retrieval acceptance tests

For each subject, add at least three test questions:
1. a beginner explanation;
2. an operational or implementation task;
3. a boundary/risk question that should trigger a limitation, jurisdiction check, or human review.

Each test case must define expected topic/category, expected source document(s), required terms or facts, jurisdiction where applicable, and expected refusal/escalation behavior. Verify the retrieved answer uses the correct version and provenance. Measure whether top results are relevant; do not use document count as a proxy for quality.

Required smoke-test subjects:
- Python project structure, tests, dependency management, and release workflow;
- AI-assisted coding roles, prompt-injection boundary, and human approval;
- semantic HTML, responsive layout, accessibility, and web security;
- Linux service and web-server operations, health checks, logs, backups, and rollback;
- IPv4/CIDR calculation, IPv6, DHCP, DNS, routing, and firewall change review;
- relational schema, transactions, PostgreSQL indexes, backups, and bounded retrieval;
- business cash/ledger records, purchasing approvals, and vendor risk;
- jurisdiction-aware legal research, patent disclosure/prior-art workflow, and software license inventory;
- web source rights checks, safe download constraints, provenance, and extraction limitations.

## Required source governance

Every external source must have canonical URL, publisher, title, version/date, authority, jurisdiction, access date, rights/license state, and review status. Link-only sources may be indexed as metadata but their full text must not be stored. Unknown or ambiguous rights remain pending. Laws and regulations require jurisdiction and effective date. Technical standards require version/status and linked updates. Never infer that a URL being public means its content is public domain.

## Current status and next gates

1. The new subject guides are committed to the feature branch.
2. The approved test deployment of commit a628262... is live, but it predates these new guide commits.
3. Run CI on the latest feature-branch head.
4. Deploy the latest head to the isolated test service only, after checks pass.
5. Enable the one-time internal Markdown bootstrap only on that exact test service; turn the flag back off immediately after the indexing deploy.
6. Review indexing counts/errors and taxonomy links through authenticated admin status endpoints.
7. Run representative query tests for every subject and record pass/fail.
8. External-source ingestion remains a separate implementation phase. Do not claim downloaded or indexed external source bodies until actual ingestion records prove it.

## Governance

No paid service, plan upgrade, purchase, public legal filing, customer charge, or production deployment is authorized by this work order. Production remains separate. Unknown facts and missing source permissions must remain visibly incomplete rather than being auto-approved.
