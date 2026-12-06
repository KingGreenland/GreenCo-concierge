# Fix Coding AI — implementation and automation readiness

Status: **IN PROGRESS — NOT AUTOMATION READY**

This record describes the source state on the feature branch. It is not a claim of production readiness.

## Implemented in this checkpoint

- Bounded single-file and multi-file source review with per-file provenance.
- Python AST syntax parsing and findings for empty implementations, dynamic `eval`/`exec`, `os.system`, unsafe `pickle` deserialization, unsafe `yaml.load`, and `subprocess` calls using `shell=True`.
- JSON and TOML parsing using the Python standard library.
- Relative-path validation, traversal rejection, duplicate path rejection, file-count and source-size limits.
- Explicit `parser_validated` versus `heuristic_only` labels. JavaScript, TypeScript, HTML and CSS reviews return `partial_static_review` when no blocking finding exists; they are not reported as fully validated.
- Structured handoff to Program Creation AI with regression-test, validation, human-review and no-deployment requirements.
- Runtime failure diagnosis based only on bounded evidence.

## Current limits — blockers to automation

1. JavaScript/TypeScript/HTML/CSS require real parsers/compilers and project-aware configuration. Current checks are heuristic.
2. Dependency resolution, SBOM generation, license verification, secret scanning and source-provenance checks are not integrated.
3. No complete, isolated, reproducible generated-project build/test pipeline is connected to this agent.
4. The module does not apply patches or write project artifacts. A controlled repair workspace and complete before/after diff verification are still required.
5. Sandbox execution is disabled until owner-managed credentials, isolation checks and cost approval are configured.
6. CI/test evidence must correspond to the exact latest source commit. Earlier green results do not validate later edits.
7. No merge, production deployment, spending, external provider use, or permission changes are authorized by this module.

## Automation readiness gate

The agent may be marked **AUTOMATION READY FOR ISOLATED DEVELOPMENT TASKS ONLY** only after all of the following are evidenced:

- Supported-language parsers/compilers pass malformed/valid fixtures and adversarial edge cases.
- Complete project manifest and dependency inventory are reproducible.
- Secret, dependency, license and source-provenance checks fail closed on unknowns.
- Candidate repairs are generated in an isolated workspace, never directly over source-of-truth files.
- Every repair has a complete diff, regression tests, build/test output, artifact hash and rollback point.
- Independent validation is performed by a separate QA/security step.
- Retry limits, timeouts, cancellation, duplicate-work detection, queue handoff and audit events pass integration tests.
- Human approval remains required for merges, production execution/deployment, external data access, spending, payments and permission changes.

Until then, this agent must report **partially_functional / evolving** and may only provide bounded diagnostics and review handoffs.

## Current evidence

- The earlier exact-head checkpoint `295f50b60200a9337784f3953fcfc9a1220dee76` recorded 957 passing regression tests and successful PostgreSQL/member acceptance, browser smoke and CodeQL checks.
- The Code Writer hardening plus Program Creation source-generation/Coordination handoff passed Python compilation and **1,005 regression tests (25 skipped)** on `d7e1b70cab21dc7beee6cd63fa8ad412d91da643`.
- That run included the Program Creation AI source-generation and Coordination routing tests. It did not include the subsequent 13-agent knowledge draw-point expansion and catalog-consistency test; exact-head validation for those latest edits is still required.
- No isolated Render deployment or authenticated end-to-end chat/repair round-trip is claimed here.

## Legal placeholders

The repository now contains pending placeholders for `LICENSE`, `NOTICE`, `THIRD_PARTY_NOTICES.md`, `DEPENDENCY_LICENSES.md`, `SOURCE_PROVENANCE.md` and `LEGAL_REVIEW.md`. These are not grants, completed notices, or legal clearance.
