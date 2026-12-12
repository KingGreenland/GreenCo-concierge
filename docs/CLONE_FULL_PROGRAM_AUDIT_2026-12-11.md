# Clone Full-Program Audit — 2026-12-11

**Scope:** GreenCo Clone Concierge and Clone-owned agents only. Master, main, production, Render, live Matrix/database mutation, physical hardware and paid services are excluded.
**Status:** IN PROGRESS. This is an initial source/branch/CI reconciliation, not a declaration that the Clone is complete or operational.
**Control rule:** Follow the five-way discrepancy rule in MASTER_AUDIT_DISCREPANCY_RULE.md. A source fix is not accepted until exact-head tests, integration and runtime evidence are separately recorded.

## 1. Changes made during this audit

| Finding | Correction | Evidence/status |
|---|---|---|
| Gate controller authority was not enforced at the owning-program command boundary; NORMAL OPERATION handback did not require a positive program acknowledgement. | Added per-gate controller mode and authority command ID; a gate-command authorization guard blocks the assigned program during CONTROLLER_OVERRIDE; NORMAL OPERATION handback requires exact program/command acknowledgement after state/interlock checks. Panel distinguishes OPEN/CLOSED commands from NORMAL OPERATION handback. | Gate verification PR #219 run 10307 passed **1,841 tests, 41 skipped**; Python compile passed. CodeQL run 6017 passed. Source/CI only. Actual owner-program handlers and dispatch integration remain unverified. |
| Chat program requests could submit an 1,800-character work-order objective to a queue contract capped at 500 characters. | Bounded the queue objective to 500 while retaining the longer request description in the payload. Added long- and short-request regressions. | Source and tests updated on the active Clone branch. Exact-head full CI pending. |
| Librarian HTML extraction used a brittle regular expression whose script/style closing-tag backreference was incorrectly escaped; active content could be included in extracted knowledge text. | Replaced regex stripping with an HTMLParser that excludes script, style, noscript and template blocks; content-type parameters and XHTML are normalized. Added hidden-content regressions. | Source and tests updated on the active Clone branch. Exact-head full CI pending. |
| Founder password authentication branch stored the raw password in a mounted secret file and derived the session-signing key from it. | On the separate Clone phone/owner-access PR branch, password files now store Argon2id verifiers; password verification uses Argon2id; sessions use a separate high-entropy OWNER_SESSION_SECRET and bind password sessions to the verifier so password rotation invalidates old sessions. Tests reject plaintext password files and missing session secrets. | PR #213 remains open and unmerged. Latest exact-head regression/CodeQL run is pending; earlier run exposed test fixtures still patching the removed plaintext-password reader, which were updated. Do not call accepted until rerun passes. |
| The full regression workflow did not run on pull requests targeting the active Clone gate-audit branch. | Added the Clone branch to the workflow pull_request target list. | Included in the gate verification candidate; exact-head result above. |

## 2. Gate-control acceptance boundary

The gate software remains simulation-only. There are 37 numbered baseline records plus the separate OUTSIDE-ACCESS-CONTROL record. Actual physical locations, labels, owning programs, affected functions, switches, actuators, controller identities, interlocks and route mappings have not been verified.

The new protocol exposes a program command guard, but no actual gate-owning program handler has been registered in the running application and no real owning-program dispatcher has been proven to invoke that guard. This is an integration blocker, not a completed operational gate system. State persistence, durable gate-event storage, owner OAuth runtime, ingress trust, hardware adapters, feedback and qualified commissioning remain separately blocked.

## 3. Branch and pull-request reconciliation

| PR | Scope | Current disposition |
|---|---|---|
| #218 | Concierge Station controller, licensing/permissions, gate-control plane, durable state-store and supervisor foundations | Draft and unmerged; currently conflict-bearing. Its exact source/test checkpoint reported 1,923 passed, 41 skipped and CodeQL success. Migration is unapplied and runtime/physical gates remain blocked. Reconcile selectively; do not merge blindly. |
| #215 | Earlier Concierge Station three-state controller | Draft/unmerged predecessor. Superseded as an integration source by the fresher #218 reconciliation branch; retain history. |
| #214 | Chat work-order length fix and safer Librarian HTML extraction | Open draft. The two source corrections and focused regressions were selectively ported to the active Clone branch; no blind merge. |
| #213 | Founder access and installable phone Concierge | Open and unmerged. Argon2id/session-key remediation is on this PR branch; exact-head tests and security checks still need successful rerun. |
| #212 / #211 | English language volume, language intelligence and direct agent messaging | Open integration work. Must be reconciled with the active Clone source and Matrix fallback/agent tests before training or activation is claimed. |
| #219 | Gate authority verification candidate | Draft verification PR. Exact candidate passed 1,841 tests/41 skipped and CodeQL. It is not a deployment or hardware acceptance. |

The Concierge Station branch contains additional source for a durable gate state store and the unified owner console. Its migration has not been applied. Integration must preserve distinct concepts: physical outside-access gate, Librarian external-source session gate, and bounded internal Clone test-window supervisor.

## 4. Whole-program audit queue

The audit will continue in this dependency order:

1. Reconcile the current Clone base, #218 Station branch, #212 language/agent-messaging branch, #213 owner/phone branch, and #214 routing/Librarian fixes. Compare changed files, API contracts, migrations, tests, branch ancestry and rollback before integrating.
2. Complete gate-owner mapping and integrate the command guard into each actual gate-owning dispatcher; register explicit override and NORMAL OPERATION handback handlers; prove per-gate/function scope and unrelated-work continuity.
3. Review owner identity, login, session revocation, rate limits, CSRF/Origin, proxy identity, cookie policy, recovery and secret storage. Keep all secrets out of source and chat.
4. Review Matrix/Librarian access, schema/read/write separation, source extraction, malware scanning, provenance/rights review, duplicate handling, fallback behavior and restart recovery.
5. Review Concierge routing, task queue bounds, leases/retries, adapter allowlists, worker registration, logs, Evolver/tester governance and agent-to-agent message isolation.
6. Review all UI routes, forms and status claims against backend implementation; remove misleading operational claims and ensure every action is owner-gated and auditable.
7. Review member/project/file rights, licensing/permissions, business/vendor, email, marketplace, video/creator, finance, health, voice/device and emergency modules. Keep disabled or unintegrated capabilities visibly blocked; no live financial, payment, external-provider, customer-data or device action without approval.
8. Review dependencies, CodeQL, secret scanning, database access boundaries, backup/restore, queue recovery, observability, rate limiting, concurrency, resource limits and disaster recovery.
9. Run exact-head Python compile, full regression, browser smoke, disposable PostgreSQL/member acceptance, CodeQL and focused integration suites on the final isolated candidate. Verify runtime only through an explicitly approved non-Render path.

## 5. Explicit non-actions and blockers

- No Render access, configuration change, deployment or hosted runtime test.
- No database or Matrix migration/write, no secret retrieval/change and no worker activation.
- No Master/main/production change or merge.
- No physical gate operation or claim of physical state/interlock verification.
- No purchase, subscription, paid API/provider use, trade, payment or payout.
- Owner OAuth, durable gate state/audit, trusted proxy ingress, physical inventory, hardware adapters and final commissioning remain unverified.

**Acceptance verdict:** Partial source fixes and one passing gate verification candidate. Full Clone program audit and integration remain OPEN.


## 6. Additional acceptance defects found during full-suite execution

| Finding | Correction | Verification |
|---|---|---|
| Clone coordinator queue could claim a capability-matching work order with no accountable ai_id, after which the worker rejected it at mandatory build-context validation and retried/dead-lettered it. The claim predicate and worker precondition disagreed. | Clone-scoped claim now requires a non-empty accountable ai_id before leasing; non-Clone scopes retain their prior missing-identity behavior. PostgreSQL acceptance test now registers a disposable synthetic Clone AI, records a fresh heartbeat, supplies its exact ID, and asserts matching-capability work without an accountable identity stays queued. | Source/test updated; rerun disposable PostgreSQL acceptance required. |
| Browser smoke, disposable member acceptance and disposable PostgreSQL workflows did not target pull requests to the active Clone gate-audit branch, so the full acceptance suite did not run there. | Added the active Clone branch to push/pull_request filters for those workflows. | New full-audit PR #220 is being used to run the exact-head suite. |

The first PostgreSQL run exposed the missing-ai_id inconsistency in test execution. The fix preserves the accountable-AI gate; it does not bypass mandatory build context or silently assign a generic owner. Latest exact-head candidate passed full Python regression (**1,846 tests, 41 skipped**), disposable PostgreSQL acceptance, disposable member acceptance and CodeQL. Browser smoke's final assertion update is awaiting its rerun.


| Finding | Correction | Verification |
|---|---|---|
| Portable Clone manifest identified a different source branch from the active Clone feature branch, creating a risk that a bundle would be attributed to the wrong source baseline. | Updated source_branch to feature/clone-gate-audit-register-2026-12-11, added the full-program audit and new routing/Librarian/PostgreSQL regression files to required_files, and added a manifest branch-identity regression. | Included in full-audit candidate PR #220; exact-head full regression pending. |


| Finding | Correction | Verification |
|---|---|---|
| Browser smoke still asserted the old fixed sentence even though the Clone Concierge now returns its structured local interpretation and reasoning response. The route was working; the assertion was stale. | Updated the browser test to assert the interpreted request and reasoning section, while retaining the request text check. | Browser smoke rerun pending. |


## 7. Critical Concierge Station branch findings — do not merge or enable as-is

The #218 Station branch adds useful owner-console, licensing, supervisor and durable-store foundations, but source review found two gate-contract blockers:

| Finding | Risk | Required correction |
|---|---|---|
| AUD-GATE-029 — Concierge Station defines NORMAL_OPERATIONAL as a GateState and sends it through GateActuator.set_state like OPEN/CLOSED. Its owner console says it restores a physical baseline. | This directly conflicts with the approved control model: NORMAL OPERATION is authority handback, not a physical position. If an actuator is later registered, this path could bypass the owning-program handback acknowledgement. | Split physical position (UNKNOWN/OPEN/CLOSED) from authority mode (NORMAL_OPERATION/CONTROLLER_OVERRIDE). Physical actuators may receive only OPEN/CLOSED. NORMAL_OPERATION must call the command-correlated owning-program handback path and require positive acknowledgement before clearing controller authority. Update owner-console and gate inventory accordingly. |
| AUD-GATE-030 — Station GateActuatorRegistry keeps OPEN expiry records only in process memory. clone_gate_state_store persists gate state/events but not the expiry/approval record or startup recovery state. | A restart can lose the bounded OPEN expiry record; the software must not assume the gate will automatically return to its safe state after restart. | Persist expiry, actor, approval reference and command/correlation identity atomically with gate state; reload and validate on startup; recover overdue OPEN states through verified actuator read-back; fail closed if persistence/recovery evidence is missing. Add restart/expiry/failure tests. |
| AUD-GATE-031 — Station exposes a second gate actuator path alongside gate_control_protocol. | Two independent authority paths can diverge; Station gate_state currently does not share the protocol's per-gate owner-program override lock and handback acknowledgement. | Unify Station dispatch, program ownership, physical adapter and durable store behind one authority state machine. No second path may issue physical gate commands or return authority independently. |

These findings are source-level review of the draft #218 branch. No actuator is currently registered and no physical actuation occurred. The branch remains draft/unmerged and must not be treated as a completed master gate controller until these contracts and exact-head tests are corrected.
