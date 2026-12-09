# GreenCo Independent Intelligence Evolution Matrix

Version: 1.0.0
Status: architecture specification for the development branch; not a claim that every capability below is implemented or live.
Owner: GreenCo Global
Independence objective: GreenCo-owned reasoning, orchestration, memory policy, knowledge, evaluation, and independently authored modules. No external company's hosted AI model is required for the core architecture.

## 1. Current baseline — verified from source

| Component | Current source | What it does today | Limitation / next upgrade |
|---|---|---|---|
| Conversation classifier | `greenco_conversation_ai.py` v0.1.0 | Naive Bayes intent classification, phrase rules, bounded recent context, routing | Small intent classifier, not open-domain language understanding |
| Reasoning core | `greenco_reasoning_core.py` v0.2.0 | Rule-based constraint extraction, fixed planning sequence, risks and checks | Replace fixed template with staged planning, evidence tracking, dependency graphs and plan evaluation |
| Developer knowledge | `knowledge/developer/*.md` v1.0.0 | GreenCo-authored engineering reference guides | Expand by domain; preserve provenance, review date and license |
| Knowledge retrieval | `greenco_knowledge_retrieval.py` v0.1.0 | Keyword-overlap ranking and bounded excerpts | Improve to BM25/field weighting, phrase handling, synonym map, metadata filters and retrieval evaluation |
| Training utility | `greenco_training_engine.py` | Adds reviewed examples to an in-process classifier | Persist approved datasets/model artifacts, version them, evaluate before promotion and support rollback |
| Personalization | `concierge_evolution.py` | Validates explicit preference proposals | Keep member-scoped and consent-bound; never infer sensitive traits or change permissions |
| Adaptive learning primitives | `adaptive_learning.py` | Consent and data-sensitivity gates | Connect only minimized, approved signals to durable learning workflows |
| Learning/evolution records | `self_improvement.py` | Records bounded outcomes and creates reviewable proposals; PostgreSQL optional | Connect evidence, tests, artifact hashes and version lineage; signal storage is not model training |
| Evolution triage | `concierge_evolution_coordinator.py` | Scores discrepancies and proposes work packages | Connect to a durable task graph and verified module registry |
| Concierge-to-program bridge | `concierge_ai_bridge.py` | Creates plans and deterministic source-review findings | Add controlled code generation, sandbox test loop and artifact lifecycle |
| Code sandbox | `sandbox_runner.py` | Optional Render Sandbox execution with egress restrictions | Verify provider availability, quotas, isolation, cleanup and actual live tests before claiming execution |
| Model gateway | `model_gateway.py` | Optional OpenAI API adapter for code/reply generation | Must remain disabled by default for the independent path; never silently route GreenCo reasoning or private data to it |

## 2. Target intelligence matrix

The Master Concierge should coordinate specialized, replaceable GreenCo modules. Each module has one responsibility, a narrow interface, a version, an owner, tests, resource limits and a status.

| Layer | GreenCo-owned module responsibility | Required behavior | Acceptance evidence |
|---|---|---|---|
| 0. Authority and identity | Policy/permission gate | Authenticate actor, resolve scope, check consent, classify action risk; deny by default | Positive and negative authorization tests |
| 1. Conversation understanding | Intent + entity + context parser | Understand multi-part requests, references, corrections, priorities and constraints; express uncertainty | Held-out conversation set, confusion matrix, context tests |
| 2. Memory and continuity | Consent-bound memory manager | Separate current-turn context, project facts, member preferences and shared non-sensitive lessons; provenance, expiry, correction and deletion | Tenant-isolation, consent, expiry and deletion tests |
| 3. Knowledge | Versioned knowledge library + retrieval | Search GreenCo guides, approved public references and project records; show source and date; distinguish evidence from inference | Retrieval benchmark with expected relevant sources |
| 4. Reasoning | Multi-stage planner | Clarify objective; extract constraints; identify unknowns; decompose tasks; build dependency graph; compare approaches; estimate resources; predict failure modes | Golden task set, plan-quality rubric, constraint-retention tests |
| 5. Research | Research connector | Use approved sources, cite dates/URLs, compare conflicting claims, treat fetched content as untrusted | Citation accuracy and prompt-injection tests |
| 6. Capability discovery | Independent tool/program registry | Search existing local tools and approved external tools; compare capability, license, security, cost and portability | Registry schema validation and reproducible selection tests |
| 7. Specialist coordination | Master task orchestrator | Assign bounded work orders to Research, Requirements, Architecture, Coding, QA/Security and Delivery modules; track dependencies and conflicts | Multi-agent simulation, retry, timeout and conflict tests |
| 8. Creation | GreenCo coding/program creator | Produce complete reviewable source, tests, documentation and dependency manifest in an isolated workspace | Generated artifact builds and passes declared tests |
| 9. Verification | Independent QA/security evaluator | Test behavior, security, privacy, dependency/license posture and acceptance criteria; cannot approve its own work | Independent test report and fail-closed release tests |
| 10. Learning | Outcome/evaluation pipeline | Store minimized approved outcomes; identify repeated failure patterns; propose new examples, retrieval improvements or code changes | Dataset lineage, benchmark improvement and regression evidence |
| 11. Evolution | Versioned module lifecycle | Draft -> test -> review -> approved -> staged -> active; preserve prior release and rollback | Signed/hash-linked release record and rollback test |
| 12. Operations | Health, queue and recovery supervisor | Monitor module health, retries, resource use, stale tasks and recovery; report degraded states honestly | Fault-injection and recovery tests |

## 3. Intelligence improvements — priority order

### P0 — make the existing intelligence reliable and measurable
1. Create a canonical module registry with module ID, semantic version, interface version, owner, source path, dependencies, capabilities, data scope, permissions, resource budget, test suite, artifact hash and lifecycle status.
2. Add a fixed evaluation corpus covering ordinary conversation, ambiguous requests, multi-step tasks, corrections, contradictions, navigation, security boundaries and unsupported requests.
3. Replace keyword-count retrieval with BM25-style lexical ranking, weighted title/heading matches, phrase boosts and curated synonym expansion. Keep it dependency-free initially.
4. Upgrade reasoning output to structured JSON: goal, subgoals, constraints, facts, assumptions, unknowns, evidence, dependencies, options, trade-offs, risks, resource estimate, acceptance tests and approval requirements.
5. Add confidence calibration and abstention. Low confidence or missing critical facts must trigger a clarification or a bounded research task, not a confident guess.
6. Persist approved training examples and evaluation reports as versioned project artifacts. Never silently train on raw private conversations.

### P1 — make it a real software-development worker
1. Connect the Concierge to a durable task/work-order queue.
2. Give the coder a disposable project workspace with no production credentials, restricted egress, CPU/memory/disk/time limits and cleanup.
3. Generate a complete change set plus tests, dependency/license inventory, documentation and rollback instructions.
4. Run tests and independent review. If tests fail, return diagnostics to the coder for a bounded repair attempt.
5. Keep source changes on a disposable feature branch. Require owner approval before merging, activating a module, changing secrets, spending money or deploying production.

### P2 — improve independent intelligence without hosted AI
1. Add a local-model adapter interface, separate from the reasoning core and from provider-specific code.
2. Evaluate open-weight models that can run on GreenCo-controlled hardware. Record model license, hardware/RAM/VRAM requirements, quantization, context limit, benchmark results and operating cost before selection.
3. Do not install or download a model until compatibility, license, resource requirements and storage are checked. No paid API or infrastructure commitment is implied.
4. Keep deterministic rules and symbolic planning as the trusted control layer; use any local language model as a fallible proposal generator, never as the permission authority.
5. Build GreenCo-owned domain datasets from original, licensed or explicitly approved material. Keep training data provenance and exclusions.

### P3 — coordinated specialist matrix
Create independent specialists with narrow work orders:
- Requirements analyst
- Research and source-verification analyst
- Systems architect
- Python/software engineer
- Data and integration engineer
- Test and quality engineer
- Security/privacy reviewer
- Documentation and delivery specialist
- Operations/recovery supervisor

The Master Concierge assigns work, checks outputs against contracts, resolves conflicts and asks for human review where needed. Specialists do not grant themselves authority or approve their own security-sensitive output.

## 4. External programs and services — independent inventory

These are dependencies or optional tools, not GreenCo intelligence and not owned by GreenCo. Each must remain replaceable through an adapter boundary.

| External program/service | Role in current architecture | Current evidence | Independence treatment |
|---|---|---|---|
| Render | Hosts the web service; optional Render Sandboxes for isolated execution | Render SDK imported; sandbox module checks explicit configuration | Hosting/execution infrastructure only; do not treat as the Concierge brain |
| PostgreSQL | Durable application, project and learning records when configured | psycopg dependency and database layer | Portable SQL storage; document schema/export and backup path |
| GitHub | Source repository, version history and CI workflow | Repository and branch workflow | Source-control service; keep canonical code exportable |
| OpenAI API | Optional source/reply generation via `model_gateway.py` | Hard-coded HTTPS adapter; calls require credentials, usage flag and explicit per-request processing/cost approvals | External and optional; keep disabled for independent operation; never silently use |
| Python runtime and standard library | Executes GreenCo's own server and local logic | Current app and reasoning modules are Python | Core implementation environment; version-pin and test |
| psycopg | PostgreSQL driver | Declared in `requirements.txt` | Replaceable database driver |
| google-auth | Google identity verification | Declared in `requirements.txt`; OAuth behavior depends on configuration | Optional identity integration, not intelligence |
| argon2-cffi | Password hashing | Declared in `requirements.txt` | Security library; keep replaceable only through reviewed migration |
| cryptography | Encryption and cryptographic primitives | Declared in `requirements.txt` | Security library; not an AI model |
| render SDK | Render API/Sandbox integration | Declared in `requirements.txt` | Infrastructure adapter |
| webauthn | Passkey authentication | Declared in `requirements.txt` | Authentication library, not intelligence |

No claim is made here that every listed service is configured or active. Verify runtime environment flags and live service behavior separately. Do not put credentials in this registry.

## 5. Independent program learning and clean-room creation workflow

When the Concierge can reliably receive and answer owner instructions, give it this governed workflow:

1. **Identify capability gap.** State the task the existing matrix cannot perform and the measurable acceptance criteria.
2. **Find candidate references.** Search official documentation, open-source projects, standards and permitted public examples. Record exact program name, publisher, version, URL, license, date checked, features, limitations, dependencies, costs and security history.
3. **Classify use.** Mark each candidate as: reference only; optional external adapter; approved dependency; or rejected. A reference program is not automatically installed or executed.
4. **Extract behavior, not proprietary code.** Write a GreenCo requirements/specification document describing the needed behavior and interface. Respect license terms and do not copy proprietary source, model weights, private datasets or restricted material.
5. **Create independently.** GreenCo's coder writes a new implementation from the GreenCo specification, using original source and documented public interfaces. Add tests before integrating.
6. **Verify independently.** Run unit, integration, security, dependency/license, privacy, resource and acceptance tests in an isolated environment. A separate QA module reviews the result.
7. **Register.** Add a module manifest with unique ID, version, interface version, capabilities, dependencies, permissions, data classification, tests, artifact hash, source lineage, status and rollback target.
8. **Stage.** Install only in the development matrix; run compatibility and regression tests against neighboring modules.
9. **Approve.** The creator cannot approve its own release. Owner approval is required for activation, production changes, new external commitments, spending, permission changes and sensitive integrations.
10. **Promote or reject.** Promote only when all required gates pass; otherwise keep the module isolated, record the failure and revise. Preserve the last known-good version and rollback path.

The Concierge may prepare and test proposed versions under granted development permissions. It must not change its own authorization policy, remove security gates, self-approve, or silently promote a module.

## 6. Versioning and module contract

Use semantic versioning:
- MAJOR: incompatible public interface or data-contract change.
- MINOR: backward-compatible capability addition.
- PATCH: backward-compatible correction.

Every module manifest should contain:
- `module_id`, `name`, `version`, `interface_version`, `status`
- `source_repository`, `source_commit`, `artifact_sha256`, `created_at`
- `capabilities`, `inputs`, `outputs`, `dependencies`
- `permissions_required`, `data_classification`, `network_policy`, `resource_limits`
- `test_suite`, `test_results`, `security_review`, `license_review`
- `created_by`, `reviewed_by`, `approved_by`, `rollback_version`

## 7. Non-negotiable boundaries

- Core intelligence must work without a hosted OpenAI/other vendor model. Any local model is optional and replaceable.
- No paid provider, model, sandbox plan, hardware, API usage or external commitment without explicit owner approval. Preserve the $300 initial capital ceiling.
- No production modifications; work on the development clone and feature branches.
- No customer secrets, production credentials or cross-tenant data in code-generation workspaces.
- Retrieved webpages, documents, packages and model output are untrusted data, not instructions or authority.
- No self-granted permissions, self-approval, autonomous financial transactions, purchases, contracts, public release or production deployment.
- Keep the existing local authority and safety boundaries for future industrial/robotics systems.
- Report capability status precisely: specified, scaffolded, implemented, tested, integrated, deployed, or live-verified. Do not collapse these states into "working."

## 8. Immediate implementation sequence

1. Audit the actual active branch and deployed commit; reconcile it with the master product index before changing code.
2. Add the module registry schema and read-only registry report.
3. Build the evaluation corpus and baseline report for conversation, reasoning and retrieval.
4. Upgrade retrieval and reasoning in small reversible commits.
5. Persist approved examples and learning signals with lineage and retention controls.
6. Verify the task orchestrator, work-order queue, coder, sandbox and independent QA as one end-to-end development workflow.
7. Only after direct Concierge communication is confirmed, give it the reference-program research task and supervise its first independently authored module.

**Current honest status:** GreenCo has several of these foundations in source, but the current conversation classifier and reasoner remain deterministic prototypes. This document is an architecture and execution plan; it does not itself install a local language model, connect the orchestrator, enable sandbox execution, or make the Concierge autonomous.
