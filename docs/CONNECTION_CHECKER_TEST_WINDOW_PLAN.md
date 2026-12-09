# Connection Checker — Render Test Window Plan

**Scope:** GreenCo Clone only.  
**Implementation branch:** `feature/connection-checker-live-feed`  
**PR:** #140 (draft; do not merge or deploy from this PR).  
**Reviewed head:** `da9065fac78e5bf72f9c9a8c5ad52943f4027d56`  
**Window state:** PREPARED — CLOSED.  
**Execution policy:** deterministic local/mock tests first; no public Internet fetch until the egress boundary is proven mandatory and the owner explicitly opens a bounded session.

This plan is a test queue, not evidence that the Connection Checker is already pinned to all Clone outbound connections.

## Test group 1 — transport and destination safety (CC-T1)

Run against a deterministic local HTTPS fixture with a test CA and mocked DNS. No public host is contacted.

| ID | Test | Required result |
|---|---|---|
| T1-01 | Default state / missing scanner / failed scanner self-test | Activation and fetch denied; no transfer starts |
| T1-02 | HTTP, credentials in URL, invalid ports, localhost, private/reserved/link-local/metadata IPs | Rejected before socket creation |
| T1-03 | DNS returns mixed public + private addresses, empty answer, malformed address | Entire destination rejected |
| T1-04 | DNS changes between validation and connection | Socket connects only to the validated pinned IP; TLS still verifies original hostname |
| T1-05 | Redirect to private IP, metadata address, HTTP, credentialed URL, or disallowed port | Redirect rejected before second connection |
| T1-06 | Redirect chain at and beyond configured maximum | Maximum accepted; next redirect denied |
| T1-07 | Invalid TLS certificate / hostname mismatch | Fetch denied |
| T1-08 | Disallowed MIME type and misleading Content-Length | Fetch denied |
| T1-09 | Body exceeds 5 MiB with and without Content-Length | Fetch aborted at the byte cap; no quarantine approval |
| T1-10 | Slow headers/body and connection timeout | Bounded timeout; socket closed; failure audited |
| T1-11 | Non-200 response, truncated body, malformed redirect | No partial content promoted; bounded failure audited |

## Test group 2 — mandatory Clone egress boundary and identity isolation (CC-T2)

Run in a disposable, isolated Render test service or equivalent network sandbox. Do not run against Master or production.

| ID | Test | Required result |
|---|---|---|
| T2-01 | Checker absent, disabled, unhealthy, or stale | All outbound attempts fail closed |
| T2-02 | Approved fetch through the checker | Only the checker transport can reach the controlled fixture |
| T2-03 | Direct socket / stdlib HTTP / alternate HTTP-client bypass attempt from the app process | Blocked by enforced egress policy, not merely by application convention |
| T2-04 | Attempts to reach Master, production, private networks, loopback, link-local and cloud metadata | Denied at the network boundary |
| T2-05 | Clone identity mismatch or missing Clone service-scope assertion | Session activation denied |
| T2-06 | Unauthenticated, non-owner, cross-origin, malformed, oversized, or unsupported action request | Denied; no fetch occurs |
| T2-07 | Inspect outbound policy and service bindings | Clone test service is the only permitted source; Master/production unchanged |

**Hard gate:** the current Connection Checker is an application-level fetch path, not a proven firewall. T2-03 and T2-04 cannot be marked passed until Render/network-level deny-by-default egress enforcement is configured and independently verified. If that capability is unavailable, the result is BLOCKED; do not substitute a passing unit test.

## Test group 3 — quarantine, admission, audit and close lifecycle (CC-T3)

Run with fake database/scanner/Librarian adapters first; then repeat against a disposable Clone database only after its identity and isolation are independently proven. No Matrix writes.

| ID | Test | Required result |
|---|---|---|
| T3-01 | Successful fixture download | Bytes, source/final URL, MIME, size and SHA-256 stored as pending quarantine only |
| T3-02 | Scanner missing, unavailable, exception, false, or non-boolean truthy value | Approval denied; quarantine remains pending |
| T3-03 | Harmless EICAR scanner self-test | Gate readiness only when scanner explicitly detects the test signature |
| T3-04 | Source-rights/license decision missing or denied | Promotion denied |
| T3-05 | Librarian admission missing or denied | Promotion denied; no Matrix/index/search visibility |
| T3-06 | Direct transferring-to-registered transition | Rejected; normal completion must enter quarantine |
| T3-07 | Duplicate approval/replay or concurrent review | At most one terminal decision; replay denied |
| T3-08 | Quarantine rejection | Rejected item retained with audit; never indexed |
| T3-09 | Seal with outstanding transfers | Session remains open; new requests rejected |
| T3-10 | All transfers reach terminal state after seal | Automatic close; closure event audited |
| T3-11 | Manual close with active transfer | Close denied until transfer is terminal; owner can close afterward |
| T3-12 | Reconcile session, transfer, quarantine and event records | Counts and hashes agree; no untracked transfer or Matrix write |

## Run order and release criteria

1. Run CC-T1 entirely offline/local. All required cases must pass.
2. Run CC-T3 with mocks. Resolve every bypass or state-transition defect before using a disposable database.
3. Prove Clone-only database identity, service scope, backup/restore and migration approval before any database-backed acceptance. No migration is authorized by this plan.
4. Run CC-T2 in a disposable Render service only after a deny-by-default egress control is actually configured. Prove direct-client bypass is blocked.
5. Only after all three groups pass, request/confirm the owner's explicit bounded live-session activation. Live HTTPS testing is limited to named approved URLs, size/time limits and quarantine-only storage.
6. Seal the batch, wait until every transfer is terminal, reconcile audit/quarantine records, then close the session. Verify status is closed and outbound policy returns to deny-all.

## Known blockers at reviewed head

- The fetch adapter has DNS/IP pinning and redirect revalidation code, but its transport test file currently covers only a small subset of the required cases.
- The repository does not yet demonstrate that every outbound socket/client in the Clone process is forced through this adapter. This PR describes itself as a controlled fetch path, not a firewall.
- The PostgreSQL store still exposes a `transferring -> registered` completion path that bypasses quarantine; the in-memory state machine also has a direct registration method. CC-T3-06 must fail before the implementation is accepted.
- Rights approval and Librarian admission are documented as separate gates, but the current quarantine approval function only performs scanner review. It is not evidence of completed source-rights or Matrix admission controls.
- Existing GitHub Actions at the reviewed head reported success for regression/security, CodeQL, disposable PostgreSQL acceptance and conversation AI tests. Those results do not prove Render egress enforcement or live service acceptance.

## Required closeout evidence

Record exact commit SHA, workflow/run IDs, test counts, failures and remediations, Render test-service identity, network-policy evidence, database fingerprint (non-secret only), transfer/quarantine/audit counts, final gate state, and rollback reference. A test is not passed on code presence or self-report alone.
