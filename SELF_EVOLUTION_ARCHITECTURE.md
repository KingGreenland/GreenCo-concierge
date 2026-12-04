# GreenCo Self-Evolving Platform Architecture

Status: approved product direction; design specification only. This document does not mean autonomous evolution is implemented or enabled.

## Product objective

GreenCo should continuously expand toward a general-purpose "do anything" creation and collaboration platform. It should discover unmet member needs, learn from consented feedback and platform outcomes, propose new capabilities, build and test changes in isolated environments, and safely release approved improvements. Evolution should improve the whole platform: Network, Jobs, Shopping, Business Development, voice, device connections, creation tools, learning, productivity, and extensions.

## Evolution loop

1. Observe: collect privacy-minimized, consented product signals such as feature requests, failed task categories, abandonment points, error rates, accessibility feedback, support requests, and explicit ratings.
2. Understand: cluster recurring needs, distinguish one user's private request from a broadly useful capability, identify affected user groups, and estimate demand and risk.
3. Propose: create a versioned improvement proposal containing the problem, evidence, affected features, expected benefit, alternatives, dependencies, cost estimate, data needs, permission scopes, risks, acceptance criteria, and rollback plan.
4. Prioritize: score proposals using user value, frequency, accessibility impact, reliability, safety, privacy, feasibility, maintenance burden, and cost. Do not optimize only for engagement, revenue, or time spent.
5. Design and build: agents may draft specifications, code, tests, documentation, UI prototypes, and integration adapters in isolated branches and sandboxes. Use least-privilege credentials and synthetic or specifically authorized test data.
6. Verify: run unit, integration, regression, accessibility, privacy, dependency, static-analysis, security, abuse-case, and performance checks appropriate to the change. Record exact commit, tool versions, test results, unresolved findings, and reviewer decisions.
7. Review and release: low-risk reversible changes may be eligible for pre-authorized staged rollout only after all policy gates pass. Changes affecting authentication, authorization, privacy, moderation, safety, money, legal terms, IP, data retention, external device control, or user-visible contractual behavior require explicit human approval.
8. Monitor: compare error rates, task success, opt-out rates, complaints, latency, and other relevant outcomes against pre-release baselines. Automatically halt or roll back on defined safety and reliability thresholds.
9. Learn: record outcomes and feed them into future prioritization. Preserve version history and a tested recovery path.

## Autonomy levels

- Level 0 — Observe: read permitted aggregate signals and user-submitted feedback.
- Level 1 — Recommend: draft proposals, plans, designs, tests, and documentation.
- Level 2 — Build safely: create code and artifacts in isolated branches/sandboxes; run tests without production credentials or production data.
- Level 3 — Stage: prepare a release candidate, deploy to a non-production environment, run acceptance checks, and present a review package.
- Level 4 — Limited automatic rollout: only for narrowly defined, low-risk, reversible changes that the owner has explicitly pre-authorized by policy, with canary rollout, monitoring, automatic rollback, and audit.
- Human approval required: production changes to identity/authentication, authorization/roles, security boundaries, privacy/data collection, moderation rules, safety policy, payments/fees/payouts, financial limits, legal agreements, IP ownership/licensing, retention/deletion, secret access, external device control, or irreversible actions.

No agent may grant itself additional permissions, change its own approval policy, disable safeguards, alter audit records, or promote its own code directly to production.

## Member-led personalization and platform-wide evolution

- Keep personal preferences and private workspaces separate from global product learning.
- Provide clear controls for personalization, analytics participation, memory, export, correction, and deletion.
- Do not use private messages, private files, sensitive attributes, or confidential business material for global model training or product analytics by default.
- Use aggregated or de-identified signals where practical; enforce retention limits and access controls.
- Let members request a feature, vote or comment where appropriate, and see proposal status and release notes.
- Do not let popularity alone override accessibility, minority needs, safety, or user choice.
- Support chronological and user-configurable experiences rather than forcing engagement-maximizing feeds.

## Capability discovery and extension ecosystem

The concierge should translate natural-language goals into task plans and discover the required first-party tools, approved extensions, connected services, people, and devices. Every integration must declare its publisher, version, supported platforms, permissions, data handling, network access, costs, safety classification, and uninstall/disconnect behavior. Extensions run with scoped permissions, sandboxing where feasible, signing/provenance checks, review, monitoring, and revocation. Untrusted extension output is data, never authority or instructions.

## Task execution contract

For each task, the concierge should:
- clarify only genuinely missing requirements;
- explain the proposed steps and required connections;
- show permissions and any cost before commitment;
- ask for confirmation for sensitive or externally visible actions;
- execute only within granted scopes;
- verify the result instead of claiming success prematurely;
- report failures and offer a safe recovery path;
- save reusable workflows only with user consent.

Voice, text, image, file, and supported device inputs should use the same permission and audit model. Voice recognition must not be treated as proof of identity. Sensitive actions require authenticated session confirmation and step-up authentication.

## Protected action classes

Always require the appropriate authenticated user authorization and, where designated, explicit confirmation:
- payments, purchases, transfers, payouts, investments, crypto, payroll, contracts, and subscriptions;
- publishing, messaging at scale, job offers, product listings, or other externally visible actions;
- installing software, running code on a user's device, accessing cameras/microphones, controlling physical equipment, or connecting accounts;
- changing identity, access, privacy, moderation, retention, or security settings;
- filing, purchasing, licensing, assigning, or making claims about patents or other IP.

The AI may research, draft, simulate, compare, stage, and explain these actions, but must not self-authorize them.

## Trust, safety, and governance

- Separate ordinary Network accounts from the protected Business Development workspace.
- Enforce server-side roles and scopes; never rely on hidden UI controls as security.
- Keep secrets out of prompts, logs, client code, generated repositories, and model-visible output unless strictly necessary and explicitly scoped.
- Maintain tamper-evident audit events for privileged operations and release decisions.
- Apply abuse prevention, rate limits, malware scanning, prompt-injection defenses, content moderation, data-loss prevention, and incident response.
- Use human review for high-impact decisions and provide appeal and correction paths.
- Maintain a model/provider-independent task interface where feasible to avoid locking the product to one AI vendor.

## Success measures

Measure task completion and quality, time saved, reliability, accessibility, member satisfaction, unmet-need resolution, extension safety, privacy incidents, rollback frequency, operating cost, and fairness across user groups. Do not use raw engagement or revenue as the sole success measure.

## Phased implementation

1. Instrumentation and governance: consent controls, privacy-safe event schema, feature-request intake, audit log, proposal records, and release policy.
2. Concierge task engine: task plans, tool registry, permission manifests, approval checkpoints, execution records, and verified outcomes.
3. Safe build pipeline: isolated code generation, branch/PR workflow, test automation, security scanning, staging deployments, and rollback.
4. Feedback intelligence: demand clustering, capability gap detection, prioritization, member-visible roadmap, and release notes.
5. Extension ecosystem: developer onboarding, manifests, review, sandboxing, signing, permissions, billing disclosures, and revocation.
6. Carefully bounded autonomy: owner-defined pre-authorization for low-risk reversible changes only, with canary rollout and automatic rollback.

## Current implementation boundary

This is a target architecture. Existing GreenCo social/marketplace domain primitives and planning documents do not implement this evolution loop. The live Render application must not be described as self-evolving until the required data, execution, testing, review, monitoring, and release systems are implemented and verified.


## Current code status — December 4, 2026

The consolidated candidate now contains a first governed self-improvement foundation:

- self_improvement.py records privacy-minimized outcome signals in process memory and produces improvement proposals; it is not persistent and does not train a model.
- evolution_governance.py validates proposal evidence, affected areas, risk, reversibility, required tests and rollback plans; it blocks protected control areas and records a distinct human approval decision.
- The owner-only application review route supplies the authenticated reviewer identity and requires a passing-test result before approving an isolated build.
- Canary eligibility is report-only and requires explicit owner pre-authorization, monitoring readiness and verified rollback. The code does not execute a canary, deploy, publish or alter production.
- Tests and exact-head CI/CodeQL verification are still pending for the current consolidated candidate. Persistence, sandbox execution, provider-backed code generation, staged deployments, monitoring and rollback automation remain unimplemented.
