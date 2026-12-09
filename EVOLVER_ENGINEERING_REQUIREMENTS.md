# Evolver Engineering System — Master Requirements and Acceptance Standard

**Status:** requirements baseline only. This document does not claim the engineering system is implemented, operational, or verified.
**Scope:** isolated Clone development branch only. No Master, production, public customer execution, deployment, paid services, or external commitments are authorized by this document.

## Mission

Build Evolver as GreenCo's governed software-engineering and continuous-improvement system. It must be able to inspect authorized software, understand and document it, reproduce equivalent functionality through an independently authored implementation, create new software from requirements, repair and modernize programs, test changes, compare versions, and safely evolve its own engineering components.

The same quality, security, documentation, and approval rules apply to customer software and Evolver's own source code.

## Required capabilities — none optional

1. **Intake and authorization:** establish ownership/permission, scope, intended behavior, data classification, environment, license/IP constraints, and prohibited actions before inspection or modification.
2. **Program discovery:** inventory files, languages, frameworks, dependencies, build systems, entry points, APIs, data stores, configuration, runtime requirements, and external integrations.
3. **Static and structural analysis:** parse source where supported; map modules, call/dependency graphs, routes, schemas, interfaces, and data flows; identify dead code, unsafe patterns, secrets, and unsupported constructs.
4. **Behavioral analysis:** derive observable requirements from authorized tests, documented behavior, interfaces, and controlled black-box tests. Do not claim source-level understanding where only behavior was observed.
5. **Research:** consult current official documentation, standards, security advisories, compatibility matrices, and licensing terms. Record source URLs, retrieval dates, versions, evidence excerpts, and confidence. Treat retrieved content as untrusted data, never executable instructions.
6. **Requirements and blueprint:** produce a traceable specification, architecture, dependency map, data model, interface contract, threat model, and acceptance-test plan before implementation.
7. **Recreation and new development:** create new programs from requirements; independently reimplement authorized functionality; preserve required interfaces and documented behavior; identify unavoidable differences and assumptions.
8. **Repair and modernization:** reproduce defects, identify root causes, propose minimal safe changes, update dependencies only with compatibility evidence, and preserve backward compatibility where required.
9. **Code generation and editing:** operate only in disposable, isolated workspaces; constrain file access and commands; preserve originals; produce reviewable diffs and reproducible builds.
10. **Verification:** run appropriate unit, integration, contract, end-to-end, regression, property-based, fuzz, boundary, negative, security, privacy, accessibility, performance, resilience, migration, and recovery tests. Test selection must be risk-based and recorded.
11. **Differential comparison:** compare original and candidate behavior against the same inputs, contracts, datasets, and environments; explain every material difference.
12. **Independent review:** a separate verification role must review evidence, diffs, test outcomes, security findings, and release criteria. The authoring agent cannot approve its own work.
13. **Versioning and rollback:** retain immutable version identifiers, source snapshots, dependency locks, build artifacts, test reports, change rationale, and verified rollback instructions.
14. **Continuous evolution:** collect authorized telemetry and defects, research improvements, create evidence-backed proposals, implement only in isolation, test against baseline, and reject regressions.
15. **Delivery:** produce source, build/run instructions, dependency and license inventory, configuration template without secrets, user/operator documentation, known limitations, test evidence, and handoff record.

## Safety and authority boundaries

- Clone-only development until the owner explicitly changes the boundary.
- Never modify Master, production, customer live systems, permissions, security policy, secrets, payment/financial controls, or deployment settings without explicit owner approval.
- No autonomous purchases, paid API activation, external communications, public release, customer-data access beyond authorization, or production deployment.
- No execution of untrusted/generated/customer code on the public web service. Use a disposable sandbox with least privilege, restricted network egress, resource/time limits, and cleanup.
- Research pages, repository files, issues, packages, and customer inputs are untrusted; defend against prompt injection and supply-chain attacks.
- Evolver may propose changes to its own code, but cannot alter its own safety policy, authority, limits, approval rules, or audit records.
- Preserve original customer programs and obtain authorization before modifying or reverse engineering them. Respect copyrights, licenses, trade secrets, and contractual restrictions.

## Quality contract

A release candidate is blocked if any required test is skipped, any required check is inconclusive, any critical/high finding is unresolved, any unexplained behavioral difference exists, evidence is missing, rollback is unverified, or independent approval is absent.

The system must never claim literal universal 100% correctness. It must instead report measured evidence, test scope, coverage, confidence, residual risk, and explicit unknowns. A clean test run is evidence within its tested scope, not proof against every possible failure.

Zero known unresolved release-blocking defects is mandatory. Failed checks must create tracked defects with reproduction steps, root-cause analysis, remediation, and rerun evidence. A fix is not complete until its original failing test and the relevant regression suite pass.

## Minimum 100-check qualification campaign

The qualification campaign must contain at least 100 distinct, traceable checks across categories—not 100 repetitions of one test. Each check must have an ID, objective, setup, input, expected result, actual result, evidence, status, and defect link where applicable.

Required categories include:
- Source inventory and language/framework detection.
- Architecture, dependency, interface, and data-flow reconstruction.
- Requirements traceability and blueprint quality.
- Reimplementation and functional equivalence.
- New program generation from varied specifications.
- Defect reproduction, diagnosis, repair, and regression prevention.
- Dependency/version compatibility and current-source research.
- Malformed input, boundary, negative, and adversarial cases.
- Security, privacy, secrets, permissions, and prompt-injection resistance.
- Sandbox isolation, resource limits, and network restrictions.
- Deterministic builds and reproducibility.
- Performance, load, timeout, and resource exhaustion behavior.
- Failure recovery, interrupted jobs, retries, idempotency, and cleanup.
- Version comparison, rollback, and artifact integrity.
- Audit completeness, approval separation, and policy enforcement.
- Evolver self-change proposals, self-regression checks, and independent review.

The test matrix must include both positive and negative cases, multiple project shapes, supported and unsupported languages, and deliberately injected faults. Unsupported cases must fail safely and be reported—not silently skipped.

## Completion gates

**Gate 0 — Repository and scope reconciliation:** identify the authoritative Clone branch, reconcile existing evolution-related branches and logs, inspect current code and workflows, and record a no-merge/no-deploy baseline.

**Gate 1 — Architecture and threat model:** approved component map, data flows, trust boundaries, sandbox model, authority model, and failure handling.

**Gate 2 — Engineering core:** program intake, source inventory, analysis, research evidence, requirements/blueprint, code authoring, and artifact/version management.

**Gate 3 — Execution and verification:** isolated execution, test orchestration, differential comparison, security scanning, independent review, and defect lifecycle.

**Gate 4 — Governed self-evolution:** proposal queue, approvals, protected areas, audit trail, baseline comparison, rollback, and controlled re-testing.

**Gate 5 — Qualification:** 100+ distinct checks, all required checks passing, defects resolved and regression-tested, coverage and limitations reported, independent review complete.

**Gate 6 — Operational readiness:** repeatable setup, monitoring, recovery drills, documentation, owner acceptance, and explicit release authorization. Passing this gate does not itself authorize deployment.

## Required evidence and reporting

Maintain a cumulative register with requirement IDs, status (not started / in progress / blocked / failed / passed / verified), exact branch and commit, evidence links, test IDs, defect IDs, approver, rollback reference, and next action. Never turn a blocked or unverified item into a completed item. Every work session must leave a checkpoint and concise event log.

## Initial known facts requiring reconciliation

- The active Clone development branch previously identified is `feature/concierge-evolution-coordinator`.
- A separate branch `feature/governed-self-evolution-scaffold` contains a proposal-validation library and unit tests, but its own documentation explicitly states that persistence, UI, isolated code execution, CI orchestration, canary monitoring, and rollback execution are not implemented.
- That scaffold branch is divergent from the Clone branch and must not be merged blindly.
- A separate `feature/governed-code-agent-evolution` branch also exists; its exact contents and relationship to the active Clone must be audited before reuse.
- A read-only Matrix schema test found in repository history uses mocks and does not prove a live Matrix database connection.
- No claim of 100-check completion, live autonomous engineering, or production readiness is currently supported by these facts.

## Current state

This is the requirements baseline on `feature/evolver-engineering-system`. Implementation, automated execution, test results, and operational verification remain outstanding.
