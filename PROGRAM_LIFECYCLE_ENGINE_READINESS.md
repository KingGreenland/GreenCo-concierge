# Program Creation and Evolution Engine — lifecycle implementation checkpoint

**Branch:** `feature/clone-capability-integration`  
**Status:** orchestration layer added; end-to-end runtime integration remains in progress.  
**Boundary:** clone branch only. No production/master edits, deployment, paid provider call, external data transfer, or Matrix write was performed.

## Existing system retained

This work extends the existing GreenCo components; it does not replace them:

- `program_creation_ai.py`: requirements analysis, program planning, supervised source-generation handoff.
- `model_gateway.py`: consent- and cost-gated provider source generation.
- `fix_coding_ai.py`: static single-file and multi-file review, defect findings, repair instructions and runtime diagnosis.
- `program_creation_workbench.py`: content-addressed project manifests, semantic versioning and upgrade comparisons.
- `sandbox_runner.py`: owner-approved, deny-all-egress disposable Python sandbox.
- `program_evolution_ai.py`: runtime observations, diagnostic work orders, research staging and evolution cycles.
- `component_evolution_review.py`: evidence-backed comparison to researched standards and Evolver improvement proposals.
- `evolution_governance.py`: independent approval, test and canary gates.
- Concierge artifact and sandbox-run persistence in the existing database layer.

## New lifecycle orchestration layer

`program_lifecycle_engine.py` composes the existing capabilities using explicit adapters and a fail-closed state sequence:

1. Validate the brief and create the Program Creation plan.
2. Request a complete project file set from the configured generator adapter.
3. Run Fix Coding AI multi-file static review.
4. Create a content-addressed, versioned candidate manifest.
5. If static findings remain, request a complete replacement candidate, preserving version lineage.
6. Submit a clean candidate to an isolated validator. The validator must enforce its own owner-approved sandbox controls and provide non-empty test evidence.
7. Submit the validated candidate to a separately identified independent reviewer. The author identity cannot self-approve.
8. Require a completed and accepted Evolver second-pass record with a run ID.
9. Require durable candidate persistence and an artifact ID.
10. Return a candidate for owner release review. Production changes and deployment remain disabled.

The orchestration module does not execute generated code itself. It does not grant sandbox authority to an adapter. It does not claim acceptance when static review, test evidence, independent review, Evolver completion, or durable persistence is missing.

## New automated coverage

`tests/test_program_lifecycle_engine.py` exercises successful orchestration, static repair retries, validation-triggered repair/retest, retry exhaustion, missing evidence, reviewer rejection, self-review identity rejection, incomplete Evolver second pass, persistence failure, path traversal, retry bounds and adapter exceptions.

The lifecycle module is registered with `internal_test_system.py` and loaded by the clone Concierge runtime for internal test attribution.

## Additional defect corrected

The existing `/api/programs/fix-generate` response incorrectly marked generated repair candidates as not requiring human acceptance. It now explicitly reports both `review_required: true` and `human_acceptance_required: true`. Candidate generation still does not imply successful execution, acceptance, merge, or deployment.

## Remaining blockers before this engine can be called operationally complete

- Connect the lifecycle adapter to the real project generator, including multi-file generation and repair responses.
- Implement durable owner-scoped multi-file project storage, version lineage, candidate diffs and rollback references. Existing `program_artifacts` stores a single source file.
- Connect the validator to a reproducible project-level sandbox/test runner. The existing Render runner currently executes one Python source file only, requires explicit owner approval and owner-managed configuration, and has no verified live run in this checkpoint.
- Connect the independent reviewer to a distinct Concierge QA/security authority that returns a verifiable reviewer identity and evidence. Static self-review by Fix Coding AI alone does not qualify.
- Connect the Evolver adapter to the existing Librarian research and component-evolution review path using verified, dated sources. A queued research request is not completed research.
- Persist each lifecycle stage, adapter identity, source digest, test output, reviewer decision, Evolver run ID, rollback point and failure state in a durable append-only work ledger.
- Add authenticated, rate-limited clone API/UI entry points and end-to-end tests for the complete lifecycle.
- Verify the actual clone runtime, database persistence, sandbox provisioning, cancellation/cleanup, and full repair/retest loop. CI simulations do not substitute for live runtime acceptance.
- Complete parser/compiler, dependency/SBOM, license, secret, provenance, security and compatibility validation for supported project languages.

## Acceptance rule

This checkpoint is **not** a claim of 100% guaranteed success or operational completion. A job is complete only when the complete project is generated, static checks pass, isolated project tests pass with evidence, independent review passes, Evolver's second pass is recorded, the candidate is durably stored with rollback lineage, and the owner separately approves any release action.

Unknown or unavailable adapters keep the job blocked. No agent may approve its own work or bypass the gates.
