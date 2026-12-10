# Librarian Connection Checker acceptance report — 2026-12-10

## Scope and safety boundary

- Repository: `KingGreenland/GreenCo-concierge`
- Test branch: `fix/clone-checker-librarian-livebase`
- Branch base: current Clone deployment branch `fix/librarian-retrieval-observability-and-gap-gating`; comparison shows 52 commits ahead and 0 behind at the test checkpoint.
- Target service: isolated Clone `srv-dc9j8jou01pc73a9sa10` only.
- Master service `srv-dc83l9tg1s2s738k9cfg` was not modified.
- No Render deployment, restart, environment change, live database query/write, migration, or live Connection Checker activation occurred in this test window.
- No paid service or purchase was created.

## Implemented in the current-base Clone branch

1. Added the Librarian-owned bounded Connection Checker orchestration path.
2. The Librarian is the only normal gate opener. The administrator API exposes status and emergency-close only.
3. The Librarian checks exact Clone service identity and explicit database-isolation attestation before any database access.
4. Checker and Matrix schemas are verified read-only before use. Runtime schema creation remains disabled.
5. External HTTPS bytes are fetched with bounded size/time/redirect controls, public-IP resolution checks and pinned destination connections.
6. Bytes are staged in quarantine and must pass the malware-scanner review callback before Matrix source registration.
7. External sources enter Matrix as `link_only`, `pending` rights review candidates. They are not auto-approved or full-text ingested. Source provenance, quarantine ID, digest and final URL are retained as metadata.
8. Only after a durable Matrix source reference exists does the Librarian use the intentional `transferring -> registered` state transition. That transition is preserved; it is not the administrator gate-control mechanism.
9. The Librarian seals the batch and the Checker auto-closes when every transfer is terminal.
10. Added Clone-only status/research routes, independent outside smoke workflow, private-only ClamAV address validation and an EICAR scanner self-test.
11. Fixed two adjacent Clone-scope test defects found by acceptance: advancement review AI IDs and worker-note specialist IDs now use the Clone-scoped registry identity.

## Internal test evidence

### Full security/regression suite

- Result: **1,632 passed; 0 failures; 40 skipped**.
- Python module compilation passed.
- Run: https://github.com/KingGreenland/GreenCo-concierge/actions/runs/48439703256

### Disposable PostgreSQL acceptance

- Result: **all workflow steps passed**.
- Connection Checker/Librarian acceptance: **5/5 passed**:
  - Real outbound HTTPS fetch through the bounded adapter from the GitHub-hosted runner.
  - Quarantine record and scanner-verdict path (scanner verdict stubbed in CI).
  - Matrix source registration as link-only/pending rights review.
  - Intentional transfer completion only after durable Matrix registration.
  - Seal, audit, and automatic gate closure.
  - Fail-closed schema creation and pending-transfer close guard.
- Coordinator PostgreSQL, AI registry PostgreSQL, advancement review PostgreSQL, worker-note/Librarian audit PostgreSQL, and member program-income PostgreSQL steps also passed.
- The PostgreSQL service was disposable CI only. The scanner verdict in the integration test was stubbed; this does not prove a live ClamAV service is installed.
- Run: https://github.com/KingGreenland/GreenCo-concierge/actions/runs/48439703230

## Outside-test status

- Fast-forwarded the current Clone feature branch to commit `70d7a9b86a6e516640787340bc7bca8b987e031a` (52 commits ahead of its previous head; 0 behind).
- Deployed that commit to isolated Clone service `srv-dc9j8jou01pc73a9sa10`; deploy `dep-dccv4gjm8hqs73c2q9ug` reached **live** at 2026-12-10 00:30:35Z.
- New instance startup logs show five loopback health requests passed, all 12 Clone operational-log chains verified, and Master-directed worker/shared auto-connect remained disabled.
- Read-only DB diagnostics remain blocked by the existing Clone database isolation gate; no live DB query/write/migration was attempted.
- Independent outside smoke run: https://github.com/KingGreenland/GreenCo-concierge/actions/runs/48440407214
  - Homepage HTTP 200.
  - `/api/status`: local Clone readiness true; status label `degraded`.
  - Local conversation engine available.
  - Unauthenticated admin endpoint: HTTP 401.
  - Unauthenticated Connection Checker endpoint: HTTP 401, confirming the new route is deployed and not public.
  - Outside smoke correctly exited nonzero because ClamAV was not configured/reachable.
  - Reported gate blocker: `ClamAV scanner must be configured and reachable before gate activation`.
- New instance startup also reported all 12 Clone operational-log chains verified and five loopback health requests passed. Its read-only database diagnostic could not confirm PostgreSQL retrieval because the Clone database identity guard blocked it; no successful DB query, DDL, write, or Matrix mutation occurred.
- The database health ping remains suppressed until Clone database isolation is attested. The environment-key listing does not show direct isolation attestation keys; linked environment groups are not included in that listing, so the live identity remains unverified.
- ClamAV is still not configured/reachable. The outside route/authentication pass is not a gate-readiness pass.
- Read-only Render environment-key inventories (names only) show that **both the Clone and Master services have a direct `DATABASE_URL` key**. This does not prove they share the same database, but it means isolation cannot be assumed. No values were read. The Clone's direct key list does not show `CLAMD_HOST`, `GREENCO_CLONE_DB_ISOLATED`, `GREENCO_CLONE_DATABASE_NAME`, `GREENCO_CLONE_DATABASE_HOST`, or `GREENCO_CLONE_DATABASE_SERVICE_ID`; linked environment-group keys are not included in the inventory.
- Clone startup's read-only protected diagnostic passed its five loopback health requests but failed the database-readiness portion with a `RuntimeError`; the Evolver-to-Librarian PostgreSQL retrieval diagnostic also reported `postgres_not_verified`. No database write, DDL, or Matrix mutation was reported.
- The operational-log audit passed all 12 Clone chains. Coordinator worker remains disabled, and Master-directed worker/shared auto-connect remains held disabled.

A missing scanner or missing database-isolation attestation remains a failed gate prerequisite, not a waiver.

## Outbound acquisition scope audit

The current implementation gates the Librarian research-candidate workflow and the new bounded Checker batch. It is **not** a network-wide egress firewall. A targeted source audit found separate outbound clients in:
- `scripts/seed_kjv_knowledge.py` and `scripts/seed_us_business_knowledge.py` (direct seed/download functions; the business URL manifest is used by the new Librarian allowlist, but its legacy fetch function remains).
- `finance_data.py` (financial-data provider retrieval).
- `model_gateway.py` (model-provider transport).
- `central_concierge_connector.py` and `greenco_clone_mcp_bridge.py` / `greenco_clone_interface_client.py` (service/bridge integrations).
- `app.py` (loopback and configured internal-service health/coordination calls).

These are not all Librarian research calls, but the two seed scripts are knowledge-acquisition paths and must be migrated to the Checker or explicitly disabled before claiming every knowledge download is gate-controlled. The other API/service transports need their own classification and allowlist policy; this report does not claim they are intercepted by the Librarian gate.

## Live prerequisites still blocking gate activation

1. **ClamAV:** the current Render Clone runtime has no confirmed private ClamAV endpoint. The code now requires private/loopback-only scanner resolution and a successful EICAR self-test. No scanner bypass is permitted.
2. **Clone database identity:** the Clone's runtime does not yet provide verified `GREENCO_CLONE_DB_ISOLATED`, `GREENCO_CLONE_DATABASE_NAME`, `GREENCO_CLONE_DATABASE_HOST`, and `GREENCO_CLONE_DATABASE_SERVICE_ID` attestation. The environment-key listing shows direct keys only; linked environment groups are not included. No database values were read and no database connection/query/write/migration was attempted.
3. **Migration:** `migrations/20261209_connection_checker.sql` is present but has not been applied. Do not apply it until Clone-vs-Master database isolation, backup and restore are independently verified.
4. **Outside runtime test:** completed for the current deployment; core liveness/auth passed, while gate readiness correctly failed closed.
5. **Remaining knowledge egress paths:** legacy KJV and U.S. business seed scripts still contain direct fetch functions; migrate them through Checker or disable direct runtime use.

## Checklist disposition

- [x] Preserve Master and production isolation.
- [x] Port changes onto the current deployed Clone baseline; do not deploy the older 431-commits-behind branch.
- [x] Wire Librarian-owned open/acquire/scan/register/seal/close orchestration.
- [x] Preserve the intentional `transferring -> registered` transition, requiring bytes and durable Matrix registration reference.
- [x] Keep external source rights review pending; no automatic full-text ingestion.
- [x] Add read-only DB identity/schema guards and keep runtime DDL disabled.
- [x] Pass full internal regression suite.
- [x] Pass disposable PostgreSQL lifecycle and audit acceptance.
- [x] Pass real outbound HTTPS fetch test from independent GitHub-hosted runner; gate auto-closed in disposable CI.
- [x] Fast-forward the Clone's configured feature branch to the tested current-base commit.
- [x] Deploy this commit to the isolated Clone service only; deploy `dep-dccv4gjm8hqs73c2q9ug` is live.
- [x] Run the independent outside smoke against the updated Render Clone; core liveness/auth checks passed and the gate correctly failed closed on scanner readiness.
- [ ] Provide a private ClamAV endpoint and pass the live scanner self-test.
- [ ] Verify Clone-vs-Master DB isolation and backup/restore; then apply the reviewed Checker migration.
- [ ] Run the live Librarian gate end-to-end on Render and verify automatic closure.

## Current status

**Internal code and disposable-PostgreSQL acceptance: PASS.**
**Real outbound HTTPS from CI: PASS.**
**Render outside liveness/auth acceptance: PASS.**
**Render gate readiness: BLOCKED (ClamAV not configured; database isolation unverified).**
**Global outbound egress enforcement: NOT ESTABLISHED; only Librarian research acquisition is wired to this gate.**
**Live gate activation: BLOCKED by scanner and Clone database-isolation prerequisites.**

The gate was opened and automatically closed in the disposable CI PostgreSQL test. The Render Clone gate was not opened.


## Update — legacy seed acquisition paths disabled on Clone branch

The prior report's statement that the KJV and U.S. business seed scripts still contain direct fetch functions is superseded for the current Clone integration branch. On candidate `19867caf00c3db09bf6108c30827d960a67cc87d`, both scripts were changed to accept local files only; their direct download functions and network imports were removed. The U.S. business source-host allowlist remains as policy metadata for Librarian URL validation, not as a fetch implementation.

The first exact-head regression run found four compatibility errors because `librarian_orchestrator` imports that allowlist constant from the business seed module. The constant has been restored without restoring any network capability. A static egress regression test is being added to scan both seeders for network imports and outbound sinks.

Other outbound integrations remain distinct from Librarian knowledge acquisition and are not claimed to be intercepted by the Librarian gate: Frankfurter FX reference-rate lookup (currency codes only; no user records), OpenAI model gateway (explicit per-request provider-processing and cost approvals; public/non-sensitive data only; `store=false`), and fixed-host Clone interface/service transports. The static source inventory is not a network firewall and does not prove runtime traffic. These integrations remain subject to their own authorization, data-minimization, fixed-destination, and runtime verification controls. Global outbound-egress enforcement is **not established**.

The corrected candidate is pending fresh exact-head CI. No external source was fetched by the seeders; no Render deploy, live Matrix write, Master change, generated-code execution, or spending occurred.


## Update — fixed-host MCP bridge redirect control

A further outbound-path review found that the Clone MCP bridge used Python's default URL opener for its fixed Clone Render endpoint, which follows redirects. The bridge now uses a redirect-rejecting opener so its bearer-authenticated requests cannot be forwarded to a redirected host. Regression tests assert the rejecting opener is used and the redirect handler refuses a different host. Exact-head CI is required before this correction is closed.


## Update — FX and video-worker outbound client hardening

The FX client now uses a no-proxy HTTPS opener and rejects redirects to destinations other than its fixed Frankfurter endpoint. The video worker now requires a separate exact hostname approval matching its HTTPS origin, rejects IP/local/internal destinations and non-origin URL components, disables environment proxies, and rejects redirects before a signed request can be forwarded. No network request or video dispatch was performed during this code change.

These controls harden the two application clients only. They do not establish DNS pinning, host ownership, network-level egress denial, or global runtime egress enforcement. Browser automation remains disabled unless an isolated browser driver can enforce member authorization before every network request.
