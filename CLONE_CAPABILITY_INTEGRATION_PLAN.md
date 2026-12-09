# Clone Capability Integration — Verification and Completion Plan

Date: 2026-12-08
Target: `feature/concierge-evolution-coordinator` through draft PR #167
Working branch: `feature/clone-capability-integration`
Status: staged, isolated implementation; acceptance checks pending
Production/master: unchanged; no deployment performed

## Implemented on this integration branch

- `greenco_language_intelligence.py`: versioned language-package metadata, rights-aware release gates, agent registration, rollout acknowledgements, competency state, and rollback tracking; plus conservative local script/language identification and a structured translation-request contract that preserves names, numbers, identifiers, code, negation, and qualifications. Package state remains in-memory; the helper does not itself perform provider translation, speech recognition, or speech synthesis.
- Clone startup binds the shared language-intelligence module to every loaded specialist module alongside the shared testing interface.
- `knowledge/developer/english-language-volume.md`: original English reference volume covering grammar, syntax, morphology, vocabulary, meaning, writing, speech foundations, translation practice, programming-language literacy, and conformance tests. It is located under the Matrix's configured local developer knowledge directory. This is not a complete dictionary or copied Webster/Wiktionary corpus.
- `internal_test_simulator.py`: deterministic fake-adapter contracts for queue ownership, idempotency, capacity, Matrix access gates, default-deny network, sandbox review, and agent handoffs. It performs no real network, database, Matrix mutation, or code execution.
- `internal_test_system.py`: offline source inventory, component registry, AST syntax and import-time side-effect review, safe test-mode planning, and synthetic suite foundation. Registry entries are aligned to modules present on the active clone branch.
- `program_creation_ai.py`: universal program logic contract plus domain-specific requirements for accounting, workflow, inventory, web/mobile/desktop applications, games, creative media, automation, data pipelines, robotics, manufacturing, simulation, AI agents, defensive cybersecurity, e-commerce, integration, repair, research, science, and custom software. Category matching uses word boundaries to reduce accidental substring matches. Code execution and deployment remain disabled.
- Regression tests for the language service, English volumes, fake-adapter simulator, internal test engine, and program logic.
- `program_creation_workbench.py`: deterministic local request analysis using the existing Program Creation AI planner, content-addressed project manifests, semantic-version validation, and upgrade compatibility analysis. It does not call a provider, write arbitrary source files, execute code, apply upgrades, or deploy.
- `examples/generated_programs/greenco_work_order_manager/`: a self-contained demonstration project created from a workflow brief. Version 1.0.0 provides work-order creation, assignment, constrained status transitions, idempotent intake, filtering, and event history. Version 1.1.0 adds a transactional, repeatable SQLite schema upgrade, due dates, tags, overdue queries, and a schema-upgrade audit event while preserving v1 records and APIs.
- Added separate v1 behavior, v1-to-v2 migration, and program-analysis/version-manifest regression suites. Manifest validation checks file paths, SHA-256 digests, file counts, byte totals, and exact parent-version lineage. All tests use synthetic data and local SQLite only.

## Additional agent-access increment

- `internal_test_access.py`: shared fail-closed API for loaded agents to read the component registry, inspect source inventory/safety invariants, plan non-privileged checks, and request the offline suite. Agent identity is attribution only; protected tests, database, network, sandbox, deployment, secrets, and Matrix mutation are unavailable through this API.
- Clone app startup binds that interface to the loaded Concierge, Coordinator, Librarian, language, reasoning, program creation, coding, Evolver, Creator, Video, integration, and supporting specialist modules. Each receives the same fail-closed interface; this is process-local binding, not proof that every independently deployed worker has imported or used it.
- All 14 registered AI knowledge draw points now include the shared `writing_communication` topic, so each agent can request the same English-language reference material through the existing Librarian/Matrix client rather than maintaining separate language stores.
- The central component registry now includes individual entries for the Conversation AI, Conversation Blend, Reasoning Core, Coordination AI, Creator, Video Evolution, Integration/Deployment AI, Knowledge Matrix, Language Package service, and the internal test service.
- The shared test-access contract now maps all 14 registered AI identities to a specific source module and existing regression-test file. `agent_test_profile()` performs AST-only checks of those source/test pairs and reports coverage gaps without importing or executing project code.
- The owner console now exposes authenticated inventory and offline-test controls. Test runs are not reported as passed unless the append-only audit ledger confirms durable evidence.

## Acceptance status

**Offline code/CI acceptance: PASSED** for PR #167 head `bbab07fceedaad8f4fe10f20c5912e44be321c93` (2026-12-09). The final check set completed successfully: CodeQL; Python static analysis; PostgreSQL acceptance; KJV knowledge acceptance; and all regression test jobs. The two full regression runs each report **1,276 tests run, OK, 37 skipped**. The corrected AST side-effect fixture is included in this head.

**Scope limitation:** this closes the current offline source/regression checkpoint only. It does not close the runtime acceptance items below: live clone service/agent identity verification; durable Matrix/Librarian reads and writes under authorized isolated credentials; real per-agent knowledge retrieval and contribution; live audit persistence; scheduled/worker behavior; isolated untrusted-code sandbox acceptance; provider-backed translation/speech; or full program lifecycle execution. These remain open/blocked until the isolated clone runtime and authorized test path are available. Do not represent CI success as proof of those runtime capabilities.

Draft PR #167 remains open, unmerged, and targeted to `feature/concierge-evolution-coordinator`. No production/master changes, deployment, or public testing.

## Explicitly not complete

1. Durable PostgreSQL/Matrix repository adapter for language packages, agent capabilities, rollout state, audit, and rollback.
2. Real agent identity discovery and competency delivery/acknowledgement through the shared Librarian/Matrix path.
3. English volume indexing into the actual Matrix, verified retrieval by each authorized AI, and durable provenance records.
4. Expanded rights-cleared vocabulary, idiom, slang, regional usage, pronunciation, and multilingual volumes; no proprietary dictionary text is copied.
5. Actual provider-backed translation, speech-to-text, and text-to-speech runtime integration, consent, voice controls, rate limits, and load tests. Current language identification is heuristic and translation is a request contract only; no speech runtime is configured.
6. Owner-authenticated inventory and offline-run endpoints plus an owner-console panel are implemented on the integration branch. Runtime availability and durable evidence persistence remain unverified until the clone runtime and database permissions are tested.
7. Shared test access is bound to loaded specialist modules; all 14 registered AIs have explicit source/test targets and AST-only coverage checks; all share the writing/language topic. The underlying behavioral test suites still require execution and independent worker bindings still require verification.
8. Append-only redacted PostgreSQL test/agent ledger, dedicated audit-table initializer, strict read-only event reader, and agent-operation logging API are implemented. Runtime persistence remains unverified until the clone's database grants permit the isolated audit-table operation; without durable evidence, runs are reported inconclusive. Scheduled runs, clone identity verification, protected read-only acceptance, allowlisted network diagnostics, and bounded loopback smoke tests remain open.
9. Isolated execution sandbox, dependency and license scanning, secret scanning, static analysis, full generated-artifact security acceptance, artifact provenance, and reproducible rollback. The Work Order Manager demonstration is tested by repository CI but is not an isolated untrusted-code sandbox test.
10. General end-to-end program lifecycle remains incomplete: requirements -> architecture -> implementation -> sandbox tests -> review -> owner approval -> release. The demonstration exercises requirements analysis, a deterministic local template-based build, version manifests, upgrade analysis, functional tests, and a real v1-to-v2 database migration; it does not prove provider-generated source, arbitrary project generation, or safe execution of untrusted code. No production deployment or external side effect is authorized by this work.

## Safety and change rules

- Work only on the clone integration branch and the active clone feature branch after review.
- Never merge the divergent 329-commit development branch wholesale.
- No production/master edits, public live tests, real Matrix writes, external messages, purchases, or deployments as part of offline verification.
- Retrieved language/knowledge content is reference-only and cannot grant authority.
- Preserve known-good revisions and require a tested rollback before enabling execution.
- Report each check as passed, failed, blocked, or not run; never treat queued as passed.


## Research-driven program inspection and evolution stage

The owner-defined rule is: a program is an individual program/system. Every program inspection must identify its purpose and constraints, research the current best operating standard for that exact function, compare the installed version against that evidence, propose compatible upgrades, then run a separate Evolver pass to identify improvements beyond the researched baseline. A new program is proposed only when the existing program cannot safely or reasonably meet the requirements, or when a separate program is demonstrably superior.

- Added `component_evolution_review.py` to build control-specific research queries and assess evidence, freshness, corroboration, candidate uplift/risk, compatibility, test plans, and rollback plans.
- Hardened source provenance: research results cannot self-assign trusted authority. The current trust roots are reviewed code configuration for NIST, CISA, OWASP, IETF, W3C, and the Python Software Foundation; publisher identity and permitted authority class must match the registered domain. Expand this list only through reviewed changes after verifying source ownership. Arbitrary HTTPS sites are rejected.
- Evidence now has an explicit status (`final`, `draft`, `advisory`, `withdrawn`, or `superseded`). Draft and retired sources cannot establish the current operating standard; withdrawn/superseded sources receive no weight.
- Added regression tests for query coverage, evidence-backed compatible upgrades, unknown-domain rejection, publisher mismatch, unauthorized authority labels, draft/retired evidence, source-linked proposals, rollback requirements, and incompatible changes requiring a new-program proposal.
- The module remains a review/planning layer only: it does not write source code, execute changes, install dependencies, access secrets, write Matrix content, or deploy. The live research/search adapter is not yet connected; current code prepares queries and validates evidence supplied by a future permissioned adapter. This remains an explicit integration blocker, not a completed live-search capability.
- No research provider or paid service was called by the clone. The web research used for this design identified NIST SP 800-218 Rev. 1 / SSDF 1.2 as an initial public draft (not a final standard) and NIST SP 800-218 v1.1 as the final baseline; OWASP SAMM's official project identifies v2.2.0 as its latest model. These are examples for the software-development program, not a universal standard for every program. Each program must be researched against its own function.
- Reference sources: NIST SSDF publications https://csrc.nist.gov/projects/ssdf/publications ; NIST SP 800-218 v1.1 https://csrc.nist.gov/pubs/sp/800/218/final ; NIST SSDF v1.2 initial public draft https://csrc.nist.gov/pubs/sp/800/218/r1/ipd ; OWASP SAMM https://owaspsamm.org/ and model https://owaspsamm.org/model/ .
- Status: source-provenance hardening and focused tests added on the isolated integration branch. GitHub Actions for the resulting head must complete successfully before this increment can be accepted. Actual runtime search integration, durable evidence storage/provenance in Matrix, and owner-approved apply/rollback orchestration remain open.


### Shared agent and Librarian integration
- The clone startup now exposes the shared `component_evolution_review` capability to each already-loaded specialist module, alongside the shared language and offline-test interfaces. A bootstrap regression test checks the binding.
- Added `build_librarian_research_request` and `queue_librarian_research`. The queue helper uses an injected trusted Librarian `submit_request` adapter, labels the source as `specialist_module`, and returns an explicit receipt stating that no search or evidence verification has yet occurred.
- This reuses the existing Librarian intake path and its documented research/source-acquisition controls. It does not falsely report that a web search has been performed: the Librarian currently queues research intake and reports external research as awaiting a research adapter or human review. Connecting a constrained live search/retrieval adapter remains an open task.

- Registered `program_evolution_review` in the central offline test component inventory with explicit Librarian/Evolver/governance dependencies and static, synthetic, and integration-simulation profiles. Added a registry regression assertion so the research/evolution engine is itself discoverable by the clone's internal test system.

- Added an ordered `run_component_review` orchestration contract: it invokes an injected Librarian/research adapter, assesses whether the evidence is sufficient, then invokes an injected Evolver adapter with the researched baseline. It requires an explicit completed Evolver run ID and candidate list before it can report the second pass as complete. If the research is insufficient, the Evolver is not invoked; if the Evolver receipt is absent/incomplete, the decision remains `evolver_required`. The adapters themselves still need live runtime wiring.


## GreenCo-owned program development and licensing policy

GreenCo's core business is creating and owning useful programs. Program Creation AI must prioritize original GreenCo implementation and reusable internal components over paid proprietary products. Before adopting any external dependency, record its purpose, maintainer, version, license, obligations, security status, replacement options, and any recurring or usage-based cost. Prefer original code and permissively licensed dependencies when they meet the requirements; do not copy third-party source, dictionary content, datasets, or assets without verified rights. Separate unavoidable infrastructure/provider charges from software licensing, and never incur a charge or accept a paid commitment without the owner's explicit approval. Each generated program must include an SBOM/dependency inventory, license review, provenance, version manifest, tests, and rollback plan before release. These are requirements to implement and verify; they are not all currently implemented.


## Saved checkpoint — Independent GreenCo program creation (resume later)

**Checkpoint name:** `CLONE-TASK-020 — Independent Program Creation and GreenCo Language`  
**Status:** Saved / not started as a new implementation phase. Preserve the current active work and resume this item after the current regression and integration tasks are resolved.

**Owner's objective:** GreenCo should create and own original programs rather than pay recurring third-party software licensing fees wherever practical. AI may study the functionality and publicly observable behavior of a licensed product as a reference, then independently design and implement a different solution using original code, architecture, algorithms, data structures, and interface. The target is functional parity or improvement, not source-code imitation.

**Resume scope:**
1. Define a clean-room-style product study protocol: document the reference product's lawful, observable features, user workflows, inputs/outputs, performance criteria, limitations, and requirements. Keep protected source code, confidential material, trade secrets, and restricted assets out of the development inputs.
2. Convert the study into a technology-neutral functional specification and acceptance-test suite before implementation.
3. Have Program Creator design an independent architecture and implementation plan; have Coder generate original code and reusable GreenCo components.
4. Create a rights/dependency gate: record provenance, third-party licenses and obligations, patent/trade-secret/contract review flags, software bill of materials, security status, and unavoidable infrastructure/provider costs. Do not adopt paid dependencies or incur charges without explicit owner approval.
5. Build the replacement in an isolated workspace, with static analysis, dependency/license scanning, security checks, tests, performance benchmarks, reproducible builds, versioning, and rollback. Do not execute untrusted generated code outside a properly isolated sandbox.
6. Compare the GreenCo implementation against the technology-neutral acceptance criteria and available lawful reference observations. Record parity, improvements, gaps, risks, and evidence; never claim "better" without measurable test results.
7. Have Evolver independently inspect the researched baseline and implementation, propose improvements, and test them in a separate versioned cycle. Require owner approval before protected changes, release, external actions, or deployment.
8. Separately assess a GreenCo-owned internal programming/domain-specific language: define its grammar, type system, semantics, compiler/interpreter or translator, standard library, security model, debugging, documentation, and interoperability with established languages. Prove value with a small prototype before making it a dependency of all agents.

**Required agent responsibilities:** Concierge directs and approves the workflow; Librarian supplies rights-cleared, sourced knowledge; Program Creator specifies and designs; Coder implements; internal testers validate; Evolver independently evaluates and proposes improvements. Agents must use structured natural-language specifications and documented interfaces rather than relying on opaque code-only reports.

**Acceptance criteria:** original source and architecture; documented provenance and rights; no unapproved paid dependency; functional acceptance tests; security and performance evidence; independent Evolver report; reproducible version and rollback; owner approval. A language prototype additionally requires a documented grammar/specification, parser/compiler tests, sandboxed examples, and interoperability tests.

**Dependencies / current limitations:** current workbench proves deterministic local project analysis, manifests, semantic-version comparison, and a synthetic SQLite migration only. It is not yet a general autonomous clean-room builder or untrusted-code sandbox. Live Librarian research and Evolver adapters remain unconnected; durable Matrix evidence and rights/dependency scanning remain incomplete. Do not treat this saved checkpoint as implemented capability.

**Resume instruction:** finish and verify the currently active clone integration/regression work first. Then start CLONE-TASK-020 from step 1, update the master task register as work proceeds, and preserve clone-only isolation. No master/production edits, public tests, merge, deployment, external messages, purchases, or paid provider calls without explicit approval.


## New owner requirement — per-volume Matrix compression from creation

**Task:** `CLONE-TASK-021 — Per-Volume Compression and On-Demand Retrieval`
**Status:** Added to the to-do register; implementation not started. This is a standing storage rule for all new knowledge volumes and a migration requirement for existing volumes.

**Owner's direction:** Starting now, every newly created Matrix knowledge volume must be stored in a compressed form as part of its creation/population workflow. Do not wait for a volume to reach a size threshold before first compression, and do not wait for the future testing/creation lab to begin the practice. Existing volumes must be inventoried and converted individually, preserving their contents and references. Compression is per volume, not a single archive of the entire Matrix.

**Implementation requirements:**
1. Research and compare current lossless compression formats/libraries for the actual Matrix data types, considering compression ratio, CPU/RAM use, decompression latency, streaming/range access, portability, security, maintenance, and license/cost. Select an established, well-supported option for the initial implementation; no paid dependency or service without owner approval.
2. Define a versioned per-volume package format with volume identity, schema/format version, subject/category, section boundaries, source/provenance metadata, content hash, compression algorithm and parameters, and creation/update timestamps.
3. Compress each volume during initial creation/population and every validated update. Keep the index and retrieval metadata available without decompressing the full volume.
4. Retrieve and decompress only the requested volume section or smallest practical unit. If the selected format cannot support true random access, use independently compressed section/chunk frames rather than requiring full-volume decompression.
5. Verify integrity before accepting a package and after decompression; reject corrupted, incomplete, unknown-version, or unsupported-algorithm packages safely.
6. Preserve original data during migration until the compressed copy has been verified and retrieval tests pass. Migrate existing volumes one at a time with checkpoints, audit records, and rollback; do not perform a destructive bulk conversion.
7. Measure storage savings, compression/decompression time, retrieval latency, memory use, and correctness on representative synthetic and approved Matrix fixtures. Report measured results, not estimates presented as facts.
8. Keep a configurable size ceiling and sealing policy for volume/chunk management, but compression begins at creation, not only when that ceiling is approached.
9. Record package version, algorithm, checksums, migration status, and errors in the Librarian/Matrix audit trail. Ensure agents continue to see ordinary structured knowledge through the retrieval interface, not opaque compressed bytes.
10. Keep compression/decompression separate from knowledge deduplication. Never discard distinct content based only on similar wording or embeddings.

**Future GreenCo-owned implementation:** Once the isolated testing and creation lab is available and its sandbox/security controls pass, create a separate research-and-benchmark task to design an original GreenCo-owned compression/retrieval format or algorithm. Compare it against the selected established baseline. Adopt it only if it is measurably better, interoperable, maintainable, secure, and independently tested. The initial established compressor remains the safe baseline and rollback option.

**Acceptance criteria:** new volumes are compressed automatically at creation; retrieval transparently returns readable requested sections; integrity and version checks pass; existing-volume migration is verified per volume with rollback; all agents continue using the ordinary Librarian interface; measured benchmarks and dependency/license records are documented. No claim of completion until the Matrix runtime and actual stored volumes are tested.

**Constraints:** clone-only; no master/production edits, public tests, deployment, merge, Matrix bulk mutation, purchases, or paid services without explicit owner approval. Preserve source volumes until each migration is verified.


## New owner requirement — complete Librarian and Library upgrade program

**Task:** `CLONE-TASK-022 — Librarian, Matrix Library, and GreenCo Language Upgrade`
**Status:** Added to the to-do register; not started. Treat this as a standalone, multi-phase project with its own architecture, implementation plan, tests, acceptance gates, and progress register. It is not merely a small feature or a file-population task.

**Owner's objective:** Build the Librarian into the reliable manager, curator, language-service provider, and retrieval interface for the entire GreenCo knowledge library. Give authorized agents the ability to read, understand, write, organize, retrieve, validate, and maintain knowledge in ordinary human language, while preserving provenance, rights, security, and storage integrity. Develop a GreenCo-owned programming/domain language as a separate but coordinated capability so agents can eventually specify, create, inspect, explain, debug, and evolve programs through documented language tools.

### A. Librarian and Matrix architecture
1. Inventory the current Matrix schema, configured knowledge roots, volumes, indexes, source records, retrieval/chunking paths, agent draw points, database permissions, worker processes, and actual runtime connections. Distinguish source code from a live operational service.
2. Design the Librarian as a standalone program with documented interfaces and clear responsibilities: intake, research requests, source evaluation, rights/provenance checks, parsing, normalization, classification, volume creation, indexing, retrieval, updates, versioning, archive/restore, maintenance, and audit.
3. Define a consistent volume and section schema with stable IDs, subjects/categories/subcategories, summaries, source links, author/publisher, publication/retrieval dates, rights/license status, confidence/status, language, format, version, checksums, and cross-references.
4. Support controlled create/read/update/archive/restore operations. Prevent silent destructive edits. Preserve distinct sources and conflicting evidence; mark conflicts and uncertainty rather than flattening them.
5. Build reliable search and retrieval: exact and semantic retrieval where available, source-linked answers, section-level access, relevance and freshness signals, and explicit reporting when material is missing or unverified.
6. Provide agent-specific permissions and knowledge scopes. Verify each authorized agent can retrieve and contribute to its permitted sections through the real shared Librarian interface; do not treat module binding alone as proof of access.
7. Add duplicate detection that compares content and provenance before suggesting deduplication. Never merge or discard merely similar but meaningfully distinct information.
8. Add source-quality and rights gates. Respect copyright, licenses, privacy, confidentiality, and retention requirements; do not ingest restricted corpora or copy proprietary dictionary/reference content without verified rights.
9. Add durable audit trails for intake, source decisions, volume changes, retrieval, agent access, compression/migration, errors, and rollback. Redact secrets and personal data where appropriate.
10. Add backups, integrity verification, recovery drills, version rollback, storage monitoring, quotas, and safe failure behavior.

### B. Per-volume storage and compression (coordinate with CLONE-TASK-021)
1. Make lossless per-volume compression the default from the creation/population of every new volume; do not wait for the volume to fill.
2. Research and benchmark established compression formats/libraries for actual Matrix data, considering compression ratio, CPU/RAM, decompression latency, selective access, portability, security, support, and license/cost.
3. Keep indexes and metadata searchable without unpacking the full volume. Use independently compressed sections/chunks when needed so a request loads only the smallest practical unit.
4. Verify checksums, format versions, package completeness, and safe decompression. Preserve originals until each migrated volume has passed integrity and retrieval tests.
5. Inventory and migrate existing volumes one at a time with checkpoints, logs, and rollback. Do not run a destructive bulk conversion.
6. Benchmark storage savings and retrieval costs on representative approved fixtures. Do not claim savings or performance without measured evidence.
7. After the isolated testing/creation lab and its sandbox/security controls are accepted, separately prototype a GreenCo-owned compression/retrieval method and compare it with the established baseline. Keep the proven baseline available for rollback.

### C. Human-language knowledge volumes and communication
1. Expand the original English reference volume into a structured, maintainable language collection: grammar, syntax, morphology, vocabulary, definitions, idioms, collocations, register, context, spelling, punctuation, writing, reading comprehension, technical terminology, and clear explanation.
2. Add practical vocabulary and informal/slang/regional usage with context, register, dates/regions where known, and cautions against treating informal language as universally appropriate.
3. Add pronunciation and phonetic/phonological references where rights-cleared sources are available.
4. Design multilingual language identification and translation as explicit services. Preserve names, numbers, units, dates, identifiers, code, negation, uncertainty, and qualifications; expose confidence and request clarification when ambiguous.
5. Treat speech-to-text and text-to-speech as separately permissioned, load-tested capabilities with consent, privacy, rate limits, and graceful fallback. Do not activate speech providers or incur usage charges without owner approval.
6. Ensure agent reports, memory notes, research summaries, specifications, test reports, and handoffs can be expressed in readable natural language, with structured data/code available as supporting artifacts rather than opaque user-facing output.
7. Keep the proposed King James Bible and other moral/philosophical reference material as a separately governed future knowledge category. Verify text licensing/public-domain status for the selected edition and keep descriptive source context; do not silently treat any one reference as an executable policy or authority override.

### D. GreenCo-owned programming language and program literacy
1. Research language design and runtime options, then define the purpose and scope of a GreenCo-owned language before implementation. It must serve both human-readable program specifications and precise machine-executable semantics where intended.
2. Specify grammar, tokens, syntax, types, values, expressions, control flow, functions/modules, errors, concurrency model if needed, package/module system, standard library, interfaces/FFI, versioning, and compatibility rules.
3. Define compiler/interpreter/translator architecture, intermediate representation, diagnostics, formatter, parser, static checks, debugger hooks, documentation, examples, and conformance tests.
4. Design security boundaries: capability-based permissions, least privilege, safe defaults, resource limits, deterministic/reproducible builds where practical, sandbox requirements, dependency/provenance tracking, and explicit gates for filesystem/network/device/process access.
5. Make interoperability with established languages and platform APIs a deliberate design requirement. Do not claim that a single language directly replaces platform drivers, compilers, operating-system services, or hardware vendor support.
6. Prototype and test the language independently before making it a dependency for all agents or rewriting existing Concierge modules. Preserve existing working implementations and provide reversible migration plans.
7. Provide language literacy/reference materials so Concierge, Program Creator, Coder, Librarian, Evolver, and testers can read and explain the language and produce structured, reviewable artifacts.

### E. Testing, rollout, and ownership
1. Create a standalone test strategy and component registry for the Librarian, Matrix storage, language volumes, language services, and GreenCo language toolchain.
2. Test parsing, indexing, retrieval, source citations, rights gates, agent permissions, concurrent updates, compression integrity, corruption recovery, migration rollback, version compatibility, load, memory use, and service failure cases.
3. Test each authorized AI separately and then test cross-agent workflows: request knowledge, retrieve sources, write a contribution, review it, version it, and retrieve the approved update.
4. Use synthetic/local fixtures first. Live Matrix acceptance requires an authorized isolated clone database and explicit owner approval for writes. Never substitute mocked tests for live acceptance evidence.
5. Require static analysis, security review, dependency/license inventory, SBOM where applicable, backup/restore tests, performance measurements, and documented rollback.
6. Release in stages: local prototype, isolated clone test, limited internal agent pilot, then owner-approved wider activation. No production/master activation, public tests, paid provider usage, external messages, purchases, or deployment without explicit approval.
7. Maintain a separate Librarian/Library Upgrade register with task IDs, dependencies, owners/agents, evidence, status, blockers, and next actions. Close tasks only after implementation, tests, runtime verification, and rollback evidence meet their acceptance criteria.

**Intended agent roles:** Concierge owns direction and owner-facing explanation; Librarian owns knowledge lifecycle and retrieval; Program Creator designs the Librarian and language architecture; Coder implements; internal testers validate; Evolver researches and independently proposes improvements; all authorized agents consume and contribute through scoped documented interfaces.

**Dependencies:** Coordinate with CLONE-TASK-021 for per-volume compression; current clone integration/regression tasks must be resolved first. The existing English volumes, language-intelligence module, Matrix indexer, knowledge draw points, and program-creation workbench are starting assets only—not proof of a complete Librarian, durable Matrix workflow, speech service, multilingual runtime, or GreenCo compiler/interpreter.

**Acceptance criteria:** standalone documented Librarian program; verified durable Matrix operations; per-volume compression from creation and safe one-at-a-time migration; source-linked searchable knowledge; verified per-agent access controls; human-readable language volumes and handoffs; tested multilingual/speech interfaces if activated; a separately specified and tested GreenCo language prototype; independent Evolver review; measured performance, security, recovery, and rollback evidence.

**Resume order:** finish active clone integration/regression work first. Then create a detailed Librarian/Library subtask register and architecture; inspect current runtime/schema; implement and verify the Librarian foundation before bulk knowledge population or broad agent rollout. Build the GreenCo language prototype as a separately gated workstream within this project. Keep all work on the isolated clone branch.


## Mandatory preflight checkpoint — Concierge identity and safe language migration

**Checkpoint ID:** `CLONE-GATE-LANGUAGE-MIGRATION-001`  
**Requirement:** Before any GreenCo-language migration, runtime replacement, or broad refactor is designed or applied, the responsible agents and reviewers must consult this checkpoint and record its completion in the task register and development log.

The Concierge must remain able to identify and operate its verified system at every migration stage. It must not infer its identity solely from the source code or language currently in use.

Required safeguards:

1. **Language-independent system blueprint:** maintain a versioned, readable architecture and operating blueprint describing the Concierge's purpose, responsibilities, modules/programs, agents, interfaces, dependencies, data stores, permissions, and recovery paths.
2. **Verified program/component registry:** record each component's stable identity, purpose, owner/role, interface contract, active version, implementation language/runtime, dependencies, health/verification state, and known-good rollback version.
3. **Compatibility boundary:** use documented, versioned interfaces/adapters so existing-language and GreenCo-language programs can interoperate during gradual migration. Do not assume the new language replaces operating systems, drivers, platform runtimes, or existing compilers.
4. **Separate language foundation:** specify and test the GreenCo language, toolchain/runtime, diagnostics, documentation, and security model independently before making it a dependency of the working Concierge.
5. **One-component-at-a-time migration:** preserve the working implementation; build the candidate alongside it; run equivalent functional, integration, security, performance, and compatibility tests; compare results; and record evidence before proposing activation.
6. **Independent verification and approval:** the component's author or Evolver cannot solely approve its own migration. Require independent test evidence and the owner's explicit approval before changing protected runtime behavior or activating a replacement.
7. **Reversible activation:** retain the last verified implementation, registry entry, configuration, and recovery procedure. Test rollback before activation; automatically fail closed to the known-good version when required compatibility or health checks fail.
8. **Self-migration restriction:** the Concierge or language toolchain must never rewrite, disable, or bypass its own identity blueprint, registry, test gates, permission boundaries, audit trail, or rollback mechanism as part of a self-upgrade.
9. **Human-readable state and audit:** at each stage record what version is running, what has and has not migrated, what remains compatible, test evidence, approvals, blockers, and the exact recovery action. Reports must be understandable in ordinary language, with structured details/code supplementary.
10. **No big-bang conversion:** no wholesale rewrite or switch-over. The existing Concierge remains the operational reference until the new implementation has passed acceptance and an owner-approved staged transition.

**Completion evidence required:** blueprint and registry schemas; compatibility contract; language/toolchain conformance results; per-component before/after test reports; independent review; rollback drill evidence; migration ledger; and owner approval. A design note or passing unit test alone does not close this gate.

**Mandatory review prompt for every relevant work session:** Before changing Concierge architecture, language, runtime, program interfaces, or migration logic, check `CLONE-GATE-LANGUAGE-MIGRATION-001`, confirm the blueprint/registry and last-known-good recovery state, and update this checkpoint if any safeguard or dependency changes.

**Status:** Requirement documented; implementation and runtime verification remain open. This gate does not authorize migration, production changes, merge, deployment, external actions, or spending.


## Deferred implementation work from the Concierge language-transition discussion

**Scheduling:** Add this work to the deferred queue. Do not interrupt the currently active clone integration/regression work to begin it. Resume after the current integration and regression tasks are resolved, in dependency order. The mandatory preflight `CLONE-GATE-LANGUAGE-MIGRATION-001` applies to every item below.

1. **Define the Concierge's stable identity and operating model.**
   - Write a language-independent, versioned system blueprint describing its mission, responsibilities, authority boundaries, agents, programs, modules, data stores, interfaces, dependencies, and recovery paths.
   - Ensure the Concierge can identify its current architecture from this blueprint and verified runtime inventory, not by guessing from its source code or programming language.
   - Keep the blueprint readable in ordinary language, with structured machine-readable records where useful.

2. **Build the verified program/component registry.**
   - Give each component a stable ID, purpose, responsible role, interface/input/output contract, implementation language/runtime, active version, dependencies, permission scope, health state, test evidence, and last-known-good version.
   - Track migration state explicitly: not started, in analysis, candidate built, testing, verified, owner-approved, active, rolled back, or blocked.
   - Reconcile registry records against actual clone runtime and source inventory; do not treat a planned or merely bound component as a verified live service.

3. **Specify and implement the compatibility boundary.**
   - Define versioned interfaces/adapters that allow existing-language and GreenCo-language programs to work together during gradual transition.
   - Document data formats, error handling, version negotiation, timeouts, security identity, permissions, and failure behavior.
   - Preserve interoperability with supported operating systems, platform runtimes, APIs, compilers, and hardware-driver interfaces. Do not assume GreenCo language replaces them.

4. **Develop the GreenCo language foundation independently.**
   - Define the language's purpose, grammar, types, semantics, modules, standard library, diagnostics, tooling, runtime/compiler/interpreter or translator, documentation, and conformance suite.
   - Define capability-based security, least-privilege defaults, resource limits, sandbox boundaries, dependency/provenance rules, and explicit gates for filesystem, network, device, and process access.
   - Test the toolchain and examples independently before making it a dependency of Concierge operations.

5. **Create a controlled, one-program-at-a-time migration process.**
   - Inventory and select a low-risk component first; document its existing behavior and dependencies.
   - Preserve the original implementation and build the GreenCo-language candidate alongside it.
   - Run equivalent functional, interface, integration, security, performance, compatibility, and failure-mode tests.
   - Compare old and new results with recorded evidence. Do not migrate the whole Concierge in one operation.

6. **Provide independent review and owner-controlled activation.**
   - Require an independent tester/reviewer separate from the component author and Evolver.
   - Require explicit owner approval before changing protected runtime behavior, permissions, or active versions.
   - Keep proposed, tested, approved, and active states distinct; no automatic activation merely because tests pass.

7. **Make recovery and rollback operational.**
   - Preserve known-good source, configuration, interface contracts, registry state, and data migration recovery instructions.
   - Test rollback before activation and verify that dependent components continue to function after rollback.
   - Fail closed to the last verified version when required health, compatibility, or integrity checks fail.
   - The Concierge/language toolchain must not be able to rewrite or bypass its own identity blueprint, registry, test gates, audit trail, permission boundaries, or recovery controls.

8. **Maintain understandable migration records.**
   - For every component, record current and candidate versions, what changed, what has and has not migrated, dependencies, test evidence, approvals, known gaps, active status, and exact recovery steps.
   - Ensure agent and owner reports explain status in ordinary human language; code and structured records supplement rather than replace readable explanations.

9. **Run a staged migration acceptance exercise.**
   - Demonstrate a compatible existing-language/GreenCo-language interaction.
   - Migrate one suitable low-risk component in the isolated clone, verify it, and perform a rollback drill.
   - Only after evidence is accepted may the next component be considered.
   - Keep the current Concierge implementation as the operational reference until the owner approves a staged transition.

**Explicit non-task clarification:** The phrase “wild tangent” in the conversation was the owner's description of interrupting or briefly taking the discussion off track. It was not a request for a “Wild Talent” project or a new talent platform. Do not create or schedule such a project based on that misinterpretation.

**Current status:** Deferred requirements captured; implementation is not started by this entry. Resume only after current clone integration/regression work is resolved. Clone-only isolation, no merge/deployment/public testing, and no spending or paid provider calls without explicit approval remain in force.


## Expanded Evolution-system verification — 2026-12-09

**Status:** Synthetic/offline implementation and regression verification passed. Live clone runtime integration remains open.

### Implemented and verified in this increment
1. **Research-to-Evolver review (component_evolution_review.py):**
   - Requires independent, current evidence for every control area explicitly measured in the component profile before declaring a research baseline ready.
   - Measures freshness from the source verification/retrieval date, not publication age alone; retains publication age as context. Withdrawn, superseded, draft, and stale-retrieval evidence cannot establish a current baseline.
   - Requires each candidate to cite known evidence, including at least one source for its own control domain.
   - Normalizes and validates evidence/candidate IDs, rejects duplicates, malformed/unhashable references, empty test steps, and incomplete Librarian/Evolver receipts.
   - Retains the rule that no proposal writes, executes, installs, applies, or deploys code; owner review and rollback remain required.
2. **Program Evolution AI lifecycle (program_evolution_ai.py):**
   - Added idempotent start protection so repeated start requests do not launch duplicate maintenance loops.
   - Added bounded stop control for the maintenance and presence heartbeat loops.
   - Invalid interval configuration falls back safely; configured intervals are bounded to 60–3,600 seconds.
   - A cycle is reported as completed only when its final summary is durably persisted; otherwise it reports completed_unpersisted.
   - Added tests confirming upgrade findings are staged for owner review with execution/deployment flags false; Master escalations require approval; Librarian follow-ups are capped and use internal intake; runtime diagnosis requests a repair proposal rather than an autonomous patch.
3. **Evolution governance (evolution_governance.py):**
   - Rejects malformed risk values, naive timestamps, credential-bearing evidence, unvalidated proposal objects, and non-boolean canary controls.
   - Preserves distinct-actor approval, passing-test requirement, explicit approval for sensitive changes, monitoring readiness, verified rollback, and owner pre-authorization.

### Test evidence
- tests.test_component_evolution_review: 28 tests passed.
- tests.test_program_evolution_ai: 17 tests passed.
- tests.test_evolution_governance: 15 tests passed.
- Two independent full regression jobs on commit c0e2f6a772f82feb06065e073a3b30253a0fc117: each ran **1,308 tests; OK; 37 skipped**.
- Latest checked PR head after the above changes: c0e2f6a772f82feb06065e073a3b30253a0fc117. CodeQL, Python analysis, PostgreSQL acceptance, KJV knowledge acceptance, Conversation AI tests, and both full regression jobs completed successfully.
- A test-only assertion mistake in the first run was corrected: ineligible negative-score candidates are intentionally not assigned to proposed_change; the retained ranked-candidate record is the correct place to verify rejection. The final tested head passed.

### What this does not prove yet
- No live Evolver model/agent run was invoked; the research and Evolver adapters in the component review are still injected contracts and are not yet wired to independently verified live clone workers.
- No real external research source was fetched by the clone's Librarian adapter in this increment.
- No live Matrix/Librarian writes, live clone run_cycle(), worker heartbeat, durable observation/proposal persistence, scheduled maintenance loop, or end-to-end approval/rollback was exercised.
- No code was applied, no permissions changed, no purchase or paid provider call occurred, and no deployment or production/master change occurred.

### Next isolated Evolution test sequence
1. Inspect and verify actual clone runtime identity and database grants before any live cycle.
2. Wire a permissioned Librarian research adapter and verify real request receipt, source retrieval, provenance, status, and rights metadata.
3. Wire the Evolver adapter to the registered clone AI and require a durable completed run ID and candidate evidence.
4. Exercise a low-risk component as a proposal-only pilot; compare researched baseline and Evolver improvements without applying changes.
5. Verify cycle persistence, start/stop, presence heartbeat, audit trail, owner approval, and rollback in the isolated clone environment.
6. Keep all live writes and activation behind the established owner approval and connection gates.
