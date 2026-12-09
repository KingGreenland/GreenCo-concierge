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

GitHub Actions were triggered by draft PR #167 against the active clone branch. At the time of this entry, checks were queued; queued is not a pass. The exact head must reach terminal results and every failure must be investigated before this increment can be accepted.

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
