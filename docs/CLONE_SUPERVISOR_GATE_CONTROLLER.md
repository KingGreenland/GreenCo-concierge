# Clone Supervisor Gate Controller

**Classification:** Clone internal testing feature only.  
**Scope:** isolated Clone feature branch; never Master or production.  
**Authority:** owner-authenticated Clone control plane; subsystem-owned gates remain authoritative.

## Operating model

There is one central Clone Gate Control Plane. It inventories controls, reports state, and dispatches only explicitly allowed actions to the subsystem that owns each gate. It does not bypass permissions or convert readiness checks into operator toggles.

The central registry distinguishes:
- **Owner actuators:** explicit actions delegated to an authoritative subsystem.
- **Readiness preflights:** read-only checks; never manually overridden.
- **Evidence/admission controls:** decisions based on source, scanner, provenance, rights and review evidence.
- **Enforcement controls:** actual security enforcement points requiring independent verification.

## Owner-operated Librarian gate

The Librarian owns the existing Connection Checker session gate. The owner operates it through:

- POST /api/admin/gate-control-plane/actuate
- gate_id=librarian_connection_checker
- action=open with a bounded purpose, or action=close with a session_id.

The route is Clone-only, same-origin, HTTPS-only, rate-limited and requires a valid signed owner session. The Librarian module independently checks the exact configured owner allowlist. It then checks Clone database isolation and Checker schema. OPEN additionally requires malware scanner self-test and Matrix schema readiness. It delegates to the existing connection_checker_store lifecycle and reads back the resulting state before reporting success.

CLOSE first seals the session so new transfers cannot be added. Existing requested/transferring downloads must reach terminal states before the session can close. If transfers remain pending, the actuator reports a blocked close; it does not claim success. When all transfers are terminal, the Librarian store's existing auto-close logic may close the sealed session, and the owner can verify closed state through the control-plane status endpoint.

This session gate controls the Librarian's bounded acquisition workflow. It does not enable arbitrary network access or prove network egress is denied.

## Internal Clone test window

The supervisor's job is separate from the Librarian gate:
1. Owner opens the Librarian gate through the owner actuator.
2. Supervisor verifies the Librarian gate is OPEN, runs every required preflight, takes a regular-mode snapshot and opens the bounded internal Clone test window.
3. Owner closes the Librarian gate through the Librarian actuator.
4. Supervisor verifies the Librarian gate is CLOSED before closing the internal test window and restoring regular mode.

The supervisor never opens or closes the Librarian gate. If it cannot verify that the Librarian gate is closed, it refuses to restore normal mode or report completion. Expiry recovery also waits for owner gate closure. A recovery identity cannot impersonate the owner or change the Librarian gate.

A PostgreSQL-backed Clone-only store, atomic single-active-window index, runtime adapter, owner-console controls, and protected-diagnostics enforcement are now authored. The migration is present but intentionally unapplied to any live database. Disposable PostgreSQL 18 CI acceptance now passes for migration repeatability, three-state persistence, concurrent transitions, expiry recovery, audit events, and invalid-expiry constraints. The actuator remains not operational on the live Clone until Clone-vs-Master identity and backup/restore are independently verified, the owner separately authorizes live migration, and the required preflights (including connector-boundary and recovery evidence) pass. A private Clone-only expiry recovery worker is implemented. It starts only when the dedicated GREENCO_CLONE_RECOVERY_TOKEN is configured (minimum 32 characters), and the test-window preflight requires both the secret and a running worker. The worker can restore the internal window only after the Librarian gate is already closed; it cannot impersonate the owner or operate the Librarian gate. The secret is never returned or logged.

## Gate inventory

The canonical source inventory is in docs/CLONE_GATE_CONTROL_PLANE_INVENTORY.md and is exposed read-only through GET /api/admin/gate-control-plane. Current classes include owner identity, Clone DB isolation, Librarian Connection Checker, malware scanner, Matrix schema, quarantine/source-rights admission, internal test window, and network-egress enforcement.

A control shown in the inventory is not automatically operational. The status endpoint distinguishes ready, blocked, unknown, not operational and unverified states. The overall readiness indicator fails closed.

## Network egress is separate

A closed Checker session is not a network firewall. Actual outside-in egress denial must be proven at the Render/network enforcement point, including bypass attempts. The current repository work does not prove that enforcement. It remains explicitly unverified and is not operator-toggleable through this control plane.

## Audit and safety requirements

Every state-changing actuator must preserve the subsystem's durable audit event and actor identity. The central control plane may add correlation and summary evidence, but cannot replace the subsystem's audit log. Unknown state, failed read-back, missing isolation, unavailable scanner, schema failure, pending transfers, concurrent active session, or failed restore blocks the dependent operation.

No live Render or Matrix activation is part of source development. Do not apply migrations, alter environment variables, deploy, restart, enable egress, or operate Master/production as part of this feature without explicit separate approval.

## Current implementation status

- [x] Canonical software gate inventory and typed control classifications; readiness, evidence/admission, permission and enforcement controls do not receive unsafe generic toggles.
- [x] Clone-only Concierge Station status and authenticated owner dispatch.
- [x] Shared three-state contract with owner authorization, bounded OPEN, durable audit, read-back and fail-closed behavior.
- [x] Librarian administrative override adapter for NORMAL_OPERATIONAL / OPEN / CLOSED; the Librarian acknowledges the state before work and at guarded work boundaries.
- [x] Clone supervisor administrative override adapter for NORMAL_OPERATIONAL / OPEN / CLOSED; CLOSED blocks new windows and coordinates safe closure only after the Librarian gate is confirmed closed.
- [x] Ordinary Connection Checker session OPEN/CLOSE and supervisor test-window START/END remain separate subsystem-owned lifecycles.
- [x] Durable override store and source-only migration authored; migration intentionally remains unapplied.
- [x] Owner console exposes the two real three-state adapters and disables OPEN until each subsystem's own preflights pass.
- [ ] Independently verify Clone-vs-Master database identity and backup/restore before any migration.
- [x] Run disposable PostgreSQL 18 migration, repeatability, three-state transition, concurrent-transition, expiry-reset, audit and expiry-constraint acceptance in isolated CI (run 48967296501, commit 466518eaa58288045a0535024d9046872f356e4d).
- [ ] Independently verify Clone-vs-Master database identity and backup/restore, obtain separate explicit authorization, then apply the migration only to the attested isolated Clone DB.
- [ ] Verify live Clone restart/recovery and owner-console persisted-state reflection after live migration and preflights are authorized.
- [ ] Verify live Clone persisted-state readback and owner-console reflection after the prior prerequisites pass.
- [ ] Configure and independently verify the dedicated Clone recovery principal/worker and private malware scanner; verify Matrix readiness in the isolated Clone runtime.
- [ ] Complete member external-connector grant enforcement at every connector operation.
- [ ] Independently prove network-egress deny enforcement and bypass resistance at the real enforcement point; the Checker session and administrative overrides do not prove this.
- [ ] Reconcile Work Order #216's 37 physical gate placeholders GATE-0001 through GATE-0037 one at a time, plus the separate outside-in gate. The durable register is `docs/WORK_ORDER_216_PHYSICAL_GATE_REGISTER.md`; all physical placeholders remain OPEN / UNIDENTIFIED until their location, controller/program, actuator, feedback, interlocks, override/hold, handback and independent test evidence are supplied.
- [ ] Complete the final 37-gate isolated diagnostic and owner closeout after each physical record passes.

**Disposition: SOURCE-ACCEPTED; DISPOSABLE POSTGRESQL ACCEPTANCE PASSED; LIVE AND PHYSICAL GATE PROJECT OPEN.** The 29-entry software control plane and the 37-entry physical-gate baseline are separate inventories. Two software administrative overrides are implemented and source-tested; two lifecycle controls remain subsystem-owned; the other 25 software entries remain read-only readiness, evidence/admission, permission or enforcement controls. Physical gate identification and live operational acceptance are not complete.
