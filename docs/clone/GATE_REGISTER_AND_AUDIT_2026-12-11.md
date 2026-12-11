# GreenCo Clone — Gate Register and Gate Audit
**Audit date:** 2026-12-11  
**Scope:** Isolated Clone feature-development branch only. Master/public concierge excluded.  
**Current audit/repair branch:** `feature/clone-routing-repair-2026-12-11` (register originally seeded on `feature/clone-gate-audit-register-2026-12-11`).  
**Audit status:** Initial source/documentation inventory; not yet a complete historical or runtime gate census.

## Purpose
Record every control that can prevent, delay, restrict, or require approval for a Clone capability. Distinguish protective security controls from missing configuration, incomplete integrations, test/release controls, and obsolete/redundant blockers. No gate is opened, bypassed, deleted, or weakened by this audit.

## Gate inventory — confirmed in inspected source and records

| ID | Gate / control | What it protects or restricts | Opening / passing condition | Evidence and current assessment |
|---|---|---|---|---|
| G-001 | Clone database identity/isolation gate | All Clone database access and writes | Exact Clone service identity and explicit database-isolation attestation; writable actions additionally require the write-enable policy | Librarian Connection Checker acceptance report 2026-12-10; database diagnostic was blocked. **BLOCKED / unresolved dependency** |
| G-002 | Database write-enable gate | DDL and database mutations | Verified Clone DB isolation plus explicit write-enable configuration | Private data-flow map 2026-12-10 reports writes disabled. **CLOSED; reason is protective but blocks dependent features** |
| G-003 | Dedicated Matrix read-only connection gate | Matrix reads | Dedicated Matrix read-only URL and valid schema | Matrix reader reported unconfigured; schema check fails closed without dedicated URL. **BLOCKED by missing configuration** |
| G-004 | Matrix schema/write gate | Matrix schema creation and writes | Dedicated approved write path and verified Clone database isolation; read-only verification is separate | `greenco_knowledge_matrix.py` separates read-only schema verification from writable verification; schema creation is not the read-only path. **PROTECTIVE; live write readiness not established** |
| G-005 | ClamAV scanner gate | File intake, external knowledge acquisition, Connection Checker batch activation, recovery release | Private scanner endpoint configured/reachable; scanner self-test (EICAR) succeeds; fail-closed verdict path | Acceptance report says scanner absent/unreachable; outside smoke reported gate blocker. CI scanner verdict was stubbed, not a live ClamAV proof. **BLOCKED by unprovisioned scanner** |
| G-006 | Librarian Connection Checker activation gate | Bounded external research/download batches | Librarian opens bounded batch after Clone identity/isolation and scanner prerequisites; batch seals and auto-closes when transfers terminal | Acceptance report: Librarian is normal gate opener; admin API status/emergency-close only; automatic closure covered in disposable PostgreSQL CI. Live activation did not occur. **IMPLEMENTED IN SOURCE; LIVE ACTIVATION BLOCKED** |
| G-007 | External-source quarantine/review gate | Matrix source registration and ingestion | Bounded fetch -> quarantine -> malware verdict -> link-only/pending-rights-review registration; no auto-approval/full-text ingestion | Acceptance report documents pipeline; CI verdict stubbed. **SOURCE/CI EVIDENCE; LIVE SCANNER NOT VERIFIED** |
| G-008 | Federation egress two-condition gate | Clone-to-peer federation traffic | Both explicit Clone egress switch and separate owner approval; peer credentials/registration also required | Private data-flow map says both conditions false/locked and no peer token keys found. **CLOSED; intentional isolation boundary** |
| G-009 | Model-provider usage gate | Calls to external model provider | Provider credentials configured and `MODEL_USAGE_ENABLED=true` | Runtime release checklist. Current inspected configuration reported provider credentials absent/usage disabled. **BLOCKED by missing approved configuration** |
| G-010 | Program sandbox gate | Execution of generated code | Render SDK credentials and `PROGRAM_SANDBOX_ENABLED=true`; sandbox must maintain deny-all egress and bounded execution/output | Runtime release checklist. **DISABLED pending credentials/configuration and cost approval** |
| G-011 | Evidence/file scan gate | Evidence upload and artifact release | ClamAV configured/reachable and clean scan result | Runtime release checklist says fail-closed when scanner absent/unreachable. **BLOCKED by scanner dependency** |
| G-012 | Video-worker external-processing approval gate | Sending render manifest to separate worker | Explicit per-job approval; data sensitivity must be synthetic/public; exact approved HTTPS host and secret; signed request/response | `video_worker_client.py`; private data-flow map. **SOURCE CONTROL PRESENT; end-to-end runtime egress still unverified** |
| G-013 | Founder authentication/authority gate | Founder authority endpoints and command submission | Verified Google OIDC identity matching configured Founder email and OWNER_EMAILS | `FOUNDER_AUTHORITY_RUNTIME.md`. **RUNTIME AUTH CONFIGURATION NOT VERIFIED; command consumer absent, so queue is not operational control** |
| G-014 | Founder command execution gate | Pause/resume/stop/restart/revoke/grant/override actions | Durable audit DB plus runtime worker/agent-registry command consumer | Founder runtime contract explicitly says commands remain `pending_runtime`; no consumer exists. **INCOMPLETE IMPLEMENTATION; must not be presented as working override** |
| G-015 | Production/release approval gate | Production deployment, live payments, machine control, external paid resources | Exact-release tests and separate owner authorization | `RUNTIME_RELEASE_GATE_CHECKLIST.md`. **INTENTIONAL APPROVAL CONTROL** |
| G-016 | Generated-code execution boundary | Prevent generated source from running in web process | Use isolated sandbox only after sandbox readiness gate | Runtime release checklist. **PROTECTIVE ARCHITECTURE REQUIREMENT** |
| G-017 | Connection Checker admin authentication | Prevent unauthenticated status/administrative access | Authenticated authorized request | Acceptance report outside smoke returned HTTP 401 for unauthenticated endpoint. **AUTH GATE VERIFIED IN OUTSIDE SMOKE** |

## Expanded source scan — additional controls found

The second pass inspected the Clone runtime entrypoint, database access layer, scanner, Connection Checker fetch/store/orchestrator, AI registry, Clone control, coordinator startup/governance, federation worker, model gateway, owner authentication, video worker and component auto-connect. The following controls were not all separately represented in the initial 17-row inventory.

| ID | Additional gate / control | Functions affected | Source evidence / current assessment |
|---|---|---|---|
| G-018 | Protected diagnostic approval gate | Read-only database diagnostics | `database.py` requires exact Clone service ID plus `GREENCO_CLONE_INTERNAL_TEST_OWNER_APPROVED=true`. **OWNER-APPROVAL CONFIGURATION GATE** |
| G-019 | Matrix read-only triple gate | Matrix read-only connections | Requires protected diagnostic approval, `GREENCO_CLONE_MATRIX_ENABLED=true`, `GREENCO_CLONE_MATRIX_ISOLATED=true`, and a dedicated read-only URL. This is stricter than merely having a database URL. **CONFIGURATION/APPROVAL GATE** |
| G-020 | Coordinator worker activation gate | Background coordinator startup | `app.py` requires exact Clone service, `GREENCO_CLONE_COORDINATOR_WORKER_ENABLED=true`, and `GREENCO_PROGRAM_EVOLUTION_ENABLED=true`; database queue readiness is also passed into startup. **MULTI-PREREQUISITE WORKER GATE** |
| G-021 | Coordinator training gate | Coordinator training actions | `greenco_clone_control.py` checks `GREENCO_COORDINATOR_TRAINING_ENABLED`. **FEATURE CONFIGURATION GATE; caller-level impact still needs full trace** |
| G-022 | Work-order approval/dispatch gate | Clone agent assignment and work-order execution | Clone control queues work for owner review; approval endpoint and per-AI concurrency/lead checks exist. Assignment dispatch remains dependent on Clone queue/worker runtime verification. **APPROVAL + INTEGRATION GATE** |
| G-023 | AI registry database gate | AI registration, heartbeat and registry persistence | `greenco_ai_registry.py` refuses Clone registry operations unless exact Clone identity and database write gate pass; it explicitly short-circuits retry loops when closed. **DEPENDENCY GATE** |
| G-024 | Component auto-connect database identity gate | Managed component connections | `component_autoconnect.py` checks Clone service identity, exact configured database URL and database write-enable policy before opening Clone managed connections. **PROTECTIVE CONNECTION GATE** |
| G-025 | Federation worker activation gate | Federation queue worker | Separate `GREENCO_FEDERATION_WORKER_ENABLED=true` required in addition to Clone egress switch and owner approval. **THREE-PART WORKER/EGRESS GATE** |
| G-026 | Connection Checker emergency kill switch | All bounded Checker fetch entrypoints | `GREENCO_CONNECTION_CHECKER_KILL_SWITCH=true` rejects fetches immediately. **INTENTIONAL EMERGENCY STOP** |
| G-027 | Quarantine approval/scanner callback gate | Release of quarantined external bytes | Approval is rejected unless a callable scanner is supplied; only approved/rejected decisions are accepted and review is one-time. **PROTECTIVE CONTENT GATE** |
| G-028 | PDF text extraction capability gate | PDF research ingestion | Checker raises `pdf_text_extraction_not_enabled`. **CAPABILITY NOT ENABLED; exact user-facing impact and intended implementation need trace** |
| G-029 | External model per-request approval gates | Program generation and concierge message processing | Each request requires provider-processing approval and model-usage-cost approval, in addition to server-side credentials and usage switch. **PER-REQUEST OWNER APPROVAL** |
| G-030 | Knowledge license/review gate for external model context | Sending Library excerpts to model provider | Model gateway only accepts public-domain and Librarian-approved excerpts. **RIGHTS/PROVENANCE GATE** |
| G-031 | Founder OAuth configuration gate | Founder sign-in and authority endpoints | Requires owner list, Google client ID/secret, HTTPS redirect URI and >=32-character session secret. **CONFIGURATION GATE; no secret values inspected** |
| G-032 | AI evolution evidence gate | Declaring an AI evolved | `greenco_ai_evolution_gate.py` rejects curriculum assignment or syntax checks as sufficient evidence; only independently recorded passing evidence qualifies. **QUALITY/ACCEPTANCE GATE** |
| G-033 | Recovery restore approval gate | Concierge recovery restore planning/application | `concierge_recovery.py` marks explicit restore approval as required. **OWNER APPROVAL; runtime apply path still needs end-to-end verification** |
| G-034 | Clone work-order scope boundary | Local coordination APIs and dispatch | `greenco_clone_control.py` returns blocked for non-Clone scope; remote/Master routes fail closed. **ISOLATION GATE** |
| G-035 | Capability activation/retirement work-order gate | Agent capability activation and retirement | `app.py` checks category capability policy flags requiring owner-approved work orders for activation and retirement. **OWNER APPROVAL GATE** |
| G-036 | Sandbox deny-all readiness gate | Sandbox acceptance/startup | Runtime gate check expects network policy `deny-all` and execution disabled until separate owner approval. **SECURITY PRECONDITION** |
| G-037 | Operational-log persistence gate | Database-backed operational log writes | Runtime check accepts approved Clone-only DB gate or local hash-chained files; DB synchronization follows database write readiness. **FALLBACK PATH EXISTS; durability/reconciliation needs test evidence** |

### New findings and risks from the expanded pass
1. The Matrix read-only path has multiple independent prerequisites: protected diagnostic approval, Matrix enabled, Matrix isolated, and dedicated reader URL. A single “Matrix enabled” label hides these dependencies.
2. Coordinator startup is deliberately multi-gated. The coordinator may remain inactive even when its code imports successfully if either worker opt-in, Program Evolution opt-in, or database queue readiness is missing.
3. Federation has distinct egress authorization and worker activation switches. A status display must report each separately; treating them as one switch would obscure why a queue is idle.
4. The Connection Checker has an emergency kill switch plus quarantine review and scanner callback controls. These should remain independent: emergency stop must not be confused with scanner readiness.
5. The model gateway has both service-level configuration and per-request approvals. It also independently refuses non-public-domain or unapproved Library excerpts.
6. Founder login configuration and Founder command execution are separate gates. Even successful OAuth does not supply the missing command consumer.
7. The source tree includes a PDF extraction-disabled branch. This may be a deliberately unimplemented capability, not an accidental security lock; confirm intended scope before treating it as an obsolete gate.
8. AI evolution requires independent recorded evidence. This is a quality control, not a general feature toggle.
9. The source scan was targeted, not yet a full static analysis of all 355 Python files and all 668 repository blobs. It found many gates but cannot honestly certify that all gates have been found.

## Source scan coverage checkpoint
- Repository tree enumerated: **668 tracked blobs**, including **355 Python files** and **278 Markdown/YAML/JSON documentation/configuration files** on the inspected Clone branch.
- Detailed line-level scan completed on a targeted set of high-impact runtime modules (including `app.py` at 6,914 lines and `database.py` at 1,961 lines), plus control, registry, security, fetch, federation, model, recovery, and owner-auth modules.
- GitHub PR history listing reviewed for recent Clone work. PR titles and timestamps are discovery leads, not proof of each gate's introducing commit. The current pass has not yet established first-introducing commit for every gate.
- Full 355-file static scan, all call-site traces, test-to-gate mapping, and exact live runtime reconciliation remain open.


## Test inventory cross-reference — source presence, not a fresh test run

The inspected branch contains focused test modules for the following gate families:
- Database identity, isolation, write enablement and read-only diagnostics: `tests/test_database_access_gate.py` (13 named test cases).
- Coordinator auto-start prerequisites: `tests/test_coordinator_auto_start.py` (6 named test cases).
- AI registry heartbeat deferral and write-gate behavior: `tests/test_ai_registry_heartbeat_gate.py` (5 named test cases).
- Model provider consent, cost approval, data sensitivity, knowledge-rights, sandbox enablement, deny-all egress and termination: `tests/test_model_gateway_and_sandbox.py` (30+ named cases).
- Model content-policy blocks: `tests/test_model_gateway_content_policy.py` (4 named cases).
- Connection Checker quarantine-to-registration transition: `tests/test_connection_checker_librarian_registration.py` (3 named cases).
- Founder console route wiring/auth contract: `tests/test_owner_app.py` (8 named cases).
- Recovery export/inspection API contract: `tests/test_concierge_recovery_api_contract.py` (2 named cases).

These test names establish that test coverage was authored; they do **not** establish that the current branch's tests were run in this audit or passed. A fresh exact-commit workflow run and inspection of the relevant job results are still required. Some test modules cover only API contracts or mocks, not live runtime dependencies.

## Findings that need a decision, not an automatic unlock
- The Matrix multi-prerequisite gate: verify whether the intended operating mode is read-only while the Librarian remains paused, or whether a dedicated isolated reader can be configured without enabling writes.
- Coordinator worker and Program Evolution switches: determine whether both are intentionally off during the first-generation controlled lab phase or whether a missing database readiness prerequisite is accidentally holding the coordinator down.
- Federation egress and federation worker switches: keep closed unless a deliberate, approved Clone-to-peer test is scheduled.
- PDF extraction disabled: decide whether PDF support is in current scope; if yes, implement bounded extraction with quarantine/scanning and tests; if not, label it explicitly as a deferred capability rather than a mysterious gate.
- Founder command queue: connect the consumer only after a separate reviewed design and isolated tests; until then, the UI/API must describe commands as queued/pending, not executed.
- Work-order owner review: inspect the full route and worker lifecycle to ensure approval can be granted, is durable/audited, and actually releases only the intended queued job.
- Operational log fallback: verify local hash-chain continuity, persistence across restart, and safe reconciliation before treating it as an equivalent substitute for database-backed logs.

## Gate classification rules
- **SECURITY:** protects data, execution, identity, network, or recovery integrity. Keep unless a reviewed replacement provides equivalent protection.
- **CONFIGURATION:** capability is blocked by missing credentials, service, URL, identity attestation, or environment configuration. Repair dependency; do not label as code defect.
- **INTEGRATION:** code exists but is not connected end-to-end (e.g. Founder command consumer).
- **APPROVAL:** deliberate owner authorization for external, financial, production, or irreversible actions.
- **RELEASE/TEST:** blocks promotion until evidence is complete.
- **OBSOLETE/REDUNDANT:** candidate for removal only after proving no caller depends on it and replacement controls are tested.

## Audit rules and owner boundaries
- Do not change Master, production, live databases, Render settings, secrets, paid resources, or external service configuration as part of this audit.
- Do not read, print, copy, or request secret values. Record only whether required secret/configuration names are present when authorized.
- Never open a security gate merely to make a feature appear operational.
- Every gate change requires before/after evidence, affected-function tests, rollback instructions, and a register update.
- A gate is not "complete" merely because code exists. Record source evidence, automated test evidence, live runtime evidence, and any remaining dependency separately.
- Preserve owner approval for spending, deployment, external data transfer, payments, and irreversible actions.

## Remaining scan work
- [ ] Enumerate all environment switches, feature flags, authorization checks, permission scopes, approval booleans, fail-closed branches, disabled routes, and worker prerequisites across the complete Clone source tree.
- [ ] Trace each gate to every caller and the actual user-visible functions it blocks.
- [ ] Compare gate history across relevant Clone branches/commits and PRs to recover creation date, introducing commit, and rationale.
- [ ] Inspect tests for gates that are implemented but untested, or tested only with stubs/mocks.
- [ ] Reconcile this inventory with current deployed Clone commit and runtime state without changing settings.
- [ ] Identify undocumented, duplicated, contradictory, orphaned, and permanently closed gates.
- [ ] Add a decision for each: KEEP, REPAIR PREREQUISITE, CONNECT MISSING INTEGRATION, REPLACE, or REMOVE AFTER TEST.
- [ ] Test each relevant capability with the gate closed and, in a disposable isolated environment, with the legitimate prerequisites satisfied.
- [ ] Complete historical attribution (first introducing commit/PR and rationale) for every gate where history is available.

## Current status
**Expanded source inventory recorded; full scan remains OPEN.** No gates were opened, bypassed, deleted, or modified. No deployment, live database operation, Matrix mutation, secret access, or paid resource action occurred during this audit.


## Repair log — 2026-12-11 (cross-reference checkpoint)

### R-001 / G-022 — Clone chat work-order routing length mismatch
- **Original master-list linkage:** coordinator/work-order routing and dispatch; canonical controlling register is `CLONE_TASK_EXECUTION_REGISTER.md`. See its R-001 cross-reference to CLONE-TASK-014, CLONE-TASK-010 and CLONE-TASK-009.
- **Finding:** Clone chat routing supplied a request objective longer than the durable work-order queue's 500-character contract. The full request description is separately bounded to 1,800 characters.
- **Repair:** `greenco_clone_control.py` now sends a 500-character queue-safe objective while retaining the normalized full request description (up to 1,800 characters) in the request payload. Added focused regression coverage in `tests/test_clone_chat_routing.py`.
- **Branch / PR:** `feature/clone-routing-repair-2026-12-11`; draft PR #214. No merge or deployment.
- **Evidence:** workflow run `48828098928` compiled Python successfully and ran 1,791 tests; 41 skipped; one new regression assertion failed because the test expected the original trailing whitespace while production code intentionally normalizes with `strip()`.
- **Follow-up repair:** corrected the test expectation to compare against `message.strip()[:1800]`. Commit `6d81740ea70e38f0648f62d2618233f0ecb5425c`.
- **Verification:** fresh push workflow run `48829033959` is queued. **OPEN — not complete until this run passes and downstream work-order approval/dispatch lifecycle is traced and tested.**
- **Rollback:** revert the routing repair commits on the feature branch; no production rollback is applicable because nothing was deployed.

### R-002 / CI workflow branch coverage
- **Finding:** the Clone routing repair branch was omitted from the workflow's pull-request and push branch filters, preventing expected CI execution.
- **Repair:** added the Clone audit and routing feature branches to the relevant workflow filters.
- **Evidence:** run `48828098928` executed on push; compile step passed; regression suite exposed the R-001 test assertion mismatch.
- **Status:** **VERIFIED CLOSED at workflow-trigger/source level**; the follow-up run `48830359087` completed successfully on the audit-register update, and the branch trigger is working.

### Master To-Do reconciliation
- Searched repository code/docs for the canonical master To-Do/checklist/register by the terms “TODO”, “master checklist”, and “development register”; no matching file was returned by GitHub code search.
- Until its exact path is found, repairs are being recorded in this durable Clone gate/repair register with explicit original-workstream cross-references. No unrelated master file will be guessed or overwritten.


### R-001 verification update — 2026-12-11
- **Fresh CI run:** `48829033959` completed successfully on commit `6d81740ea70e38f0648f62d2618233f0ecb5425c`.
- **Job evidence:** all workflow steps passed, including Python compilation and regression suite. The run that previously failed now passes.
- **Suite result:** 1,791 tests executed, 41 skipped, 0 failures (from the successful run's test output).
- **Status:** the request-length mismatch and its regression test are **VERIFIED CLOSED at source/CI level**. The broader G-022 approval-to-worker execution lifecycle remains **OPEN** pending isolated integration/runtime proof; no live queue writes or worker activation were performed.
- **Lifecycle source review:** approval transitions only `blocked_approval` to `queued` and writes an approver audit row; claim filters by service scope, approval state, declared domain/capabilities, dependencies and AI freshness; completion requires matching processing lease owner and writes completion checkpoint. These source controls were reviewed, not exercised against a disposable DB in this run.


## G-020 / G-022 follow-through — coordinator activation and queue lifecycle source audit

### R-003 — Activation policy review
- **Files inspected:** `coordinator_auto_start.py`, `coordinator_work_orders.py`, `tests/test_coordinator_auto_start.py`.
- **Confirmed:** auto-start is an eligibility decision only; it never starts a worker. It requires the exact Clone Render service ID, the Clone worker opt-in, Program Evolution opt-in, and database availability. It explicitly reports that production changes, spending, permission changes, and external actions are not authorized.
- **Confirmed:** queue scope is derived from the Render service ID (`clone`, `master`, or `local`). Clone and Master use distinct worker-enable flags.
- **Existing test coverage reviewed:** six auto-start policy tests cover eligible Clone opt-in, each principal disabled/mismatched condition, and absent Clone flag. These tests are included in the repository regression workflow, but this source review does not substitute for runtime verification.
- **Decision:** retain the activation gate. It is a necessary isolation/safety boundary, not redundant. No environment flags changed and no worker started.
- **Status:** **SOURCE REVIEW COMPLETE; RUNTIME OPEN** because the connected session has not established a disposable Clone DB and verified actual DB readiness/worker heartbeat.

### R-004 — Work-order approval, claim, and completion source audit
- **Files inspected:** `coordinator_work_orders.py`, `greenco_clone_control.py`.
- **Confirmed:** approval moves only `blocked_approval` to `queued` within the current service scope and writes an approval audit row; claim filters by service scope, approval requirement, supported domain/capabilities, dependency completion in the same scope, and fresh AI registry presence; completion requires the matching processing lease owner and writes a runtime checkpoint; failures retry or dead-letter with recorded error codes.
- **Authority caller follow-up:** the API caller chain was traced in the later R-004 authority entry below. It requires same-origin validation and a signed, unexpired owner session whose email is in `OWNER_EMAILS` before calling the store. This closes the source-level authorization concern only.
- **Decision:** do not weaken or remove approval, scope, dependency, or lease protections. Do not manually approve or dispatch work.
- **Status:** **SOURCE REVIEW COMPLETE; DISPOSABLE-DB / HTTP / WORKER INTEGRATION TEST OPEN**.

### Master To-Do reconciliation checkpoint
- Canonical master To-Do file remains unidentified in the connected repository search. This register remains the durable interim crosswalk. No master-list item is marked complete solely from source inspection.


## Master register location reconciliation — 2026-12-11
- Canonical controlling master To-Do register recovered from repository tree: `CLONE_TASK_EXECUTION_REGISTER.md`.
- Repair R-001 is cross-referenced to CLONE-TASK-014, CLONE-TASK-010 and CLONE-TASK-009; R-002 to CLONE-TASK-010/025; R-003/R-004 to CLONE-TASK-001/002/014/015/016/018/025.
- Master register update committed as `209460cede3a8ec5c511d86a74abc7b9567b372c` on the isolated repair branch. The controlling task statuses remain open where runtime acceptance is still missing; only the specific objective-length defect and CI branch-trigger path are closed at source/CI level.


### R-004 authority caller trace — 2026-12-11
- **Confirmed caller boundary:** `app.py` approval endpoint enforces same-origin + `self.authorized()` + configured database + rate limit before calling the queue store. `self.authorized()` resolves a signed owner session through `owner_auth.session_email()`, which verifies HMAC signature, expiry and membership in `OWNER_EMAILS`. Owner session creation likewise rejects non-allowlisted emails. The queue store's non-empty `approved_by` validation is therefore backed by owner-session authorization at the API boundary.
- **Worker-control endpoint:** same-origin and owner-session protected; Clone activation additionally requires the explicit Clone-only worker flag and configured DB URL.
- **Closure nuance:** caller authority concern closed by source trace; no live HTTP auth flow or disposable DB lifecycle test has been run. G-020/G-022 remain open pending integration evidence.


## R-005 — Audit-register consistency and CI follow-up
- **Finding:** historical R-001/R-002/R-004 paragraphs retained stale statements after later evidence had closed the relevant source-level concerns, causing contradictions in the same register.
- **Repair:** normalized those paragraphs to point to the canonical master register, reflect the successful CI trigger, and distinguish source-level authorization closure from still-open runtime integration.
- **Verification:** fetched and inspected the updated register before editing; successful CI run `48830359087` (run 9810) completed with job `150143003203` successful. Job log: 1,791 tests ran, 41 skipped, 0 failures.
- **Status:** register consistency repair committed; source/CI only. It does not close any runtime gate.


## R-006 — G-001 / G-002 Clone database identity and write-enable source audit
- **Files inspected:** `database.py` (`expected_clone_database_name`, `expected_clone_database_host`, `database_url_host_matches`, `database_identity_matches`, `database_writes_enabled`, `connection`, `read_only_connection`, `initialize`, `initialize_once`); `tests/test_database_access_gate.py`; `internal_test_database.py`.
- **Source findings:** normal DB writes require exact Clone Render service ID, explicit `GREENCO_CLONE_DB_ISOLATED=true`, a syntactically valid owner-configured database name and host. Before yielding a normal connection, code checks the URL scheme/host and queries `current_database()` for exact database-name match. Schema initialization is disabled when the write gate is closed. Protected read-only diagnostics have a separate Clone + owner-approval gate, host/name attestation and transaction-level read-only/statement/lock timeouts.
- **Synthetic test coverage reviewed:** wrong service, missing isolation flag, missing name/host, wrong host before connection, non-Postgres scheme, mismatched actual database name, no-connection behavior when disabled, and read-only diagnostic owner gate. Tests use mocked/synthetic connections; they do not prove live Render DB identity.
- **Gate decision:** G-001 **KEEP** (required identity/isolation boundary). G-002 **KEEP CLOSED** until exact DB identity/isolation is owner-attested; closed means writes are intentionally disabled, not that the feature is operational. Do not weaken either gate.
- **Defect found in this review:** none established in the inspected source/tests. No speculative code change made.
- **Status:** **SOURCE + MOCKED REGRESSION REVIEW COMPLETE; LIVE ATTESTATION OPEN/BLOCKED**. No DB URL, secret, environment setting, schema or data was read/changed by this audit. No DB query was issued.
- **Mapped master tasks:** CLONE-TASK-001 (Clone-only DB/queue scope), CLONE-TASK-010 (acceptance suite), CLONE-TASK-016 (durable queue integration), CLONE-TASK-025 (master register/reconciliation).


## R-007 — Librarian HTML active-content stripping defect (G-006/G-007)
- **Finding:** `librarian_connection_checker._extract_text()` used a doubled backslash in the raw regular expression intended to match closing `script`/`style` tags. The expression therefore did not use the intended capture-group backreference, so script/style bodies could survive HTML stripping and enter extracted research text. This is a concrete parser defect, not a missing configuration gate.
- **Repair:** corrected the closing-tag backreference to a single regex backreference. Added a regression test proving visible page text remains while script and style contents are removed.
- **Scope:** isolated branch only; no external fetch, database access, Matrix mutation, scanner activation, or deployment.
- **Verification:** source and test commits recorded below. **CI verification pending**; do not mark this repair closed until the exact branch-head workflow passes and its test log is inspected.
- **Related finding:** the Librarian DB identity helper also requires `GREENCO_CLONE_DATABASE_SERVICE_ID` but currently only checks that it is non-empty and returns it; it does not compare it with an independently verified database resource identity. This is not a valid service-identity attestation by itself. Keep G-001/G-004 and the Librarian batch blocked until a trustworthy Clone DB resource-ID source is established; do not invent or infer one from the hostname.
- **Commits:** source `23fe2d3ce36e4049a455c5d96dff70adad0cea33`; regression test `1b9de46e3aa2e1b9d2615df7b37879d6c775b8cc`.
- **Master tasks:** CLONE-TASK-004, CLONE-TASK-005, CLONE-TASK-008, CLONE-TASK-010, CLONE-TASK-018, CLONE-TASK-025, CLONE-TASK-026.


### R-007 verification update — 2026-12-11
- Initial regex-based cleanup attempt failed its newly added regression test: output split words around braces and did not preserve expected visible text. CI run `48831957366`: 1,792 tests, 1 failure, 41 skipped. This failure was retained as evidence; the test was not weakened.
- Replaced regex-only HTML extraction with Python's structured `HTMLParser`, collecting visible text and suppressing script/style/noscript/template blocks. Added charset-parameter and nested hidden-content coverage.
- Exact-head CI run `48832514784` passed: **1,793 tests, 41 skipped, 0 failures**. Both extraction regression tests passed. Source commit `1bac9ad44276cd59a30403f8df24fe050c7036c2`; tests commit `f75e5bdce94306b899f6df8b08bf8f0a08acdf27`.
- **Disposition:** parser repair CLOSED at source + full CI regression level. G-006/G-007 remain open for operational scanner, database isolation, and end-to-end Matrix registration/retrieval proof.
- **Information round-trip requirement:** not yet performed against a real disposable PostgreSQL Matrix. Existing unit tests mock `matrix.search` or the read-only connection. Existing 2026-12-10 acceptance report records a disposable PostgreSQL lifecycle test for link-only registration but explicitly does not claim live ClamAV or a verified Matrix content retrieval round-trip. No Clone live DB query/write was attempted.
- **Next acceptance test:** in a disposable PostgreSQL instance only, seed a synthetic approved/public-domain source and exact known chunk; call `greenco_knowledge_matrix.search()` via its dedicated read-only connection; assert exact excerpt, source ID, URL, publisher, jurisdiction, license/review status; test negative cases (pending/unapproved, disallowed license, wrong jurisdiction) return no result; compare counts/hash and prove no writes from the reader. Keep live Clone blocked until Clone DB isolation attestation and ClamAV are independently provided.
