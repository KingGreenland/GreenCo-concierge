# Governed Code-Writing Agent Evolution

## Purpose
The GreenCo Code-Writing Agent should improve as the site gains capabilities and receives verified task outcomes. The loop is: capture a minimized learning signal, measure capability gaps, propose a scoped improvement, review it, prepare a build in isolation, test it, and stage a versioned change for review.

## Implemented in this stage
- `self_improvement.py` validates bounded task outcome signals and improvement proposals.
- `database.py` persists minimized learning signals and reviewable proposals in PostgreSQL when `DATABASE_URL` is configured.
- The status report distinguishes durable PostgreSQL storage, process-memory-only operation, and configured-but-unavailable storage.
- Capability gap scores are calculated by domain from completed, partial, blocked and failed outcomes.
- Proposals that declare protected security, identity, payment, privacy, legal-release or production-deployment controls are blocked from isolated-build approval.
- Owner approval can authorize only an isolated-build stage. It never authorizes production deployment.
- Learning writes require same-origin administrator authentication and rate limiting.
- Raw prompts, source code, personal information and secrets are not accepted as learning data.

## Connected components and current limits
- `model_gateway.py` provides a bounded HTTPS adapter for source generation and Concierge replies. External calls require explicit per-request processing consent, cost consent, public-data classification, server-side credentials and the owner-controlled `MODEL_USAGE_ENABLED` switch.
- `sandbox_runner.py` provides disposable Render Sandbox execution with deny-all network egress, bounded source/output/runtime, cancellation and cleanup. It remains disabled unless the owner configures the Render API credential and explicitly enables it.
- `fix_coding_ai.py` provides deterministic source review and repair findings.
- `program_creation_ai.py` prepares staged program specifications and repair plans.
- `concierge_ai_bridge.py` connects Concierge to Program Creation AI and Fix Coding AI for local planning and review handoffs.

This is not model-weight training or autonomous production maintenance. It does not store tenant-specific memory, grant itself permissions, merge pull requests, spend money, collect payments, or deploy to production. Provider-backed generation and sandbox execution remain unavailable until their owner-managed credentials and settings are configured.

## Required next stages
1. Add tenant-scoped memory only with explicit consent, retention and deletion controls.
2. Configure an approved model provider through Render secrets; keep keys out of source, logs and user-facing output.
3. Configure Render Sandbox credentials and verify deny-all egress, resource/time limits, cancellation and cleanup before enabling execution.
4. Add integration tests, secret/dependency scanning, reproducible artifacts and signed provenance for each supported program type.
5. Stage changes on disposable clone branches, run tests, and keep production merge/deploy gates separate.
6. Feed verified outcomes and explicit user feedback into learning signals; never train a shared model on private tenant data by default.

## Non-negotiable boundaries
The agent may discover alternatives, write adapters, repair code, and improve GreenCo-owned workflows. It must not bypass platform-holder SDK/certification requirements, licensing, access controls, privacy/consent, security controls, financial permissions, legal review, or release approval. It cannot grant itself permissions, alter its own guardrails, spend money, collect payments, publish products, or deploy itself.


## Fix Coding AI evolution checkpoint — 2026-12-06

- Expanded the bounded source-review limit from 100,000 to 500,000 characters per file and added a 4,000,000-character aggregate cap for project reviews.
- Added multi-file project review with normalized relative paths, duplicate-path rejection, traversal protection, per-file language selection, and file-path provenance on findings.
- Added real standard-library parsing for JSON and TOML documents.
- The Program Creation AI handoff now includes a complete project manifest, required validation outputs, and explicit human-review / no-execution / no-deployment controls.
- Added regression cases for multi-file provenance, traversal, duplicate paths, size limits, JSON parsing, TOML parsing, and handoff controls.
- Latest feature-branch commit: `67e5d9a7640d4bc726d51ae79a5df9e27747ae54`.
- **Verification status: pending.** The GitHub connector returned no workflow runs or commit status checks for this commit, and this environment could not clone the repository to execute the test suite locally. These changes are not yet validated by CI.
- **Automation status: not enabled.** JavaScript/TypeScript and HTML/CSS remain heuristic delimiter checks rather than full compiler/parser validation. Dependency/license scanning, runtime execution, integration tests, and independently verified repair application are not implemented by this module. Do not mark the agent evolved or automatic until these gaps are addressed and the full evidence gate passes.


## Fix Coding AI hardening and CI checkpoint — 2026-12-06

- Added Python AST security findings for dynamic `exec`, `os.system`, unsafe `pickle.load(s)`, unsafe `yaml.load` without an explicit loader, and `subprocess` shell execution with `shell=True`.
- Hardened language validation against non-string/unhashable input.
- Marked JavaScript, TypeScript, HTML and CSS checks as `heuristic_only`; clean heuristic-only reviews now return `partial_static_review`, not a full pass. Multi-file reports expose parser-coverage counts.
- Added regression tests for these findings, type validation and validation-coverage reporting.
- Exact source commit tested: `aed0c7a161eec74cfcb1574001fdda9272910a3b`.
- GitHub Actions security/regression workflow run `47606170098`: **1,002 tests passed, 25 skipped**; Python compile step passed.
- Conversation AI workflow run `47606170063`: passed.
- Disposable PostgreSQL/member acceptance run `47606170072`: still running at checkpoint time; its result must be checked before this overall branch checkpoint is called fully accepted.
- The regression log included expected database-backed self-report attempts failing in the database-less unit-test process for Coordination AI and Reasoning Core. The decorator preserved the actual task execution; PostgreSQL acceptance remains the test for persisted registry reporting.
- Automation remains **not ready**: no full JS/TS/HTML/CSS parser/compiler, dependency/license/SBOM scanner, secret/provenance scanner, isolated repair-write loop, or verified sandbox execution is connected. Provider and sandbox activation still require owner-managed credentials and explicit cost/usage approval.
- No production deployment, merge, provider usage, spending, or permission changes were performed.


## Program Creation AI source-generation and specialist inventory checkpoint — 2026-12-06

- Added `generate_program_source()` to Program Creation AI. It converts an approved brief into a one-file source artifact using the existing HTTPS model gateway, then sends the source to Fix Coding AI for review.
- Added a Concierge `program_generate` handoff and Coordination AI allowlist entry. The Program Creation specialist route now identifies the registered Program Creation AI and Fix Coding AI IDs.
- Both external provider-processing approval and model-usage-cost approval are required per request; the owner-controlled provider configuration and `MODEL_USAGE_ENABLED` switch are also required. No provider call or cost was enabled by this work.
- Source is returned as a reviewable artifact only: no repository write, code execution, sandbox invocation, merge, or deployment.
- Program Creation AI now self-registers and appears in the core registry.
- Registered Librarian, Creator Agent and Video Evolution AI with self-report hooks and role-specific lifecycle descriptions. The core registry now has 13 components; all 13 have role-specific logic profiles and knowledge draw-point assignments in source.
- Added regression tests for source generation handoff, coordination routing, agent registry, specialist logic profiles, and the 13-agent knowledge catalog.
- Verified commit `d7e1b70cab21dc7beee6cd63fa8ad412d91da643`: Python compilation passed; **1,005 regression tests passed, 25 skipped**. This included the 13-agent registry and logic-profile checks.
- The later knowledge draw-point expansion and catalog-consistency test were committed after that green run. Their exact-head CI result is still unverified in this checkpoint; do not infer they passed from the earlier run.
- Individual components remain `partially_functional / evolving`; no agent has been marked evolved or automation-ready.
- Remaining blockers include full JS/TS/HTML/CSS parsers, isolated repair-write workflow, independent QA, dependency/license/SBOM and source-provenance checks, provider configuration/cost consent, sandbox credentials/enablement, and exact-head integration validation.
