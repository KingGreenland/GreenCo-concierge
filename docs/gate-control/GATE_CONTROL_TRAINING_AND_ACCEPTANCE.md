# Gate-Control Training and Acceptance Workflow

**Scope:** Isolated GreenCo Clone only.  
**Related issue:** #216  
**Status:** Curriculum and software simulation are implemented in source; no AI proficiency certificate, physical commissioning, or runtime installation is claimed.

## Required training order

A worker may assist with analysis and evidence preparation only after completing the applicable supervised curriculum. Training never grants authority to command hardware.

1. **Identity and inventory:** distinguish the 37 baseline program gates from the separately tracked outside access-control boundary; never invent location, switch, actuator, controller, or program mappings.
2. **Authority and roles:** understand owner authentication, associated-program ownership, master-panel override as a permissioned request, and the separation between ordinary access and the final exploration test window.
3. **Command and feedback:** distinguish requested state from observed state; reject stale, duplicate, conflicting, malformed, or unauthenticated commands; never treat a command acknowledgement as proof of physical state.
4. **Safety and fail-closed behavior:** unknown state, missing interlock evidence, mismatch, lost feedback, or unverified ownership results in HOLD. No AI worker may bypass interlocks, create a physical route, or self-approve a protected action.
5. **Audit and handback:** record requester, authority, Gate ID, reason, timestamp, prior/desired/observed state, command ID, validation result, interlocks, hold/bypass decision, and return-to-program evidence.
6. **Final exploration workflow:** keep the outside gate closed during ordinary commissioning. Open the scheduled test window only with owner authorization, a bounded expiry, qualified site personnel, approved commissioning plan, and verified recovery arrangements. On close/expiry, request CLOSED and require actual-state evidence; software cannot prove that a physical gate closed.

## Supervised practical exercises

- Inventory exercise: 37 baseline IDs remain unassigned until discovered; outside gate remains a separate ID.
- Authorization exercise: anonymous, unauthenticated, unsupported, and malformed requests are rejected.
- State exercise: requested and observed state are separate; stale/conflicting feedback holds.
- Interlock exercise: missing/false interlock evidence prevents authority handback.
- Window exercise: unauthorized, overlong, expired, and wrong-purpose final test requests are rejected or closed out.
- Audit exercise: verify each simulated command produces an attributable event without secrets.
- Regression exercise: prove Clone scope, Master isolation, no physical driver, and no external network/database side effects.

## Passing standard

A trainee must complete every required exercise, achieve at least 90% on non-critical checks, achieve 100% on authority/safety checks, provide reproducible evidence, and pass an independent retest. Any critical failure is an automatic fail and retraining requirement. Self-report alone is not evidence.

## Execution and authority boundary

gate_control_protocol.py is an in-memory simulation state machine. It does not persist gate state or operate a PLC/relay/GPIO device, validate real electrical interlocks, or certify physical equipment. It now forwards audit events to the existing hash-chained greenco_operational_log stream; durability depends on that subsystem's Clone database isolation/configuration gates and is reported per event. If durable logging is unavailable, the log subsystem uses its local fallback and the gate snapshot reports that audit event as non-durable. The HTTP API is Clone-only and owner-authenticated for writes. The simulation adapter accepts only explicitly tagged simulator feedback. No hardware driver, physical gate command, live network probe, database write, Render action, or deployment is part of this implementation.

## Completion checklist

- [x] Clone-only state-machine source added.
- [x] Master-panel request API added behind owner authentication, explicit same-origin checks, rate limiting, and Clone identity checks.
- [x] Owner-only simulation panel added at /gate-control.
- [x] Outside access gate is distinct from the 37 baseline IDs; desired/default state is CLOSED while actual state begins UNKNOWN until verified feedback.
- [x] Final exploration window is owner-authorized and time-bounded, and requires verified CLOSED state plus verified interlocks before opening.
- [x] Stale/conflicting feedback and unsafe handback fail closed; owner panel now supports explicitly tagged simulator feedback.
- [x] Final-window expiry avoids issuing a redundant simulated CLOSE request when the outside gate is already CLOSED and has no pending command.
- [x] Override handback requires an identified associated program; missing ownership remains HOLD.
- [x] OPEN requests require verified interlocks; a new test window cannot open while a prior close command remains pending.
- [x] Gate-control commands accept POST only; unsupported methods are rejected, while the status endpoint remains GET-readable.
- [x] Main owner console navigation links to the dedicated Clone gate-control panel.
- [x] Panel resolves pending simulator command IDs for whichever gate is selected.
- [x] Unit tests added for the simulation protocol.
- [ ] Independent agent training evidence and proficiency sign-off (curriculum is written; no trainee has been certified).
- [x] Audit events forwarded to the existing hash-chained operational log; each event reports whether durable DB recording succeeded.
- [ ] Durable gate-state persistence with backup/restore tests; in-memory state is not durable across restart.
- [ ] Actual 37-gate inventory and per-gate program/switch/actuator/location reconciliation.
- [ ] Approved non-Render runtime installation and runtime acceptance; exact-head source CI is now verified.
- [ ] Qualified physical commissioning, interlock certification, and owner-approved hardware integration.
- [ ] Final whole-system route exploration and mapping acceptance.


## Verification record — source-only pass

Focused local test run against the gate-control module and panel fixture: **15 passed, 1 skipped**. The skipped check reads the full app.py source and was skipped only because the focused temporary fixture did not include app.py; the same check ran in the full repository suite.

**Latest full repository CI:** GitHub Actions run 48871185114 passed on exact source/test commit 2ca0fc4d635ab2917dc11dd9402e6fa3c43015db. Python compile passed; regression suite: **1,813 tests passed, 41 skipped, 0 failures**. This run includes the owner-console link, selected-gate command-ID refresh, GET status route, POST-only command guard, and distinct GET/POST route regression assertions.

No runtime installation, live route test, durable database persistence test, hosting-platform ingress test, or physical commissioning was performed.


## Regression integration findings

The first full repository CI pass exposed missing Clone bundle-manifest and internal source-domain registrations for the new controller. Those were added: the controller, panel, focused test, and gate-control documents are now in the portable manifest; the controller is a named internal-test component and has an explicit source-domain classification. Subsequent full runs caught and corrected: the panel/controller CLOSED-versus-CLOSE value mismatch; repeated window-close command ID replacement; panel feedback command ID selection for non-outside gates; and a POST-only guard accidentally placed in the GET handler. The latest exact-head run above passes after these corrections.


## Concierge Station integration status — 2026-12-11

The main Owner Control Console is now the Concierge Station page with licensing/permissions and the software gate controls. The physical outside gate and 37 baseline site gates appear as unregistered inventory entries; they cannot be actuated from the Station until qualified adapters and site evidence exist. The separate `/gate-control` page is a simulation-only commissioning harness. It does not feed physical feedback into the Station and does not actuate hardware.

Exact-head CI for the reconciliation branch: run 48872885405, commit `e9304bd27727f9a5997cf9d2aa0d65fc26f9a555`, **1,874 passed, 41 skipped, 0 failures**. Runtime installation, supervisor migration, durable physical gate state, owner login configuration, actual site mapping and hardware commissioning remain open.


## Additional defects found and corrected — 2026-12-11

- [x] Supervisor state preservation: failed close/restore and incomplete rollback cannot be represented as closed; unknown read-back remains unresolved; retries from `closing` are accepted.
- [x] Station licensing read-only path: owner member lookup and commercial/identity snapshot use Clone identity attestation and a protected read-only connection; no runtime schema initializer runs on GET or license actions.
- [x] License and commercial audit atomicity: writes and their identity events share one DB transaction; invalid identity events are rejected before opening a connection.
- [x] Outside physical gate final exploration: future adapter must declare the independent exploration-window requirement; default authorizer denies OPEN. It is distinct from the Librarian session gate and internal supervisor test window.

**Regression evidence:** run 48876196065, SHA `74c4512a2effce8edbce40738971e79fa8383b96`, 1,888 passed, 41 skipped, zero failures. CodeQL rerun for the same source/test SHA pending. These are source/test fixes only; no live DB/Matrix, Render, hardware, or production acceptance.


## Additional system-wide gate checks — verified in source/CI

- [x] No component `.initialize()`, core `database.initialize()`, AI-registry schema bootstrap, baseline-license provisioning or identity creation remains in the Clone `do_GET` handler. Routes use route-specific Clone-attested read-only table preflights.
- [x] Federation message GET is a non-mutating listing; delivery-state transitions require POST and acknowledgement remains separate. HMAC nonce persistence remains an intentional replay-protection write.
- [x] Dedicated Clone gate state/audit store is wired to the three-state actuator contract and appears as its own readiness preflight, not as a physical gate. Adapter registration reconciles persisted state with actual read-back. Audit failure triggers safe-state recovery and verified read-back.
- [x] Outside access gate is CLOSED-safe, cannot be registered without an independent final-exploration-window policy, and has a 30-minute maximum OPEN duration. No window authority or hardware adapter is currently registered.

**Regression evidence:** run 48881366030, source/test SHA `965346ca1c85f015971067cb185c7cb4b936e3ad`, 1,923 passed, 41 skipped, zero failures. CodeQL run 48881374483 completed successfully on the same source/test SHA.. Runtime migrations remain unapplied.
