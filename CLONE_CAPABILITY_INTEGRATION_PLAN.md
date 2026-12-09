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
