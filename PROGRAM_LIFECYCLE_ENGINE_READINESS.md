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
- `sandbox_runner.py`: owner-approved, deny-all-egress disposable Python sandbox and multi-file project compile/regression runner.
- `program_independent_reviewer.py`: separate manifest-verifying static QA reviewer.
- `librarian_matrix_research_adapter`: read-only bridge from approved, dated, trust-registered Matrix sources into the component evolution evidence review.
- `program_project_storage.py`: owner-scoped immutable multi-file version storage with checksums and retention.
- `program_evolution_ai.py`: runtime observations, diagnostic work orders, research staging and evolution cycles.
- `component_evolution_review.py`: evidence-backed comparison to researched standards and Evolver improvement proposals.
- `evolution_governance.py`: independent approval, test and canary gates.
- Concierge artifact and sandbox-run persistence in the existing database layer.

## New lifecycle orchestration layer

`program_lifecycle_engine.py` composes the existing capabilities using explicit adapters and a fail-closed state sequence. It now includes concrete adapters for the isolated project sandbox, independent reviewer, Librarian-backed component evolution review, and durable owner-scoped project storage. The project generator adapter in `program_creation_ai.py` now calls the multi-file `model_gateway.generate_project` function.

1. Validate the brief and create the Program Creation plan.
2. Request a complete project file set from the configured generator adapter.
3. Run Fix Coding AI multi-file static review.
4. Create a content-addressed, versioned candidate manifest.
5. If static findings remain, request a complete replacement candidate, preserving version lineage.
6. Submit a clean candidate to an isolated validator. The validator must enforce its own owner-approved sandbox controls and provide non-empty test evidence.
7. Submit the validated candidate to a separately identified independent reviewer. The author identity cannot self-approve.
8. Require a completed and accepted Evolver second-pass record with a run ID.
9. If Evolver generates an upgraded code candidate, run Fix Coding AI static review again, create a child version manifest, run isolated regression validation again, and obtain a fresh independent reviewer decision. The first review cannot approve code written after it.
10. Require durable candidate persistence and an artifact ID.
10. Return a candidate for owner release review. Production changes and deployment remain disabled.

The orchestration module does not execute generated code itself. Its sandbox adapter requires per-run owner approval plus the server-side sandbox enablement gate. It does not grant sandbox authority to an adapter. It does not claim acceptance when static review, test evidence, independent review, Evolver completion, or durable persistence is missing.

## Multi-file generation and validation

- `model_gateway.generate_project` uses explicit provider-processing and cost approvals, public-data-only processing, owner-controlled provider enablement, strict JSON output, bounded file count/size, safe relative paths, and a mandatory regression-test file.
- `program_creation_ai.lifecycle_project_generator` sends complete create or repair requests to that provider adapter and returns a full replacement file set.
- `sandbox_runner.execute_project` uploads a validated project archive to a disposable deny-all-egress Render microVM, runs Python compile checks and unittest discovery, requires a test suite, and always attempts sandbox termination. It does not install dependencies or deploy.
- `program_project_storage.py` stores immutable version records under the authenticated owner, validates per-file and aggregate checksums, rejects unsafe paths, and prevents duplicate owner/project/version tuples.
- `program_independent_reviewer.py` independently checks manifest integrity, Python syntax, dangerous code patterns, credential-like assignments, test-suite presence and successful validation evidence.

## New automated coverage

`tests/test_program_lifecycle_engine.py` exercises successful orchestration, static repair retries, validation-triggered repair/retest, retry exhaustion, missing evidence, reviewer rejection, self-review identity rejection, incomplete Evolver second pass, persistence failure, path traversal, retry bounds and adapter exceptions.

The lifecycle module is registered with `internal_test_system.py` and loaded by the clone Concierge runtime for internal test attribution. An Evolver-generated replacement now passes a second static-review, isolated-validation, and independent-review cycle before persistence; failed second-layer checks block the candidate.

## Additional defect corrected

The existing `/api/programs/fix-generate` response incorrectly marked generated repair candidates as not requiring human acceptance. It now explicitly reports both `review_required: true` and `human_acceptance_required: true`. Candidate generation still does not imply successful execution, acceptance, merge, or deployment.

## Remaining blockers before this engine can be called operationally complete

- Connect the lifecycle adapters to an authenticated clone API/UI entry point and the actual owner identity/session. The underlying generation, repair, sandbox, independent-review, and storage adapters now exist.
- Verified exact branch-head commit `d88386622bafef34f948faced643a92ee3c70d01`: Concierge security/regression workflow passed **1,525 tests, 37 skipped**; the new Evolver-upgrade second-layer tests all passed. Conversation AI tests passed; disposable PostgreSQL acceptance (including KJV knowledge acceptance) passed; CodeQL passed. This is CI evidence for the isolated source branch, not a live Render runtime or provider/sandbox activation.
- Add owner-visible project version history, before/after project diffs, rollback retrieval and cleanup verification to the UI/API. The new multi-file storage is implemented but has not yet been exercised against the live clone database.
- Verify the new multi-file sandbox runner against the configured Render sandbox group with explicit per-run approval. No live sandbox run has been performed in this checkpoint.
- Connect the independent reviewer identity to the Concierge QA authority registry and durable review ledger. The new static reviewer is a distinct module, but its live agent identity and audit record have not yet been verified.
- Supply a real Evolver proposal adapter that produces evidence-cited candidate improvements and a durable run receipt. The Librarian Matrix adapter now supplies only approved, dated sources from trusted publishers; missing evidence leaves the review blocked. A queued research request is not completed research.
- Persist each lifecycle stage, adapter identity, source digest, test output, reviewer decision, Evolver run ID, rollback point and failure state in a durable append-only work ledger.
- Add authenticated, rate-limited clone API/UI entry points and end-to-end tests for the complete lifecycle.
- Verify the actual clone runtime, database persistence, sandbox provisioning, cancellation/cleanup, and full repair/retest loop. CI simulations do not substitute for live runtime acceptance.
- Complete parser/compiler, dependency/SBOM, license, secret, provenance, security and compatibility validation for supported project languages.

## Verified CI checkpoint — 2026-12-09

Exact tested commit: `d88386622bafef34f948faced643a92ee3c70d01` on `feature/clone-capability-integration`.

- Concierge security/regression tests: **1,525 passed, 37 skipped**.
- New tests passed for Evolver-generated upgrades requiring a second static review, isolated retest, independent reviewer, and persistence only after acceptance.
- Conversation AI workflow: passed.
- Disposable PostgreSQL acceptance: passed.
- KJV knowledge acceptance: passed.
- CodeQL: passed.
- Pull request #167 remains unmerged; no production/master changes or deployments were made.

## Acceptance rule

This checkpoint is **not** a claim of 100% guaranteed success or operational completion. A job is complete only when the complete project is generated, static checks pass, isolated project tests pass with evidence, independent review passes, Evolver's second pass is recorded, the candidate is durably stored with rollback lineage, and the owner separately approves any release action.

Unknown or unavailable adapters keep the job blocked. No agent may approve its own work or bypass the gates.
