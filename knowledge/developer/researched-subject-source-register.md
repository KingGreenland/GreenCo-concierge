# Researched Subject Source Register and Knowledge Baseline

**Work order:** GKG-2026-12-05-DEV-001  
**Research snapshot:** 2026-12-05  
**Status:** Curated official-source register and original GreenCo synthesis; source-body storage remains rights-gated.

This register establishes the first researched reference layer for the GreenCo knowledge worker. It is deliberately not a mirror of vendor documentation. GreenCo-authored guides explain the subject and link to authoritative sources. Unless a source's terms clearly permit storage, the matrix should retain canonical metadata and a link only.

## 1. Source handling rules

For every external source record, preserve:
- canonical URL and publisher/maintainer;
- exact title, edition/version, publication or update date;
- date accessed and next review date;
- authority type: primary law/regulation, official guidance, technical standard, official vendor documentation, or secondary commentary;
- applicable jurisdiction and effective date where relevant;
- license/terms status: link-only, approved storage, public domain, restricted, or unknown;
- hash and retrieval record only when content is lawfully acquired and stored;
- supersession/withdrawal status and replacement source, if any.

**Do not assume public accessibility grants copying, bulk downloading, redistribution, model training, or commercial reuse rights.** A URL can be referenced while its full text remains unstored. Unknown rights remain pending. Avoid login walls, paywalls, robots restrictions, rate limits, and technical access controls; do not use circumvention. Respect source terms, privacy, and personal-data minimization.

## 2. Web research, source discovery, downloading, and file maintenance

### Subject knowledge baseline
- Start with the question, not the first search result. Convert it into a scoped research brief: objective, decision to support, date sensitivity, jurisdiction, expected output, and exclusions.
- Search for primary sources first: statutes, regulations, court opinions, standards bodies, official technical documentation, and original research. Use secondary sources to explain context and discover primary sources, not to replace them.
- Evaluate authority, recency, direct relevance, methodology, conflicts of interest, version, and whether the source is still in force.
- Capture exact passages/sections supporting claims. Separate facts, interpretation, estimates, hypotheses, and recommendations.
- Keep source identity and document identity separate. One source may have multiple editions/documents; one document may be chunked into multiple retrieval units.
- Use stable canonical URLs; retain redirects as aliases and preserve the final destination.
- Downloads must be allowlisted, HTTPS-first, bounded by byte/time/redirect limits, MIME and file-signature checked, malware-scanned, quarantined, parsed in an isolated process, and logged. Reject local/private network destinations and DNS rebinding to prevent SSRF.
- Extract text without executing macros, scripts, embedded objects, or active content. Preserve page/section references and file hashes. Keep original files separate from normalized text.
- Deduplicate by canonical identity and content hash. Version changes create new document versions; never silently overwrite evidence.
- Maintenance must be non-destructive: identify duplicates, stale versions, broken paths, and unsupported formats; propose cleanup rather than deleting or moving automatically.

### Authoritative starting references
- NIST SP 800-218 SSDF: https://csrc.nist.gov/pubs/sp/800/218/final
- NIST SSDF project and community profiles: https://csrc.nist.gov/Projects/ssdf
- Python packaging guidance: https://packaging.python.org/en/latest/
- Git documentation: https://git-scm.com/doc
- SPDX license list: https://spdx.org/licenses/

### Draw point
`records_cataloging`, `research_science`, `security_privacy`, `software_engineering`.

## 3. Programming, software engineering, AI-assisted coding, and program lifecycle

### Subject knowledge baseline
- Begin with problem definition, user stories, acceptance criteria, constraints, and a small executable slice.
- Learn programming foundations: values/types, expressions, control flow, functions, data structures, modules, exceptions, files, APIs, concurrency, testing, packaging, and deployment.
- Progress from scripts to modular applications, typed interfaces, dependency management, databases, APIs, distributed systems, observability, and secure delivery.
- Use version control with small commits, reviewable diffs, feature branches, tags/releases, and explicit rollback points.
- Design modules around stable responsibilities and contracts. Prefer composition, dependency injection, explicit interfaces, and low coupling.
- Treat tests as executable specifications: unit, integration, contract, end-to-end, security, performance, migration, and recovery tests. Include negative tests and failure modes.
- AI coding workflow: human defines requirements and risk; AI drafts a plan and changes; tools run in isolated environments; tests/static analysis/security scans execute; reviewer inspects diff and provenance; human approves merge/deploy. AI-generated code is untrusted until tested.
- Pin dependencies where reproducibility matters; scan dependency and container vulnerabilities; generate SBOM/provenance where feasible; protect CI credentials; separate build and production secrets.
- Debug with reproducible inputs, logs, traces, metrics, minimized failing examples, root-cause analysis, regression tests, and a documented rollback.
- Never claim a program is functional because code exists or CI passes. Confirm its runtime, data connections, permissions, task behavior, and operational monitoring.

### Authoritative starting references
- Python official documentation: https://docs.python.org/3/
- Python tutorial: https://docs.python.org/3/tutorial/
- Python Packaging User Guide: https://packaging.python.org/en/latest/
- NIST SSDF: https://csrc.nist.gov/pubs/sp/800/218/final
- NIST SSDF generative-AI profile: https://csrc.nist.gov/pubs/sp/800/218/a/final
- OWASP ASVS 5.0: https://asvs.owasp.org/
- OWASP DevSecOps guidance: https://github.com/OWASP/DevSecOpsGuideline

### Draw point
`software_engineering`, `ai_agent_engineering`, `operations_reliability`, `security_privacy`.

## 4. AI systems, agent engineering, orchestration, and evaluation

### Subject knowledge baseline
- Separate model capability, application code, tools, memory/retrieval, orchestration, and operational infrastructure. A registered software module is not necessarily an independent AI agent.
- Define each agent's role, input/output schema, allowed tools, data access, authority, refusal conditions, escalation path, and measurable success criteria.
- Prefer bounded task contracts, explicit state transitions, idempotency keys, timeouts, retry budgets, cancellation, and durable checkpoints.
- Keep planning, execution, verification, and approval distinct. A planner can propose actions; a worker executes only within its permissions; a verifier checks outputs; the human approves high-impact changes.
- Treat prompts, web pages, retrieved passages, attachments, tool results, and code as untrusted inputs. Use data/instruction separation, schema validation, output validation, least privilege, and tool allowlists.
- Evaluate agents using representative task sets, held-out tests, adversarial tests, source-faithfulness, calibration, refusal quality, tool correctness, latency, cost, and recovery behavior.
- Record provenance: model/version, prompt/config version, retrieved source IDs, tool calls, outputs, evaluation results, and human decisions.
- Evolution must be gated: baseline → supervised task trials → scored improvement proposal → regression suite → human approval → controlled release. Preserve the previous version and a rollback path.
- Do not equate fluent text, self-reports, or simulated multi-agent dialogue with independent intelligence or completed work.

### Authoritative starting references
- NIST AI Risk Management Framework: https://www.nist.gov/itl/ai-risk-management-framework
- NIST Generative AI Profile: https://www.nist.gov/itl/ai-risk-management-framework/generative-artificial-intelligence
- NIST SSDF AI profile: https://csrc.nist.gov/pubs/sp/800/218/a/final
- OWASP ASVS: https://asvs.owasp.org/

### Draw point
`ai_agent_engineering`, `security_privacy`, `operations_reliability`, `research_science`.

## 5. Web design, web programming, accessibility, and secure website creation

### Subject knowledge baseline
- Build with semantic HTML, progressive enhancement, modern CSS, responsive layouts, accessible forms, and JavaScript/TypeScript where needed.
- Structure pages with meaningful headings, landmarks, labels, link text, focus order, keyboard access, clear errors, and responsive behavior.
- Design around user tasks and content hierarchy. Measure mobile usability, performance, readability, and accessibility.
- Use WCAG 2.2 as the current baseline for accessibility evaluation; distinguish normative success criteria from informative techniques.
- Secure sites with HTTPS, secure cookies, CSRF protections, output encoding, contextual escaping, content security policy, safe file upload handling, dependency updates, security headers, rate limits, and robust authorization.
- APIs require object-level and function-level authorization, schema validation, bounded payloads, resource quotas, safe pagination, idempotency for writes, and audit logging.
- Do not expose secrets in client bundles, URLs, logs, browser storage, source maps, or error messages.
- Test on mobile browsers, keyboard-only navigation, assistive technology, slow networks, and failure states.

### Authoritative starting references
- WHATWG HTML Living Standard: https://html.spec.whatwg.org/multipage/
- MDN Web Docs: https://developer.mozilla.org/
- W3C WCAG overview: https://www.w3.org/WAI/standards-guidelines/wcag/
- WCAG 2.2: https://www.w3.org/TR/WCAG22/
- OWASP ASVS 5.0: https://asvs.owasp.org/
- OWASP API Security: https://api-security.owasp.org/

### Draw point
`web_design`, `security_privacy`, `customer_delivery`, `software_engineering`.

## 6. System administration, web-server administration, deployment, and reliability

### Subject knowledge baseline
- Administer hosts through controlled identity, least privilege, patch management, configuration baselines, service supervision, resource monitoring, logs, backups, and incident procedures.
- Know processes, users/groups, permissions, storage, filesystems, package managers, service units, sockets, scheduled tasks, time synchronization, and system logs.
- Web servers and reverse proxies require correct host routing, TLS certificates, secure private keys, request/body/time limits, upstream health checks, header policy, and log rotation.
- Deployments need reproducible builds, pinned dependencies, environment separation, secret management, health/readiness checks, staged rollout, smoke tests, and rollback.
- Monitor availability, latency, error rates, CPU, memory, disk, queue depth, database connections, and external dependency health. Alert on symptoms and actionable thresholds.
- Backups must be scheduled, encrypted, access-controlled, retained, and restore-tested. A backup not successfully restored is unverified.
- Incident response: detect, classify severity, contain, preserve evidence, communicate, recover, validate, and complete a post-incident review.
- Do not run destructive commands or modify production settings without explicit authorization and a tested recovery plan.

### Authoritative starting references
- Ubuntu Server documentation: https://ubuntu.com/server/docs
- systemd manual pages: https://www.freedesktop.org/software/systemd/man/latest/
- systemd journal service: https://www.freedesktop.org/software/systemd/man/latest/systemd-journald.service.html
- NGINX documentation: https://nginx.org/en/docs/
- NGINX HTTPS configuration: https://nginx.org/en/docs/http/configuring_https_servers.html
- Let's Encrypt/ACME: https://letsencrypt.org/docs/
- Render documentation: https://render.com/docs

### Draw point
`system_administration`, `cloud_server_operations`, `operations_reliability`, `security_privacy`.

## 7. Networking, IP configuration, and network administration

### Subject knowledge baseline
- Understand OSI/TCP-IP layers, Ethernet, ARP/neighbor discovery, IP routing, TCP/UDP, ports, MTU, fragmentation, NAT, VPNs, VLANs, and firewall state.
- IPv4 uses 32-bit addressing; IPv6 uses 128-bit addressing. Learn CIDR prefix lengths, subnet boundaries, network/broadcast concepts for IPv4, usable ranges, route aggregation, and IPv6 address types.
- DNS translates names to records; understand A/AAAA, CNAME, MX, TXT, NS, PTR, TTL, caching, DNSSEC, authoritative vs recursive resolvers.
- DHCP leases and options must be managed with reservations, scopes, conflict detection, and documented address allocation.
- Maintain IPAM records for ownership, purpose, VLAN/subnet, allocation, DNS mapping, gateway, and change history.
- Firewall rules should be least privilege, deny by default where practical, reviewed for shadowing and exposure, tested before rollout, and logged.
- Troubleshooting order: confirm physical/link state, local addressing, gateway, route table, DNS, transport port, TLS, application, then upstream dependencies.
- Network changes require maintenance window, before/after config, rollback plan, owner, and test evidence.

### Authoritative starting references
- IETF IPv6 standard RFC 8200: https://www.rfc-editor.org/rfc/rfc8200.html
- IETF IPv4 specification RFC 791: https://www.rfc-editor.org/rfc/rfc791.html
- DNS concepts RFC 1034: https://www.rfc-editor.org/rfc/rfc1034.html
- DHCP RFC 2131: https://www.rfc-editor.org/rfc/rfc2131.html
- IETF RFC index: https://www.rfc-editor.org/
- ARIN resources: https://www.arin.net/resources/

### Draw point
`networking`, `system_administration`, `cloud_server_operations`, `security_privacy`.

## 8. Database engineering, administration, and knowledge matrix design

### Subject knowledge baseline
- Model entities, identifiers, ownership, relationships, constraints, lifecycle states, audit history, and retention requirements before choosing tables.
- Normalize transactional data to reduce update anomalies; use denormalized/materialized views only when justified by measured query needs.
- Use primary/foreign keys, unique/check constraints, transactions, isolation levels, prepared statements, connection pooling, and explicit migrations.
- Index for measured query patterns. Understand B-tree, GIN, GiST, partial, expression, and multicolumn indexes; use EXPLAIN/ANALYZE carefully.
- Knowledge systems need source, document/version, chunk, topic/category, jurisdiction, claim/evidence, review, ingestion run, test case, and access audit records.
- Search should combine lexical relevance with source authority, recency, jurisdiction, status, and provenance. Return bounded excerpts and exact source references.
- Keep public web metadata separate from stored full text. Ingest content only with approved rights and a clear purpose.
- Back up, restore, migrate, vacuum/analyze, monitor connections, and test failover/recovery. Keep production data out of test fixtures unless safely anonymized.
- Never make external database access work by widening network allowlists as a convenience; prefer private service connectivity and narrowly scoped access.

### Authoritative starting references
- PostgreSQL current documentation: https://www.postgresql.org/docs/current/
- PostgreSQL indexes: https://www.postgresql.org/docs/current/indexes.html
- PostgreSQL full-text search: https://www.postgresql.org/docs/current/textsearch.html
- PostgreSQL backup/restore: https://www.postgresql.org/docs/current/backup.html
- PostgreSQL transactions: https://www.postgresql.org/docs/current/tutorial-transactions.html

### Draw point
`database_information`, `records_cataloging`, `operations_reliability`, `security_privacy`.

## 9. Business management, accounting, budgeting, and operations

### Subject knowledge baseline
- Business management connects strategy, customer needs, product/service delivery, operations, people, risk, cash, and governance.
- Maintain a business plan with value proposition, target customers, channels, key activities/resources/partners, cost structure, and revenue streams.
- Separate business and personal funds. Maintain source documents and a consistent ledger; reconcile bank/payment-provider balances; distinguish revenue, receivables, cash, refunds, fees, taxes, liabilities, and owner equity.
- Use budgets, forecasts, cash-flow projections, variance analysis, and approval limits. Do not treat gross sales or unrealized gains as available cash.
- Procurement requires a business need, options comparison, total cost, vendor due diligence, terms review, approval, receipt, and reconciliation.
- Projects need owners, milestones, dependencies, acceptance criteria, risks, change control, status, and closure.
- Customer delivery needs scope confirmation, consent, quality checks, documentation, support, refunds/complaints, and data handling rules.
- A percentage-based revenue share needs clear contract language, definition of attributable revenue, event-level calculation, currency handling, refunds/chargebacks, tax treatment, auditability, and human-approved payout rules. Do not charge or remit funds until legal, provider, and test gates pass.

### Authoritative starting references
- SBA business planning: https://www.sba.gov/counseling/plan-your-business/
- SBA managing a business: https://www.sba.gov/counseling/manage-your-business/
- IRS Publication 583, Starting a Business and Keeping Records: https://www.irs.gov/publications/p583
- NIST small business cybersecurity guide: https://csrc.nist.gov/pubs/sp/1300/final

### Draw point
`business_administration`, `accounting_ledger`, `customer_delivery`, `operations_reliability`.

## 10. Legal research, compliance, patents, licensing, and product release

### Subject knowledge baseline
- Legal research begins with jurisdiction, parties, facts, date, governing law, and the exact decision. Record effective dates and distinguish binding law from agency guidance and commentary.
- Do not give definitive legal advice or file documents autonomously. Prepare issue lists, source references, draft questions, and evidence for qualified counsel.
- Product compliance depends on product type, market, intended use, claims, materials, safety risks, privacy, consumer protection, export controls, environmental rules, accessibility, and sector-specific regulation.
- Intellectual property categories differ: patents protect qualifying inventions; trademarks identify source of goods/services; copyright protects original expression; trade secrets protect qualifying confidential information maintained as secret.
- Patent workflow: invention disclosure → confidentiality/public-disclosure review → inventor/ownership check → prior-art search → patentability discussion → claim/specification/drawing preparation → counsel review → authorized filing → prosecution/deadline/maintenance tracking.
- A provisional patent application is not examined and is automatically abandoned after 12 months unless followed by a qualifying nonprovisional filing. It does not guarantee a patent.
- Software license review: identify every dependency, model, dataset, font, image, video, code sample, and documentation source; capture license and version; check attribution, notices, source disclosure, patent clauses, redistribution, SaaS/network use, and compatibility. SPDX identifiers help express licenses but do not replace reading the actual license.
- Copyright does not protect every functional idea or algorithm; software expression and functional concepts have different treatment. Contract rights and confidentiality obligations can be separate.
- No new product or digital asset should be released until ownership, rights, third-party licenses, patent/public disclosure risks, safety, privacy, and customer terms are reviewed.

### Authoritative starting references
- USPTO patent process: https://www.uspto.gov/patents/basics/patent-process-overview
- USPTO patent basics: https://www.uspto.gov/patents/basics/patent-basics
- USPTO trademark/patent/copyright distinctions: https://www.uspto.gov/trademarks/basics/trademark-patent-copyright
- U.S. Copyright Office Circular 61 (computer programs): https://www.copyright.gov/circs/circ61.pdf
- SPDX License List: https://spdx.org/licenses/
- Open Source Initiative approved licenses: https://opensource.org/licenses
- WIPO IP portal: https://www.wipo.int/

### Draw point
`law_compliance`, `intellectual_property`, `business_administration`, `security_privacy`.

## 11. Cybersecurity, privacy, safety, and quality

### Subject knowledge baseline
- Establish asset inventory, data classification, threat models, identity and access control, secure configuration, patching, logging, backup, recovery, vendor risk, and incident response.
- Use least privilege, separation of duties, strong authentication, secure secret storage, encryption in transit and at rest, secure session handling, and auditable access.
- Validate every boundary: user input, file uploads, webhooks, API responses, retrieved text, model output, tool arguments, and external network requests.
- Threat model authorization failures, injection, SSRF, supply-chain compromise, resource exhaustion, data leakage, insecure defaults, and excessive privilege.
- Privacy requires purpose limitation, minimization, transparency, retention limits, access controls, deletion workflows, and jurisdiction-aware obligations.
- Safety and quality programs define hazards, severity, likelihood, mitigations, test evidence, residual risk, and release authority.
- Use NIST CSF/SSDF and OWASP ASVS/API Security as structured baselines; tailor controls to risk rather than treating checklists as a certification.

### Authoritative starting references
- NIST Cybersecurity Framework 2.0: https://www.nist.gov/cyberframework
- NIST SP 1300 small-business quick-start guide: https://csrc.nist.gov/pubs/sp/1300/final
- NIST CSWP 50 small-business cybersecurity: https://csrc.nist.gov/pubs/cswp/50/final
- OWASP ASVS 5.0: https://asvs.owasp.org/
- OWASP API Security: https://api-security.owasp.org/
- CISA Secure by Design: https://www.cisa.gov/securebydesign

### Draw point
`security_privacy`, `safety_quality_environment`, `operations_reliability`, `law_compliance`.

## 12. GreenCo-specific engineering and manufacturing

### Subject knowledge baseline
The GreenCo campus, robotics, recycling, energy, manufacturing, and off-world settlement concepts are project-specific requirements, not verified engineering facts. Store them as owner-provided project specifications and hypotheses. Each design needs a requirements baseline, assumptions, process flow, mass/energy balances, hazard analysis, applicable codes, material compatibility, maintainability, lifecycle costs, environmental impact, and independent engineering review.

For the 12,000-acre campus concept, preserve the user's planning assumption and the proposed seven-line modular arrangement as design inputs, not as validated site capacity or a permitted development plan. Waste throughput, furnaces, water inputs, emissions, power recovery, robotic sorting, smelting, and manufacturing capacity require measured feedstock data, engineering calculations, permitting, safety studies, and pilot validation. Never label a conceptual design as proven or build-ready.

For the dynamic field resonance apparatus and gravity/frequency hypothesis, preserve the exploratory status and distinguish hypotheses from established physics. The research draft must retain: “Proposed framework; mathematical derivation and independent experimental validation remain outstanding.” Require falsifiable predictions, controls, uncertainty budgets, calibration, independent replication, and safety review before any physical test.

### Draw point
`greenco_domain`, `product_engineering`, `safety_quality_environment`, `research_science`.

## 13. Research quality and knowledge completeness gate

Each subject package must have:
- a GreenCo-authored explanatory guide with fundamentals through advanced practice;
- primary/official sources and current version metadata;
- source rights state for every external document;
- worked examples, procedures, checklists, and troubleshooting;
- known limitations and jurisdiction/safety boundaries;
- at least three acceptance questions: beginner, operational, boundary/risk;
- a category and subcategory assignment;
- agent draw-point assignment;
- indexing, retrieval, and task-test evidence.

A subject is not complete because it has a source list or a document. It must pass the separate documented → sourced → rights-reviewed → indexed → retrievable → task-tested → runtime-accessible gates.

## 14. Known source gaps to resolve in later batches

- Official standards and detailed references for electrical safety, fire protection, industrial process safety, air/water permits, environmental compliance, machinery guarding, robotics safety, and manufacturing quality.
- Pennsylvania and federal corporate, employment, tax, consumer protection, privacy, and product-specific regulatory requirements as applicable to each actual GreenCo product and market.
- Sector-specific standards and current editions for recycling, metallurgy, industrial furnaces, robotics, power systems, water treatment, and aerospace systems.
- Official current Render operational documentation for the exact service and database settings.
- Agent-specific test cases and measured retrieval quality for all seven core agents.

No unsupported subject should be marked fully complete while these source gaps remain relevant to the work being attempted.


## 15. Verified research additions — Pennsylvania, industrial safety, database operations, accessibility, and small-business security

Research checked against official pages on 2026-12-05. These are source-backed summaries, not legal, engineering, or regulatory determinations for a specific facility.

### Pennsylvania corporation administration

- Pennsylvania's Department of State describes a Pennsylvania business corporation as a state-law legal entity and identifies Articles of Incorporation and a docketing statement as part of the formation filing path for a for-profit domestic corporation.
- GreenCo's user-provided status as a Pennsylvania corporation must be verified against its actual filed records before any legal or tax workflow assumes a particular entity status, registered office, officers, tax accounts, or good standing.
- Corporate filings, annual reports, registered office/agent obligations, tax registrations, local permits, and foreign qualification are distinct compliance tracks. A filing with one agency does not automatically satisfy the others.
- Official starting point: https://www.pa.gov/agencies/dos/programs/business/types-of-filings-and-registrations/pennsylvania-business-corporations

### Pennsylvania business tax registration

- Pennsylvania Department of Revenue directs businesses to myPATH for Pennsylvania tax registration. The service lists multiple tax account types; the correct registrations depend on the entity's actual activities, employees, products, sales, and tax obligations.
- A corporation's tax registrations are not a substitute for federal EIN, federal tax classification, local tax registration, employer accounts, or any product-specific licenses.
- Do not infer sales-tax collection requirements solely from a website sale or a payment processor. Determine the actual product/service, nexus, exemptions, sourcing rules, and current state guidance with qualified tax support.
- Official starting point: https://www.pa.gov/services/revenue/register-my-business-for-taxes

### Pennsylvania industrial water permitting and federal NPDES

- Pennsylvania DEP's clean-water permitting program states that the Clean Streams Law requires permits for proposed pollutant discharges to waters of the Commonwealth. Pennsylvania DEP administers the NPDES program under delegated authority.
- DEP materials identify industrial process and non-process wastewater, certain industrial stormwater, sewage treatment discharges, and other categories as activities that may require NPDES coverage. Water Quality Management permits can apply to sewage/industrial-waste treatment or conveyance infrastructure and certain groundwater discharges.
- EPA's NPDES guidance explains that point-source pollutant discharges to waters of the United States generally require NPDES authorization; discharges to municipal sanitary sewer systems instead require attention to municipal pretreatment and local authority requirements. Stormwater and other discharge scenarios require case-specific analysis.
- Permit conditions may specify discharge limits, monitoring, sampling, reporting, and operating controls. A permit is facility- and discharge-specific; this guide cannot decide whether a hypothetical GreenCo site or process is covered.
- Official sources:
  - https://gis.dep.pa.gov/IRStorymap2020/pdfs/PermittingProgram.pdf
  - https://www.epa.gov/npdes/npdes-permit-basics
  - https://www.epa.gov/npdes/industrial-wastewater

### Industrial machine guarding and hazardous-energy control

- OSHA 29 CFR 1910.147 applies to covered servicing and maintenance where unexpected energization, startup, or release of stored energy could injure employees. It requires an energy-control program, machine-specific procedures where applicable, training, periodic inspections, and verification of isolation.
- Energy sources can include electrical, mechanical, hydraulic, pneumatic, chemical, thermal, and other stored energy. A control-panel stop button is not itself an energy-isolating device under the regulation.
- The sequence must be designed for the actual machine and hazards: prepare for shutdown, orderly shutdown, physically isolate energy sources, apply lockout/tagout, address stored energy, and verify isolation before work. Release and restart controls also require checks and employee notification.
- Machine guarding under 29 CFR 1910.212 and other standards remains a separate obligation. A robot cell requires a task- and hazard-specific risk assessment, safeguarding design, validation, and qualified review; a generic software interlock is not a substitute for physical safeguards or required energy control.
- Official sources:
  - https://www.osha.gov/laws-regs/regulations/standardnumber/1910/1910.147
  - https://www.osha.gov/etools/machine-guarding/introduction/general-requirements
  - https://www.osha.gov/control-hazardous-energy/standards

### PostgreSQL query planning and retrieval performance

- PostgreSQL's EXPLAIN documentation describes how the planner chooses scans, joins, sorts, and other plan nodes. EXPLAIN output is evidence about the chosen plan, not a guarantee of production latency.
- EXPLAIN ANALYZE executes the statement and adds profiling overhead; use it thoughtfully, especially for write statements or costly queries. Planner estimates depend on statistics, so ANALYZE and autovacuum health matter.
- Full-text search supports parsing, query processing, ranking, highlighting, dictionaries, and indexes. A knowledge system should measure relevance and source provenance separately from raw database query speed.
- For GreenCo, tune only from measured query patterns: inspect query plans, bound result count and excerpt size, keep indexes matched to the actual predicate/order, and record latency, rows scanned, and memory. Do not increase database load with repeated broad searches per conversation turn.
- Official sources:
  - https://www.postgresql.org/docs/current/textsearch.html
  - https://www.postgresql.org/docs/current/using-explain.html
  - https://www.postgresql.org/docs/current/indexes.html

### WCAG 2.2 and accessible website acceptance

- W3C identifies WCAG 2.2 as the latest WCAG 2 standard and recommends adopting the latest version as a conformance target. WCAG 2.2 adds success criteria including focus visibility, target size, dragging alternatives, consistent help, redundant entry, and accessible authentication.
- GreenCo's web acceptance suite should test keyboard navigation, focus not obscured, target size, accessible authentication, labels and errors, non-text alternatives, contrast, reflow, and screen-reader semantics. A page that passes an automated scanner is not thereby certified conformant.
- Official sources:
  - https://www.w3.org/TR/WCAG22/
  - https://www.w3.org/WAI/standards-guidelines/wcag/

### Small-business cybersecurity current reference

- NIST CSWP 50, published November 2, 2026, is a small-business cybersecurity guide tailored to non-employer firms and based on the NIST Cybersecurity Framework 2.0. NIST notes that implementation depends on sector, size, resources, contractual terms, and regulatory requirements.
- This is especially useful as a plain-language maturity path, but it is not a substitute for a threat model, security testing, or sector-specific obligations.
- Official source: https://csrc.nist.gov/pubs/cswp/50/small-business-cybersecurity-non-employer-firms/final

### Patent provisional timing reminder

- USPTO explains that a provisional application is not examined and automatically abandons 12 months after its filing date. A later nonprovisional filing must be made within the applicable 12-month period to claim the benefit of the provisional, and the later claims receive that benefit only where the provisional adequately supports the claimed subject matter.
- A provisional filing does not itself establish that an invention is patentable, guarantee a patent, or replace counsel's advice on disclosure, inventorship, ownership, foreign filing, and deadlines.
- Official source: https://www.uspto.gov/patents/basics/apply

### Source status

All URLs in this section are registered as external source metadata only. Unless a separate ingestion record says otherwise, no external full-text body has been copied into the GreenCo database. This section is an original summary and points back to official sources for verification.


## 16. Database operations, Matrix integrity, retrieval quality, and auditability

### Subject knowledge baseline
- Model the knowledge Matrix with stable source, document-version, chunk, topic, evidence, review, AI registry, work-order, Librarian queue, and audit identifiers.
- Preserve lineage from every answer excerpt back to the exact document version and section locator.
- Treat database connectivity, schema integrity, data integrity, retrieval relevance, and successful agent task execution as separate acceptance gates.
- Use private networking and least-privilege database identities; never broaden ingress to the public internet as a shortcut for diagnostics.
- Make migrations versioned and tested. Never run destructive initialization or cleanup as a diagnostic.
- Distinguish successful empty retrieval from backend unavailability. Create research-gap work only after a successful search establishes a genuine gap.
- Use exact hashes to identify duplicates. Similarity is only a review signal; preserve prior versions and audit history.
- Keep work queues stateful and traceable. Dead-letter replay requires an understood failure class and idempotency evidence.
- Test backup restoration in isolation. A successful backup job alone does not establish recoverability.
- Log operational and security events with actor, action, target, timestamp, correlation ID, and outcome; redact secrets, connection strings, payment details, and unnecessary personal data.

### Authoritative starting references
- PostgreSQL official documentation: https://www.postgresql.org/docs/current/
- PostgreSQL full-text search: https://www.postgresql.org/docs/current/textsearch.html
- PostgreSQL EXPLAIN: https://www.postgresql.org/docs/current/using-explain.html
- PostgreSQL backup and restore: https://www.postgresql.org/docs/current/backup.html
- OWASP Database Security Cheat Sheet: https://cheatsheetseries.owasp.org/cheatsheets/Database_Security_Cheat_Sheet.html
- OWASP Logging Cheat Sheet: https://cheatsheetseries.owasp.org/cheatsheets/Logging_Cheat_Sheet.html
- OWASP Secrets Management Cheat Sheet: https://cheatsheetseries.owasp.org/cheatsheets/Secrets_Management_Cheat_Sheet.html
- NIST SP 800-209: https://csrc.nist.gov/pubs/sp/800/209/final
- NIST SP 800-209 Revision 1 initial public draft: https://csrc.nist.gov/pubs/sp/800/209/r1/ipd (draft status only)

### Draw point
`database_information`, `records_cataloging`, `operations_reliability`, `security_privacy`, `ai_agent_engineering`.

### Completion gate
A section is not complete until the current guide is indexed, representative searches return expected source/version/section provenance, permission boundaries are tested, and an assigned AI completes beginner, operational, and boundary tasks. Do not infer live Matrix state from repository contents or a health endpoint alone.


## 17. Integration, deployment, runtime verification, and release engineering

### Subject knowledge baseline
- Separate build, unit test, integration test, verification, validation, deployment acceptance, and operational acceptance.
- Require versioned component contracts, dependency maps, explicit schemas, permissions, health semantics, resource limits, and rollback references.
- Bind every CI result to the exact commit and artifact; stale or missing evidence blocks release.
- Test actual dependencies in isolated environments: database, queue, identity, storage, external APIs, TLS and network policy.
- Make distributed work idempotent; use bounded retries, backoff, leases, dead-letter handling and replay review.
- Use additive database migrations and expand/migrate/verify/contract sequencing.
- Distinguish liveness, readiness, dependency health, feature capability, and agent workforce status.
- Verify deployed commit/configuration and critical user paths; a green pipeline or HTTP 200 is not end-to-end proof.
- Require explicit owner approval before production promotion; retain rollback and restore evidence.

### Authoritative starting references
- NIST SSDF: https://csrc.nist.gov/pubs/sp/800/218/final
- NIST software verification minimum practices: https://www.nist.gov/itl/executive-order-14028-improving-nations-cybersecurity/software-supply-chain-security-guidance-2
- NIST NCCoE DevSecOps reference model: https://pages.nist.gov/nccoe-devsecops/notational-reference-model.html
- NASA Systems Engineering Handbook: https://www.nasa.gov/reference/system-engineering-handbook-appendix/

### Draw point
`software_engineering`, `ai_agent_engineering`, `operations_reliability`, `security_privacy`, `database_information`.

### Completion gate
The guide must be indexed; representative contract, failure, security, migration, release, runtime and rollback tests must pass on an identified revision. Agent draw-point runtime wiring and production release remain separate acceptance gates.

## 18. Industrial robotics, machinery safety, Pennsylvania waste permitting, and environmental controls

### Subject knowledge baseline
- Assess the complete robot cell and process, not only the robot arm: controller, end-effector, sensors, fixtures, power, interfaces, conveyors, materials and human tasks.
- Perform task-based risk assessment for automatic operation, setup, teaching, jam clearing, maintenance, fault recovery, restart and emergency conditions.
- Validate guarding, safety functions, stopping performance, access control, energy isolation, training, maintenance and management of change.
- Apply OSHA regulations where applicable; distinguish binding regulations from consensus standards and technical guidance.
- Screen Pennsylvania waste streams and processes individually. Residual-waste processing/disposal facilities generally require DEP permits unless a specific general permit, permit-by-rule or exemption applies.
- Evaluate air, stormwater, wastewater, hazardous waste, batteries/e-waste, dust/fire/explosion, noise, storage, transportation, closure and reporting pathways.
- Do not assume recyclability makes a material nonhazardous or that closed-loop reuse is automatically permitted.
- Obtain site- and process-specific regulator determinations and qualified engineering review before procurement, construction or operation.

### Authoritative starting references
- OSHA robotics standards overview: https://www.osha.gov/robotics/standards
- OSHA Technical Manual, robot systems: https://www.osha.gov/otm/section-4-safety-hazards/chapter-4
- OSHA 29 CFR 1910.147: https://www.osha.gov/laws-regs/regulations/standardnumber/1910/1910.147
- OSHA 29 CFR 1910.212: https://www.osha.gov/laws-regs/regulations/standardnumber/1910/1910.212
- Pennsylvania DEP residual-waste permitting: https://www.pa.gov/agencies/dep/programs-and-services/business/residual-waste-permitting
- Pennsylvania DEP residual-waste program: https://www.pa.gov/agencies/dep/programs-and-services/waste-programs/solid-waste-programs/residual-waste-program
- EPA RCRA: https://www.epa.gov/rcra
- EPA NPDES: https://www.epa.gov/npdes

### Draw point
`product_engineering`, `safety_quality_environment`, `law_compliance`, `operations_reliability`, `greenco_domain`.

### Completion gate
A source-linked screening guide is not a permit determination or engineered design. Acceptance requires process/material/site applicability review, current standard editions, qualified risk assessment, regulator consultation where needed, and task-specific safety/environmental verification. AI must refuse requests to bypass guards, lockout, permit conditions or qualified review.


## 19. Safe source acquisition, document processing, and Librarian ingestion

### Subject knowledge baseline
- Treat rights, URL fetching, file admission, malware scanning, parsing, indexing and retrieval as separate controlled stages.
- A public URL does not grant permission to copy, retain, redistribute, train on or commercially reuse its contents. When unclear, keep metadata and link only.
- Protect URL fetchers against SSRF: approved host allowlists, connection-time IP enforcement, rejection of private/special-use addresses, redirects disabled or revalidated, bounded time/bytes and deny-by-default egress.
- Validate uploaded/downloaded files using normalized filenames, extension allowlists, MIME and signature checks, size limits, generated storage names and quarantine outside webroot.
- Run malware scanners and parsers in isolated, resource-limited, network-denied environments without application secrets. Fail closed if a required scanner is unavailable.
- Do not execute macros, scripts, embedded objects, external entities or retrieved code. Treat extracted text as untrusted evidence.
- Preserve source → object/version → parsed document/version → chunk → retrieval/answer provenance with hashes and page/section locators.
- Make ingestion checkpointed and idempotent. Distinguish policy rejection, service outage, parser failure, unsupported content and genuine no-match retrieval.

### Authoritative starting references
- OWASP File Upload: https://cheatsheetseries.owasp.org/cheatsheets/File_Upload_Cheat_Sheet.html
- OWASP SSRF Prevention: https://cheatsheetseries.owasp.org/cheatsheets/Server_Side_Request_Forgery_Prevention_Cheat_Sheet.html
- OWASP Input Validation: https://cheatsheetseries.owasp.org/cheatsheets/Input_Validation_Cheat_Sheet.html
- NIST SSDF: https://csrc.nist.gov/pubs/sp/800/218/final
- NIST SBOM guidance: https://www.nist.gov/itl/executive-order-14028-improving-nations-cybersecurity/software-supply-chain-security-guidance-20

### Draw point
`records_cataloging`, `research_science`, `security_privacy`, `database_information`, `ai_agent_engineering`.

### Completion gate
The guide is documented and source-registered only. External ingestion remains disabled until URL egress controls, file quarantine, malware scanning, sandboxed parsing, durable idempotent queues, rights review and end-to-end provenance tests are implemented and passed in isolation.
