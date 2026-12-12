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
- [x] Strict literal-boolean owner authorization enforced by all four state-changing controller methods.
- [x] Malformed simulator feedback types and empty simulator identities rejected as validation errors.
- [x] Every baseline and outside-boundary gate record exposes unverified site identity, controller mapping, and its open acceptance checklist.
- [x] Diagnostic-first source audit reports each gate's missing evidence and Gate-ID-scoped remediation work-order ID; owner panel displays diagnostic status and unresolved defect count.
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


## Per-gate diagnostic audit

The owner panel's diagnostic column is a source-record completeness audit, not a physical diagnostic. It identifies missing location/label, program, switch, actuator, controller, communications, security, bypass, observed feedback, interlock, independent-review, commissioning, durable-state, and durable-audit evidence. Each unresolved gate receives a stable Gate-ID-scoped remediation work-order identifier. The diagnostic explicitly records that no physical inspection or actuation was performed. Do not change a gate to VERIFIED based on this source audit or on simulated feedback.

**Exact-head source verification:** commit `7e382a4794025c901403c046eafc03e4a56b8af3`, GitHub Actions run `48903773979`: compile passed; **1,829 tests passed, 41 skipped, 0 failures**. Runtime and physical acceptance remain open.


## Master-panel override program contract

Every override creates a command-correlated program_override_event addressed to the gate's associated program_id, with the affected function_id, reason, requester, target state, and required action RUN_FUNCTION_SPECIFIC_BYPASS_CHECK_OR_HOLD_FUNCTION. The associated program must acknowledge the exact current command and its own identity with either BYPASS_CHECK_PASSED (only with a positive boolean check) or FUNCTION_HELD / SAFETY_HOLD (with bypass not passed). Stale command IDs, wrong program IDs, invalid decisions, or missing acknowledgements are rejected. Owner authority cannot hand back control until state/feedback/interlocks are verified and the owning program has acknowledged. This is a source-level acknowledgement contract; actual program dispatch, per-gate program mapping, durable outbox delivery, and physical actuation are not yet verified.

The authorized bypass/recovery route matrix is maintained in MASTER_GATE_REGISTER.md. Physical egress, maintenance isolation, emergency access, and communications-loss routes require site-specific engineering and independent verification; software must not defeat life-safety interlocks.


The owner panel now exposes a same-origin, owner-authenticated dispatch action. It invokes only the registered in-process handler for the exact associated program identity. An unregistered handler leaves the event pending and blocks handback; a handler exception records a hold. The panel accepts a free-form affected function ID so each gate can target its own function. No owning-program handlers are yet registered in the live application and no per-gate program identities have been verified, so this is a tested integration hook, not a claim of end-to-end program connection.
