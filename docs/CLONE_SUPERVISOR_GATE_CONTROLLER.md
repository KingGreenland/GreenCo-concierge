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

A PostgreSQL-backed Clone-only store, atomic single-active-window index, runtime adapter, owner-console controls, and protected-diagnostics enforcement are now authored. The migration is present but intentionally unapplied. The actuator remains not operational until the migration is approved/applied to a separately attested Clone database, exact-head tests pass, and the required preflights (including connector-boundary and backup/restore evidence) pass. A private Clone-only expiry recovery worker is implemented. It starts only when the dedicated GREENCO_CLONE_RECOVERY_TOKEN is configured (minimum 32 characters), and the test-window preflight requires both the secret and a running worker. The worker can restore the internal window only after the Librarian gate is already closed; it cannot impersonate the owner or operate the Librarian gate. The secret is never returned or logged.

## Gate inventory

The canonical source inventory is in docs/CLONE_GATE_CONTROL_PLANE_INVENTORY.md and is exposed read-only through GET /api/admin/gate-control-plane. Current classes include owner identity, Clone DB isolation, Librarian Connection Checker, malware scanner, Matrix schema, quarantine/source-rights admission, internal test window, and network-egress enforcement.

A control shown in the inventory is not automatically operational. The status endpoint distinguishes ready, blocked, unknown, not operational and unverified states. The overall readiness indicator fails closed.

## Network egress is separate

A closed Checker session is not a network firewall. Actual outside-in egress denial must be proven at the Render/network enforcement point, including bypass attempts. The current repository work does not prove that enforcement. It remains explicitly unverified and is not operator-toggleable through this control plane.

## Audit and safety requirements

Every state-changing actuator must preserve the subsystem's durable audit event and actor identity. The central control plane may add correlation and summary evidence, but cannot replace the subsystem's audit log. Unknown state, failed read-back, missing isolation, unavailable scanner, schema failure, pending transfers, concurrent active session, or failed restore blocks the dependent operation.

No live Render or Matrix activation is part of source development. Do not apply migrations, alter environment variables, deploy, restart, enable egress, or operate Master/production as part of this feature without explicit separate approval.

## Current implementation status

- [x] Canonical gate inventory and typed classifications.
- [x] Read-only central status endpoint and Clone-only route.
- [x] Central dispatcher for explicitly allowed Librarian actuator actions.
- [x] Librarian owner actuator for OPEN/CLOSE with preflight, audit and read-back.
- [x] Clone-only owner actuator HTTP endpoint; legacy emergency-close route delegates to Librarian.
- [x] Supervisor scaffold changed to require owner-operated Librarian gate state; removed supervisor external-gate open/close calls.
- [x] Focused tests authored for actuator delegation and sequencing.
- [x] Durable PostgreSQL store, atomic reservation index, append-only event records, read-back state and migration authored (migration not applied).
- [x] Runtime adapter, owner-only start/end dispatch and protected-diagnostics window enforcement authored.
- [x] Private expiry recovery worker authored; disabled until a dedicated service secret is configured and the worker is confirmed running.
- [ ] Apply migration only after separate Clone DB isolation and backup/restore authorization; then test against disposable PostgreSQL and the isolated Clone.
- [ ] Configure the dedicated Clone recovery secret through the approved secure environment workflow; verify worker startup and expiry recovery on disposable PostgreSQL.
- [x] Owner console controls for Librarian OPEN/CLOSE and internal test-window START/END.
- [ ] Integrate any additional subsystem-owned actuators discovered in the full inventory; readiness/evidence gates remain non-toggleable.
- [x] Full regression and exact-head CI verification: run 48872885405 passed 1,874 tests, 41 skipped, zero failures.
- [ ] Independent DB isolation/backup-restore, private scanner and network-egress acceptance.
- [ ] Live Clone operational acceptance after explicit owner authorization.

**Disposition: IN PROGRESS.** Source commits and authored tests are not a claim that the full control system is complete or operational.


## Physical outside gate separation

The supervisor owns only the bounded internal Clone software test window. It does not open or close the Librarian external-source session gate and does not operate the physical `OUTSIDE-ACCESS-CONTROL` gate. The Librarian gate remains owner-operated through its own subsystem actuator; the physical gate remains a separate inventory entry with desired CLOSED / actual UNKNOWN and no registered hardware adapter. The physical simulation harness is not evidence of physical state.
