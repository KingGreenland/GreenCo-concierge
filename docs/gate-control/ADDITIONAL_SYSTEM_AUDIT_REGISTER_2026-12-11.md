# Additional Clone System Audit Register — 2026-12-11

**Scope:** Isolated Clone branch only. Master/main/production are excluded.  
**Related:** Gate-control issue #216; additional audit issue to be created.  
**Rule:** Every finding is tracked to source correction, regression evidence, and runtime/physical acceptance separately. A source fix is not an installation or operational acceptance.

## Findings discovered during gate-control integration

| ID | Severity | Area | Finding | Correction / disposition | Verification | Status |
|---|---|---|---|---|---|---|
| AUD-GATE-001 | High | Override workflow | Owner panel could create a pending override but could not submit the controller's simulator-only feedback, so the software exercise could not complete. | Added explicit `record_simulated_feedback` API action and a panel section clearly marked SIMULATOR FEEDBACK ONLY. No physical feedback is accepted. | Focused regression added; full CI pending for current head. | SOURCE FIXED / CI PENDING |
| AUD-GATE-002 | Medium | Final-window expiry | Expiry generated a new simulated CLOSE command even when the outside gate was already CLOSED and no command was pending. | Expiry now requests a simulated close only when state/desired state/pending command requires it. | Regression covers already-closed expiry and open/pending expiry. | SOURCE FIXED / CI PENDING |
| AUD-GATE-003 | High | Authority handback | Override release could report return to the associated program even when no associated program identity was registered. | Handback now holds unless observed state and interlocks are verified and an associated program ID is present. | Regression tests both missing and synthetic registered program identity. | SOURCE FIXED / CI PENDING |
| AUD-GATE-004 | Medium | Request throttling | Child HTTP server sees the parent proxy as its peer (loopback), so a per-client-IP limiter would group unrelated users into the same bucket. | Gate-control throttling is now keyed by the authenticated owner identity after owner-session validation. | Source assertion added; full CI pending. | SOURCE FIXED / CI PENDING |
| AUD-GATE-005 | High | External ingress / proxy trust | Parent proxy forwards incoming `X-Forwarded-Proto` and `X-Forwarded-For` headers unchanged. Child `secure_transport_request()` trusts `X-Forwarded-Proto: https`. This is a source-level trust boundary that needs proof of the hosting edge's header behavior before HTTPS enforcement or client-IP decisions are treated as verified. | No header rewrite was made without a trusted, documented ingress contract. Inspect platform behavior and add a controlled spoof-header test during an approved isolated runtime window; alternatively use a verified platform-supplied header or trusted proxy attestation. | Source inspection only; no live header probe, no Render access, no deployment. | OPEN / RUNTIME EVIDENCE REQUIRED |
| AUD-GATE-006 | High | Gate-state persistence | Controller gate state and pending commands remain in process memory and reset on restart. | Keep state persistence explicitly false. Design a Clone-identity-gated state store with migration, transaction, backup/restore, and fail-closed recovery tests before enabling. | No database access or migration executed. | OPEN / IMPLEMENTATION REQUIRED |
| AUD-GATE-007 | High | Durable audit | Gate events now forward to the existing hash-chained operational log. That subsystem may use a local fallback if Clone database logging is not enabled/verified. | Snapshot reports per-event durable result and count; never claim all audit events are durable based on local fallback. | Unit test mocks a successful durable log response; real database-backed persistence remains unverified. | SOURCE WIRED / RUNTIME EVIDENCE REQUIRED |
| AUD-GATE-008 | High | Owner login | Owner route uses signed Google OIDC sessions and Secure/HttpOnly/SameSite cookies in source, but required owner OAuth environment settings and real sign-in were not verified in the Clone runtime. | No credentials or secrets changed. Verify owner allowlist, callback, secret length, and live login in an approved Clone-only runtime window. | Source review only. | OPEN / RUNTIME CONFIG REQUIRED |
| AUD-GATE-009 | Critical | Physical inventory | 37 baseline IDs remain placeholders with no verified locations, switches, actuators, controllers, interlocks, or associated program identities. | Keep all baseline commissioning records OPEN and UNKNOWN until visited and reconciled. Outside access gate remains a separate asset. | No site visit or physical inspection. | OPEN / SITE EVIDENCE REQUIRED |
| AUD-GATE-010 | Critical | Physical actuation | No certified hardware driver, independent interlock verification, or physical feedback adapter exists. | Continue simulation-only. Any later hardware adapter requires qualified design, authorization, independent safety review, and commissioning. | No physical actuation or certification. | OPEN / ENGINEERING AND SITE APPROVAL REQUIRED |
| AUD-GATE-011 | High | Single ingress gateway | Child listener is loopback-only in source; parent proxy is public. This does not prove the hosting platform exposes only that parent route or that no secondary ingress exists. | Retain single-ingress architecture requirement; verify external routes, service exposure, and emergency access expiry during approved isolated runtime testing. | Source review only; no live probe, no Render action. | OPEN / PLATFORM EVIDENCE REQUIRED |

## Immediate source acceptance checklist

- [x] Add owner panel simulator feedback so command lifecycle can be exercised without hardware.
- [x] Reject non-POST gate-control methods.
- [x] Prevent override handback without verified associated-program identity.
- [x] Avoid redundant expiry close commands when already CLOSED.
- [x] Key gate-control throttling by authenticated owner identity rather than the proxy's loopback peer address.
- [x] Forward gate audit events to the existing operational log and expose durable/non-durable result.
- [ ] Run full Clone CI on the current head and inspect every failed job.
- [ ] Verify runtime owner authentication and Clone-only scope.
- [ ] Implement durable gate-state persistence only after Clone database identity and isolation are owner-verified.
- [ ] Resolve trusted ingress-header contract and prove single external ingress.
- [ ] Complete site inventory and qualified physical commissioning.
- [ ] Schedule the outside-gate final exploration window only after all prerequisites pass.

## Acceptance rule

The gate-control software simulation may be called source/CI complete only when exact-head CI passes. Overall gate control remains OPEN until runtime authentication, durable state/audit, ingress isolation, actual gate mapping, qualified physical commissioning, and final route exploration have independent evidence. No software status may be represented as proof of physical gate position or interlock state.


| AUD-GATE-012 | Critical | Outside gate state semantics | The initial outside-gate record displayed CLOSED as an observed state even though no sensor feedback had been received; a new test window could be opened without verified interlock feedback. | Actual state now begins UNKNOWN while desired/default remains CLOSED. OPEN requests require verified interlocks. Final test windows require verified CLOSED state, no pending command, and verified interlocks; an expired window cannot be reopened until close feedback is verified. | Regression tests added for unknown initial state, interlock hold, expiry close, and safe re-opening. Full CI pending. | SOURCE FIXED / CI PENDING |

## Updated verification notes

The gate audit stream now forwards every controller event to the existing hash-chained operational log. The `audit_persistence` flag is true only when every event attempt in the current process has a durable database result; local fallback does not count as durable. Gate state remains in memory and is still not durable. The parent proxy header trust finding remains open: source inspection shows caller-supplied forwarding headers are passed to the child, and the child trusts X-Forwarded-Proto for HTTPS determination. No live probe or Render access was performed.
