# Concierge Station Master Controller Architecture

**Status:** SHARED CONTROLLER FRAMEWORK IMPLEMENTED AND SOURCE-TESTED; real gate adapters and isolated runtime acceptance remain open.  
**Scope:** isolated Clone feature branch only. Master Concierge, production, live services, and external infrastructure are excluded.

## 1. Purpose

Make the Concierge Station the single owner-facing administration surface for the Clone. The Station coordinates the gate control plane, license issuance, permission assignment, capability entitlements, operational evidence, and security response. This consolidates administration without replacing the subsystem that owns an individual security decision.

“Master Controller” in this document means the Concierge Station's Clone-scoped controller. It does not mean the suspended Master Concierge or authorize changes to it.

## 2. Core architecture

1. **Concierge Station UI** — one authenticated owner workspace for system overview, gate status/actions, member lookup, license issuance/status changes, permission packages, audit and incident review.
2. **Master Controller / orchestrator** — validates actor, scope, requested action, dependencies and policy; routes only allow-listed commands to the owning subsystem; reads back the resulting state.
3. **Gate registry** — source of truth for gate ID, owning subsystem, gate class, supported states/actions, scope, prerequisites, base/optional classification, evidence, dependencies and rollback.
4. **Subsystem actuator adapters** — narrow typed adapters. A controller never writes directly around the Librarian, database boundary, sandbox, member commercial service, or other authoritative subsystem.
5. **Entitlement and license service** — records member license, product/package, permission set, effective dates, expiry, suspension/revocation and approval evidence.
6. **Authorization policy** — checks identity, tenant/member scope, resource, action, license entitlement, explicit consent and safety policy on every protected operation.
7. **Audit and evidence ledger** — actor, action, target, previous/requested/resulting state, reason, approval reference, correlation ID, timestamp, read-back evidence and failure/rollback outcome.
8. **Security containment** — rapid revocation and isolation of the affected session, token, connector, agent or service; preserves evidence and verifies containment.

## 3. Standard three-state actuator contract

Every **operator-actuated gate** must expose the same three logical states through its own master switch:

- `NORMAL_OPERATIONAL` — normal baseline policy is active. The gate is functioning in its ordinary approved configuration; this does not mean unrestricted access.
- `OPEN` — an explicitly authorized, latched override is active. It remains OPEN until the Master Control Switch explicitly issues `NORMAL_OPERATIONAL`; no timer or test-window expiry may release it. The command requires a purpose, actor, scope, prerequisite checks and subsystem read-back.
- `CLOSED` — the controlled operation is denied/disabled and existing access paths are revoked or invalidated where applicable.

State changes are requested through the Station and executed by the owning subsystem. The Station must not report a state change as successful until the owner adapter confirms it by read-back.

**Not every registry item is an actuator.** Readiness checks, evidence/admission decisions, rights reviews, backup/restore proof and network-enforcement attestations are read-only controls. They can report `NORMAL_OPERATIONAL`, `OPEN`, or `CLOSED` only if their real subsystem provides a safe actuator; otherwise they remain `READY`, `BLOCKED`, `UNKNOWN`, or `UNVERIFIED` and must never gain a manual PASS/override button. This preserves the rule that evidence cannot be manufactured by a switch.

The global master control coordinates requests but cannot force an unsafe gate open, override local authority, or silently change an external gate. Emergency containment may request closure/revocation; the owning subsystem must confirm it.

## 4. Base functionality versus optional capabilities

The system must determine classification from source inventory, runtime evidence, dependency mapping and controlled tests — not from assumptions or product labels.

- **Base operational capability:** minimum identity, Concierge interaction, core routing, data integrity, audit, recovery, and required security functions. It remains available independent of paid upgrades.
- **Optional capability:** separable feature package that can be enabled/disabled without removing or degrading base operations.
- **Mandatory security control:** independent safety policy that applies to both base and optional capabilities and cannot be bypassed by subscription, owner convenience, or a global switch.

For each candidate optional feature, record its dependencies and test that disabling it leaves the base service healthy. If base service fails, the feature is not yet safely separable and must not be sold or switched off as an add-on.

## 5. Licensing and permissions at the Station

The Station is the owner-facing place to find a member and administer licenses. It may call the existing trusted `member_commercial` workflows for license assignment and status changes. The member license carries an explicit permission set and effective/expiry terms.

The following are separate checks, not synonyms:

- **Identity:** who is making the request.
- **License:** which package or product is assigned and its status/term.
- **Permission:** which named action/resource is authorized.
- **Consent:** whether the member approved the particular data use, external model processing, or project change.
- **Safety:** whether security, isolation, rights, and subsystem prerequisites permit execution.

A capability activates only when all applicable checks pass. Payment status alone must never open a security gate. Billing can inform entitlement only through a verified, trusted billing workflow. No payment collection, Stripe activation, payout, spending, or paid service is authorized by this architecture change.

Base license and baseline permissions must remain intact when an optional license expires, is suspended, or is revoked. Revocation should invalidate relevant sessions/capability caches promptly and be read-back verified. Owner-issued grants require a named approver and approval reference; never accept caller-supplied owner identity.

## 6. Security response and containment

When suspicious activity is detected, the controller may coordinate a containment request: close the affected actuator, revoke sessions/tokens, suspend the affected member or agent grant, isolate the affected connector/service, preserve logs, and verify that the old access path no longer works. Do not shut down unrelated base services unless isolation cannot otherwise contain the threat. A controller compromise must not be able to bypass independent subsystem authorization.

## 7. Classification and evidence workflow

For every discovered control:

1. Inventory its source module, route, UI, database state, worker and real enforcement point.
2. Classify it as actuator, readiness preflight, evidence/admission, permission boundary, or enforcement control.
3. Identify the subsystem owner and all dependencies.
4. Determine whether it is base, optional, or mandatory security using dependency evidence.
5. Map the three-state contract only where a real safe actuator exists.
6. Implement a typed adapter and Station presentation; reject unknown gate IDs/actions.
7. Test normal/open/closed transitions, latched-state persistence, explicit release, license expiry, revocation, denial, restart, race conditions, read-back and rollback using isolated fixtures.
8. Verify disabling optional functionality leaves base tests green.
9. Record exact commit, test run, evidence, blockers and rollback. Do not claim operational completion from source presence or mocks alone.

## 8. Existing source reuse and current gaps

- `clone_gate_control_plane.py` already contains a Clone-only gate inventory, status collection and narrow dispatch for the Librarian Connection Checker and internal test window.
- `librarian_connection_checker.py` remains authoritative for the Librarian session gate.
- `clone_supervisor_runtime.py` and `clone_supervisor_store.py` provide the in-progress internal test-window foundation; its migration remains unapplied and live acceptance remains blocked.
- `member_commercial.py` already supports baseline license provisioning, license grant/status changes, permission lists and effective/expiry dates.
- `app.py` now exposes a Clone-only Concierge Station GET/action facade with same-origin HTTPS, authenticated owner, rate limits and strict dispatch.
- `concierge_station_controller.py` coordinates gate and license requests, delegates to the existing subsystem authorities, and requires license/gate read-back.
- `owner-console.html` now presents gate controls and member license/permission administration in one Concierge Station workspace; UI requests are routed through the Station facade.
- This is source integration only until exact-head CI and independent runtime acceptance are complete.
- External connector grant enforcement, actual network-egress proof, backup/restore acceptance, exact runtime acceptance and exhaustive gate inventory remain open.

## 9. Non-negotiable boundaries

- Clone branch only; no Master, main, production, live deployment or public testing.
- No live gate opening, database migration, Matrix write, credential change, network-egress enablement, payment, purchase or paid commitment without separate explicit approval.
- No generic override endpoint; no manual PASS for evidence gates.
- Unknown state fails closed; successful actuation requires owner-subsystem read-back.
- Preserve rollback and append-only audit evidence.
- A task closes only after implementation, focused tests, regression tests, exact-head CI and independent verification of the real enforcement point.

## 10. Ordered implementation plan

A. Reconcile the existing gate registry with the three-state actuator contract and distinguish actuator gates from read-only evidence controls.  
B. Rework the Station into the single owner-facing control hub, preserving subsystem authority and Clone-only route checks. (Source facade and Station UI are now authored; exact-head acceptance pending.)  
C. Integrate member search/commercial read, license assignment, suspension/revocation and permission-set display into the Station using existing trusted APIs. (UI and facade are now authored; exact-head acceptance pending.)  
D. Add evidence-backed base/optional/security classification and dependency mapping; do not auto-classify from names.  
E. Add entitlement evaluation as a separate policy layer; no payment provider or automatic billing integration in this phase.  
F. Add verified containment workflows for session/token/connector/agent isolation, without one global kill switch that can damage unrelated base functions.  
G. Add deterministic three-state, authorization, entitlement, dependency, revocation, containment, restart, concurrency, rollback and Clone-isolation tests.  
H. Run exact-head CI and independent isolated acceptance; keep every unverified runtime dependency explicitly blocked.

**Disposition:** Replanned architecture recorded. Existing controller and licensing code are foundations, not proof that the integrated Station is complete.

## 11. Verification checkpoint — 2026-12-11

- Station facade, owner console wiring, and license read/write delegation are present on the isolated branch.
- Exact tested source head: `e619901e2adb91b2c26caacad4ddf1c3196f8a6e`.
- GitHub Actions run #9949 (run ID `48852204783`) completed SUCCESS: Python compile passed; full regression `1,676 tests`, `0 failures`, `40 skipped`.
- A prior run #9948 exposed a stale source-contract assertion that still expected the old direct license endpoints. The test was corrected to require the new central Station facade. The corrected exact-head run #9949 passed.
- This is source/CI verification only. The UI has not been deployed or exercised against a live Clone session; no member license was issued, no gate was opened, and no production or Master action occurred.
- The standardized three-state actuator transitions, evidence-backed base/optional classification, entitlement propagation, and incident-containment acceptance remain open.


## 12. Shared gate-controller framework — implementation checkpoint

The reusable controller framework is now implemented in `concierge_gate_contract.py` and wired through the Concierge Station action dispatcher.

### Common master-switch contract
Every registered operator-actuated gate adapter must implement exactly these three states:
- `NORMAL_OPERATIONAL` — restore the subsystem's approved ordinary operating policy.
- `OPEN` — latch the authorized override until explicit `NORMAL_OPERATIONAL` release; requires owner identity, purpose, approval reference, prerequisite checks and subsystem read-back. Timed internal test-window expiry is separate and cannot release this gate state.
- `CLOSED` — deny the controlled operation through the owning subsystem and verify the resulting state.

An adapter that implements only one or two states is rejected at registration. Unknown gate IDs, unsupported states, missing approvals, timer-based gate release requests, non-owner actors, audit failures and read-back mismatches fail closed. The Station does not fabricate a gate state or silently substitute one state for another.

### Central Station integration
- The Station has one universal three-state control panel.
- It lists only real adapters registered by their owning subsystem; the controls remain disabled while no compliant adapter is registered.
- The panel routes all requests through the Station facade and the common contract.
- The canonical gate inventory exposes required states, adapter registration status, capability classification and evidence status.
- Existing legacy gate controls remain delegated to their owning subsystems until those subsystems are individually migrated and tested against the common contract. No false three-state compliance is claimed.

### Capability and entitlement separation
The shared policy distinguishes `BASE`, `OPTIONAL`, `MANDATORY_SECURITY` and `UNCLASSIFIED`.
- Base functionality does not depend on a paid license.
- Optional functionality requires identity, active license, named permission, applicable consent and safety approval.
- Mandatory security is never disabled by licensing and remains required regardless of payment status.
- Unclassified capabilities fail closed for entitlement decisions and stay unclassified until evidence is recorded.
- Classification requires a traceable evidence reference and dependency list; no classification is inferred from a feature name.

### Source-level acceptance
The new tests cover all three transitions, strict adapter registration, owner denial, latched OPEN and explicit-release requirements, audit/read-back failure, evidence-backed classification, base-function preservation, optional entitlement checks, mandatory-security invariance, Station dispatch and UI wiring.

### Explicit remaining work
This completes the reusable controller foundation, not the gate inventory itself. The two current legacy actuators (Librarian Checker and internal test window) are still marked `adapter_pending` for the standardized three-state contract. They must be migrated one at a time by the owner subsystem. All other discovered controls must be inventoried and classified from source/dependency/runtime evidence. The supervisor database migration remains unapplied, and no live Clone acceptance or deployment has occurred.


### Exact-head verification — 2026-12-11

- Tested source head: `8757b160710523ea5b3297ba8de567cf129672bf`.
- GitHub Actions run #9973 / `48856046125`: **SUCCESS**.
- `python -m compileall -q .`: PASS.
- Full regression: **1,691 tests, 0 failures, 40 skipped**.
- This exact head includes the common three-state framework, latched OPEN/CLOSED overrides and explicit handback, serialized per-gate state transitions, Station universal controls, stale-control fail-safe behavior, and the new focused tests.
- No application source changes followed this tested head at the time of this record; subsequent updates are documentation only.
- This is source/CI acceptance. No live gate adapter has been registered, no gate was opened/closed, and no runtime database migration or deployment occurred.


## Physical site gate inventory integration — 2026-12-11

The Station's canonical gate inventory now also includes the physical site assets as a separate control domain:

- `GATE-0001` through `GATE-0037`: baseline physical/program gate placeholders.
- `OUTSIDE-ACCESS-CONTROL`: separate outside access boundary; it is not numbered as one of the 37 baseline gates.
- Desired/default state for the outside access boundary is CLOSED. Actual state is UNKNOWN until a verified feedback adapter is commissioned.
- None of these physical entries has a registered three-state actuator. The Station displays them as `adapter_pending`; no OPEN/CLOSE action is enabled.
- The physical ID constants are owned by `clone_gate_control_plane.py`. The `gate_control_protocol.py` simulation harness imports those constants rather than maintaining a second ID list.
- The `/gate-control` page is a separate simulation-only commissioning harness. It does not provide physical feedback, a hardware driver, or a certified safety interlock.

Keep three gate concepts distinct:
1. **Physical outside access gate:** site boundary asset; remains desired CLOSED / actual UNKNOWN until qualified commissioning.
2. **Librarian Connection Checker gate:** digital external-source session gate; owner-operated through the Librarian after Clone DB isolation, scanner and Matrix preflights. It does not operate the physical gate.
3. **Clone internal test-window supervisor:** bounded software test window with durable state/migration and independent recovery. It does not open or control the Librarian or physical outside gate.

No migration has been applied, no physical adapter has been registered, and no runtime/physical acceptance is claimed.


## Outside access gate final-exploration lock

The physical `OUTSIDE-ACCESS-CONTROL` gate is not allowed to use the Librarian Connection Checker session gate or the Clone internal supervisor test window as its authorization source. It remains desired CLOSED / actual UNKNOWN until its own qualified feedback and actuator adapter are commissioned. Any future actuator registration must set `requires_exploration_window=True`; the shared three-state contract rejects OPEN unless a separate, independent physical final-exploration-window authorizer approves the exact Gate ID and owner approval reference. The default authorizer is deny-all. No such physical window authority or hardware adapter is currently registered, so no physical OPEN command can succeed. The authorization window may be time-bounded, but it only authorizes the OPEN command; it must not automatically close or release the gate. The gate remains latched until the Master Control Switch explicitly issues NORMAL_OPERATIONAL. Interlocks and state read-back remain mandatory.


## Durable gate state and audit integration

The shared three-state actuator contract is now wired to `clone_gate_state_store.py` for persistent gate events and last verified state. Registration requires a readable Clone gate-state migration, reconciles persisted state against actual adapter read-back, and records the initial state before accepting the adapter. Verified transitions persist state and audit in one transaction. If a post-transition audit/read-back fails, the adapter is driven to its declared safe state and that state is verified; failure to verify the safe state is a hard error. The outside access gate is constrained to CLOSED as its safe state, a separate, owner-authorized exploration approval for the OPEN command; the gate remains latched until explicit NORMAL_OPERATIONAL release, and a separate final-exploration-window authorization. The migration is source-only and unapplied; therefore no physical adapter can currently register or operate.
