# Clone Gate Control Status Register — 2026-12-11

Scope: isolated Clone/development branch only. This register distinguishes source/test completion from database installation and physical commissioning. No Master, production, Render, Matrix, live database, external ingress, or physical actuator was changed by this work.

## Software gate areas

| Gate area | Label | Evidence / boundary |
|---|---|---|
| Override command state machine | PERFORMED / FIXTURE-TESTED | Owner authorization, pending command, feedback validation, fail-closed state and explicit handback are implemented in `gate_control_protocol.py`. Simulation only. |
| Associated-program bypass check | PERFORMED / FIXTURE-TESTED | Holds on program mismatch, pending feedback, active override, non-OPEN state or unverified interlocks. Only returns `ALLOW_SIMULATED_FUNCTION`; operational authorization is always false. |
| Shared three-state actuator contract | PERFORMED / FIXTURE-TESTED | Owner-only adapter registration, three-state contract, approval reference, latched OPEN/CLOSED overrides, explicit NORMAL_OPERATIONAL release, read-back and audited failure handling are implemented in source. No physical adapter is registered. |
| Gate override latch enforcement | SOURCE IMPLEMENTED / CI VERIFIED | OPEN and CLOSED remain latched; expiry sweeps are inert. Only an explicit owner-authorized NORMAL_OPERATIONAL command releases the override. Exact-head CI run 48972642903 passed at `dbe85ca9ed4a2984d265a523a456134e788af89c`: compile passed; 1,938 tests passed, 41 skipped, zero failures. |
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

OPEN and CLOSED are administrative override states, not timed sessions. Internal test-window expiry is separate and cannot release a gate override. The independent simulation protocol now expires/closes only its software test window; it records that the outside gate state is unchanged and requires explicit Master Control Switch action for gate release. The Station API rejects a gate `expires_at` field; the owner panel no longer requests one.\n\nThe 37 entries below are **software placeholder keys only**, not permanent physical gate IDs. Permanent sequential identifiers GATE-0001 through GATE-0037 must be assigned only after the 37 existing physical records have been reconciled, duplicates and aliases resolved, and the source register checked. The current keys are retained only so the simulator and audit records have stable provisional references.

No physical location, existing panel/board, switch/channel label, owning controller program, actuator, feedback source, or interlock mapping has been verified. Do not infer or populate these fields from placeholder order. Each field remains open until supported by a source record and independent verification.

| Current software placeholder key | Permanent physical ID | Verified location | Existing board / switch | Owning program | Actuator / interface | Feedback / interlocks | Evidence reference | Actual state | Desired policy | Mapping / commissioning status |
|---|---|---|---|---|---|---|---|---|---|---|
| GATE-0001 | NOT ASSIGNED | UNVERIFIED | UNASSIGNED | UNASSIGNED | UNASSIGNED | UNVERIFIED | NONE | UNKNOWN | CLOSED (policy only) | OPEN_UNMAPPED / UNCOMMISSIONED |
| GATE-0002 | NOT ASSIGNED | UNVERIFIED | UNASSIGNED | UNASSIGNED | UNASSIGNED | UNVERIFIED | NONE | UNKNOWN | CLOSED (policy only) | OPEN_UNMAPPED / UNCOMMISSIONED |
| GATE-0003 | NOT ASSIGNED | UNVERIFIED | UNASSIGNED | UNASSIGNED | UNASSIGNED | UNVERIFIED | NONE | UNKNOWN | CLOSED (policy only) | OPEN_UNMAPPED / UNCOMMISSIONED |
| GATE-0004 | NOT ASSIGNED | UNVERIFIED | UNASSIGNED | UNASSIGNED | UNASSIGNED | UNVERIFIED | NONE | UNKNOWN | CLOSED (policy only) | OPEN_UNMAPPED / UNCOMMISSIONED |
| GATE-0005 | NOT ASSIGNED | UNVERIFIED | UNASSIGNED | UNASSIGNED | UNASSIGNED | UNVERIFIED | NONE | UNKNOWN | CLOSED (policy only) | OPEN_UNMAPPED / UNCOMMISSIONED |
| GATE-0006 | NOT ASSIGNED | UNVERIFIED | UNASSIGNED | UNASSIGNED | UNASSIGNED | UNVERIFIED | NONE | UNKNOWN | CLOSED (policy only) | OPEN_UNMAPPED / UNCOMMISSIONED |
| GATE-0007 | NOT ASSIGNED | UNVERIFIED | UNASSIGNED | UNASSIGNED | UNASSIGNED | UNVERIFIED | NONE | UNKNOWN | CLOSED (policy only) | OPEN_UNMAPPED / UNCOMMISSIONED |
| GATE-0008 | NOT ASSIGNED | UNVERIFIED | UNASSIGNED | UNASSIGNED | UNASSIGNED | UNVERIFIED | NONE | UNKNOWN | CLOSED (policy only) | OPEN_UNMAPPED / UNCOMMISSIONED |
| GATE-0009 | NOT ASSIGNED | UNVERIFIED | UNASSIGNED | UNASSIGNED | UNASSIGNED | UNVERIFIED | NONE | UNKNOWN | CLOSED (policy only) | OPEN_UNMAPPED / UNCOMMISSIONED |
| GATE-0010 | NOT ASSIGNED | UNVERIFIED | UNASSIGNED | UNASSIGNED | UNASSIGNED | UNVERIFIED | NONE | UNKNOWN | CLOSED (policy only) | OPEN_UNMAPPED / UNCOMMISSIONED |
| GATE-0011 | NOT ASSIGNED | UNVERIFIED | UNASSIGNED | UNASSIGNED | UNASSIGNED | UNVERIFIED | NONE | UNKNOWN | CLOSED (policy only) | OPEN_UNMAPPED / UNCOMMISSIONED |
| GATE-0012 | NOT ASSIGNED | UNVERIFIED | UNASSIGNED | UNASSIGNED | UNASSIGNED | UNVERIFIED | NONE | UNKNOWN | CLOSED (policy only) | OPEN_UNMAPPED / UNCOMMISSIONED |
| GATE-0013 | NOT ASSIGNED | UNVERIFIED | UNASSIGNED | UNASSIGNED | UNASSIGNED | UNVERIFIED | NONE | UNKNOWN | CLOSED (policy only) | OPEN_UNMAPPED / UNCOMMISSIONED |
| GATE-0014 | NOT ASSIGNED | UNVERIFIED | UNASSIGNED | UNASSIGNED | UNASSIGNED | UNVERIFIED | NONE | UNKNOWN | CLOSED (policy only) | OPEN_UNMAPPED / UNCOMMISSIONED |
| GATE-0015 | NOT ASSIGNED | UNVERIFIED | UNASSIGNED | UNASSIGNED | UNASSIGNED | UNVERIFIED | NONE | UNKNOWN | CLOSED (policy only) | OPEN_UNMAPPED / UNCOMMISSIONED |
| GATE-0016 | NOT ASSIGNED | UNVERIFIED | UNASSIGNED | UNASSIGNED | UNASSIGNED | UNVERIFIED | NONE | UNKNOWN | CLOSED (policy only) | OPEN_UNMAPPED / UNCOMMISSIONED |
| GATE-0017 | NOT ASSIGNED | UNVERIFIED | UNASSIGNED | UNASSIGNED | UNASSIGNED | UNVERIFIED | NONE | UNKNOWN | CLOSED (policy only) | OPEN_UNMAPPED / UNCOMMISSIONED |
| GATE-0018 | NOT ASSIGNED | UNVERIFIED | UNASSIGNED | UNASSIGNED | UNASSIGNED | UNVERIFIED | NONE | UNKNOWN | CLOSED (policy only) | OPEN_UNMAPPED / UNCOMMISSIONED |
| GATE-0019 | NOT ASSIGNED | UNVERIFIED | UNASSIGNED | UNASSIGNED | UNASSIGNED | UNVERIFIED | NONE | UNKNOWN | CLOSED (policy only) | OPEN_UNMAPPED / UNCOMMISSIONED |
| GATE-0020 | NOT ASSIGNED | UNVERIFIED | UNASSIGNED | UNASSIGNED | UNASSIGNED | UNVERIFIED | NONE | UNKNOWN | CLOSED (policy only) | OPEN_UNMAPPED / UNCOMMISSIONED |
| GATE-0021 | NOT ASSIGNED | UNVERIFIED | UNASSIGNED | UNASSIGNED | UNASSIGNED | UNVERIFIED | NONE | UNKNOWN | CLOSED (policy only) | OPEN_UNMAPPED / UNCOMMISSIONED |
| GATE-0022 | NOT ASSIGNED | UNVERIFIED | UNASSIGNED | UNASSIGNED | UNASSIGNED | UNVERIFIED | NONE | UNKNOWN | CLOSED (policy only) | OPEN_UNMAPPED / UNCOMMISSIONED |
| GATE-0023 | NOT ASSIGNED | UNVERIFIED | UNASSIGNED | UNASSIGNED | UNASSIGNED | UNVERIFIED | NONE | UNKNOWN | CLOSED (policy only) | OPEN_UNMAPPED / UNCOMMISSIONED |
| GATE-0024 | NOT ASSIGNED | UNVERIFIED | UNASSIGNED | UNASSIGNED | UNASSIGNED | UNVERIFIED | NONE | UNKNOWN | CLOSED (policy only) | OPEN_UNMAPPED / UNCOMMISSIONED |
| GATE-0025 | NOT ASSIGNED | UNVERIFIED | UNASSIGNED | UNASSIGNED | UNASSIGNED | UNVERIFIED | NONE | UNKNOWN | CLOSED (policy only) | OPEN_UNMAPPED / UNCOMMISSIONED |
| GATE-0026 | NOT ASSIGNED | UNVERIFIED | UNASSIGNED | UNASSIGNED | UNASSIGNED | UNVERIFIED | NONE | UNKNOWN | CLOSED (policy only) | OPEN_UNMAPPED / UNCOMMISSIONED |
| GATE-0027 | NOT ASSIGNED | UNVERIFIED | UNASSIGNED | UNASSIGNED | UNASSIGNED | UNVERIFIED | NONE | UNKNOWN | CLOSED (policy only) | OPEN_UNMAPPED / UNCOMMISSIONED |
| GATE-0028 | NOT ASSIGNED | UNVERIFIED | UNASSIGNED | UNASSIGNED | UNASSIGNED | UNVERIFIED | NONE | UNKNOWN | CLOSED (policy only) | OPEN_UNMAPPED / UNCOMMISSIONED |
| GATE-0029 | NOT ASSIGNED | UNVERIFIED | UNASSIGNED | UNASSIGNED | UNASSIGNED | UNVERIFIED | NONE | UNKNOWN | CLOSED (policy only) | OPEN_UNMAPPED / UNCOMMISSIONED |
| GATE-0030 | NOT ASSIGNED | UNVERIFIED | UNASSIGNED | UNASSIGNED | UNASSIGNED | UNVERIFIED | NONE | UNKNOWN | CLOSED (policy only) | OPEN_UNMAPPED / UNCOMMISSIONED |
| GATE-0031 | NOT ASSIGNED | UNVERIFIED | UNASSIGNED | UNASSIGNED | UNASSIGNED | UNVERIFIED | NONE | UNKNOWN | CLOSED (policy only) | OPEN_UNMAPPED / UNCOMMISSIONED |
| GATE-0032 | NOT ASSIGNED | UNVERIFIED | UNASSIGNED | UNASSIGNED | UNASSIGNED | UNVERIFIED | NONE | UNKNOWN | CLOSED (policy only) | OPEN_UNMAPPED / UNCOMMISSIONED |
| GATE-0033 | NOT ASSIGNED | UNVERIFIED | UNASSIGNED | UNASSIGNED | UNASSIGNED | UNVERIFIED | NONE | UNKNOWN | CLOSED (policy only) | OPEN_UNMAPPED / UNCOMMISSIONED |
| GATE-0034 | NOT ASSIGNED | UNVERIFIED | UNASSIGNED | UNASSIGNED | UNASSIGNED | UNVERIFIED | NONE | UNKNOWN | CLOSED (policy only) | OPEN_UNMAPPED / UNCOMMISSIONED |
| GATE-0035 | NOT ASSIGNED | UNVERIFIED | UNASSIGNED | UNASSIGNED | UNASSIGNED | UNVERIFIED | NONE | UNKNOWN | CLOSED (policy only) | OPEN_UNMAPPED / UNCOMMISSIONED |
| GATE-0036 | NOT ASSIGNED | UNVERIFIED | UNASSIGNED | UNASSIGNED | UNASSIGNED | UNVERIFIED | NONE | UNKNOWN | CLOSED (policy only) | OPEN_UNMAPPED / UNCOMMISSIONED |
| GATE-0037 | NOT ASSIGNED | UNVERIFIED | UNASSIGNED | UNASSIGNED | UNASSIGNED | UNVERIFIED | NONE | UNKNOWN | CLOSED (policy only) | OPEN_UNMAPPED / UNCOMMISSIONED |
| OUTSIDE-ACCESS-CONTROL | SEPARATE BOUNDARY (not one of 37) | UNVERIFIED | UNASSIGNED | UNASSIGNED | UNASSIGNED | UNVERIFIED | NONE | UNKNOWN | CLOSED (policy only) | OPEN_UNMAPPED / UNCOMMISSIONED |

**Separate boundary asset:** OUTSIDE-ACCESS-CONTROL is not included in the 37 baseline gates. Its actual state is UNKNOWN; CLOSED is desired policy only. It has no verified location, board/switch, program, actuator, feedback, interlock, or hardware driver.

## Acceptance rules

- A source or fixture-test pass is not a physical gate pass.
- No gate may be labelled COMMISSIONED until its location, owner program, actuator, feedback, interlocks, safe state, control handback and independent read-back have been verified.
- A restart must invalidate stale feedback and pending commands; functions remain on HOLD until reconciliation.
- A persistence failure must fail closed and must not leave an in-memory override transition appearing successful.
- The outside-access boundary remains CLOSED by policy; actual physical state remains UNKNOWN until verified.
- The issue and physical inventory remain OPEN until all required evidence exists.

## Latest verified test baseline

The latest verified source/test tree is commit `4fea9e71d62c19b4865ddb85965178d60fc83d9f`: **1,938 tests passed, 41 skipped, zero failures** (run 10231); Python compilation passed. CodeQL analysis completed successfully on that same commit (run 6009). Current branch head `a61484e6549b722f1a6a80c33fa8c02720157273` is a documentation-only update after those checks; no source or test files changed after the verified tree. These results validate source and tests only; they do not establish physical gate mapping, hardware actuation, database installation, deployment, or runtime commissioning.


## 2026-12-12 follow-up verification — test-window isolation

The separate simulation protocol was corrected so expiry or manual closure of an internal test window never issues a gate close or releases a gate override. The event records `gate_state_unchanged`, requires Master Control Switch release, and records that no physical actuation occurred. The owner must explicitly close the gate; the test supervisor may restore its own regular mode only after CLOSED feedback is confirmed. Regression coverage includes OPEN remaining OPEN after test-window expiry, then changing only after an explicit switch command.

Exact-head GitHub Actions run **48973004407** at `e8984ca765c48d487649d9242c94e8474a0f4e8e` succeeded: **1,938 tests passed, 41 skipped, zero failures**. Compile and full test job passed. Software simulation behavior only; no physical actuators or runtime services were operated.


## 2026-12-12 final latch hardening — failed verification does not actuate

A further conflict was removed: after an OPEN/CLOSED command, an audit or read-back failure no longer causes the shared actuator contract to issue a second automatic command to the declared safe state. It records the actual/unknown state and failure, does not report success, and keeps program handoff blocked. A separate owner-authorized Master Control Switch command is required to change the latched gate state. Exact-head GitHub Actions run **48973329638** at `7c82d566a13102b2f1016d1f0498276a21ac96a8` succeeded: compile passed; **1,938 tests passed, 41 skipped, zero failures**.


## 2026-12-12 — current-head verification and Clone integration boundary

- Current isolated gate-development branch head: `032a9340641fdc2ffa9841fd7a5e5b6dbbdbed9a`. GitHub Actions run `48973461038` completed successfully: Python compilation passed; **1,938 tests passed, 41 skipped, zero failures**.
- The gate-control changes remain in draft PR #218 and are not merged or deployed. The PR remains isolated from `main`/Master.
- Read-only Render inspection found the configured Clone service (`srv-dc9j8jou01pc73a9sa10`) still tracks `fix/librarian-retrieval-observability-and-gap-gating` at `93a469ff3ffaa668597168437cbdf0ce37ae05a8`, with auto-deploy disabled. The gate controller files are not present on that configured branch. Therefore, passing CI on the gate-development branch is not evidence that the deployed Clone is running these changes.
- Render Postgres reports available status, Free plan, and recorded expiry 2027-01-01. Its external IP allowlist is empty, so the Render read-only SQL tool could not connect. This is not proof that the same-region application connection is unavailable. No allowlist change was made; actual runtime schema/migration status remains unverified.
- The two gate-state migration files exist in source but have not been applied. Durable database restart recovery remains open until Clone database identity, backup/restore, migration status and restart behavior are verified through an approved Clone-only path.
- All 37 physical gate entries and the separate outside boundary remain placeholders without verified site locations, owning programs, controller/switch IDs, actuator adapters, feedback or interlock evidence. No hardware operation or commissioning is claimed.
- No branch switch, merge, deployment, database/Matrix mutation, public ingress/egress change, spending, Master/production modification or physical actuation occurred.
