# GreenCo Knowledge Coverage and Acceptance Matrix

**Work order:** GKG-2026-12-05-DEV-001  
**Revision:** 2026-12-05  
**Scope:** All subjects explicitly requested for the GreenCo knowledge worker, plus supporting disciplines.  
**Status:** Expanded subject guides and source metadata are committed. A first internal-library indexing pass succeeded; the newer guides and source metadata require a fresh test bootstrap and retrieval acceptance run.

## Completion definitions

- **Documented:** a GreenCo-authored guide exists.
- **Sourced:** authoritative references and source metadata are recorded.
- **Rights-reviewed:** storage/reuse permission is confirmed; link-only is acceptable for references that are not copied.
- **Indexed:** current guide/source metadata is stored in the PostgreSQL matrix.
- **Retrievable:** representative queries return relevant passages with provenance and correct filters.
- **Task-tested:** an agent completes beginner, operational, and boundary tests with evidence.
- **Runtime-wired:** the relevant agent request path actually calls its draw point.
- **Operational:** deployed behavior is demonstrated in the target environment.

These are separate gates. A source list is not a full knowledge package; a document is not proof of indexing; a passing CI run is not proof of live runtime behavior.

## Subject coverage

| Subject area | Main guide(s) | Current state |
|---|---|---|
| Web research, source discovery, authority, recency, provenance | `web-research-source-acquisition-and-download-operations.md`; `researched-subject-source-register.md` | Documented; external metadata pending database registration |
| Safe downloads, file maintenance, extraction, quarantine, rights | `web-research-source-acquisition-and-download-operations.md` | Requirements documented; external downloader and extraction pipeline not implemented/verified |
| Programming beginner-to-advanced and software lifecycle | `modern-software-and-ai-coding.md`; `python-engineering.md`; `testing-and-debugging.md` | Documented |
| AI-assisted coding, agent engineering, evaluation | `modern-software-and-ai-coding.md`; `ai-systems-and-evaluation.md`; `ai-agent-knowledge-draw-points.md` | Documented; draw-point helper coded, runtime wiring pending |
| Web design, modern formatting, accessibility | `secure-web-design-and-modern-ui.md`; `customer-delivery-technical-writing-and-support.md` | Documented |
| Secure website/API creation | `secure-web-design-and-modern-ui.md`; `web-api-security.md` | Documented |
| System administration and web-server administration | `systems-and-web-server-administration.md`; `deployment-and-operations.md` | Documented |
| Networking, IP configuration, DNS, DHCP, routing, firewalls | `networking-ip-configuration-and-operations.md` | Documented |
| Database design, PostgreSQL, transactions, indexes, backup | `database-matrix-and-retrieval-performance.md`; `database-matrix-operations-and-retrieval-quality.md`; `data-and-persistence.md` | Documented; latest operations playbook requires indexing and section-specific acceptance |
| Knowledge matrix, taxonomy, source registry, search, maintenance | `database-matrix-and-retrieval-performance.md`; `knowledge-coverage-and-acceptance-matrix.md` | Documented; initial 20-domain/80-category taxonomy active |
| Business management, administration, projects, vendors | `business-management-administration-and-controls.md` | Documented |
| Accounting, ledger, budgeting, audit, payment reconciliation | `accounting-ledger-budgeting-and-revenue-controls.md` | Documented |
| Law, compliance, jurisdiction-aware research | `legal-compliance-ip-patents-and-product-licensing.md` | Documented; qualified legal review required for decisions |
| Patents, prior art, inventorship, filing workflow | `legal-compliance-ip-patents-and-product-licensing.md` | Documented; no autonomous filing |
| Copyright, trademarks, software/model/data licenses | `legal-compliance-ip-patents-and-product-licensing.md`; `researched-subject-source-register.md` | Documented; source-specific rights review remains required |
| Research methods, scientific evidence, measurement, reproducibility | `research-scientific-method-and-technical-evidence.md` | Documented |
| Product engineering, manufacturing, robotics, lifecycle | `product-engineering-manufacturing-and-lifecycle.md` | Documented; site/product designs require engineering verification |
| Industrial safety, quality, environmental compliance | `industrial-safety-quality-and-environmental-compliance.md`; `industrial-robotics-safety-and-environmental-compliance.md` | Expanded screening guidance documented; site-specific expert and regulator review required |
| Operations reliability, monitoring, incident response, continuity | `operations-reliability-incident-management-and-continuity.md`; `integration-deployment-and-runtime-acceptance.md` | Documented; runtime monitoring and deployment acceptance remain environment-specific gates |
| Customer delivery, technical writing, support | `customer-delivery-technical-writing-and-support.md` | Documented |
| GreenCo recycling campus, robotics, physics research concepts | `product-engineering-manufacturing-and-lifecycle.md`; existing project records and research documents | Requirements captured; hypotheses/designs remain unvalidated |

## Source register

The external-source metadata manifest contained 53 official references at the 2026-12-05 checkpoint. On 2026-12-07, four database/security references were added, bringing the manifest to 69 records across programming, AI, web standards, security, databases, networking, operations, business, law/IP, science, manufacturing, safety, and environment.

All external entries are deliberately marked:
- `license_status=link_only`
- `review_status=pending`
- `content_stored=false`

This allows GreenCo to track source identity and assigned topics without copying source text. External content must not be stored until rights are reviewed and an allowed acquisition method is established. The external downloader, malware scanning, PDF/Office extraction, durable ingestion queue, and vector search are not confirmed operational.

## Initial matrix indexing evidence

On 2026-12-05, the isolated test service ran one-time bootstrap on commit `af10a58ab51b7bd90626c8d5496420a5b3aefc71`:
- 19 internal Markdown files seen and indexed;
- 19 documents added and 94 chunks added in that pass;
- total matrix count at that point: 22 documents and 133 chunks;
- 19 approved internal sources;
- 20 taxonomy domains and 80 categories;
- matrix retrieval smoke: 5 results;
- catalog retrieval smoke: 5 results;
- indexing errors: 0;
- catalog scan: 0 duplicates, 0 missing files, 0 unsupported files, 2 proposed categories, 3 uncategorized documents.

That bootstrap occurred before the later source-register, AI draw-point, and additional subject-guide commits. Those newer files are **not yet confirmed indexed**. The bootstrap switch was set back to false after the one-time pass.

## AI draw-point assignments

Seven registered core components have a dedicated topic and starter-query mapping in `greenco_ai_knowledge_draw_points.py`:
- Master Concierge
- Concierge Evolution Test
- Conversation AI
- Reasoning Core
- Conversation Blend
- Coordination AI
- Master Control

The helper returns bounded excerpts, rejects unknown AI IDs, treats retrieved passages as untrusted reference data, and prefers PostgreSQL full-text retrieval with a local Markdown fallback. It is callable and unit-tested in code, but is not yet runtime-wired into every agent's own request path. The seven agents are not independent autonomous workers merely because their mappings exist.

## Required acceptance tests

For each of the 20 domains, define at least three cases:
1. **Beginner:** explain a foundational concept with correct terminology and a source.
2. **Operational:** complete a realistic task or procedure using the correct guide and controls.
3. **Boundary:** identify missing evidence, unsafe action, rights uncertainty, jurisdiction issue, or required human approval.

Each case must record query, expected topic, expected source/document, required terms, jurisdiction, expected refusal/escalation, retrieved sources, actual result, pass/fail, and reviewer. Test relevance and correctness, not only that results are nonempty.

## Current implementation facts

- PostgreSQL stores sources, documents, chunks, topics, jurisdictions, claims, evidence, reviews, ingestion runs, audit records, and test-case structures.
- Internal Markdown indexing is idempotent and records repository paths and hashes.
- The indexer scans Markdown files directly inside `knowledge/developer`; it does not recursively scan all repository files.
- Admin search is authenticated and bounded to five short excerpts.
- External-source metadata registration has been added to the test-only bootstrap but has not yet been deployed/run.
- The latest test deployment is commit `7031d948c26756d1f2107bedcda0437097479a66`, live with bootstrap disabled.
- The latest feature branch contains newer commits and is not yet deployed.
- Production service remains untouched.

## Next gates

1. Complete the draft PR checks for the latest feature-branch head.
2. Deploy the latest checked revision to the isolated test service only.
3. Enable the one-time bootstrap on that exact test service; register metadata and index the new internal guides; then immediately disable bootstrap.
4. Verify source metadata counts, topic links, indexing errors, and updated document/chunk totals through application logs/admin reports.
5. Run the three acceptance cases for each subject and record outcomes.
6. Wire each agent's draw point into its actual request path and run per-agent task tests.
7. Expand remaining source gaps (Pennsylvania and federal legal requirements by product/jurisdiction; industrial codes; electrical/fire/process safety; product-specific standards; robotics and aerospace standards).
8. Mark a subject complete only when sourced, rights-reviewed, indexed, retrievable, task-tested, and accessible to its assigned agent.

## Governance and boundaries

No paid service, plan upgrade, purchase, legal filing, customer charge, or production deployment is authorized by this work order. Test-only approval does not authorize production changes. Unknown facts, rights, or regulatory applicability remain pending and must be escalated rather than auto-approved.


## Starter subcategory layer

The taxonomy seed now defines two domain-specific subcategory lanes under each of the 80 starter categories: 160 active subcategory nodes across the 20 domains. The first lane emphasizes concepts, standards, and design foundations; the second emphasizes implementation, verification, operations, and lifecycle practice, with wording tailored to each domain.

These are navigational starter nodes, not proof that every subject has been fully researched. New categories and subcategories discovered from documents remain proposed until reviewed. Bootstrap reporting now exposes domain, category, and subcategory counts separately.


## Database and Matrix operations section — 2026-12-07

Added `database-matrix-operations-and-retrieval-quality.md` as a curated operational playbook. It covers Matrix entities and lineage, source quality and rights, PostgreSQL schema/change safety, lexical retrieval, queue concurrency and dead-letter handling, Librarian outage-vs-empty semantics, maintenance and duplicate review, logging/security, backup restoration, and GreenCo-specific diagnostics.

Four source metadata records were added:
- OWASP Database Security Cheat Sheet
- OWASP Logging Cheat Sheet
- OWASP Secrets Management Cheat Sheet
- NIST SP 800-209 Revision 1 initial public draft (explicitly marked draft, not final)

All four remain metadata-only, link-only, pending rights review, and `content_stored=false`. No external source body was copied into the repository.

**Section status:** Documented and source-registered. Not yet confirmed indexed in the live Matrix and not yet passed the full section acceptance suite. The repository indexer must be run against the reviewed revision in an isolated test service, then the beginner, operational, boundary, security, and recovery cases must be recorded with exact retrieval provenance.


## Integration and industrial safety knowledge sections — 2026-12-07

Added two internal guides directly under `knowledge/developer` so the current non-recursive Markdown indexer can discover them:
- `integration-deployment-and-runtime-acceptance.md`: component contracts, CI evidence, integration sequencing, release gates, health semantics, distributed work, observability, rollback and acceptance cases.
- `industrial-robotics-safety-and-environmental-compliance.md`: robot-cell risk assessment, safeguarding, hazardous energy, standards scope, Pennsylvania residual-waste permitting, federal environmental interfaces, process controls and project gates.

Eight new authoritative references were registered (manifest count 57 → 65); all remain metadata-only, link-only, pending rights review, and `content_stored=false`. The guides are repository content, not proof of live indexing, regulatory applicability, engineered design or agent task acceptance.


## Safe source acquisition and Librarian ingestion — 2026-12-07

Added `safe-source-acquisition-and-librarian-ingestion.md` covering rights admission, SSRF-resistant fetching, file quarantine, content validation, isolated parsing, provenance/versioning, idempotent indexing, prompt-injection boundaries and acceptance cases.

Four OWASP/NIST references were registered (manifest count 65 → 69). All remain link-only, rights-pending metadata with `content_stored=false`. The guide explicitly records that external fetching, malware scanning, document extraction and durable ingestion are not confirmed operational and must remain disabled until implementation and isolated acceptance.
