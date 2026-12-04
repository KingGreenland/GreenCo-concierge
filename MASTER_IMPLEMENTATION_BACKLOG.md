# GreenCo Global — Master Implementation Backlog and Release Test Plan

> **Current controlling status:** Use [MASTER_PRODUCT_INDEX.md](MASTER_PRODUCT_INDEX.md) for the unified application, complete program catalogue, active candidate branch and current release gates. This document retains earlier audit evidence and historical branch checkpoints; older PR/branch references below are not the current release target. The active candidate is `integration/unified-product-acceptance` under draft PR #81; it is unmerged and undeployed.


**Audit date:** 2026-12-04  
**Repository:** KingGreenland/GreenCo-concierge  
**Deployment:** https://greenco-concierge.onrender.com

This is the single ordered checklist for requirements gathered across GreenCo Concierge conversations. It records source, test and deployment status honestly. It is not a claim that every feature is operational.

## Status definitions

- **Designed:** requirements or architecture documented.
- **Coded:** source exists.
- **Tested:** automated/manual tests passed for the identified commit.
- **Deployed:** feature exists in the verified live deployment and its live behavior was checked.
- **Blocked:** provider, owner setting, legal review, native client, user decision or infrastructure capability is missing.

A feature is not production-ready merely because its source exists or unit tests pass.

## Non-negotiable constraints

1. Initial capital ceiling: **$300**. No purchases, paid model/API use, subscriptions, paid infrastructure, provider commitments or other financial commitments without explicit owner approval.
2. Human authority remains final for money, legal agreements, patent decisions, production, publishing, vendor commitments, external communications, account access and irreversible actions.
3. Keep member profiles, messages, files, projects and customer workspaces tenant-isolated. Private content is not global training data by default.
4. Do not collect confidential customer project material until authentication, authorization, storage protection, retention, deletion and incident controls are verified.
5. Public capability claims must match live, tested behavior.
6. No GreenCo-created product is released for production/public distribution until the internal IP/security hold is cleared, evidence is recorded, required legal review is complete and an authorized human approves release. AI review is advisory, not a patent, legal opinion or freedom-to-operate guarantee.
7. Piggyback uses only authorized, enabled links and consenting peers. It never overrides certified radio power, network-owner limits, carrier rules or metered-data consent.

## Current verified baseline — 2026-12-03

| Area | Repository state | Live/deployment state |
|---|---|---|
| Public website and Python service | Source exists; homepage, health and status routes implemented | Render service deploys from main; latest confirmed deployment commit: adf890145e3d02b17b464e57754a200738d15957 |
| Owner authentication | Google OIDC/session implementation exists in main | Owner allowlist and session secret are configured; Google OAuth client ID/secret were still unconfigured in the last recorded audit |
| Customer/member authentication | Member account/session implementation exists on Concierge feature branch | Not confirmed on main or live |
| Personalized Concierge | Per-member preference/evolution foundation and navigation API exist on feature branch | Not confirmed live; no connected model-driven agent runtime |
| Adaptive learning/social intent | Consent-bound proposal/scoring foundation exists on feature branch | Not confirmed live; persistent global learning and social network incomplete |
| Signal Finder/device commands | Intent interpretation and command contracts exist on feature branch | No native device bridge or actual device actuation |
| Piggyback | Link policy, timed boost policy, relay scheduler, suggestions, approval workflow, typed/voice-transcript command parser and tests exist on feature branch | No native radio adapter, live encrypted peer transport or microphone integration |
| Health/emergency modules | Safety-oriented warning/context/program/handoff modules and tests exist on feature branch | Not confirmed live; not a substitute for emergency services or clinical care |
| Video/media | Video project-planning module exists on feature branch | No connected generation/editing/rendering provider; not a finished media suite |
| Program creation | program_creation_ai.py creates reviewable plans and performs initial safety screening | No model runtime, isolated code execution, durable customer workspace or automatic artifact delivery |
| Independent IP reviewer | Separate worker source exists in ip_guard_service.py | Separate worker deployment, credentials/model, monitoring and release-gate end-to-end verification are not confirmed active |
| Revenue participation | revenue_share.py calculates 5% in integer minor units | No verified checkout/webhooks, append-only ledger, connected-account settlement, refund/chargeback reconciliation or payouts |
| Database | PostgreSQL connectivity probe and database code exist | Application-side connection was reported passing by prior monitor; backup/restore drill and migration plan remain open; free database expires 2027-01-01 |
| Funding/markets | Planning/advisory documents and modules exist | No brokerage, trading, custody or automatic transfer capability |
| Vendor/manufacturing/distribution | Requirements and workflow plans exist | No verified end-to-end vendor, factory, carrier or fulfillment integration |
| Standalone Concierge product | Requirements documented | No packaged native phone/tablet/desktop app or signed update pipeline |

### Git and CI facts

- Main head observed in this audit: de0f2a2217ebc0ed73309e2409b34669480ac850.
- feature/emergency-dispatch-script is 90 commits ahead of main and includes member Concierge, adaptive learning, Signal Finder, health/emergency, video planning and Piggyback work.
- Latest observed feature-branch Actions run for commit 4b4bd62469798e25edbfd0bca279e66c27289da9 passed. A subsequent full run on commit a295d0f327f9af3f1957bd2f7dc824d898fb0365 completed successfully with **205 tests passed**. Documentation commits after that run have their own CI checks pending/completing.
- The feature branch is not the Render deploy branch. No live deployment of branch-only capabilities is claimed.
- Open staged PRs #13–#19 form the feature integration chain; PR #20 was previously merged into the chain. Separate PRs #11 and #12 are also open. Review and integrate deliberately; do not merge to production solely because a branch test passed.

## Ordered implementation work

### P0 — Release integrity and live reliability

- [x] **P0.0 PR dependency-chain review.** Inspected live PR metadata and changed-file inventories for PRs #11–#33. Identified #12 as superseded by broader PR #13 and #19 as an alternate-base review of the same head as #21; both redundant review paths were closed without deleting feature code. Confirmed #27/#29 and #31/#32 are already merged into the Business Operations development branch, while #33 is still stacked on #26. Repeated edits to shared files are expected stacked diffs and must be validated cumulatively; no duplicate runtime module was inferred from filenames alone. Detailed dispositions are recorded in FINAL_PROGRAM_COMPLETION_AUDIT.md. **Completed source-control review; no merge to main or deployment.**


- [ ] **P0.1 Source/deployment reconciliation.** Record exact main SHA, feature-chain SHA and deployed Render SHA. Review staged PR chain and conflicts. Produce one tested release candidate.
  - Pass when: no unexplained source/deploy drift; CI green on exact candidate SHA; release notes identify included/excluded features.
- [ ] **P0.2 Live route verification.** Externally test /, /health, /api/status, /products, /terms, /privacy, /ip-clearance, member endpoints and protected admin endpoints.
  - Pass when: expected status codes/schemas are recorded, unauthorized calls are denied, and no secrets/personal data leak.
- [ ] **P0.3 Render health check.** Set service health-check path to /health and verify it is retained.
  - Pass when: Render reports healthy using the application health route.
- [ ] **P0.4 Database continuity.** Verify app-side PostgreSQL access, role privileges, backup availability, restore into a test database, retention and migration path before free database expiry 2027-01-01.
  - Pass when: a documented successful restore drill exists; no broad public database IP allowlist is added.
- [ ] **P0.5 Monitoring/recovery.** Verify scheduled uptime monitor, CodeQL and Dependabot findings; add log review, alert ownership, rollback and incident checklists.
  - Pass when: monitoring produces recorded results and an operator can identify the deployed SHA and restore the prior known-good release.

#### December 4 verified additions (staged candidate only)

- [x] Added fail-closed artifact security module `artifact_security.py`: filename/path traversal and active-content extension checks, supported media-type and file-signature checks, 10 MiB upload limit, SHA-256 fingerprinting, and ClamAV INSTREAM scanning. Scanner absence, timeout, malformed response or malware detection rejects the evidence upload.
- [x] Wired complaint evidence ingestion to require a clean scanner result before persistence. Added regression tests for clean scans, malware, scanner outage, invalid file signatures, unsafe filenames and health/status reporting.
- [x] Added a Playwright/Chromium browser smoke workflow covering primary navigation, nine public routes, JavaScript page errors, health/status JSON and mobile horizontal overflow. Exact initial browser workflow run #1 passed; standard regression workflow run #1775 passed. CodeQL run #1207 was still in progress at this checkpoint.
- [ ] Antivirus service deployment/configuration remains open: no ClamAV daemon is configured in Render, so evidence uploads correctly remain blocked. This code is not a live antivirus deployment.
- [ ] Browser smoke coverage is not a full interaction suite. Authenticated customer journeys, every button/action, payment sandboxes, real provider integrations and production-browser behavior still require dedicated tests.

### P1 — Identity, tenant isolation, security and privacy

- [ ] **P1.1 Activate owner OIDC.** Configure Google OAuth client settings in Render without exposing secrets; test both allowlisted owners and deny an unlisted account.
  - Pass when: sign-in, expiry, logout, state/CSRF protection and owner-only admin/IP routes work.
- [ ] **P1.2 Customer identity.** Integrate member accounts into the release candidate; add verified email, recovery, MFA/passkey roadmap, session revocation, account deletion/export and abuse throttles. **Implemented on feature branch:** 3-failure/5-minute lockout; neutral forgot-password request with 30-minute single-use hashed reset tokens; 10 one-time 128-bit backup recovery codes with current-password reauthentication for generation; session revocation and token/code invalidation after recovery. Regression tests added; latest checks pending.
  - Pass when: cross-account access tests fail closed and every private object has server-side ownership checks; email verification, recovery and MFA remain outstanding.
- [ ] **P1.3 Private workspaces.** Build tenant-scoped projects, files, history, preferences, approvals, tasks and deliverables with encrypted storage and retention/deletion.
  - Pass when: test tenants cannot read/mutate one another's records; export/deletion/audit tests pass.
- [ ] **P1.4 Repository/supply-chain review.** Review public Git history for secrets/confidential material; enable secret scanning/push protection where available; rotate exposed credentials; resolve/document CodeQL and dependency alerts.
  - Pass when: scan and remediation evidence are recorded. No invention disclosures, customer files or secrets in public GitHub.
- [ ] **P1.5 Security/abuse operations.** Add rate limits, abuse detection, incident reporting, audit events, backup encryption and breach response.
  - Pass when: abuse cases, owner alerts and recovery procedures are tested.

### P2 — Concierge runtime and Create All Needs pipeline

- [ ] **P2.1 Model gateway.** Provider abstraction, strict schemas, timeouts, bounded retries, usage metering, model allowlist, tenant quotas and hard default-disabled spend ceiling.
  - Pass when: no provider call occurs without credentials and owner-approved budget; test provider can be swapped without business-logic changes.
- [ ] **P2.2 Durable project orchestrator.** Intake → clarification → research → scope/estimate → customer approval → build → test → independent review → delivery → support.
  - Pass when: state, task dependencies, progress, retries, resumability and human escalation persist.
- [ ] **P2.3 Specialist agents.** Typed contracts for requirements, research, architecture, coding, QA/security, media, delivery and support agents.
  - Pass when: agents exchange validated artifacts and cannot grant permissions, approve their own work, spend, publish or deploy.
- [ ] **P2.4 Research/source handling.** Dated citations, licensing checks and prompt-injection-resistant retrieval; external content remains untrusted data.
  - Pass when: source URLs/timestamps are retained and external instructions cannot override system policy.
- [ ] **P2.5 Isolated code execution.** Disposable per-project sandboxes, resource limits, egress policy, no production credentials, artifact scanning and cleanup.
  - Pass when: generated/customer code never executes in the public web process; isolation and cleanup tests pass.
- [ ] **P2.6 Delivery/quality gates.** Source/editable files, build/run instructions, dependencies/licenses, test report, limitations and change log.
  - Pass when: every promised deliverable opens/runs and satisfies approved acceptance tests or is marked incomplete.
- [ ] **P2.7 Business Operations automation intake.** Candidate now captures creation source mode, selected automation/CAD/visual/plant capabilities, target systems and desired export formats, then creates a deterministic capability plan.
  - Pass when: exact-head CI passes and the intake is connected to approved vision/CAD/workflow adapters, isolated artifact generation, validation and downloadable deliverables. Current implementation is planning-only.

### P3 — Individual Concierge and social/collaboration platform

- [ ] **P3.1 Member-specific evolution.** Persistent member preferences, conversation style, interests, goals and feedback; user controls to inspect, correct, pause, reset and delete.
  - Pass when: learning remains private to that member.
- [ ] **P3.2 Consent-bound platform improvements.** Separate private personalization from aggregated learning; proposals include evidence, confidence, risks and rollback.
  - Pass when: private content/sensitive traits are not shared by default; sensitive changes require human approval.
- [ ] **P3.3 Social network.** Persistent posts, profiles, follow/connect, comments, reactions, groups, messaging, notifications, blocking, reporting and moderation.
  - Pass when: ownership, privacy, deletion, blocking, spam/scam and moderation tests pass; chronological feed remains available.
- [ ] **P3.4 Jobs/collaboration.** Verified listings, applications, collaboration requests, status and fraud reporting.
  - Pass when: applicant data is limited to authorized parties and provenance/report flows work.
- [ ] **P3.5 Human connection.** Consent-first introductions and contact exchange.
  - Pass when: no contact data is disclosed before both parties consent.
- [ ] **P3.6 Central federation worker foundation.** Durable PostgreSQL queue, idempotent delivery, stale-lease recovery, bounded retry/backoff, dead-letter state, reply persistence-before-ack, owner/admin peer registry and queue-management APIs are present in the consolidated candidate. The current candidate head has not yet passed a fresh full CI run; worker remains disabled and undeployed.
  - Pass when: exact-head tests/CodeQL pass, managed secrets and approved peer config are set, egress/DNS controls are enforced, separate worker deployment is verified, and two-company end-to-end tests pass.
- [ ] **P3.7 Federation identity/transport contract.** UUID company identity is aligned across Business Matrix, handoff envelope and signed connector; handoff-to-transport conversion is implemented in the candidate.
  - Pass when: exact-head tests pass and cross-tenant replay, impersonation, rotation, revocation and isolation tests succeed.

### P4 — Media and standalone Concierge products

- [ ] **P4.1 Media adapters.** Approved providers for video, animation, effects, audio, captions, presentations, editing and rendering; job queues/progress.
  - Pass when: a test project creates a real playable/rendered artifact with rights, cost and content checks.
- [ ] **P4.2 Media workspace.** Asset uploads, versions, timeline/storyboard metadata, edit instructions, previews, exports and cleanup.
  - Pass when: a test commercial/documentary/social clip can be created, revised, exported and reopened.
- [ ] **P4.3 Standalone client.** Phone/tablet/desktop packages with secure authentication, sync, offline queue and signed updates.
  - Pass when: supported builds, update/rollback, accessibility, privacy and sync tests pass.
- [ ] **P4.4 Connected-device bridges.** Authorized platform APIs, explicit pairing, capability checks, revocation and audit.
  - Pass when: unpaired devices cannot receive commands and sensitive commands require confirmation.

### P5 — Piggyback connectivity

- [ ] **P5.1 Native telemetry.** Signed adapter reports only user-authorized interface metrics/capabilities.
  - Pass when: collection is transparent, unsupported platforms degrade safely, and no hidden network/credential discovery occurs.
- [ ] **P5.2 Timed performance mode.** Connect start/stop command to OS-supported preferences and restoration.
  - Pass when: activation is reported only after native confirmation; prior settings restore on expiry, stop, crash or error.
- [ ] **P5.3 Multi-link transfer.** Real download chunking across authorized links with checksums, retries, reassembly and cancellation.
  - Pass when: controlled downloads verify byte-for-byte and respect user/network-owner caps.
- [ ] **P5.4 Concierge relay.** Rendezvous, authenticated pairing, end-to-end encryption, integrity checks, quotas, acknowledgements, retries and revocation.
  - Pass when: peers opt in per session; revoked peers receive no further data; no covert bandwidth use/policy evasion.
- [ ] **P5.5 Voice activation.** Native speech capture with OS permission and microphone indicator; transcript feeds existing parser.
  - Pass when: spoken/typed activation and stop commands produce identical safe confirmations and audit events.

### P6 — Payments, 5% participation and marketplace

- [ ] **P6.1 Merchant readiness.** Complete Stripe business verification and website/legal requirements; test mode until provider approval.
  - Pass when: approved account and test credentials exist; secrets never enter source/chat.
- [ ] **P6.2 Product agreements.** Versioned product-specific agreements, customer/rights-holder acceptance, eligible product IDs, scope, base, refunds, term and termination.
  - Pass when: no transaction accrues commission without accepted agreement linked to the product/rights holder.
- [ ] **P6.3 Payment orchestration.** Hosted checkout, signed webhooks, idempotency, refunds, disputes/chargebacks and reconciliation.
  - Pass when: duplicate/out-of-order events cannot double-charge or double-credit.
- [ ] **P6.4 Commission ledger/settlement.** Append-only entries; 5% of qualifying ex-tax, ex-refund product proceeds; processor fees shown separately; internal and approved outside-vendor sales facilitated through GreenCo.
  - Pass when: calculation, seller/GreenCo balances, refund reversals, exports and provider reconciliation agree.
- [ ] **P6.5 Marketplace/fulfillment.** Seller onboarding, catalogue, inventory, cart/order state, shipping, tracking, returns and disputes.
  - Pass when: provider sandbox order lifecycle completes and payment/shipping data remains private.
- [ ] **P6.6 Launch approval.** Legal, tax, accounting and payment-provider review plus explicit owner approval.
  - Pass when: no live money movement before all reviews/tests are recorded.

### P7 — Independent IP/security review and release control

- [ ] **P7.1 Deploy reviewer separately.** Deploy ip_guard_service.py as least-privilege worker with provider/model config, budget, separate token, logs and health monitoring.
  - Pass when: synthetic test case is reviewed; customer source/secrets are not sent by default.
- [ ] **P7.2 IP case registry.** Product ID, contributors/rights holders, disclosure controls, invention metadata, public search evidence, reviewer findings, counsel status, filing/license references and decision history.
  - Pass when: private evidence access is restricted and confidential disclosures are absent from public GitHub.
- [ ] **P7.3 Enforce gate everywhere.** Publishing, production, manufacturing, vendor handoff and marketplace release endpoints all fail closed.
  - Pass when: missing/pending/rejected/expired clearance blocks each route; only authorized human approval releases.
- [ ] **P7.4 Qualified legal review.** Patent counsel review of ownership, prior art, filing/acquisition/licensing and freedom to operate.
  - Pass when: counsel decision is recorded privately; AI output alone never clears legal release.

### P8 — Funding, vendors, manufacturing and future programs

- [ ] **P8.1 Funding/markets.** Sourced research, watchlists, investor materials and scenarios; trades, custody, transfers and investment decisions stay disabled without separate controls and human approval.
- [ ] **P8.2 Vendor/supplier network.** Verified onboarding, capability, quotes, compliance, insurance, quality and delivery records.
- [ ] **P8.3 Manufacturing handoff.** Versioned specifications, bills of materials, quality plans, inspection evidence, traceability and change approvals.
- [ ] **P8.4 Sales/distribution.** Licensing, orders, distribution, returns and vendor reconciliation after marketplace/payment gates.
- [ ] **P8.5 Industrial campus/planetary settlement R&D.** Separate staged research programs; do not present facilities, robots, spacecraft or manufacturing lines as current web capabilities.
- [ ] **P8.6 Open Discovery Initiative.** Keep Hugging Face project as a linked separate project until authentication, APIs, ownership and sync are deliberately integrated and tested.

## Finished-product test gates

A release candidate is ready for controlled testing only when all applicable gates are green:

1. Build: dependency install, Python compile and reproducibility checks.
2. Unit/regression: complete suite passes on exact candidate SHA.
3. Integration: database, auth, member workspace, mocked/test model gateway, IP reviewer, sandbox payments and external adapters pass contracts.
4. Security: CodeQL, dependency/secret scans, tenant isolation, IDOR, CSRF, session, rate limit, prompt injection, upload and sandbox tests.
5. Privacy: consent, minimization, retention, export, correction and deletion tests.
6. Functional: end-to-end request-to-artifact; member evolution; consented collaboration; media artifact; authorized Piggyback download; synthetic IP-gated release; Stripe sandbox purchase/refund/commission reconciliation.
7. Operations: health route, scheduled monitor, backup restore, logs, alert, incident response and rollback.
8. Human sign-off: owner approves launch scope; relevant legal/accounting/provider reviews complete.

A feature missing a provider, native app, legal review, customer consent or owner approval remains **blocked**, not passed.

## Immediate next actions

1. Complete release-branch integration review; feature branch is not live.
2. Revisit Render health-check configuration, OAuth client setup, live endpoint checks and database backup/restore.
3. Keep member intake, AI provider calls, IP reviewer runtime, payment collection, payouts and product release disabled until their individual gates pass.
4. Build durable customer workspaces/orchestration before enabling customer project intake.
5. Work P0 through P7 in order; update this file and DEVELOPMENT_LOG.md with exact commits, CI runs and deployment evidence.

## Explicitly not claimed

This audit does not claim an autonomous GPT running 24/7, live AI program generation, a finished standalone app, production media generation, antenna power amplification, encrypted peer transfer, live Stripe billing, active 5% collection/payouts, a deployed independent patent reviewer, patent protection, manufacturing capacity or investment execution.


## December 3 integration checkpoint

- Full feature branch is staged for consolidated inspection in draft [PR #21](https://github.com/KingGreenland/GreenCo-concierge/pull/21), targeting `main`.
- Candidate head: `1ca33a491861511f719a494bc3ba5f89b87dd5ca`; PR test run #481 (`47204421821`) passed dependency installation, Python compilation and regression tests.
- The PR is 97 commits / 76 files and is **not merged or deployed**. Successful CI does not close the remaining P0/P1 gates.
- Current Render deployment is still `adf890145e3d02b17b464e57754a200738d15957`; `main` is 16 commits ahead. Render auto-deploys `main`, so do not merge without release review and owner authorization.
- Live direct route checks remain unverified in the current inspection environment; Render health-check path is still blank and requires dashboard setting to `/health`.
- Continue with code/security review of PR #21, then P0 live route/database/backup recovery work, then owner authentication and tenant isolation. Keep all paid/runtime/payment activations off until their gates and owner approvals are satisfied.


## December 3 remediation dispositions

### Fixed in the staged integration branch
- [x] Shared site Concierge iframe now starts hidden; launcher opens it on user activation.
- [x] API rate limits now use isolated per-purpose buckets: 60 general API requests/10 minutes, 10 member registration/login requests/10 minutes, and 5 complaint-intake requests/10 minutes.
- [x] OAuth login/callback/logout and Hugging Face redirect handlers now terminate their response path instead of falling through to subsequent route handling.
- [x] Regression tests cover the above defects; latest PR #21 head `e7cbb3ea838e9e32f2b97d660c69e48365f442a2` passed GitHub regression workflow #494.

### Still open; requires external configuration, live verification or additional implementation
- [ ] Set Render service health-check path to `/health` in the Dashboard; connected Render tools expose no health-check-path update operation.
- [ ] Verify owner Google OAuth client ID/secret, redirect URI, allowlist and successful production login without exposing secrets in chat.
- [ ] Perform live HTTPS smoke tests for homepage, Concierge widget, member login/profile, admin authentication and API status.
- [ ] Configure and test PostgreSQL backup/restore; migrate off the Free database before its 2027-01-01 expiry.
- [ ] Complete security/privacy review of 104-commit integration candidate and confirm tenant isolation, session lifecycle, abuse controls and account recovery/MFA requirements.
- [ ] Connect approved model provider and secure isolated code execution; no paid provider calls without owner approval.
- [ ] Complete Stripe verification, checkout/webhooks, 5% ledger/reconciliation/refunds/payouts; no live money movement until owner approval.
- [ ] Build native microphone/device connectivity and encrypted opt-in relay adapters; current Piggyback modules are policy/command foundations.
- [ ] Deploy independent IP reviewer and fail-closed release integration; qualified patent/legal review and human release approval remain mandatory.

PR #21 remains draft and unmerged. Render auto-deploys `main`; do not merge until the above P0/P1 release gates are satisfied and the owner explicitly authorizes production publication.


## December 4 full-program audit addendum

- The comprehensive cross-conversation requirements inventory and dependency-ordered release checklist now live in [FINAL_PROGRAM_COMPLETION_AUDIT.md](FINAL_PROGRAM_COMPLETION_AUDIT.md). Use that document as the detailed audit companion to this master backlog.
- The integrated feature branch at 0391d0d passed full CI run 663. This does not mean the code is deployed or that all provider/native integrations are active.
- Secure company-side federation is implemented and tested. A central-side signed HTTPS client was added in PR #33; its focused tests and the full suite passed on PR head 685e55a44c849b7a7898606f48f154f1e76579ee in Actions run 665.
- Central federation worker, durable PostgreSQL queue, owner/admin peer registration/revocation and queue status/retry APIs are now present in the consolidated candidate; exact-head CI remains unverified. Managed secret deployment, DNS/IP egress controls, separate worker deployment, live peer pairing and two-tenant end-to-end verification remain open.
- PR #33 is a draft stacked on feature/business-operations-custom-development. No default-branch merge or Render deployment has occurred.
- The remaining P0–P6 items in FINAL_PROGRAM_COMPLETION_AUDIT.md are still release blockers or provider/owner/legal/native-integration dependencies. No feature is to be described as live solely because its source or tests exist.


## December 4 superseding candidate status — head 7e60aba7

- Consolidated candidate branch: feature/final-program-readiness-and-central-connector at 7e60aba7. PR #33 is clean against feature/business-operations-custom-development (84 commits ahead, 0 behind, 29 files, 2,817 changed lines). PR #34 to main is dirty (369 ahead, 26 behind, 127 files, 15,156 changed lines); do not merge either PR without owner approval.
- PR #28's distinct Business Operations intake layer has been recovered into the candidate. It records source mode, capability choices, target systems and desired output formats and creates a deterministic plan only. It does not perform vision analysis, CAD export or live automation.
- PR #29/#30 source (business matrix/tenant, plant marketplace and federation contract modules plus UI/API/tests) is present in the candidate, but not in the #26 base branch or main.
- The central federation worker and owner/admin APIs are source-complete foundations, not operational. The worker is disabled; no live credentials or peers are configured; no two-company test or Render worker deployment exists.
- Exact-head tests/CodeQL are not confirmed for 7e60aba7. Prior passing runs on 0a6e845 do not verify this newer candidate. Main/live Render status and owner activation gates remain separate.


### December 4 live-environment and source reconciliation checkpoint

- Render service remains on the free web-service plan, auto-deploying the GitHub main branch. Current deployed commit is adf890145e3d02b17b464e57754a200738d15957; the feature candidate is not deployed.
- Render service health-check path is still blank. The connected Render actions available in this session do not expose a health-check-path update operation; set it to /health in the Render Dashboard and verify.
- Current main commit observed: b315d960b0ca1cae33b52a3b02298b2544a8d94b. The consolidated feature branch comparison reports 446 commits ahead and 1 behind, with merge base 7a426065820a6cd5f4fe6917f014da4a7e55004b. This is a large integration candidate, not an approved release. Do not merge/deploy without conflict review and owner approval.
- Render PostgreSQL instance greenco-concierge-db is available on the free plan and expires 2027-01-01T16:10:58Z. Its IP allow-list is empty. A read-only query from the hosted Render connector was blocked by that allow-list; no allow-list widening was attempted. Backup/restore and migration remain unverified.
- Latest code test run on commit 7b85a721320d8d764d69368bb0b8cb26e7488383 passed compilation and all 428 regression tests. CodeQL run #1217 was still in progress at this checkpoint. Browser smoke run #1 on the preceding code-identical candidate passed all steps; the browser suite itself was not changed by the later ClamAV protocol-test-only commit.
- No production route smoke test was recorded from this session: the external browser fetch could not access the Render URL, and Render request logs returned no request records. Treat live route verification as open.


## December 4 — personal device command center architecture

- Added [PERSONAL_DEVICE_COMMAND_CENTER.md](PERSONAL_DEVICE_COMMAND_CENTER.md) to capture the requested phone-as-command-center design: OS-permission-based capability profiling, phone/laptop/desktop enrollment, secure device registry, resource-aware task placement, encrypted relay, desktop companion and owner-visible remote sessions.
- Defined a staged implementation path: capability contracts; native mobile shells; secure pairing; limited laptop task worker; visible remote viewing/input; cross-device orchestration; independent security and physical-device testing.
- Explicit boundary: no silent takeover, covert remote access, hidden surveillance, permission bypass, or unrestricted shell. Device owners enroll and can see, limit and revoke sessions. The user's ability to work away from the laptop is supported through approved remote sessions, not invisible access.
- Current implementation remains design-only for this feature. Existing browser automation, company federation and device-intent contracts are not a native personal device fleet. No mobile app, device pairing, remote desktop session or live device control is active.
- Next engineering step: implement and test device/capability/pairing/task/revocation contracts with execution disabled; then build native shells and secure enrollment. Physical iOS/Android and Windows/macOS/Linux testing remains mandatory.
- No paid service provisioned, no credentials requested, no production deployment, and no change to the $300 spending ceiling.


## December 4 — source generation/runtime completion checkpoint

### Completed on the integration branch
- [x] Added a bounded OpenAI Responses API source-generation gateway with secret-only environment configuration, fixed HTTPS destination, redirect rejection and request/response limits.
- [x] Restricted external processing to explicitly approved public, non-sensitive briefs; require the server-side owner usage flag.
- [x] Added owner-authenticated generation, owner-scoped database artifacts, integrity hashes, expiry cleanup and authenticated downloads.
- [x] Added Program Studio UI for explicit external-processing consent, generated-source download and separate Python sandbox approval.
- [x] Added a disposable Render Sandbox adapter with deny-all egress, bounded command/output, no guest API credentials and cleanup attempt.
- [x] Added regression and browser coverage for consent, auth, artifact ownership, sandbox gates, and UI behavior.
- [x] Regression, browser-smoke and CodeQL all passed on earlier exact candidate commit 20a40b2ac1f14c4976a12ef7c4171e77ea21a647 (442 tests); later UI/consent changes require their own exact-head rerun.

### Still blocked / not live
- [ ] Owner must configure OPENAI_API_KEY, OPENAI_MODEL and approve MODEL_USAGE_ENABLED=true; no external model calls or API spend occurred.
- [ ] Owner must configure RENDER_API_KEY, RENDER_WORKSPACE_ID and approve PROGRAM_SANDBOX_ENABLED=true; no real sandbox was created or run.
- [ ] Run a real, owner-approved sandbox smoke test and verify billing/cleanup; no sandbox cost has been incurred by this work.
- [ ] Verify database backup retention and perform a non-production restore before the free database expiry on 2027-01-01.
- [ ] Set Render health-check path to /health; connected service tools do not expose this setting.
- [ ] Reconcile the large candidate branch against main and perform final release/security review. Do not merge or deploy without owner approval.
- [ ] Complete media/movie generation, image-to-CAD, native phone app, personal device pairing, laptop remote control and other platform adapters in their own staged projects.

## 2026-12-04 runtime and operations update

### Code implemented in the staged branch
- [x] Add bounded OpenAI Responses API source-generation adapter with explicit consent, no response storage, and a separate owner-controlled usage-cost flag.
- [x] Add owner-authenticated source generation, Postgres artifact persistence, 30-day expiry, safe download and checksum verification.
- [x] Add Render Sandboxes SDK adapter for disposable Python execution with deny-all egress, bounded command/output and termination attempt; keep disabled by default.
- [x] Add encrypted PostgreSQL backup and non-destructive non-production restore utility with unit tests.
- [x] Add ClamAV daemon reachability probe and preserve fail-closed upload policy.
- [x] Make `/health` readiness return 503 when a configured database is unreachable.
- [ ] Complete exact-head CI/CodeQL validation on the latest validation commit.

### Live operations still blocked
- [ ] Configure OpenAI provider secret/model and approve API usage costs before enabling `MODEL_USAGE_ENABLED`.
- [ ] Configure Render Sandbox API key/workspace and approve billable test execution before enabling `PROGRAM_SANDBOX_ENABLED`.
- [ ] Provision private ClamAV service and test clean/infected/unreachable outcomes against the live daemon.
- [ ] Run encrypted `pg_dump` backup to durable storage and verify restore against a separate non-production database.
- [ ] Set Render health-check path to `/health` in Dashboard and verify live routes after approved deployment.
- [ ] Implement and test Stripe Connect checkout, signed webhook ingestion, application-fee collection, refunds, reconciliation and payouts before enabling payments.
- [ ] Reconcile the large candidate branch against `main`; do not merge/deploy without review and explicit approval.

## 2026-12-04 adaptive local extension manager

### Implemented on the validation branch
- [x] Add responsive `/extensions` management screen and homepage navigation link.
- [x] Assess browser-exposed approximate RAM class, logical processor count, storage quota and network profile without sending a device profile to the server.
- [x] Use a conservative lightweight tier when the browser does not expose RAM (notably some iOS Safari versions); never infer missing memory.
- [x] Add locally persisted feature toggles and resource gates: Quick Notes, SHA-256 file integrity, text/code preview, single-image preview and batch-image thumbnails.
- [x] Bound local file sizes and preview counts; keep notes/files in the browser and avoid arbitrary downloaded extension code.
- [x] Add Python route assertions and Playwright tests for 320px mobile layout, low-memory behavior, local note persistence and high-memory feature unlocks.
- [ ] Run exact-head Python regression, browser smoke and CodeQL workflows.
- [ ] Validate on physical iOS Safari, Android Chrome, low-memory phones and desktop browsers; browser-reported memory is approximate and does not represent currently free RAM.
- [ ] Future signed extension packages require publisher signatures, permission review, isolation, rollback and revocation; do not install arbitrary code.
- [ ] Future Master Concierge task placement requires enrolled devices, encrypted pairing, visible sessions, per-task authorization and owner revocation. Not part of this local extension screen.

The extension manager is coded on the validation branch only. It is not yet merged or deployed to Render. The local feature modules are real browser-side utilities; they do not imply that the movie creator, local AI models, CAD integrations or remote device control are already operational.
