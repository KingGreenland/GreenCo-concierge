# Clone Gate Register — Baseline 37

**Scope:** Clone Concierge only. Master/production is excluded and must remain untouched.  
**Control issue:** [#216](https://github.com/KingGreenland/GreenCo-concierge/issues/216)  
**Baseline:** 37 owner-reported gates. This is an initial tracking baseline, not evidence that 37 physical gates have been located or inspected.

## Status rules

- `NOT VISITED`: no verified inspection record exists.
- `VISITED`: Gate ID/location evidence recorded; associated program diagnostics not yet accepted.
- `REPAIR REQUIRED`: associated program reported a missing, invalid, conflicting, or unsafe dependency.
- `RETEST REQUIRED`: configuration changed; acceptance checks have not yet passed.
- `VERIFIED`: correct gate/program/switch/actuator association confirmed by approved isolated tests and independent evidence.
- `BLOCKED`: safe test path or required evidence is unavailable. Record the exact blocker.
- Every row remains **OPEN** until its acceptance evidence is recorded. Never infer a switch, actuator, location, or program association from numbering alone.

## Gate register

| Gate ID | Visit status | Switch mapping | Actuator mapping | Associated program | Work record |
|---|---|---|---|---|---|
| GATE-0001 | NOT VISITED | NOT ASSIGNED | NOT ASSIGNED | NOT ASSIGNED | OPEN |
| GATE-0002 | NOT VISITED | NOT ASSIGNED | NOT ASSIGNED | NOT ASSIGNED | OPEN |
| GATE-0003 | NOT VISITED | NOT ASSIGNED | NOT ASSIGNED | NOT ASSIGNED | OPEN |
| GATE-0004 | NOT VISITED | NOT ASSIGNED | NOT ASSIGNED | NOT ASSIGNED | OPEN |
| GATE-0005 | NOT VISITED | NOT ASSIGNED | NOT ASSIGNED | NOT ASSIGNED | OPEN |
| GATE-0006 | NOT VISITED | NOT ASSIGNED | NOT ASSIGNED | NOT ASSIGNED | OPEN |
| GATE-0007 | NOT VISITED | NOT ASSIGNED | NOT ASSIGNED | NOT ASSIGNED | OPEN |
| GATE-0008 | NOT VISITED | NOT ASSIGNED | NOT ASSIGNED | NOT ASSIGNED | OPEN |
| GATE-0009 | NOT VISITED | NOT ASSIGNED | NOT ASSIGNED | NOT ASSIGNED | OPEN |
| GATE-0010 | NOT VISITED | NOT ASSIGNED | NOT ASSIGNED | NOT ASSIGNED | OPEN |
| GATE-0011 | NOT VISITED | NOT ASSIGNED | NOT ASSIGNED | NOT ASSIGNED | OPEN |
| GATE-0012 | NOT VISITED | NOT ASSIGNED | NOT ASSIGNED | NOT ASSIGNED | OPEN |
| GATE-0013 | NOT VISITED | NOT ASSIGNED | NOT ASSIGNED | NOT ASSIGNED | OPEN |
| GATE-0014 | NOT VISITED | NOT ASSIGNED | NOT ASSIGNED | NOT ASSIGNED | OPEN |
| GATE-0015 | NOT VISITED | NOT ASSIGNED | NOT ASSIGNED | NOT ASSIGNED | OPEN |
| GATE-0016 | NOT VISITED | NOT ASSIGNED | NOT ASSIGNED | NOT ASSIGNED | OPEN |
| GATE-0017 | NOT VISITED | NOT ASSIGNED | NOT ASSIGNED | NOT ASSIGNED | OPEN |
| GATE-0018 | NOT VISITED | NOT ASSIGNED | NOT ASSIGNED | NOT ASSIGNED | OPEN |
| GATE-0019 | NOT VISITED | NOT ASSIGNED | NOT ASSIGNED | NOT ASSIGNED | OPEN |
| GATE-0020 | NOT VISITED | NOT ASSIGNED | NOT ASSIGNED | NOT ASSIGNED | OPEN |
| GATE-0021 | NOT VISITED | NOT ASSIGNED | NOT ASSIGNED | NOT ASSIGNED | OPEN |
| GATE-0022 | NOT VISITED | NOT ASSIGNED | NOT ASSIGNED | NOT ASSIGNED | OPEN |
| GATE-0023 | NOT VISITED | NOT ASSIGNED | NOT ASSIGNED | NOT ASSIGNED | OPEN |
| GATE-0024 | NOT VISITED | NOT ASSIGNED | NOT ASSIGNED | NOT ASSIGNED | OPEN |
| GATE-0025 | NOT VISITED | NOT ASSIGNED | NOT ASSIGNED | NOT ASSIGNED | OPEN |
| GATE-0026 | NOT VISITED | NOT ASSIGNED | NOT ASSIGNED | NOT ASSIGNED | OPEN |
| GATE-0027 | NOT VISITED | NOT ASSIGNED | NOT ASSIGNED | NOT ASSIGNED | OPEN |
| GATE-0028 | NOT VISITED | NOT ASSIGNED | NOT ASSIGNED | NOT ASSIGNED | OPEN |
| GATE-0029 | NOT VISITED | NOT ASSIGNED | NOT ASSIGNED | NOT ASSIGNED | OPEN |
| GATE-0030 | NOT VISITED | NOT ASSIGNED | NOT ASSIGNED | NOT ASSIGNED | OPEN |
| GATE-0031 | NOT VISITED | NOT ASSIGNED | NOT ASSIGNED | NOT ASSIGNED | OPEN |
| GATE-0032 | NOT VISITED | NOT ASSIGNED | NOT ASSIGNED | NOT ASSIGNED | OPEN |
| GATE-0033 | NOT VISITED | NOT ASSIGNED | NOT ASSIGNED | NOT ASSIGNED | OPEN |
| GATE-0034 | NOT VISITED | NOT ASSIGNED | NOT ASSIGNED | NOT ASSIGNED | OPEN |
| GATE-0035 | NOT VISITED | NOT ASSIGNED | NOT ASSIGNED | NOT ASSIGNED | OPEN |
| GATE-0036 | NOT VISITED | NOT ASSIGNED | NOT ASSIGNED | NOT ASSIGNED | OPEN |
| GATE-0037 | NOT VISITED | NOT ASSIGNED | NOT ASSIGNED | NOT ASSIGNED | OPEN |

## Required evidence per gate

Record the observed physical/virtual location, label, associated program identifier, diagnostic report, reported missing dependencies, exact configuration repair, switch-to-gate mapping, actuator identity, test method/environment, expected and observed result, interlock/fail-closed result, reviewer, timestamp, and evidence reference. Do not store credentials or secret values here.

## Acceptance

A gate is verified only when its associated program reports a complete, unambiguous mapping; the switch can address only its assigned gate; the actuator identity and feedback are consistent; invalid or missing associations fail closed; no neighboring gate is affected; and the approved isolated commissioning test passes. Physical operation requires a qualified, approved site procedure and verified hardware safety controls. Software records or simulated tests do not certify real equipment.


## Outside access-control gate — special commissioning rule

The outside access-control gate is a separately controlled boundary and is **physically CLOSED by default** throughout individual gate visitation, per-gate diagnostics, wiring checks, repairs, and routine testing. It must not be opened as part of ordinary internal gate commissioning. It may be opened only during a specifically scheduled and authorized final full-system exploration/route-mapping test window, under an approved site-specific safe commissioning plan with qualified personnel, verified interlocks and recovery arrangements, and a defined closeout. At the end of the window, return it to CLOSED, verify actual state, and record the evidence. If prerequisites are not met, keep it closed and hold the test. Do not assign it one of GATE-0001–GATE-0037 until its actual identity is established.


## Master-panel override requirement

The outside access-control gate's own associated control program must implement the authorized master-control-panel OPEN/CLOSE override capability. The panel issues a request; the owning gate program remains the enforcement point and must authenticate the requester/panel, authorize the specific action and reason, validate interlocks/current state, reject stale/conflicting/unsafe commands, address only the identified gate, independently confirm actual state, and audit requester/authority, reason, timestamp, prior and observed state, validation, result, and authority handback. This capability does not change the gate's CLOSED-by-default rule or permit ordinary per-gate testing to open it. The final full-system exploration requires its scheduled authorized window. Any separately authorized legitimate access opening must satisfy the access-control policy and safety checks; emergency access, if provided, must be narrowly scoped, logged, time-limited, and expire automatically. This is a required design/implementation item, not evidence that the feature is already coded or physically tested.


## Separate outside access-control asset record

| Asset ID | Visit status | Program/controller | Switch/actuator mapping | Normal state | Override | Work record |
|---|---|---|---|---|---|---|
| OUTSIDE-ACCESS-CONTROL | NOT VISITED | NOT VERIFIED | NOT ASSIGNED | CLOSED | Master-panel OPEN/CLOSE request required in its owning program; owner authorization and safety checks required | OPEN |

This is a separately tracked boundary asset, not one of the 37 baseline GATE-0001–GATE-0037 IDs unless an on-site inventory later proves the numbering relationship. Routine internal gate commissioning must not open it. The final full-system exploration requires a scheduled, authorized window. Ordinary access requests may use the authorized master-panel access override, but they are not the final exploration window. The source simulation is not proof of actual gate state, location, wiring, interlocks, or hardware readiness.


## Authorized bypass and recovery route register

This register documents permitted functional routes around a failed or overridden function. It does NOT authorize bypassing identity checks, physical safety interlocks, life-safety controls, or the designated external ingress gateway. No physical route is considered verified until its real location, owner, dependencies, and site evidence are recorded.

| Route ID | Route / purpose | Permitted condition | Required controls and evidence | Current status |
|---|---|---|---|---|
| BYP-01 | Normal associated-program path | Normal operation; no override active | Owning program retains control; gate state and dependencies monitored | Design documented; per-gate mapping unverified |
| BYP-02 | Owner master-panel override to owning gate program | Authenticated owner request for one identified gate and stated function | Owner authorization; exact Gate ID; reason; current state; interlocks; owning-program bypass check or function hold; command-correlated feedback; program acknowledgement; audit; explicit handback | Controller request/event, local handler registry/dispatch hook, owner-panel dispatch action, and acknowledgement contract implemented in source; no actual owning-program handlers or physical controller integration verified |
| BYP-03 | Function-specific safe hold | Bypass check fails, evidence is missing/stale, communications fail, or safety condition is uncertain | Hold only affected function; preserve safe state; alert owner; record cause; do not improvise a substitute path | Fail-closed design; per-function implementation unverified |
| BYP-04 | Independent life-safety egress | Only where required by applicable code and engineered site design | Independent qualified design; never defeated by software override; site-specific inspection and acceptance | Not mapped; requires qualified site review |
| BYP-05 | Maintenance isolation and recovery | Planned repair by authorized qualified personnel | Approved lockout/tagout and energy-isolation procedure; local verification; work permit; restoration checklist; independent retest | Procedure must be supplied/validated per installation |
| BYP-06 | Emergency access/recovery | Exceptional emergency access only where explicitly configured and legally/safely permitted | Narrow scope; designated approver; time limit; local safeguards; event log; automatic expiry; closeout and actual-state confirmation | Not configured or verified |
| BYP-07 | Communications-loss local safe mode | Loss of master link or stale command/feedback | Local controller maintains engineered safe state; no silent alternate network ingress; queue and reconcile events after secure reconnection | Architecture and hardware behavior unverified |
| BYP-08 | External network ingress recovery | Recovery of designated internet gateway only | Single designated gateway; separately authenticated recovery procedure; alternate ingress disabled unless separately approved and audited | Gateway identity and alternate-route inventory unresolved |

Route rules: never infer a route from a software label. Document source and destination asset IDs, owning program, purpose, authorization, safety dependencies, expiry, monitoring, audit event, and recovery before approval. A route is VERIFIED only after physical/site evidence and independent retest. A software override is a request to the owning program, not permission to skip its checks.
