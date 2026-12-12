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

This is the software/control-plane inventory from the current feature-branch source review. It is distinct from the 37 physical-gate placeholders GATE-0001 through GATE-0037 in `docs/WORK_ORDER_216_PHYSICAL_GATE_REGISTER.md`; the external gate is tracked separately. Neither inventory may be substituted for the other. Software inventory exhaustiveness and physical identification are separate acceptance tasks.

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
| Internal Clone test window | `clone_supervisor_gate_controller.py`, `clone_supervisor_runtime.py` | Bounded owner-authorized window, grouped preflights, snapshot/restore, durable store and runtime adapter are authored | Separate subsystem lifecycle; runtime remains blocked until migration, backup/restore, recovery-principal and Clone acceptance prerequisites pass. |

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
- **Phase 1 — Shared control-plane contract:** implemented in source with typed states, owner authorization, action allowlists, correlation IDs, audit callbacks, readback verification and fail-closed compensation.
- **Phase 2 — Librarian administrative override:** implemented in source as a separate durable three-state override, registered to the Librarian subsystem and exposed through the Concierge Station owner console. The Librarian acknowledges the state before work and at guarded work boundaries.
- **Phase 3 — Internal test-window lifecycle:** the supervisor retains its separate bounded start/end lifecycle with durable storage, preflights and recovery, and now also has a three-state administrative override. CLOSED blocks new windows and only closes existing windows after the Librarian gate is confirmed closed.
- **Phase 4 — Remaining controls:** the source inventory classifies readiness, evidence/admission, permission-boundary and enforcement gates. They remain non-toggleable unless their owning module defines a safe, tested action.
- **Phase 5 — Acceptance:** source-level regression is passing on the current Clone branch. Database migration, restart/recovery acceptance, Clone-vs-Master isolation proof, and independent network-egress proof remain blocked pending their separate prerequisites. No live Render/Matrix activation until those prerequisites are met.

## Current disposition

**OPEN — source implementation is in place for two real three-state administrative override adapters, but operational acceptance is not complete.** The Librarian and Clone supervisor each have a registered durable adapter, owner-console dispatch, audit events and subsystem acknowledgment. The ordinary Connection Checker session and Clone supervisor test-window START/END remain separate subsystem lifecycle controls. The override migration is intentionally unapplied; restart recovery, live Clone database readback and network-egress enforcement have not been accepted. No live gate was opened, no external network access was enabled, and no Render, Matrix, Master, production, credential, database or paid resource was changed by this source-only work.


## Expanded source inventory (review pass 2)

A targeted source review of additional gate-bearing modules found these further controls. They are included in the live registry and deliberately remain non-toggleable unless the authoritative module already exposes a narrowly scoped action.

| Control / gate | Authority | Classification | Current control-plane treatment |
|---|---|---|---|
| Clone DB access | database.py | Readiness preflight | Requires Clone service ID, owner-configured host/name, DB isolation flag and connected database identity. No override. |
| Protected diagnostics | database.py / internal_test_database.py | Readiness preflight | Requires Clone identity and separate owner approval; read-only only. |
| Member external-integration grants | access_boundary.py | Permission boundary | Default-deny member/resource/action-specific grants, expiry, revocation and audit. Connector enforcement is explicitly still pending. |
| Creator-owned file access | greenco_file_access.py | Permission boundary | Verified identity, account ownership boundary, explicit ACL, step-up verification and owner approval for non-owner privileged changes. |
| Librarian content admission | greenco_librarian_admission.py | Evidence/admission | Scanner callback, bounded file rules, provenance/quality and human approval; no global pass switch. |
| AI evolution completion | greenco_ai_evolution_gate.py | Evidence/admission | Independent source/curriculum/domain/unit/integration/regression/security evidence and zero critical findings. |
| IP clearance / production release | database.py / ip_guard_service.py | Evidence/admission | Blocks release until rights route, ownership, confidentiality, public disclosure, counsel, independent review, implementation and creator approval are recorded. |
| Recovery eligibility | greenco_recovery.py / internal_recovery_controller.py | Evidence/admission | Validated clean artifact, isolation, health checks and explicit operator approval; decision layer does not execute recovery. |
| Generated-code sandbox | sandbox_runner.py | Readiness preflight | Disabled by default; requires explicit sandbox group, compatible SDK/runtime, deny-all egress, owner authentication and per-run approval. |
| Agent work-order approval | coordinator_work_orders.py / greenco_clone_control.py | Evidence/admission | Allow-listed Clone adapters and owner approval; queueing is not execution authority. |

### Registry status semantics

The control-plane status endpoint returns a row for each gate with its authority, classification, allowed actions, state, readiness flag and blockers. Readiness checks are not action buttons. Evidence/admission controls are reported as policy/evidence states and cannot be forced to PASS. Permission boundaries do not receive a central override.

The member external-integration registry currently reports connector enforcement pending; this must remain blocked until every connector operation is shown to call the grant check immediately before use. The network-egress enforcement item remains unverified until a separate enforcement-point test proves deny-all behavior and bypass resistance. The internal test-window store, migration, runtime adapter and owner-console controls are authored. Disposable PostgreSQL 18 acceptance now passes for the shared override migration and gate-store transitions. The live system remains non-operational until the migration is separately authorized and applied to the independently attested Clone database and its live preflight evidence passes. Backup/restore is currently unverified, the member connector enforcement boundary remains incomplete, and a separate recovery principal is not configured.

### Owner console

The Clone owner console now contains a Gate Control section:
- refreshes the central read-only inventory;
- displays the Librarian gate state and session list;
- enables NORMAL_OPERATIONAL and CLOSED only when a real adapter is registered and its durable store is ready; OPEN remains disabled until the subsystem-specific preflights pass;
- allows the authenticated owner to set the Librarian and Clone supervisor administrative overrides to NORMAL_OPERATIONAL, OPEN (bounded expiry), or CLOSED with an approval reference;
- keeps the ordinary Connection Checker session OPEN/CLOSE and supervisor test-window START/END lifecycles separate from their administrative overrides;
- allows the owner to start a bounded 1–30 minute internal test window only after the Librarian gate is confirmed open and all preflights pass;
- allows the owner to end the internal window only after the Librarian gate is confirmed closed;
- displays blocked pending-transfer close outcomes without claiming closure.

The console does not expose manual toggles for scanner, Matrix, DB isolation, IP, recovery, evolution, file-access, member permission, or network-enforcement gates. Those require evidence or their own authoritative workflows.


## Supervisor persistence and migration boundary

The Clone supervisor store uses two new tables and a partial unique index that atomically permits only one active/opening/closing/failed window at a time. State changes and actor-attributed events are durable. Runtime schema creation is disabled; the migration is source-only and must not be applied until the Clone database identity and backup/restore are independently verified and the owner separately authorizes the migration.

The runtime adapter fails closed when the migration or unique index is absent. Protected read-only diagnostics now require an active supervisor test window both at the route and function boundary. Expiry recovery is implemented but disabled until a dedicated service secret is configured and the private worker is confirmed running. It cannot reuse the owner's identity or close the Librarian gate.

The test-window preflights include owner identity, Clone database and Matrix isolation, data/agent permission boundaries, scanner/quarantine and protected-diagnostics approval, audit readiness, and independent backup/restore verification. The backup/restore preflight currently blocks activation.

## Three-state administrative override — implementation status

The Librarian and Clone supervisor each have a separate owner administrative override, distinct from their subsystem lifecycle controls:

- `NORMAL_OPERATIONAL`: releases the administrative override; the owning program resumes its normal authority.
- `OPEN`: permits the bounded subsystem workflow until its required expiry. Librarian OPEN requires Clone isolation, scanner, Checker and Matrix schema readiness. Supervisor OPEN additionally requires its recovery principal/worker and independently verified backup/restore, and the Librarian gate must be open before a test window starts. Neither OPEN state bypasses quarantine, provenance, rights, or remaining supervisor preflights.
- `CLOSED`: the owning program acknowledges the override. The Librarian refuses to start or continue guarded batch work at the next boundary. The supervisor refuses new test windows and closes existing windows only after the Librarian gate is confirmed closed.

The implementation is in `clone_gate_override_store.py`, `librarian_connection_checker.py`, `clone_supervisor_runtime.py`, and `concierge_gate_contract.py`. Both adapters use the same durable state and event tables defined in `migrations/20261212_clone_gate_overrides.sql`. The owner console's universal three-state controls dispatch through the Concierge Station. The ordinary Connection Checker session OPEN/CLOSE and supervisor test-window START/END actions remain separate, subsystem-owned lifecycles.

**Deployment remains blocked:** disposable PostgreSQL 18 acceptance passed (run `48967296501`, exact source commit `466518eaa58288045a0535024d9046872f356e4d`) for migration repeatability, state transitions, concurrent updates, expiry reset, audit and constraints. The migration is intentionally unapplied to live resources. Until Clone-vs-Master database identity and backup/restore are independently verified and the owner separately authorizes migration to the isolated Clone database, live runtime persistence, restart recovery, and live state acknowledgment remain unverified. No live gate has been actuated as part of this source-only work.
