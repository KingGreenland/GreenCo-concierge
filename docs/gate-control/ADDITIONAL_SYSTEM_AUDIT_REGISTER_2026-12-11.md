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


| AUD-GATE-013 | High | State value contract | Owner panel sent canonical `CLOSED` while controller accepted `CLOSE` only; panel close requests would fail. | Controller now accepts `CLOSED` as canonical and `CLOSE` as a compatibility alias, normalizing both to CLOSED. | Full CI run 48871185114 passed 1,813 tests, 41 skipped. | SOURCE FIXED / CI VERIFIED |
| AUD-GATE-014 | Medium | Final-window close idempotency | Repeated close requests could replace an already-pending CLOSE command ID and invalidate earlier feedback. | Repeated close preserves an existing pending CLOSE command; a pending OPEN command is replaced with a new CLOSE command. | Regression included in full CI run 48871185114. | SOURCE FIXED / CI VERIFIED |
| AUD-GATE-015 | Medium | Panel feedback routing | Panel refreshed pending command ID only for the outside gate, so other selected gates could not complete simulator feedback through the UI. | Panel now reads pending command ID from the currently selected gate. | Panel assertion and full CI run 48871185114. | SOURCE FIXED / CI VERIFIED |
| AUD-GATE-016 | High | HTTP method routing | POST-only guard was initially inserted into the GET status route instead of the POST command route. That would block status refresh and leave PUT/DELETE delegation insufficiently guarded. | Guard moved into do_POST gate command handler; GET status remains readable; source regression checks both handlers independently. | Full CI run 48871185114. | SOURCE FIXED / CI VERIFIED |
| AUD-GATE-017 | Medium | Owner navigation | Gate panel was not reachable from the primary Owner Control Console. | Added Gate Control navigation link to owner-console.html and the original admin page. | Owner-console source test and full CI run 48871185114. | SOURCE FIXED / CI VERIFIED |
| AUD-GATE-018 | High | Concierge Station integration | Existing draft PR #215 contains a richer three-state Concierge Station, subsystem-owned actuators, license/permission controller, durable internal test-window store and owner console. It is separate from the new physical-gate simulation and is not integrated here. Its branch diverges from the current active branch by 279 commits ahead / 135 behind. | Keep the physical outside gate, Librarian external-source gate, and internal supervisor window as distinct concepts. Do not merge blindly; create a fresh integration/rebase plan and exact-head test before adopting Station code. | PR #215 exact-head run 48856227555 passed 1,691 tests/40 skipped, but its branch remains draft/unmerged and live DB migration is unapplied. | OPEN / INTEGRATION REQUIRED |
| AUD-GATE-019 | Medium | Global web security hardening | Source review shows global CSP permits unsafe-inline scripts/styles, same_origin_request() treats missing Origin as same-origin, owner sessions are stateless until expiry, and rate-limit buckets are process-local. | Requires focused cross-route threat model, nonce/hash migration, CSRF regression suite, revocation design, and shared/distributed rate limiter. Do not change shared auth globally without compatibility tests. | Source review only; not a confirmed exploit. | OPEN / SECURITY REVIEW |
| AUD-GATE-020 | Medium | Proxy-aware rate limiting | Most endpoints still key rate limits on self.client_address; in the Clone child behind the local parent proxy, that peer can be loopback rather than the real caller. Gate route was changed to authenticated-owner keying, but other routes need a trusted client-identity contract. | Do not trust arbitrary X-Forwarded-For. Establish and verify platform-provided client identity at the edge, or use authenticated principal/resource keys for protected routes. | Source review only; no live probe. | OPEN / CROSS-SERVICE HARDENING |


## Concierge Station reconciliation — 2026-12-11

- Ported the three-state Station controller, owner licensing/permissions facade, Librarian gate actuator and durable bounded internal supervisor window into `feature/clone-station-reconcile-2026-12-11`.
- Added 37 physical gate placeholders plus separate `OUTSIDE-ACCESS-CONTROL` to the Station's canonical inventory. All remain adapter-pending; outside gate desired/default CLOSED, actual UNKNOWN. The simulation harness imports canonical IDs from the Station inventory.
- The Librarian external-source session gate, physical outside access gate and internal supervisor test window are distinct controls.
- Owner console is now the Concierge Station with gate and license controls; physical simulation panel remains a separate non-hardware test harness.
- Exact-head GitHub Actions run 48872885405 at `e9304bd27727f9a5997cf9d2aa0d65fc26f9a555` passed: compile passed; **1,874 tests passed, 41 skipped, zero failures**.

**Still open:** supervisor migration application, Clone DB isolation/least privilege, backup/restore, recovery principal secret/worker, owner OAuth runtime, real Librarian preflights, physical site mapping and qualified interlocks/hardware, trusted ingress/single-ingress proof, egress acceptance, and broader CSP/CSRF/session/rate-limit hardening. No Render, DB/Matrix, Master/production or physical operation occurred.


**Review handoff:** Draft PR #218 opened from this reconciliation branch to `feature/clone-gate-audit-register-2026-12-11`: https://github.com/KingGreenland/GreenCo-concierge/pull/218. GitHub reports mergeable=true, mergeable_state=unstable. It remains draft and was not merged.

**Security analysis:** GitHub CodeQL run 48873475143 completed successfully on branch head `593434f23134b41ea16f8f8324152c7bd7ec82d0`. Uploaded SARIF was inspected: **0 CodeQL findings**. This is static-analysis evidence only; it does not replace runtime security, ingress, database, or physical commissioning acceptance.