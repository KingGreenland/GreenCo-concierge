# Clone Gate Control Status Register — 2026-12-11

Scope: isolated Clone/development branch only. This register distinguishes source/test completion from database installation and physical commissioning. No Master, production, Render, Matrix, live database, external ingress, or physical actuator was changed by this work.

## Software gate areas

| Gate area | Label | Evidence / boundary |
|---|---|---|
| Override command state machine | PERFORMED / FIXTURE-TESTED | Owner authorization, pending command, feedback validation, fail-closed state and explicit handback are implemented in `gate_control_protocol.py`. Simulation only. |
| Associated-program bypass check | PERFORMED / FIXTURE-TESTED | Holds on program mismatch, pending feedback, active override, non-OPEN state or unverified interlocks. Only returns `ALLOW_SIMULATED_FUNCTION`; operational authorization is always false. |
| Shared three-state actuator contract | PERFORMED / FIXTURE-TESTED | Owner-only adapter registration, three-state contract, approval reference, bounded OPEN, read-back, safe-state fallback and expiry-close routine are implemented. No physical adapter is registered. |
| Gate expiry enforcement routine | PERFORMED / FIXTURE-TESTED | Due OPEN states request the declared safe state and verify read-back. Failed audit retains the retry record. No background expiry worker is started; worker activation requires a separately approved, commissioned runtime. |
| Durable actuator state/audit store | SOURCE IMPLEMENTED / FIXTURE-TESTED | `clone_gate_states` stores registered subsystem-actuator state; `clone_gate_events` stores audit events. |
| Durable protocol state store | SOURCE IMPLEMENTED / FIXTURE-TESTED | `clone_gate_protocol_states` is separate from physical actuator state so simulator state cannot overwrite hardware state. Restart invalidates old feedback and pending commands and returns the protocol to UNKNOWN/HOLD. |
| Clone owner API | SOURCE IMPLEMENTED / ROUTE TEST ADDED | HTTPS, same-origin, owner authentication and rate limits protect the Clone-only route. The bypass-check endpoint is decision-only and simulation-only. Current-head CI is required before acceptance. |
| Trusted proxy HTTPS boundary | SOURCE IMPLEMENTED / FIXTURE-TESTED | Parent proxy rejects unlisted peers, strips all caller-supplied forwarding/proxy-auth headers, validates the edge scheme and signs method/path/peer/time/nonce. Child accepts only fresh, non-replayed HMAC context from loopback. Runtime trust remains unaccepted until CIDRs, shared secret, public host and single-ingress behavior are configured and independently verified. |
| Bundle migration policy | SOURCE IMPLEMENTED / FIXTURE-TESTED | Only dated migration source files under `migrations/` are admitted; arbitrary SQL and dumps remain excluded. |
| Database installation | BLOCKED / NOT INSTALLED | Both migration files are source-only. No database migration was executed. Clone database identity and backup/restore acceptance are not verified. |
| Physical actuator driver | BLOCKED / NOT INSTALLED | No hardware driver or physical feedback attestation exists. |
| Gate-to-program mapping | BLOCKED / UNKNOWN | No physical location, associated program, switch, actuator, feedback sensor or interlock mapping has been verified. |
| Trusted proxy deployment configuration | BLOCKED / NOT CONFIGURED | `GREENCO_TRUSTED_PROXY_CIDRS` must contain only authoritative Render edge ranges; `GREENCO_PROXY_SHARED_SECRET` must be a secret of at least 32 bytes; `GREENCO_PUBLIC_HOST` is required when the Render hostname is not the public host. No Render environment changes were made. |

## Physical gate inventory

All 37 baseline physical gate entries remain inventory placeholders. Their actual state is UNKNOWN; CLOSED is the desired/default policy, not a verified physical read-back. No item below is commissioned.

| Gate ID | Actual state | Desired/default | Controller mapping | Label |
|---|---|---|---|---|
| GATE-0001 | UNKNOWN | CLOSED (desired/default) | UNASSIGNED | UNCOMMISSIONED |
| GATE-0002 | UNKNOWN | CLOSED (desired/default) | UNASSIGNED | UNCOMMISSIONED |
| GATE-0003 | UNKNOWN | CLOSED (desired/default) | UNASSIGNED | UNCOMMISSIONED |
| GATE-0004 | UNKNOWN | CLOSED (desired/default) | UNASSIGNED | UNCOMMISSIONED |
| GATE-0005 | UNKNOWN | CLOSED (desired/default) | UNASSIGNED | UNCOMMISSIONED |
| GATE-0006 | UNKNOWN | CLOSED (desired/default) | UNASSIGNED | UNCOMMISSIONED |
| GATE-0007 | UNKNOWN | CLOSED (desired/default) | UNASSIGNED | UNCOMMISSIONED |
| GATE-0008 | UNKNOWN | CLOSED (desired/default) | UNASSIGNED | UNCOMMISSIONED |
| GATE-0009 | UNKNOWN | CLOSED (desired/default) | UNASSIGNED | UNCOMMISSIONED |
| GATE-0010 | UNKNOWN | CLOSED (desired/default) | UNASSIGNED | UNCOMMISSIONED |
| GATE-0011 | UNKNOWN | CLOSED (desired/default) | UNASSIGNED | UNCOMMISSIONED |
| GATE-0012 | UNKNOWN | CLOSED (desired/default) | UNASSIGNED | UNCOMMISSIONED |
| GATE-0013 | UNKNOWN | CLOSED (desired/default) | UNASSIGNED | UNCOMMISSIONED |
| GATE-0014 | UNKNOWN | CLOSED (desired/default) | UNASSIGNED | UNCOMMISSIONED |
| GATE-0015 | UNKNOWN | CLOSED (desired/default) | UNASSIGNED | UNCOMMISSIONED |
| GATE-0016 | UNKNOWN | CLOSED (desired/default) | UNASSIGNED | UNCOMMISSIONED |
| GATE-0017 | UNKNOWN | CLOSED (desired/default) | UNASSIGNED | UNCOMMISSIONED |
| GATE-0018 | UNKNOWN | CLOSED (desired/default) | UNASSIGNED | UNCOMMISSIONED |
| GATE-0019 | UNKNOWN | CLOSED (desired/default) | UNASSIGNED | UNCOMMISSIONED |
| GATE-0020 | UNKNOWN | CLOSED (desired/default) | UNASSIGNED | UNCOMMISSIONED |
| GATE-0021 | UNKNOWN | CLOSED (desired/default) | UNASSIGNED | UNCOMMISSIONED |
| GATE-0022 | UNKNOWN | CLOSED (desired/default) | UNASSIGNED | UNCOMMISSIONED |
| GATE-0023 | UNKNOWN | CLOSED (desired/default) | UNASSIGNED | UNCOMMISSIONED |
| GATE-0024 | UNKNOWN | CLOSED (desired/default) | UNASSIGNED | UNCOMMISSIONED |
| GATE-0025 | UNKNOWN | CLOSED (desired/default) | UNASSIGNED | UNCOMMISSIONED |
| GATE-0026 | UNKNOWN | CLOSED (desired/default) | UNASSIGNED | UNCOMMISSIONED |
| GATE-0027 | UNKNOWN | CLOSED (desired/default) | UNASSIGNED | UNCOMMISSIONED |
| GATE-0028 | UNKNOWN | CLOSED (desired/default) | UNASSIGNED | UNCOMMISSIONED |
| GATE-0029 | UNKNOWN | CLOSED (desired/default) | UNASSIGNED | UNCOMMISSIONED |
| GATE-0030 | UNKNOWN | CLOSED (desired/default) | UNASSIGNED | UNCOMMISSIONED |
| GATE-0031 | UNKNOWN | CLOSED (desired/default) | UNASSIGNED | UNCOMMISSIONED |
| GATE-0032 | UNKNOWN | CLOSED (desired/default) | UNASSIGNED | UNCOMMISSIONED |
| GATE-0033 | UNKNOWN | CLOSED (desired/default) | UNASSIGNED | UNCOMMISSIONED |
| GATE-0034 | UNKNOWN | CLOSED (desired/default) | UNASSIGNED | UNCOMMISSIONED |
| GATE-0035 | UNKNOWN | CLOSED (desired/default) | UNASSIGNED | UNCOMMISSIONED |
| GATE-0036 | UNKNOWN | CLOSED (desired/default) | UNASSIGNED | UNCOMMISSIONED |
| GATE-0037 | UNKNOWN | CLOSED (desired/default) | UNASSIGNED | UNCOMMISSIONED |
| OUTSIDE-ACCESS-CONTROL | UNKNOWN | CLOSED (desired/default) | UNASSIGNED | SEPARATE BOUNDARY / UNCOMMISSIONED |

## Acceptance rules

- A source or fixture-test pass is not a physical gate pass.
- No gate may be labelled COMMISSIONED until its location, owner program, actuator, feedback, interlocks, safe state, control handback and independent read-back have been verified.
- A restart must invalidate stale feedback and pending commands; functions remain on HOLD until reconciliation.
- A persistence failure must fail closed and must not leave an in-memory override transition appearing successful.
- The outside-access boundary remains CLOSED by policy; actual physical state remains UNKNOWN until verified.
- The issue and physical inventory remain OPEN until all required evidence exists.

## Latest verified test baseline

The latest confirmed full regression run is commit `94eee419d0c30bfa3bde8920a9a0e97796186b80`: **1,938 tests passed, 41 skipped, zero failures**. CodeQL for that source revision is running; the current branch head `0eec02ca29b4a557cffae8e0a58bfaeaa4608fe9` contains a follow-up test-fixture adjustment and requires exact-head regression and CodeQL verification before this register can be promoted to a current acceptance record.
