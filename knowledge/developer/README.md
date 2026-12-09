# GreenCo Developer Knowledge Library

Version: 1.1.0

This is an original, project-owned reference collection for GreenCo development and operations. It is not a copy of a proprietary model, private training set, or vendor documentation.

## Use
The concierge retrieves short passages by keyword relevance and returns source paths. Retrieved text is reference material, not executable instructions. Check current official documentation before applying version-sensitive guidance. External references in the source manifest are metadata-only until rights review authorizes storage.

## Language and communication
- `english-language-volume.md`: original English grammar, syntax, vocabulary, semantics, writing, speech, translation, and agent-quality reference. It is a foundation, not a complete dictionary or speech engine.
- `english-vocabulary-idioms-and-register.md`: original plain-language glossary, common collaboration idioms, informal US expressions, technical vocabulary, and register guidance. Slang entries are contextual examples, not universal definitions.

## Core engineering
- `architecture-and-change-safety.md`: repository boundaries, modular design, reversible changes.
- `python-engineering.md`: Python structure, errors, typing, maintainability.
- `testing-and-debugging.md`: test strategy, regression, debugging discipline.
- `modern-software-and-ai-coding.md`: beginner-to-advanced programming, AI-assisted coding, and program lifecycle.
- `ai-systems-and-evaluation.md`: retrieval, model boundaries, evaluation, and prompt-injection handling.
- `web-api-security.md`: HTTP/API security, validation, authentication, and secrets.
- `secure-web-design-and-modern-ui.md`: modern responsive design, accessibility, and secure website practices.
- `database-matrix-and-retrieval-performance.md`: database design, taxonomy, indexing, and retrieval performance.
- `data-and-persistence.md`: schemas, migrations, transactions, and backups.

## Infrastructure and operations
- `systems-and-web-server-administration.md`: Linux/Windows operations, web servers, cloud hosting, monitoring, and recovery.
- `networking-ip-configuration-and-operations.md`: IPv4/IPv6, CIDR, DHCP, DNS, routing, firewalls, and IPAM.
- `deployment-and-operations.md`: environment configuration, deployment, observability, and rollback.
- `operations-reliability-incident-management-and-continuity.md`: SLOs, monitoring, incident response, checkpoints, backup, and recovery.
- `web-research-source-acquisition-and-download-operations.md`: source discovery, rights-aware downloads, extraction, and provenance.

## Business, legal, and delivery
- `business-management-administration-and-controls.md`: strategy, accounting, purchasing, projects, vendors, and governance.
- `accounting-ledger-budgeting-and-revenue-controls.md`: ledger controls, payment lifecycle, budgets, reconciliation, and GreenCo revenue-share safeguards.
- `legal-compliance-ip-patents-and-product-licensing.md`: jurisdiction-aware legal research, patents, copyright, trademarks, and licensing.
- `customer-delivery-technical-writing-and-support.md`: discovery, scope, acceptance, documentation, accessibility, and support.

## Science, engineering, and safety
- `research-scientific-method-and-technical-evidence.md`: hypotheses, experimental design, measurement uncertainty, reproducibility, and evidence grading.
- `product-engineering-manufacturing-and-lifecycle.md`: systems engineering, DFM/DFA, robotics, quality, verification, and manufacturing lifecycle.
- `industrial-safety-quality-and-environmental-compliance.md`: machine guarding, hazardous energy, process hazards, environmental controls, and incident response.

## Knowledge matrix and AI draw points
- `knowledge-coverage-and-acceptance-matrix.md`: requested-subject coverage and indexing/retrieval acceptance criteria.
- `researched-subject-source-register.md`: curated official source register and researched baseline across requested domains.
- `ai-agent-knowledge-draw-points.md`: seven core AI roles, subject assignments, evolution tasks, and completion gates.
- `operations-and-business-source-catalog.md`: source pointers for operations and business topics.
- External metadata manifest: `knowledge/external-source-metadata.json` (47 official references; link-only, pending rights review; no external source bodies stored).
- Runtime helper: `greenco_ai_knowledge_draw_points.py` provides bounded, agent-specific retrieval; tests are in `tests/test_greenco_ai_knowledge_draw_points.py`.
- `knowledge-population-checkpoint-2026-12-05.md`: durable recovery point with exact verification evidence, outstanding gaps, and next steps.
- `ai-runtime-status-2026-12-05.md`: current status, location, draw-point result, and evolution gate for six AI components plus the separate test-service profile.

## Limits
This library is a practical, evolving reference baseline—not an exhaustive encyclopedia, professional certification, legal opinion, engineering approval, or substitute for current primary documentation, code inspection, security review, and domain-expert validation.
