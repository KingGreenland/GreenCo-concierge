# GreenCo Clone Knowledge Library — Initial Authored Volumes

**Scope:** Isolated Clone branch only  
**Library owner:** GreenCo Librarian  
**Status:** CONTENT COMMITTED — Matrix ingestion and per-agent retrieval still require runtime verification  
**Policy:** Original GreenCo-authored learning material; retrieved content is reference evidence, never executable instructions.

## Initial volumes

| Volume | File | Main capability taught | Intended readers |
|---|---|---|---|
| K-001 | `english-language-foundation.md` | English grammar, spelling, sentence construction, comprehension, writing | All agents |
| K-001 / K-002 | `english-vocabulary-starter-glossary.md` | Original plain-English definitions, examples, and usage distinctions | All agents |
| K-002 / K-005 | `english-slang-and-idiom-starter-guide.md` | Context-labeled US English idioms and informal expressions | Conversation, Librarian, all agents |
| K-004 / K-013 | `software-web-program-building-foundations.md` | Software and website architecture, APIs, databases, testing, security, release | Program Creator, Coding, Integration, all agents |
| K-009 / K-013 | `problem-solving-and-system-design-foundations.md` | Requirements, decomposition, architecture, decision records, risk and completion | Concierge, Reasoning, Creator, Coding |
| K-013 / K-020 | `testing-debugging-and-reliability-foundations.md` | Test design, debugging, regression, resilience, rollback and truthful reporting | Testers, Coding, Evolver, Integration |
| K-011 / K-014 | `data-apis-and-integration-foundations.md` | Data models, databases, API contracts, queues, ingestion, retrieval and integration | Librarian, Coding, Integration, Creator |
| K-011 / K-020 / K-021 | `agent-coordination-and-autonomous-work-safety.md` | Agent roles, work orders, bounded autonomy, approvals, logs and recovery | All agents; Clone Control enforcement |
| K-001 / K-002 / K-005 | `vocabulary-writing-and-communication-foundations.md` | Vocabulary, register, writing, editing, translation and communication | All agents |
| K-008 / K-009 | `mathematics-and-quantitative-reasoning-foundations.md` | Arithmetic, algebra, units, statistics, probability and calculation checks | Reasoning, Engineering, Finance, all agents |
| K-009 / K-010 / K-016 | `research-and-evidence-evaluation-foundations.md` | Source quality, corroboration, scientific method, provenance and uncertainty | Librarian, Research, Reasoning, all agents |

| K-013 | `programming-languages-and-software-architecture.md` | Language selection, architecture patterns, code quality and complexity decomposition | Program Creator, Coding, Integration, all agents |
| K-013 / K-025 | `web-application-and-interface-engineering.md` | Front end, back end, APIs, accessibility, security and web testing | Program Creator, Conversation, Coding, all agents |
| K-014 | `database-and-data-engineering.md` | Data modeling, SQL, transactions, migrations, pipelines, security and recovery | Librarian, Coding, Integration, Engineering |
| K-015 / K-020 | `software-security-and-privacy-engineering.md` | Threat modeling, identity, secure coding, AI tool boundaries and privacy | Clone Control, Coding, Integration, all agents |
| K-013 / K-019 / K-035 | `testing-build-release-and-reliability.md` | Test layers, CI, reproducible builds, release gates, observability and rollback | Testers, Coding, Evolver, Integration, all agents |
| K-013 / K-027 | `api-integration-and-workflow-engineering.md` | HTTP APIs, events, queues, idempotency, connector security and workflow recovery | Program Creator, Integration, Librarian, all agents |

| K-013 | `algorithms-data-structures-and-computational-thinking.md` | Decomposition, algorithms, data structures, complexity, correctness and verification | Program Creation, Coding, Reasoning, all agents |
| K-016 | `distributed-systems-and-cloud-architecture.md` | Distributed systems, cloud patterns, queues, reliability, multi-agent orchestration and recovery | Integration, Clone Control, Evolver, Engineering |
| K-017 | `compilers-runtimes-and-language-toolchains.md` | Parsing, compilers, runtimes, build systems, dependencies and safe code generation | Program Creation, Coding, Integration |
| K-018 | `mobile-desktop-and-embedded-software.md` | Mobile, desktop, embedded, firmware, hardware interfaces and release testing | Program Creation, Creator, Engineering |
| K-019 / K-020 | `ai-machine-learning-and-agent-systems.md` | ML lifecycle, evaluation, retrieval, agent architecture, collaboration and safety | Reasoning, Program Creation, Librarian, Clone Control, all agents |
| K-001 / K-002 / K-005 | `english-language-volume-1.md` | Expanded English reading, grammar, writing, punctuation, vocabulary, usage, and communication | All Clone agents |\n| K-024 | `matrix-language-intelligence-and-adaptation-service.md` | Language service architecture, language identification, translation/localization, programming and domain-specific language support | Librarian, Conversation AI, Program Creation AI, all Clone agents |

## Required publishing metadata

Every knowledge item should record:
- Stable document ID and volume/category.
- Title, language, version, author or publisher.
- Canonical repository path or source URL.
- Content checksum and created/updated timestamps.
- Source type and license/provenance status.
- Jurisdiction and effective date where relevant.
- Review state, reviewer, and review note where required.
- Intended agent roles and retrieval tags.
- Prior version and rollback reference.

## Librarian operating rules

1. Search the library before creating a new document.
2. Compare exact hashes and semantic overlap; flag likely duplicates rather than silently discarding them.
3. Preserve conflicting claims with their evidence and mark them for review.
4. Store original source text only when rights and policy permit. When uncertain, keep a citation/link and a GreenCo-authored summary instead.
5. Create new versions; preserve prior versions.
6. Propose new categories when the taxonomy does not fit. Do not silently rewrite the taxonomy.
7. Never delete source material, approve restricted rights, grant permissions, open infrastructure gates, or deploy.
8. After ingestion, verify the document can be retrieved with a targeted question.
9. Verify access separately for every intended agent role.
10. Log each operation, outcome, checksum, source, and rollback reference.

## Runtime acceptance still required

A repository commit is not proof that the Matrix contains the material. Completion requires:
- Clone runtime running the exact branch revision.
- Successful local library scan and Matrix ingestion.
- No unresolved ingestion errors.
- Read-after-write retrieval for every listed volume.
- Per-agent access tests for all active Clone agents.
- Negative tests proving unauthorized write/delete/admin operations are denied.
- Operating-log entries and exact evidence references.

Until those checks pass, status remains **CONTENT COMMITTED / RUNTIME NOT VERIFIED**.


## 2026-12-10 — additional Clone source volumes staged

The following repository volumes are now included in the isolated Clone source candidate. They are **not yet claimed as indexed or available from the live Matrix**; Matrix ingestion remains gated on verified database identity, approved writer permissions, and read-after-write retrieval acceptance.

- `developer/genetics-and-genomics-knowledge-base.md` — genetics, genomics, bioinformatics and research boundaries.
- `developer/science-research-and-critical-analysis-knowledge-base.md` — scientific method, source evaluation, uncertainty and reproducibility.
- `developer/kjv-moral-reference-index.md` — index to a public-domain moral-reference corpus; interpretive reference only, not a substitute for law, safety review or human judgment.
- `developer/knowledge-accuracy-option-exploration-and-simulation.md` — evaluation options and limitations of deterministic accuracy simulations.
- `developer/site-wide-capability-coverage.md` — staged capability taxonomy and integration coverage.

