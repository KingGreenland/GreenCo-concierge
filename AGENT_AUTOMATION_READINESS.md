# GreenCo AI agent automation readiness

**Overall state: NOT YET AUTOMATION READY.** This is the current engineering inventory, not a claim that all agents are independently deployed or fully autonomous.

## Registered agents

The core registry contains 14 components (12 Clone-side runtime roles plus 2 Master identities retained only as historical/base catalog entries; the Master service remains excluded from Clone execution). Each has a module self-report, a role-specific logic profile and a knowledge draw point:

1. `greenco-master-concierge` — user-facing coordinator and final response owner.
2. `greenco-concierge-evolution-test` — isolated development/test service identity.
3. `greenco-conversation-ai` — local Naive Bayes intent classifier and authored response policies; not a general-purpose LLM.
4. `greenco-reasoning-core` — deterministic decomposition, constraints, risks and verification plans.
5. `greenco-conversation-blend` — additive local knowledge and reasoning layer with baseline fallback.
6. `greenco-coordination-ai` — evidence packages, specialist handoffs, work-order and capacity coordination.
7. `greenco-master-control` — advisory oversight, routing and authority-boundary checks.
8. `greenco-program-evolution-ai` — bounded monitoring, curriculum scheduling and remediation proposals.
9. `greenco-fix-coding-ai` — bounded source review, Python security findings and repair handoffs.
10. `greenco-program-creation-ai` — requirements planning and consent-gated reviewable source generation.
11. `greenco-librarian` — knowledge research intake, coverage checks and approved-library indexing.
12. `greenco-creator-agent` — requirements-to-design and parametric starter-model planning.
13. `greenco-video-evolution-ai` — video production briefs and feedback-governed revision proposals.
14. `greenco-integration-deployment-ai` — deterministic component-contract, release-manifest, dependency, migration, health-check and rollback-evidence validation.

These are components loaded in the Concierge runtime, not 13 separately provisioned machines or independent model instances. Runtime self-reports are claims recorded by the component; they are not proof of independent execution.

## Cross-sector logic and learning

- The deterministic cross-sector logic baseline has 10 synthetic scenarios covering psychology/human factors, administration/governance, system management, coordination, business operations, legal/regulatory research, finance boundaries, software/security, research/science and engineering safety.
- The recorded baseline result is 10/10 passed without executing actions or granting authority.
- This is competency testing of a rule-based reasoning scaffold, **not model-weight training or proof of professional competence**.
- Conversation classifier training remains review-gated and in-process; user conversations are not automatically harvested.
- Evolution curriculum assignments and draft logic profiles are not completion evidence. The evidence gate requires source review, curriculum completion, domain validation, unit/integration/regression tests, security review and zero open critical findings.

## Fix Coding AI and Program Creation AI

Implemented:
- Multi-file bounded review, path traversal and duplicate-path rejection, provenance-preserving handoff.
- Python AST syntax review, JSON and TOML parsing.
- Python findings for dynamic execution, OS command execution, unsafe pickle/YAML deserialization and subprocess `shell=True`.
- JavaScript, TypeScript, HTML and CSS are explicitly labeled heuristic-only; a clean heuristic review is not a full pass.
- Program Creation AI now has a source-generation path through the existing HTTPS model gateway and sends the generated artifact to Fix Coding AI review.
- Both provider-processing approval and model-cost approval are required per request, and the owner-controlled provider switch/credentials must also be configured.
- Generated source is returned for review only. It is not written to a repository, executed, or deployed.

Still missing before coding automation:
- Full language parsers/compilers and project-aware multi-file build/test support for every supported language.
- A controlled repair-write workspace with full diffs, artifact hashes, rollback and independent QA.
- Integrated secret scanning, dependency/SBOM and license verification, and source-provenance checks.
- Verified isolated sandbox execution and end-to-end generated-project tests.
- Provider configuration and per-request cost approval. No provider use or cost is enabled by this work.

## Other specialist boundaries

- Librarian: local approved-library indexing and research intake are implemented; arbitrary external source acquisition remains disabled.
- Creator Agent: plans and parametric starter artifacts; external vision provider, live CAD integrations and physical plant actuation are not enabled.
- Video Evolution AI: production planning and revision proposals; no rendering, paid provider calls, model training or publishing.

## Current lifecycle and operating boundaries

All 14 catalogued components remain `partially_functional / evolving` until individual completion evidence is recorded. No component may self-grant permissions or mark itself evolved. The campaign processes bounded batches (up to eight eligible agents per cycle) and is designed to resume through subsequent cycles; a queued curriculum is not a completed curriculum.

No production deployment, merge, purchase, payment, external provider use, permission change or physical actuation is authorized by this readiness record. The development/test service is not production. Render free-tier sleep/restart behavior means continuous 24/7 operation is not guaranteed.

## Verification evidence

- Exact code checkpoint `d7e1b70cab21dc7beee6cd63fa8ad412d91da643`: Python compile step passed; regression workflow reported 1,005 tests passed and 25 skipped. This included the 14-agent registry and role-specific logic-profile checks.
- Earlier checkpoint `f5efdcb72f6152a81e5a63d33995f451b7cb08a1`: supervised program-generation handoff tests passed; browser smoke and PostgreSQL/member acceptance passed; CodeQL analysis completed successfully.
- The 14-agent knowledge-draw-point expansion and its new test were committed after the `d7e1b70` run. Their exact-head CI verification is still pending; do not treat the earlier green run as validating those later edits.

## Next required gate

Run the exact latest commit through Python compilation, full regression, PostgreSQL/member acceptance, browser smoke and CodeQL. Then validate the live isolated test service and each agent's actual registry presence/heartbeat, queue handoffs, cancellation/retry behavior and measured task completion. Only after those results are independently recorded may individual agents advance through the evidence gate.
