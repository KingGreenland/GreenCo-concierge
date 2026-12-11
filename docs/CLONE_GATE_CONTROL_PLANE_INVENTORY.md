# Clone Gate Control Plane — Verified Inventory and Build Contract

**Scope:** isolated Clone Concierge only. This is an internal testing/control capability, not customer-facing functionality. Master, production, and the configured live Clone service are outside this source-only change.

## Purpose

Build one owner-facing control plane that discovers and reports every existing Clone safety gate, exposes only the actions that gate's owning subsystem actually supports, and records each request and verified state transition. The control plane coordinates existing controls; it does not replace them or grant a general bypass.

A gate is not complete because it appears in a dashboard. Each control must have:
- an identified authoritative owner/module;
- a documented state model and allowed transitions;
- an authenticated actor and narrowly scoped permission;
- a real actuator that delegates to the owning subsystem;
- durable audit evidence with actor, timestamp, requested action, observed result, and failure reason;
- fail-closed behavior when state is unknown or verification fails;
- isolated tests for allow, deny, failure, concurrency, restart/recovery, and cross-service isolation.

## Initial source-verified inventory

This is the initial inventory from the current feature-branch source review. It is deliberately not described as exhaustive until the remaining gate-bearing modules and routes are reviewed.

| Control / gate | Current authority | Current behavior found | Control-plane treatment |
|---|---|---|---|
| Owner identity | `owner_auth.py` | Google OIDC; signed, short-lived owner session; exact configured `OWNER_EMAILS` allowlist | Identity source for owner-only actions. Never expose a generic enable/disable toggle. |
| Clone service/database isolation | `librarian_connection_checker.verify_clone_database_isolation()` | Explicit Clone service ID, DB URL, host, database-name and resource attestation before Librarian DB work | Read-only preflight; no override. |
| Connection Checker session | `connection_checker_store.py`, invoked by `librarian_connection_checker.py` | Librarian batch calls `activate`, `seal`, transfer lifecycle, and auto-close; manual close refuses pending transfers | Existing Librarian-owned gate. Add an owner-authorized actuator that delegates to Librarian; do not write session tables directly or create a second gate. |
| Connection Checker admin route | `app.py` | Clone-only, same-origin, HTTPS, owner-session authenticated POST; currently accepts only `action=close` and labels it emergency-close-only | Extend only after the Librarian actuator contract and pending-transfer semantics are tested. |
| Malware scanner readiness | `connection_checker_fetch.py` / `artifact_security` | Scanner self-test is a prerequisite; missing/unhealthy scanner blocks Librarian batch | Readiness/preflight, not an owner bypass switch. |
| Quarantine and source admission | `connection_checker_fetch.py`, `greenco_librarian_admission.py`, `librarian_connection_checker.py` | Quarantine, scanner review, source provenance/rights checks, and pending human rights review | Owning subsystem retains decisions; control plane reports state and permitted review actions only. |
| Matrix schema/readiness | `greenco_knowledge_matrix.py` and Librarian integration | Read-only schema verification before bounded acquisition | Readiness/preflight; no schema mutation from the control plane. |
| AI evolution completion | `greenco_ai_evolution_gate.py` | Requires source, curriculum, domain, unit/integration/regression, security, and zero-critical-finding evidence | Evidence gate; cannot be manually marked passed. |
| Internal Clone test window | `clone_supervisor_gate_controller.py` | Current scaffold has bounded owner-authorized window, grouped preflights, snapshot/restore contract and fake-backend tests | Central supervisor actuator for the internal window. Durable backend and runtime adapters are not yet implemented. |

## Critical design correction

The current supervisor scaffold calls `force_close_external_source` before and after its internal test window. That conflicts with the owner's later direction that the existing Librarian gate is to be operated through an owner-authorized actuator. The design must not conflate:

1. the Librarian's Connection Checker session gate (the existing session lifecycle); and
2. actual network/egress enforcement (which is not proven by creating or closing a database session).

The control plane must not claim that closing a Connection Checker session proves network egress is blocked. Actual network-level deny/bypass verification remains a separate security acceptance item.

The current admin POST route is emergency-close-only. The Librarian batch itself opens sessions through its own workflow. A future owner actuator must call a Librarian-owned function, preserve all Librarian preflights, and verify the resulting session state. It must not call `connection_checker_store.activate` as an alternate control path from the HTTP handler.

## Owner actuator sequence for the Librarian gate

1. Owner signs in through the existing owner identity provider.
2. Owner requests OPEN through the Clone control plane.
3. The actuator calls a Librarian-owned operation; Librarian verifies Clone DB isolation, scanner readiness, Checker schema, Matrix schema, and no conflicting active session.
4. Librarian opens its existing session and records the authenticated owner actor and purpose. The control plane reports OPEN only after read-back confirms it.
5. The guarded internal Clone test window may be opened only after the required preflights and the expected Librarian gate state are confirmed.
6. When testing ends, the owner requests CLOSE through the same actuator.
7. Librarian applies its existing close rules. Pending-transfer behavior must be explicitly handled; an unconfirmed close is an unsafe state, not a success.
8. The supervisor restores regular Clone mode only after the Librarian gate is confirmed closed. If closure cannot be verified, block subsequent tests and preserve an unsafe/degraded state.
9. Audit every transition. No automatic owner impersonation, hidden open/close, Master route, production action, or live gate test during development.

## Build order

- **Phase 0 — Inventory:** enumerate every gate-bearing module, route, UI control, permission boundary and enforcement point; identify authority and state owner.
- **Phase 1 — Shared control-plane contract:** typed gate IDs, state/readiness/failure states, action allowlists, actor context, correlation IDs, audit contract and Clone-only enforcement.
- **Phase 2 — First actuator:** integrate the Librarian Connection Checker owner actuator into its existing gate; update admin route and owner UI only after backend tests pass.
- **Phase 3 — Internal test-window actuator:** connect the supervisor to durable Clone-only storage and real preflight adapters; remove the conflicting external-gate force-close behavior.
- **Phase 4 — Remaining controls:** add status and permitted actuators one subsystem at a time. Preflight/evidence gates remain non-toggleable unless their owner module explicitly defines a safe action.
- **Phase 5 — Acceptance:** focused tests, full regression, concurrency/restart/failure tests, exact-head CI, Clone-vs-Master isolation, and separate network-egress proof. No live Render/Matrix activation until the independent prerequisites are met.

## Current disposition

**OPEN — inventory and implementation are incomplete.** Source review confirms the existing Librarian session lifecycle and a Clone-only emergency-close endpoint, but does not yet provide a complete owner actuator, durable central registry/backend, exhaustive gate inventory, or operational acceptance. No live gate was opened, no external network access was enabled, and no Render, Matrix, Master, production, credential, database or paid resource was changed by this source review.
