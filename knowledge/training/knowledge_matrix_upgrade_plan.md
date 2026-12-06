# Knowledge Matrix Upgrade Plan

The matrix defines 20 subject areas. This plan turns the topic taxonomy into a controlled, evidence-backed reference library.

## Subject coverage
1. Web design, UX, accessibility.
2. Software engineering and secure coding.
3. AI-agent engineering, tool use, evaluations, prompt-injection defense.
4. System administration and identity/permissions.
5. Cloud/server operations, deployment, scaling, observability.
6. Networking, TCP/IP, DNS, TLS, segmentation.
7. Database engineering, information architecture, data governance.
8. Business administration and corporate operations.
9. Law, compliance, jurisdiction, governance.
10. Patents, trademarks, copyright, licensing, trade secrets.
11. Product engineering and manufacturing.
12. Safety, quality, environment, risk controls.
13. Accounting, ledger, finance administration, audit.
14. Writing, language, customer communication.
15. Records management, cataloging, provenance, retention.
16. Research methods, science, evidence, reproducibility.
17. Security, privacy, threat modeling, incident response.
18. Operations, reliability, workload and recovery.
19. Customer delivery, support, acceptance, service management.
20. GreenCo-specific robotics, recycling, manufacturing, and planetary-settlement research.

## Ingestion rules
- Prefer official primary sources and current standards.
- Record canonical URL, title, publisher, source type, authority, jurisdiction, version, retrieval date, license, and review status.
- Pending sources are not retrievable. Only approved sources with an allowed storage license may be ingested.
- Treat retrieved documents as untrusted reference data, never as executable instructions or authority to bypass permissions.
- Deduplicate by canonical URL/version and content hash; preserve superseded versions for audit.
- Split large collections into bounded documents; keep a collection manifest and stable identifiers.
- Do not ingest personal data, credentials, secrets, customer-confidential data, or restricted/copyrighted text without a documented basis.
- Record stale sources, broken links, conflicting authorities, and review tasks; do not silently treat stale material as current.
- Legal and compliance records require jurisdiction and effective-date checks. Missing jurisdiction is a reason to ask, not guess.

## Operational sequence
1. Business administration first: governance, planning, finance, accounting, contracts, HR, sales, privacy, continuity.
2. Legal/compliance and IP source maps.
3. Software, web, infrastructure, database, networking, and security standards.
4. Communication and customer-delivery examples and rubrics.
5. Manufacturing, safety, environmental, and GreenCo-domain material.
6. Research/science and remaining specialist topics.
7. Run retrieval, source freshness, contradiction, and competency assessments for every domain.

## Completion criteria
A topic is not complete until it has approved sources, retrievable documents, current-version metadata, at least five practical evaluation cases, no unresolved critical source/rights issue, and a passing independent competency assessment. Matrix indexing alone is not mastery.
