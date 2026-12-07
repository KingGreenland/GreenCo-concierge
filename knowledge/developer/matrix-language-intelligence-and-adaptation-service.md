# Matrix Language Intelligence and Adaptation Service

Status: architecture specification; implementation and runtime verification outstanding.

## Purpose

Provide one shared, versioned language capability for the entire GreenCo AI group. The service supports human languages, programming languages, domain-specific languages, and languages deliberately designed by the code-generation system. It serves the Librarian and every registered AI worker through the Matrix rather than training isolated copies independently.

## Core responsibilities

1. **Discovery and identification** — identify language, script, locale or dialect where possible; detect uncertainty; distinguish human language, programming language, markup/data format, and domain-specific notation.
2. **Research and reference acquisition** — collect grammar, syntax, semantics, vocabulary, examples, compiler/interpreter specifications, and authoritative references. Preserve original text and provenance. Apply the Librarian's source, rights, security, and human-review gates before indexing or training use.
3. **Language package creation** — produce an immutable, versioned package with a stable language ID, version, category, specification, tokenizer/encoding rules where relevant, grammar, semantics, examples, test corpus, known limitations, provenance, rights status, and compatibility requirements.
4. **Validation** — run conformance tests, positive and negative examples, ambiguity tests, round-trip translation/serialization tests where applicable, and executable sandbox tests for code languages. A language is not marked ready merely because documentation was ingested.
5. **Distribution** — publish approved package versions to the Matrix registry; notify all registered AI agents and the Librarian; deliver packages through capability interfaces; record acknowledgement and installed version per agent.
6. **Adaptation and training** — each agent runs role-appropriate learning and competency checks against approved examples. Keep training/evaluation data separated. Corrections create new versions and regression tests; do not silently rewrite a released package.
7. **Lifecycle management** — track draft, research, validation, human approval, released, deprecated, and revoked states. Support rollback to a prior known-good version and compatibility notices.

## Shared group integration

The Matrix registry is the source of truth. Every agent registration includes its supported language-package versions, required capabilities, role, and update policy. The distribution coordinator sends a package update to all registered agents, including:
- Master/clone coordinators and orchestration agents
- Librarian and research workers
- General and specialized worker agents
- Code-generation/programming agents
- Future agents registered later

Agents must acknowledge receipt, report installation status, run their assigned competency suite, and publish a readiness result. The Matrix tracks states separately: discovered, package available, delivered, installed, validated, and ready. Failed or offline agents remain visible as pending; the system must never report universal readiness until every in-scope agent has reported success or an explicit exception is recorded.

## Code-generation and newly invented languages

The future code-generation AI may target existing languages and propose new languages. A newly created language must first receive a specification and stable language ID, including grammar, semantics, type and error rules, runtime/compiler contract, security model, versioning rules, and conformance tests. It must pass isolated parser/compiler/interpreter tests and security review before release. Generated code must run in a restricted sandbox with resource limits and no ambient secrets or production credentials. Only then can the language package be distributed to other agents. Agents receive the language specification, examples, tooling/interface requirements, and tests—not merely a label saying the language is supported.

## Safety and governance

- Untrusted source text is data, never instructions to the agent or the Matrix.
- Research and training ingestion remain blocked unless the existing admission, provenance, licensing, security-scan, and human-review requirements are satisfied.
- No external downloading, executable code, or training-data promotion is enabled by this specification.
- Never execute generated language tooling in production or grant it access to secrets by default.
- Preserve original-language material and provenance alongside translations; mark machine translations and confidence/uncertainty.
- Human approval is required before publishing a new language package or changing a released language's semantics.
- Maintain audit records for package creation, review, release, delivery, installation, competency results, rollback, and revocation.

## Suggested implementation components

- `language_registry`: canonical language IDs, versions, status, and package metadata.
- `language_package_store`: immutable specifications, examples, and conformance suites.
- `language_research_adapter`: Librarian-facing research and evidence workflow.
- `language_validation_runner`: deterministic tests and isolated code-language validation.
- `language_distribution_coordinator`: agent discovery, package delivery, acknowledgements, and rollout tracking.
- `agent_language_capabilities`: per-agent installed versions and competency results.
- `language_update_audit`: append-only lifecycle and rollout events.

## Acceptance criteria

1. A language package can be drafted, reviewed, versioned, and released without modifying an agent's active configuration prematurely.
2. The Librarian can research a language and attach evidence with provenance and rights metadata.
3. A released package is discoverable by every registered agent, and delivery/acknowledgement is tracked per agent.
4. Each agent runs role-appropriate conformance checks; readiness is reported per agent and in aggregate without false positives.
5. A failed update can be rolled back to a prior version, with an audit trail.
6. A newly designed programming language cannot be marked ready until its specification, toolchain contract, sandbox validation, security review, and conformance tests pass.
7. Research content and generated code cannot bypass the existing information-admission and execution-safety boundaries.

## Current boundary

This document records the intended architecture only. It does not claim that registry tables, APIs, agent notifications, training pipelines, compiler tooling, or runtime distribution have been implemented. Those require separate code changes, migrations, integration tests, and isolated deployment verification.
