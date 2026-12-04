# GreenCo Global — Master Implementation Backlog and Release Test Plan

**Audit date:** 2026-12-03  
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

- [x] **P2.1 Model gateway foundation.** Provider abstraction, strict JSON contracts, timeouts, bounded response sizes, exact HTTPS host allowlist, OpenAI Responses and Anthropic Messages adapters, token metering, PostgreSQL usage ledger, UTC-day budget reservation, per-request cap and default-disabled owner/provider/spend gates.
  - Foundation pass: provider calls are impossible until all approval flags, credentials, model, host allowlist, rate card and positive caps are configured; mock adapter tests exercise provider switching without changing specialist business logic.
  - [ ] Runtime activation: owner selects provider/model, verifies current pricing and terms, supplies credentials, approves a budget and completes privacy/security review. No live provider calls or charges have occurred.
- [ ] **P2.2 Durable project orchestrator.** Intake → clarification → research → scope/estimate → customer approval → build → test → independent review → delivery → support.
  - Pass when: state, task dependencies, progress, retries, resumability and human escalation persist.
- [~] **P2.3 Specialist role foundation.** Typed, tool-disabled roles exist for requirements, research, architecture, software, QA/security, media, CAD/engineering planning, delivery and support. The member project panel requires provider/model-specific consent and returns drafts for customer review.
  - Remaining: connect real approved model runtime; add typed artifact exchange, coordinator/dependency graph, handoffs and bounded retries. Roles cannot grant permissions, approve their own work, spend, publish or deploy.
- [~] **P2.4 Research/source foundation.** Crossref, arXiv and Europe PMC scholarly search; dated citation metadata, DOI/source URLs, conservative license classification, bounded abstract excerpts, private tenant-scoped source registry and untrusted-source markers.
  - Remaining: general web/news/patent/regulation/market connectors, safe URL import/extraction, citation verification/conflict resolution, and consent-governed research-agent context. External instructions remain untrusted data.
- [~] **P2.5 Isolated code sandbox foundation.** A separate Render Sandbox worker, durable tenant-scoped job queue, fixed Python/Node validation tasks, bounded source/output/runtime, deny-all egress, no credentials passed to the sandbox, heartbeat-gated queueing, a PostgreSQL-enforced global concurrency cap and terminate-after-job cleanup. Runtime remains disabled until explicit owner approval and a private imported image/group are configured.
  - Remaining: exact-head CI, actual staging sandbox acceptance after spend approval, attachment malware-scan integration, sandbox output artifact transfer, additional language runtimes and cleanup/timeout drills.
- [~] **P2.6 Versioned artifact and delivery foundation.** Private member/project artifact store, filename version history, SHA-256 hashes, download-only responses, explicit member approval/rejection/delivery states and deletion of draft/rejected versions.
  - Remaining: AI-generated artifact manifests, sandbox output transfer, malware scanning, automated validation/test reports, CAD/image previews, build/run instructions and dependency/license reports. Approval is not patent clearance or production release.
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


## December 4, 2026 — Create Anything platform build sequence

The user's priority is a fully working, user-friendly creation platform. Public discoverability, launch marketing and live production deployment are secondary until the product's core workflows are complete. Work proceeds one stage at a time; when an external credential, provider, legal decision or user approval blocks progress, record the blocker and resume at the same stage.

### Stage 1 — Customer project workspaces
- [x] Durable PostgreSQL project records scoped to the authenticated member.
- [x] Project lifecycle with requirements, research, scope, approval, build, test, review, delivery, support and blocked states.
- [x] Project event history.
- [x] Explicit member approval required before build approval and delivery.
- [x] Authenticated, same-origin API routes with request limits.
- [x] Customer-facing project creation form, project list, status and history view, and approval controls in the member workspace.
- [x] Regression tests for authentication, cross-origin rejection, project creation, member-scoped listing, and approval gate.
- [x] Exact-head regression workflow 47255825092 passed on 78d4c04ba1c1715192077d7ede3154ad67e834fc (419 tests).
- [ ] Exact-head CodeQL workflow 47255825058 pending at the time of this entry.
- [ ] Runtime verification against a configured PostgreSQL environment and signed-in browser session remains to be completed; source/CI success is not proof of live DB operation.

Implementation review: draft PR #48, targeting the consolidated candidate branch. Do not merge or deploy without explicit owner review.

### Stage 2 — File and media intake
- [x] Member-scoped, project-owned multipart uploads; authenticated list, download and delete routes.
- [x] File name, extension, content signature/structure and office archive validation; client MIME values are ignored.
- [x] 10 MB/file, 30 MB/project, 100 MB/member and 30-file/project limits.
- [x] Private PostgreSQL BYTEA storage, no public URLs, attachment-only downloads, nosniff and no-store headers.
- [x] Durable quarantine queue, bounded scan attempts, scan audit events and clean-only future AI retrieval helper.
- [x] Fail-closed ClamAV INSTREAM client and optional worker; scanner is disabled until a private TCP endpoint is configured.
- [x] Unit, HTTP route and PostgreSQL integration coverage added.
- [ ] Configure and run a private ClamAV service plus background worker in staging; do not expose ClamAV TCP publicly.
- [ ] Verify signed-in browser upload/download/delete against a staging PostgreSQL database.
- [ ] Add OCR, image/document extraction, CAD parsing, previews and explicit consent-governed AI ingestion in later stages.
- [ ] Move large media to private object storage when usage requires it; no paid storage has been approved.

Implementation: draft PR #49, stacked on Stage 1 PR #48. Exact-head PR regression and PostgreSQL integration passed on 95fff5e92d8e57085b49d414492ec7021a46c55a (run 47257755595); CodeQL passed (run 47257755600). The private scanner service and signed-in staging browser acceptance remain pending. Do not merge or deploy without explicit owner review.

### Next stage
Stage 3 — Provider-neutral AI model gateway and specialist reasoning: model selection/routing, provider credentials stored only in secrets, per-task context and token/cost limits, structured tool permissions, tenant-scoped prompts, audit trails, human approval gates and a safe fallback when no model provider is configured. No provider purchase or credential activation without owner approval.

### Platform build sequence
1. Customer project workspaces (Stage 1 above).
2. File and media intake.
3. Provider-neutral AI model gateway and specialist reasoning.
4. Research/discovery connectors.
5. Creation engine for applications, websites, code, documents and designs.
6. Isolated build/test environment.
7. CAD and engineering automation.
8. Quality review, packaging and delivery.
9. Customer commerce and 5% transaction accounting.
10. Consent-governed continuous improvement.

Current boundary: project workspaces are implemented in the draft candidate; model execution, file uploads, code execution, external connectors, payments, deployment and autonomous agent execution remain disabled or incomplete.



### Stage 3 — Provider-neutral AI gateway and specialist reasoning (source foundation in progress)
- [x] Provider-neutral gateway contract and provider registry.
- [x] OpenAI Responses API adapter with `store=false` and no requested tools.
- [x] Anthropic Messages API adapter using the Messages request/usage contract.
- [x] Google Gemini generateContent adapter with thought-token-aware usage metering.
- [x] Generic GreenCo JSON adapter for a reviewed proxy or future provider.
- [x] Owner-only approval flags, exact HTTPS host allowlist, API secrets from environment only, response/time/token bounds and redirect rejection.
- [x] Per-request worst-case cost reservation, UTC-day PostgreSQL global and per-member budget ledgers and metered settlement; hard global daily ceiling cannot exceed $300.
- [x] No prompts or outputs stored in the usage ledger.
- [x] Versioned member consent bound to the current provider/model, with revocation.
- [x] Nine typed specialist roles, no external tool permissions, and project-scoped member API/UI.
- [ ] Exact-head regression, PostgreSQL integration and CodeQL acceptance.
- [ ] Owner provider selection, verified price schedule, credential setup and explicit spend approval. Until then, no provider calls or charges can occur.
- [ ] Live provider sandbox tests and privacy/security review before enabling customer AI processing.

Next code focus after the gateway foundation: Stage 4 research/source connectors, with source citations, licensing metadata, prompt-injection-resistant retrieval and no external instructions treated as trusted policy.


### Stage 3 follow-up — member consent controls
- [x] Expose active saved consent separately from current provider/model authorization.
- [x] Allow members to revoke saved project-assistance consent while the model gateway is disabled or provider configuration changes.
- [x] Add HTTP and PostgreSQL regression coverage; exact-head CI remains pending.



### Stage 4 — Research and source connectors (scholarly metadata foundation)
- [x] Crossref scholarly metadata search with DOI, authors, publisher, date and license metadata.
- [x] arXiv Atom search with XML DTD/entity rejection and provider throttling.
- [x] Europe PMC biomedical search with open-access/license metadata.
- [x] Private member/project source registry, candidate/selected workflow, source audit events and shared provider throttling.
- [x] Member API and customer-facing project research panel with citations, source links and rights status.
- [x] No arbitrary URL fetching, no full-text downloads and no AI source ingestion.
- [ ] Exact-head regression, PostgreSQL integration and CodeQL acceptance.
- [ ] Add general web/news, patents, regulations, market and product source connectors.
- [ ] Add safe user-URL import, PDF/OCR extraction, citation verification and source conflict/quality analysis.
- [ ] Add explicit consent-gated selected-source context to research specialist; keep source content untrusted.

Next stage after scholarly connector acceptance: Stage 5 isolated code execution and artifact generation, subject to disposable sandbox, resource limits, egress policy and artifact scanning.\n  - 2026-12-04 verification: Stage 4 is in draft PR #52 on `feature/research-source-connectors-v2`, stacked on verified Stage 3 head `047e8ce9696676f5beb9e7bf9289cc9f1a4d404d`. Europe PMC rights-label regression fixed in commit `877e640c27db81676fe8f960ba5bdd3ebc1ec83e`; exact-head CI is pending. Prior Stage 4 PostgreSQL integration and CodeQL passed on the earlier candidate head, but do not count them as exact-head acceptance. PR #51 was superseded and closed unmerged.

### Stage 5 — Isolated code execution and durable validation jobs
- [x] Add Render SDK adapter pinned to current documented version 1.13.0; lazy import keeps the web service independent when disabled.
- [x] Add owner-only provider/spend/worker gates; require API key, workspace, existing sandbox group, pre-imported image and explicit compute plan.
- [x] Use `NetworkPolicy(type="deny-all")`, no sandbox environment variables, bounded timeouts, fixed command allowlist and terminate-after-job cleanup.
- [x] Add Python syntax/unit-test and JavaScript syntax/unit-test job types; no arbitrary shell commands.
- [x] Add bounded source manifests, safe relative paths, private PostgreSQL job queue, member isolation, lease recovery and owner cancellation.
- [x] Add separate worker entry point and minimal Python/Node runtime Dockerfile; no Render worker/group/image was created.
- [x] Add member code-testing UI, job history and status API.
- [x] Document current Render public-beta pricing and owner activation steps in CODE_SANDBOX.md.
- [ ] Exact-head regression, PostgreSQL integration and CodeQL acceptance.
- [ ] After owner approval only: build/publish/import the sandbox image, configure the existing sandbox group and explicit plan, create a separate background worker, then run controlled staging tests.
- [ ] Add generated artifact manifests, output retrieval/size scanning, artifact registry, downloadable files and delivery/quality gates.

Next stage after code-test acceptance: Stage 6 artifact generation and versioned artifact storage, then CAD/visual/automation adapters. Keep all execution and deployment approval-gated.



### Stage 6 — Versioned project artifacts and delivery workflow
- [x] Add private PostgreSQL artifact storage with member/project isolation and project/member quotas.
- [x] Add version history per filename, SHA-256, source metadata, timestamps and status.
- [x] Add attachment-only downloads with nosniff and sandbox content policy; no inline preview or public URLs.
- [x] Add explicit member approval, rejection and delivered states; preserve approved/delivered records and allow draft/rejected deletion.
- [x] Extend supported source/CAD text formats and add a customer-facing artifact/version panel.
- [x] Add authenticated list/upload/download/status/delete APIs and PostgreSQL/HTTP/UI tests.
- [x] Document format, storage and approval boundaries in PROJECT_ARTIFACTS.md.
- [ ] Exact-head regression, PostgreSQL integration and CodeQL acceptance.
- [ ] Connect model-generated file manifests to artifact storage.
- [ ] Add safe sandbox output transfer, malware scanning, validation reports and artifact provenance.
- [ ] Add CAD/3D/image previewers and customer delivery packaging; keep production release behind IP/patent and safety gates.

Next stage: connect the model gateway to structured multi-file generation, then transfer generated outputs through isolated validation into the artifact registry. No automatic production or customer release.


## December 4 — Task 5/6 release-integration and branch-reconciliation checkpoint

- Added a fail-closed regression target for the authenticated owner production-release decision API, including missing-database behavior.
- Delivery acceptance is explicitly distinct from IP clearance and from factory/public release.
- Stacked development branches remain draft and unmerged. PR #54 and PR #55 are divergent Stage 5 implementations; PR #56/#57 build on the #55/#56 chain. They must be reconciled by file-level review and exact-head CI before any merge.
- Production `main` and the live Render deployment remain unchanged. No deployment, external model/API activation, sandbox creation, purchase or payment enablement is authorized by this checkpoint.
- Next integration gates: reconcile duplicate sandbox implementations; merge the selected Stage 5 foundation into the Stage 4 branch only after review; then layer artifact storage/scanning and delivery manifests; wire every future public/manufacturing release action to the same IP decision; complete independent worker activation only after explicit model/cost/privacy approval.


## December 4 — Task 6 Creator Studio preview work

- Added a rotatable browser-side schematic preview for simple box/cylinder geometry; no dependency or external provider required.
- The preview is a visual aid only and does not imply CAD-kernel, STEP/STL, image recognition or manufacturing validation capability.
- CI now checks Creator Studio JavaScript syntax and static preview controls/labels. Exact-head checks pending.
- Next: inspect exact-head checks, browser/manual accessibility review, and plan isolated CAD-kernel validation before any neutral mesh/solid exports.


## December 4 — production reconciliation

- [x] Read-only Render/GitHub source-to-deploy comparison completed.
- [x] Record exact active staged branch chain and exact-head CI status.
- [x] Document health-check, database connectivity, auto-deploy and source/deployment gap blockers in `PRODUCTION_RELEASE_RECONCILIATION.md`.
- [ ] Complete exact-head CI for PR #63 and #64, including JavaScript syntax validation and PostgreSQL integration.
- [ ] Review the 42-commit main-to-live delta as a separate production release, including migrations, auth, payment state, worker configuration and rollback.
- [ ] Verify the live `/health` endpoint and configure the Render health-check path after the expected response is confirmed.
- [ ] Obtain explicit owner authorization before any merge to auto-deploying `main`, Render setting change or production deployment.
- [ ] Establish an approved private database inspection path; do not open the database allowlist publicly.

