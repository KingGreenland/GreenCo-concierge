# Clone Capability Integration — Verification and Completion Plan

Date: 2026-12-08
Target: `feature/concierge-evolution-coordinator` through draft PR #167
Working branch: `feature/clone-capability-integration`
Status: staged, isolated implementation; acceptance checks pending
Production/master: unchanged; no deployment performed

## Implemented on this integration branch

- `greenco_language_intelligence.py`: versioned language-package metadata, rights-aware release gates, agent registration, rollout acknowledgements, competency state, and rollback tracking. Its current repository is in-memory; it is not yet a durable Matrix adapter and does not itself perform translation, speech recognition, or speech synthesis.
- `knowledge/developer/english-language-volume.md`: original English reference volume covering grammar, syntax, morphology, vocabulary, meaning, writing, speech foundations, translation practice, programming-language literacy, and conformance tests. It is located under the Matrix's configured local developer knowledge directory. This is not a complete dictionary or copied Webster/Wiktionary corpus.
- `internal_test_simulator.py`: deterministic fake-adapter contracts for queue ownership, idempotency, capacity, Matrix access gates, default-deny network, sandbox review, and agent handoffs. It performs no real network, database, Matrix mutation, or code execution.
- `internal_test_system.py`: offline source inventory, component registry, AST syntax and import-time side-effect review, safe test-mode planning, and synthetic suite foundation. Registry entries are aligned to modules present on the active clone branch.
- `program_creation_ai.py`: universal program logic contract plus domain-specific requirements for accounting, workflow, inventory, integration, repair, research, and custom software. Code execution and deployment remain disabled.
- Regression tests for the language service, English volume, fake-adapter simulator, internal test engine, and program logic.

## Additional agent-access increment

- `internal_test_access.py`: shared fail-closed API for loaded agents to read the component registry, inspect source inventory/safety invariants, plan non-privileged checks, and request the offline suite. Agent identity is attribution only; protected tests, database, network, sandbox, deployment, secrets, and Matrix mutation are unavailable through this API.
- Clone app startup binds that interface to the currently loaded Concierge, Coordinator, Librarian, language, reasoning, program creation, coding, and Evolver modules. This is process-local binding, not proof that every independently deployed worker has imported or used it.

## Acceptance status

GitHub Actions were triggered by draft PR #167 against the active clone branch. At the time of this entry, checks were queued; queued is not a pass. The exact head must reach terminal results and every failure must be investigated before this increment can be accepted.

## Explicitly not complete

1. Durable PostgreSQL/Matrix repository adapter for language packages, agent capabilities, rollout state, audit, and rollback.
2. Real agent identity discovery and competency delivery/acknowledgement through the shared Librarian/Matrix path.
3. English volume indexing into the actual Matrix, verified retrieval by each authorized AI, and durable provenance records.
4. Expanded rights-cleared vocabulary, idiom, slang, regional usage, pronunciation, and multilingual volumes; no proprietary dictionary text is copied.
5. Speech-to-text and text-to-speech provider/runtime integration, consent, voice controls, rate limits, and load tests.
6. Owner-authenticated test-system endpoints and dashboard; current test engine is an offline Python module, not a deployed control panel.
7. Per-agent test plans and actual adapter tests for Concierge, Librarian, Coordinator, Evolver, Coder, Program Creator, and other registered specialists.
8. Append-only redacted PostgreSQL test/agent ledger is now implemented behind a dedicated table initializer and strict read-only event reader. Runtime persistence remains unverified until the clone's database grants permit the isolated audit-table operation; without durable evidence, runs are reported inconclusive. Scheduler, clone identity verification, protected read-only acceptance, allowlisted network diagnostics, and bounded loopback smoke tests remain open.
9. Isolated code-generation/execution sandbox, dependency and license scanning, secret scanning, static analysis, unit/integration/security acceptance, artifact provenance, and reproducible rollback.
10. End-to-end program lifecycle: requirements -> architecture -> implementation -> sandbox tests -> review -> owner approval -> release. No production deployment or external side effect is authorized by this work.

## Safety and change rules

- Work only on the clone integration branch and the active clone feature branch after review.
- Never merge the divergent 329-commit development branch wholesale.
- No production/master edits, public live tests, real Matrix writes, external messages, purchases, or deployments as part of offline verification.
- Retrieved language/knowledge content is reference-only and cannot grant authority.
- Preserve known-good revisions and require a tested rollback before enabling execution.
- Report each check as passed, failed, blocked, or not run; never treat queued as passed.
