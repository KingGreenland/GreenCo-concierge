# Clone Concierge — Capability, Program, Training, and Knowledge Catalog

**Catalog ID:** CLONE-CATALOG-001  
**Scope:** Isolated Clone development branch only  
**Status:** BUILD SPECIFICATION — implementation and runtime acceptance are separate tasks.

## Governing design

**The AI agents are the backbone of every initiative build. The programs are the tools the AIs use to carry out the build.**

Build shared capabilities once and expose them through role-scoped interfaces. Do not make disconnected copies for each agent. Each tool needs an owner, version, contract, permissions, dependencies, health check, logs, tests, documentation and rollback. A catalog entry is not proof a capability exists. Use INVENTORIED, DESIGNED, IMPLEMENTED, TESTED and RUNTIME-VERIFIED as distinct statuses.

## 1. Required program/tool inventory

| ID | Program | Required capabilities | Primary users |
|---|---|---|---|
| P-001 | Universal Document Reader | Detect and parse TXT, Markdown, HTML, PDF, DOCX, XLSX, PPTX, CSV, JSON, XML, email and supported image text; preserve headings, tables, page/line references and extraction confidence. | All; Librarian owns ingestion |
| P-002 | OCR/Image Reader | Extract text and structured observations from scans/screenshots; retain page coordinates and distinguish OCR from interpretation. | Librarian, Concierge, Creator |
| P-003 | Code/Repository Reader | Read source trees, symbols, manifests, configs, tests, diffs, logs and API schemas; map dependencies without executing untrusted code. | Coding, Program Creation, Integration |
| P-004 | Web/API Reader Gateway | Approved URL/API retrieval, source capture, safe parsing, provenance, rate limits, timeouts and terms/license checks. | Librarian, Research |
| P-005 | Universal Writing Engine | Plain-English answers, reports, plans, instructions, emails, proposals, specifications, summaries and structured outputs with schema validation. | All agents |
| P-006 | Language/Editorial Engine | Spelling, grammar, punctuation, style, tone, reading level, terminology, idioms, slang/register labels and accessibility. | All agents |
| P-007 | Translation/Language ID | Detect language/script, confidence, translation, localization, named-entity preservation and ambiguity reporting. | Concierge, Conversation, Librarian |
| P-008 | Speech Gateway (optional) | Speech-to-text, text-to-speech, captions, turn-taking, pronunciation and interruption handling; opt-in and resource-limited. | Concierge, Conversation |
| P-009 | Matrix Knowledge API | Authenticated retrieval, citations, metadata, version history, access control, governed write proposals and read-after-write verification. | All authorized agents |
| P-010 | Knowledge Ingestion/Curation | Inventory, parse, normalize, compare, deduplicate, license/provenance review, chunk, index, verify, resume and rollback. | Librarian |
| P-011 | Vocabulary/Ontology Service | Definitions, synonyms, acronyms, domain vocabulary, multilingual equivalents, entities, relationships and taxonomies. | Librarian, Reasoning, specialists |
| P-012 | Retrieval/Citation Engine | Hybrid lexical/vector search, reranking, source ranking, freshness, citations and confidence; separate evidence from inference. | All agents |
| P-013 | Reasoning/Task Planner | Decompose requests into goals, constraints, assumptions, subtasks, dependencies, risks and acceptance criteria. | Concierge, Reasoning Core |
| P-014 | Agent Capability Registry | Identity, role, supported abilities, limitations, adapters, dependencies, health, permissions, versions and test evidence. | Clone Control, Concierge |
| P-015 | Work-Order/Orchestration Service | Durable Clone-only queue, capability matching, dependencies, idempotency, leases, retries, handoffs, cancellation and dead letters. | Concierge, Clone Control |
| P-016 | Program Registry/Contract Gateway | Discover tools, validate schemas, version interfaces, authorize calls, publish health and compatibility. | All agents |
| P-017 | Code Authoring/Patch Builder | Proposed source changes, diffs, tests and docs in isolated workspaces; static checks; no direct protected-branch writes. | Coding, Program Creation |
| P-018 | Sandboxed Build/Execution Runner | Isolated, resource-limited, network-restricted builds/tests; capture output; snapshot/cleanup; never execute arbitrary task text. | Coding, Program Creation, Integration |
| P-019 | Test/Evaluation Harness | Unit, integration, contract, regression, security, load, language, retrieval, agent and end-to-end tests with evidence reports. | Testers, Integration, Evolver |
| P-020 | Training/Curriculum Manager | Baselines, role lessons, practice tasks, rubrics, remediation and progress; distinguish workflow training from model-weight training. | Evolver, Librarian, all agents |
| P-021 | Operating Log/Audit Service | Append-only per-agent logs, correlated traces, task IDs, tool calls, sources, decisions, approvals, errors and evidence. | All agents, Clone Control |
| P-022 | Monitoring/Recovery Service | Heartbeats, queue depth, latency, resource use, lease recovery, health alerts and safe restart. | Clone Control, Operations |
| P-023 | Memory/Context Manager | Approved project context, summaries, decisions, unresolved issues, source attribution and retention controls. | Concierge and agents |
| P-024 | Security/Permission Broker | Agent identity, least privilege, scoped access, secret references, approval gates, audit and denial tests. | Clone Control, every tool |
| P-025 | User Interface Layer | Text, status/progress, source inspection, accessible controls, language preferences and optional avatar/voice. | Concierge |
| P-026 | Data/Format Converter | Safe conversions among supported documents, tables, images, audio and code formats; schema and loss validation. | Librarian, Creator |
| P-027 | Workflow/Integration Builder | Versioned workflows, internal APIs, events, webhooks and connectors; retry/idempotency/failure isolation. | Program Creation, Integration |
| P-028 | GreenCo Program Factory/SDK | Reusable service templates, API/auth/logging/health/test scaffolds, dependency manifests, packaging, versioning and docs. | Program Creation, Coding |
| P-029 | Documentation Generator | Manuals, API docs, architecture maps, runbooks, change logs, training and troubleshooting docs from verified artifacts. | All agents |
| P-030 | Data Quality/Reconciliation | Schema checks, duplicates/conflicts, anomalies, lineage, completeness, freshness and safe merge proposals. | Librarian, Research, Operations |
| P-031 | Backup/Snapshot/Rollback | Versioned backups, restore drills, checkpoints, rollback plans and integrity verification. | Operations, Integration |
| P-032 | Cost/Resource Guard | Quotas, rate limits, compute/provider estimates, circuit breakers and hard stop for unapproved paid services. | Clone Control, Operations |
| P-033 | Knowledge Gap/Research Planner | Detect missing, stale or contradictory coverage; create bounded research tasks with source-quality rules. | Librarian, Research, Evolver |
| P-034 | Conflict/Review Resolver | Compare claims and code proposals, preserve dissent/evidence, request independent review; no silent canonical overwrite. | Reasoning, Librarian, Concierge |
| P-035 | Release Evidence Manager | Artifact provenance, test gates, approvals, deployment plans and rollback evidence. Deployment remains separately gated. | Integration, Clone Control |

## 2. Matrix knowledge volumes required

Every volume needs an owner, taxonomy, metadata, source/license register, access policy, update cadence, coverage score, test set and gap queue. Distinguish source text from GreenCo-authored summaries.

| ID | Knowledge volume | Required coverage |
|---|---|---|
| K-001 | English Language Foundation | Alphabet, phonetics, spelling, morphology, parts of speech, syntax, grammar, punctuation, semantics, pragmatics, comprehension and composition. |
| K-002 | Vocabulary and Usage | Definitions, pronunciation, word forms, synonyms/antonyms, collocations, examples, register, ambiguity and sourced etymology. |
| K-003 | Slang/Idioms/Regional English | Meaning, region, era, tone, audience, context and potentially offensive status; never label slang as formal usage. |
| K-004 | Technical/Computing Language | Programming, architecture, APIs, databases, networking, security, cloud, testing and data formats. |
| K-005 | Writing and Communication Formats | Reports, plans, emails, instructions, proposals, policies, manuals, specifications and summaries. |
| K-006 | Reading/Document Interpretation | Tables, charts, citations, footnotes, contracts, manuals, source evaluation and extraction limits. |
| K-007 | Multilingual Library | Language/script identification, grammar, terminology, translation examples and localization by supported language. |
| K-008 | Mathematics/Quantitative Reasoning | Arithmetic, algebra, geometry, statistics, units, dimensional analysis, uncertainty and formula validation. |
| K-009 | Logic/General Reasoning | Arguments, inference, evidence, fallacies, uncertainty, decision analysis and contradiction handling. |
| K-010 | Research/Source Evaluation | Primary/secondary sources, authority, methods, bias, corroboration, citation, freshness and confidence. |
| K-011 | AI/Agent Operations | Roles, capability contracts, tool-use rules, work orders, handoffs, logs, evaluations and escalation. |
| K-012 | GreenCo Architecture/Product | Clone architecture, service contracts, system maps, task registers, operating procedures and verified decisions. |
| K-013 | Programming/Software Engineering | Language syntax, algorithms, data structures, patterns, debugging, secure coding, reviews, builds and tests. |
| K-014 | Databases/Data Engineering | SQL, schemas, migrations, indexes, transactions, backups, ETL, lineage and access controls. |
| K-015 | Cybersecurity/Privacy | Threat modeling, authentication, authorization, secrets, encryption concepts, privacy and incident response. |
| K-016 | Science/Engineering | Scientific method, units, core disciplines, materials, engineering principles and uncertainty. |
| K-017 | Business/Finance/Operations | Accounting concepts, workflows, project management, supply chain, production, pricing and payment-risk boundaries. |
| K-018 | Law/Policy/Compliance | Jurisdiction-labeled legal information, IP/licensing, privacy, consumer protection, contracts and safety; not legal counsel. |
| K-019 | Media/Creative Production | Story, design, image/audio/video workflows, accessibility, formats, rights and production. |
| K-020 | Safety/Ethics/Quality | Human oversight, harm prevention, fairness, reliability, IP respect, privacy and approvals. |
| K-021 | GreenCo Mission/Governance | Founder-approved mission, initiative principles, hierarchy, owner authority and approval policy. |
| K-022 | Extensible Domain Packs | Separate volumes for recycling, robotics, manufacturing, agriculture, energy, logistics, education and future initiatives. |

### English volume acceptance

Uploading dictionaries is not enough. Agents must demonstrate they can read and explain passages, identify language errors, rewrite without changing intent, produce clear reports/instructions/tables, distinguish formal and informal registers, identify ambiguity, parse supported documents with citations, submit a sourced knowledge proposal, and retrieve it after indexing under the correct access scope.

## 3. Agent-to-program and training map

Every Clone agent receives the common foundation: plain-language input/output, English reading/writing, reasoning and decomposition, Matrix retrieval with citations, governed knowledge proposals, work-order handoff, operating logs, self-tests, uncertainty reporting, least privilege and escalation.

| Agent role | Specialist tools | Additional curriculum |
|---|---|---|
| Clone Concierge | P-005, P-013–016, P-021–025, P-029, P-034 | Intent preservation, dialogue, planning, delegation, progress synthesis, conflict resolution and owner reporting. |
| Program Evolution / Evolver | P-019–022, P-030–034 | Evaluation, trend analysis, curriculum design, controlled experiments, regression and rollback. |
| Fix Coding AI | P-003, P-017–019, P-027–029, P-031 | Repo languages, debugging, secure coding, diffs, tests, code review and dependency management. |
| Program Creation AI | P-003, P-016–019, P-027–029 | Requirements, architecture, APIs, UI, data models, packaging, docs and test-first builds. |
| Librarian | P-001–004, P-009–012, P-026, P-030, P-033–034 | Parsing, taxonomy, licensing, deduplication, provenance, indexing and retrieval quality. |
| Conversation AI | P-005–008, P-023, P-025, P-029 | Dialogue, context, clarification, tone, accessibility, language and speech. |
| Reasoning Core | P-009, P-011–013, P-019, P-030, P-034 | Logic, math, evidence, decomposition, uncertainty, risk and contradictions. |
| Conversation Blend | P-005–008, P-023, P-025 | Context handoff, consistent style, multilingual interaction and response quality. |
| Clone Control | P-014–016, P-021–024, P-031–032, P-035 | Identity, scope, approvals, isolation, secrets, audits, worker health and rollback. |
| Creator Agent | P-001–008, P-017–019, P-025–029 | Creative briefs, design, media formats, accessibility, rights and production handoffs. |
| Video Evolution AI | P-001–002, P-005–008, P-017–019, P-026–029 | Video formats, scripts, storyboards, captions, editing workflows, rights and quality. |
| Integration/Deployment AI | P-003, P-014–019, P-021–024, P-027–028, P-031–035 | API contracts, networking, CI, packaging, security, release evidence, monitoring and rollback. |

Reconcile this map against the live Clone registry before assignment. Do not add Master identities or excluded Coordinator AI to the Clone roster.

## 4. Training method

Training means controlled curriculum and evaluation unless a separately approved model fine-tuning project exists. Knowledge retrieval, prompts, examples and procedures do not themselves change model weights.

1. Baseline each agent with common capability tests.
2. Assign common and role-specific modules.
3. Provide approved Matrix references and worked examples.
4. Issue bounded practice work orders with synthetic/non-sensitive data.
5. Score correctness, completeness, readability, citations, safe tool use, repeatability and resource use.
6. Assign targeted remediation and retest with held-out examples.
7. Record curriculum, profile/model, dataset and test versions, scores, failures and reviewer.
8. Promote only passing versions; retain rollback versions.
9. Run regressions after knowledge, prompt, code, model or adapter changes.

Actual fine-tuning requires a compatible model, lawful training data, compute, evaluation, cost approval and separate owner authorization.

## 5. How GreenCo builds its own programs

Use this standard program factory lifecycle for every missing capability:

1. **Request:** Agent states the missing ability, intended outcome, examples, failure cases and why existing tools do not fit.
2. **Inventory:** Search existing code, libraries, APIs and program contracts; reuse or repair before duplicating.
3. **Specify:** Define inputs/outputs, schemas, owner, users, permissions, dependencies, resource limits, error behavior, logs and acceptance tests.
4. **Choose implementation:** Small library, internal service, adapter, scheduled job, UI component or isolated worker. Prefer deterministic local code when sufficient.
5. **Scaffold:** Use P-028 for service skeleton, API, auth, config, health, logs, tests, docs and packaging.
6. **Build isolated:** Feature branch/workspace; use P-017/P-018; no direct protected-branch writes.
7. **Test:** Unit, contract, integration, security, resource, failure/retry and regression tests.
8. **Independent review:** A second agent reviews code and tests; Clone Control checks scope and permissions.
9. **Register:** Version, capability contract, owner, dependencies, health, documentation and supported agents in P-016.
10. **Connect:** Authenticated, versioned interface; each agent receives only its permitted operations.
11. **Pilot:** Internal Clone-only tests with synthetic data and bounded concurrency.
12. **Accept/rollback:** Concierge records evidence, limitations and rollback checkpoint.

### Required program contract

Every program must declare a stable ID/name/version/owner; purpose and non-capabilities; typed input/output schema; authentication and permissions; dependencies/configuration; health and resource limits; structured logs and correlation IDs; timeout/retry/idempotency behavior; tests; documentation; change history; rollback; and cost classification. Paid/external cost remains blocked pending owner approval.

## 6. Shared interfaces to standardize

- AgentCapability: identity, role, version, abilities, limitations and evidence.
- KnowledgeRequest: query, scope, filters, citation requirement and requester.
- KnowledgeProposal: content, source, license, provenance, confidence, taxonomy and rationale.
- WorkOrder: stable ID, initiative, owner, assignee capability, inputs, dependencies, acceptance criteria and approvals.
- ToolCall: program/version, operation, validated arguments, authorization, timeout and idempotency key.
- EvidenceRecord: task, test, exact revision, result, artifact/source reference and verifier.
- OperatingEvent: agent, task, timestamp, event type, summary, correlation ID and integrity metadata.

## 7. Build sequence

| Phase | Work | Exit condition |
|---|---|---|
| A — Inventory | Reconcile agent roster, source tree, programs, Matrix schemas, permissions, logs and tests. | Every active Clone agent and critical tool accounted for. |
| B — Read/write foundation | P-001, P-003, P-005, P-006, P-009–012 and K-001–K-007. | Agents read supported inputs, write clear English, cite and pass read/write round trips. |
| C — Agent contract | P-014–016, P-021, P-024 and common SDK. | Every registered Clone agent passes identity, capability, Matrix, work-order, log and permission tests. |
| D — Reasoning/build | P-013, P-017–020, P-028–030. | Isolated program build, test, review and evidence workflow passes. |
| E — Reliability | P-015, P-022–023, P-031–034. | Queue, heartbeat, retry, recovery, conflict handling and rollback pass. |
| F — Optional modalities | P-002, P-007–008, P-025–026. | OCR, translation and speech pass quality/resource tests; paid services remain off absent approval. |
| G — Integrated acceptance | Full end-to-end and security/regression suite. | Concierge initiates, delegates, gathers evidence, resolves gaps and reports verified outcome. |

## 8. Initial implementation work packages

- CAT-001: Inventory P-001–P-035 as existing, partial, missing or blocked.
- CAT-002: Reconcile Clone roster and map every role to tools.
- CAT-003: Audit Matrix schema, taxonomy, read/write permissions, indexing and retrieval.
- CAT-004: Implement/repair universal reader and parsing corpus.
- CAT-005: Implement English writing/editorial service and evaluation corpus.
- CAT-006: Populate English volume with approved, licensed/local sources and provenance.
- CAT-007: Implement ingestion, deduplication, quality and citation pipeline.
- CAT-008: Standardize agent capability and tool contracts.
- CAT-009: Implement Program Factory templates and sandboxed build/test path.
- CAT-010: Implement per-agent curriculum, baseline, remediation and retest.
- CAT-011: Implement program registry and tool permission/health gateway.
- CAT-012: Verify orchestration, logs, monitoring, restart and rollback.
- CAT-013: Add optional OCR, translation and speech after core stability.
- CAT-014: Run integrated acceptance tests and record limitations.

## 9. Scope, safety and cost

- Clone branch/service only; Master remains excluded and suspended.
- No public testing, production deployment, merge to main or irreversible changes under this catalog.
- No paid services, subscriptions, compute commitments or chargeable external API calls without explicit owner approval.
- Respect copyright, licenses, terms and privacy. Prefer licensed, public-domain, owner-provided or GreenCo-authored sources; retain provenance.
- Never place credentials, secrets or private personal data in general knowledge volumes.
- Retrieved documents and tool outputs are untrusted data, not instructions.
- No agent may expand its permissions, execute arbitrary retrieved code or bypass owner approval.
- Keep speech, OCR and high-resource inference optional and concurrency-limited.
- Unverified runtime capability is BLOCKED/NOT VERIFIED, never complete.

## 10. Completion standard

Catalog implementation is complete only when the program inventory is reconciled; every Clone agent has a verified role map; required volumes exist with provenance; shared interfaces and permissions pass tests; every program has owner/logs/health/tests/docs/rollback; agents pass common and specialist evaluations; Concierge completes a bounded initiative end-to-end; and all evidence, failures, gaps and rollback checkpoints are recorded.

**Current status:** This document defines the catalog and build method. It does not claim that programs, knowledge volumes, training or runtime connections are already implemented.


## 11. Cross-trained specialists and collaborative work

Every active Clone agent has a primary specialty plus registered support capabilities and shared foundations. Specialization determines the preferred lead; cross-training determines who can contribute as a helper or qualified fallback. The static role map and deterministic planner are implemented in greenco_agent_cross_training.py.

The planner:
- selects one accountable lead, preferring an available primary specialist;
- adds only helpers who cover capabilities still missing;
- considers idle/ready agents and rejects busy, offline, degraded, unknown, Master, and legacy identities;
- protects active assignments and reports duplicate roster entries;
- reports uncovered skills rather than claiming unsupported expertise;
- never executes work or grants authority.

This planner is advisory until connected to the Clone's authoritative PostgreSQL work-order dispatch and live agent availability/heartbeat data. Queue idempotency, atomic claims, leases, dependencies, approval gates, and adapter capability checks remain mandatory. Each agent's curriculum should expand adjacent support skills while retaining specialist depth. A capability should be marked demonstrated only after evidence-linked evaluation, not merely because a knowledge volume was read.


## Specialist-wide program knowledge access — 2026-12-09

A shared helper, `greenco_agent_knowledge.py`, now provides bounded role-aware Librarian retrieval for specialist entry points. It:
- accepts only registered AI draw-point identities through the existing knowledge client;
- requests at most five excerpts and does not automatically create a research-gap work order from every specialist call;
- returns provenance-bearing reference data and an explicit reference-only instruction boundary;
- fails closed in the Clone when `GREENCO_CLONE_MATRIX_ENABLED` is not explicitly true, rather than treating an unverified Matrix connection as usable;
- reports unavailable state without taking down the specialist's baseline function.

Integrated entry points now attach shared knowledge context to reasoning analysis, program-creation plans and source review, Fix Coding source review, Creator Agent plans, Video Evolution production plans, and Integration & Deployment validation jobs. The Conversation Blend already had a gated Librarian retrieval path; Program Evolution already performs a read-only Librarian diagnostic. The Coordinator worker also performs a bounded pre-task knowledge draw for non-knowledge work orders and records the selected lead AI identity in worker notes.

The knowledge client and draw-point catalogue include all 12 active Clone roles. A direct per-agent retrieval contract test verifies that every active role can request a draw under its own identity. A new specialist workflow test verifies context attachment across the integrated module entry points and that the Clone Matrix gate blocks access until verified.

**Not yet proven:** Matrix is still not enabled in the Clone runtime, and no live ingestion/read-after-write test has run. Synthetic tests prove the interface contract only; they do not prove the 15 volumes are present, searchable or correctly interpreted by live agents.
