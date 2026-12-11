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
