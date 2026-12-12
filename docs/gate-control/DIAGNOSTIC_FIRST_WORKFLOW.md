# Diagnostic-First Gate Commissioning Workflow

**Scope:** Clone-only source and isolated test environment. Master/production remains untouched.  
**Control issue:** #216  
**Baseline:** GATE-0001 through GATE-0037, subject to reconciliation against discovered inventory.

## Operating sequence

1. Visit one gate and establish its actual identity/location. Assign or verify its unique Gate ID and label; register it in the Clone gate index.
2. Invoke diagnostics in the program that owns that gate. Do not manually test already identified and independently verified switch mappings.
3. Convert every program complaint into a Gate-ID-scoped work order: missing switch, actuator, channel, controller, interlock, feedback, ownership, permission, or route.
4. Repair only the owning program/configuration after checking its dependencies and preserving a rollback point.
5. Run the associated program's targeted tests. Confirm the switch-to-gate and gate-to-actuator associations are unique and exact, and confirm invalid/missing associations fail closed.
6. Where physical commissioning is authorized, a qualified person follows the approved site-specific isolation, lockout/tagout, and test procedure. Use a safe isolated fixture or simulation when those conditions are not established. Do not treat a software association as proof that hardware cannot energize an unintended actuator.
7. Record diagnostics, repair diff/commit, test evidence, reviewer and outcome. Mark the gate VERIFIED only after all acceptance checks pass. Otherwise leave it OPEN or BLOCKED with the exact next action.
8. Move to the next unverified gate. After the 37 baseline rows, reconcile any additional discovered gates and investigate missing/duplicate/orphaned records.
9. Run a whole-system diagnostic across all registered gates, including negative tests, interlock/fail-closed behavior, authority handback, fault recovery, audit logging, and cross-gate isolation.
10. Only after per-gate and system acceptance, inventory and rationalize bypasses/routes. Preserve safety and recovery paths; remove nothing until dependency analysis, rollback and regression evidence support it.

## Required diagnostic contract

Each program diagnostic should return a structured result containing: Gate ID; program/controller identity; timestamp and configuration revision; required dependencies; observed switch/channel/actuator mapping; interlock and feedback status; missing/invalid/conflicting items; recommended work-order identifier; severity; and evidence reference. A diagnostic must not silently create a physical control path or energize an actuator.

## Completion states

- `OPEN`: not yet fully implemented/tested/verified.
- `BLOCKED`: prerequisite or safe test condition missing; exact blocker recorded.
- `REPAIR REQUIRED`: diagnostic found a defect.
- `RETEST REQUIRED`: repair made but acceptance not yet established.
- `VERIFIED`: all stated checks pass with retrievable evidence and independent review where appropriate.

A queued task, code change, self-reported success, label, or simulated test alone is not completion of physical gate commissioning.


## Outside access-control gate exception

The outside access-control gate remains **physically CLOSED** during all individual gate commissioning, internal diagnostics, wiring checks, repairs, and routine tests. It is not an ordinary internal gate and must not be opened during routine per-gate work. Opening is permitted only within a specifically scheduled and authorized window for the final full-system exploration, integrated route test, and mapping exercise, with an approved safe commissioning plan, qualified personnel, verified interlocks and recovery arrangements, and a defined closeout. At the end of that window, return the gate to CLOSED, verify its actual state, and record the evidence. If safe prerequisites are absent, keep it closed and hold the test. “Leave the gate open” in per-gate tracking means leave its **commissioning work record OPEN**, not leave physical equipment open or energized.


## Master-panel override for outside access gate

Implement the authorized master-control-panel OPEN/CLOSE override in the outside gate's own associated control program. The master panel sends a request; the gate program is the enforcement point. It must authenticate the panel/requester, authorize the action and stated reason, validate interlocks and current state, reject stale/conflicting/unsafe commands, target only the identified gate, independently confirm actual state, and log requester/authority, reason, timestamp, prior/observed state, validation, result, and authority handback. This capability is required regardless of the gate's CLOSED-by-default policy. It does not authorize routine per-gate opening: the final full-system exploration still requires its scheduled authorized window. Separately authorized legitimate access must follow the explicit access-control policy and safety checks. Emergency access, if configured, must be narrowly scoped, logged, time-limited, and automatically expire. Do not claim implementation or physical verification until code and tests provide evidence.


## Master-panel access versus final exploration window

The master panel's owner-authenticated OPEN/CLOSE request is a control request, not direct hardware authority. The outside gate's owning program must validate the requester, purpose, current state, interlocks, and feedback before any real controller integration can be considered. A normal authorized access request is separate from the scheduled final full-system exploration window. The final exploration window is time-bounded and owner-authorized; expiry/close requests CLOSED and requires actual-state evidence. Missing/stale feedback or unverified interlocks hold the affected function. The current Clone API and controller are simulation-only and cannot operate a physical gate.


## Bypass route documentation requirement

Before accepting any gate as commissioned, reconcile its legitimate operating and recovery routes against the Authorized bypass and recovery route register in MASTER_GATE_REGISTER.md. Identify the exact source/destination, owning program, purpose, authorization, safety dependencies, expiry, monitoring, audit, and recovery. Missing route evidence is a blocker. Never document an authentication bypass or a way to defeat a physical safety interlock as an approved route.
