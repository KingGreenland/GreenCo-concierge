# Concierge Station Master Controller Architecture

**Status:** REPLAN BASELINE — implementation in progress; not accepted or operational yet.  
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
- `OPEN` — a narrowly scoped, explicitly authorized allowance is active. It must have a purpose, actor, scope, expiry/limit, prerequisite checks and read-back.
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
7. Test normal/open/closed transitions, expiry, revocation, denial, restart, race conditions, read-back and rollback using isolated fixtures.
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
