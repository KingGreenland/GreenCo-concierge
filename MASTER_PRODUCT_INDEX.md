# GreenCo Global — Unified Product Index and Acceptance Register

**Unified candidate branch:** `integration/unified-product-acceptance`  
**Source baseline:** `feature/virtual-acceptance-test-1` plus the unified navigation and Program Studio async/cancellation integration  
**Production service:** suspended; no production deployment  
**Repository visibility:** public at last verified check  
**Release verdict:** IN PROGRESS — not accepted as a finished product

## 1. One application, shared services

GreenCo is being consolidated as one Python web application with a shared homepage, common navigation, one member/account layer, shared authorization and audit boundaries, and specialized workspaces. The workspaces are modules of the same application, not a collection of separately deployed sites.

### Primary workspaces

| Area | Route | Current verified status |
|---|---|---|
| Community, discovery and science feed | `/` | Homepage/feed prototype; sample content and social interactions are not a live community service |
| My Concierge and member account | `/member` | Registration, login, preferences, session revocation and backup-code recovery have passed earlier isolated member tests; exact current candidate still needs acceptance rerun |
| Member projects and workspace | Member project APIs/UI | Implemented on the candidate; dedicated disposable PostgreSQL and browser acceptance still pending on the latest revision |
| Program Studio | `/programs` | Planning, consent-gated source generation, owner-scoped artifacts, async sandbox run records, polling and cancellation code; provider/sandbox disabled pending credentials, explicit approvals and CI |
| Creator Agent and Automation | `/creator-studio` | Planning and OpenSCAD starter generation foundations; CAD, browser and plant connectors are not live |
| Extension Manager | `/extensions` | Local capability-adaptive extension catalog and notes; third-party execution/marketplace lifecycle not live |
| Game Creator | `/game-creator` | Planning, platform catalog, quote/release checks; native builds, publishing and monetization not live |
| Advanced Bidding | `/advanced-bidding` | Planning and evaluation foundations; no live auction or money movement |
| Vendor network | `/vendor-network` | Vendor discovery and project foundations; onboarding, contracts, settlement and fulfillment not live |
| Business Operations | `/business-operations` | Member-owned project and matrix foundations; plant control and external system writes not live |
| Business Development | `/business-development` | Protected Tier 2 workspace deliberately fails closed pending separate identity, MFA and step-up authorization |
| Products and marketplace | `/products` | Product presentation and policy; checkout, inventory, shipping and returns not live |
| Funding and markets | `/funding` | Research/advisory foundation; no brokerage, custody, live trading or investment execution |
| Email Studio / Greenmail | `/email`, `/greenmail` | Draft and owner-authorized send foundations; provider credentials and domain control remain unverified |
| Safety and emergency handoff | `/emergency-call` | Handoff and emergency profile foundations; no verified live dispatch/calling integration |
| Report a concern | `/report` | Intake code and security scanning integration; customer intake disabled until scanner/privacy gates pass |
| IP clearance | `/ip-clearance` | Clearance records and fail-closed gate foundations; independent reviewer worker is not live |


## 1.1 Additional programs and long-range initiatives

These workstreams are part of the GreenCo master program and are not to be discarded merely because they do not yet have a complete public route.

| Program | Current source / presentation | Honest status |
|---|---|---|
| Central Concierge orchestrator and agent registry | Agent platform plans, Concierge routing, task/approval foundations | Scaffold/specification; no verified model-backed autonomous multi-agent orchestrator or durable 24/7 task engine |
| Secure Business Matrix and central/local federation | Business Operations UI, tenant registry, signed transport, worker and peer APIs | Code foundation and focused tests; no verified live pairing or two-independent-tenant delivery |
| Open Discovery Initiative | Separate Hugging Face initiative and prior project specifications | Separate project; not yet integrated with GreenCo member identity, shared data, moderation or navigation |
| Community, science, news and discovery feed | Homepage sample cards and social-marketplace foundations | Prototype only; no durable source ingestion, member publishing, moderation or community operations |
| Jobs and tasks marketplace | Social marketplace/job workflow specifications and foundations | Staged; no verified listing/application/contract/milestone/dispute/payment lifecycle |
| Personal Health and Wellness Center | Health context, evaluation, monitoring, program and safety modules | Source/specification foundation; no complete member-facing health center or clinical validation |
| Critical health-event detection | Critical-event detection and health-safety modules | Research/alert foundation only; not diagnostic, no validated live monitoring or guaranteed detection |
| Human Connection Intelligence | Human connection flow, personality, social and consent modules | Partial foundations; live integrations and consent/retention acceptance outstanding |
| Personal Device Command Center | Device-command and piggyback connectivity modules | Architecture/source foundation; no live device control or universal device connector |
| Piggyback connectivity and Concierge relay | Connectivity boost, relay, suggestions and signal finder modules | Staged concepts/source; carrier/device permissions, live network adapters and performance validation absent |
| Video Evolution Engine and media creation | Video/media evolution specifications and related source | Not a finished video-production product; no verified end-to-end media generation/edit/export pipeline |
| Avatar, character and personality studio | Concierge Avatar, character customization and conversational personality | Local customization/source foundations; no verified production voice synthesis or licensed voice asset pipeline |
| Voice and confidential communications | Custom voice consent and secure communications foundations | Consent model/source exists; no production end-to-end encrypted voice/key-exchange service |
| Robotics and manufacturing campus | GreenCo campus planning: 12,000-acre concept, seven-plus inline building lines, recycling/material preparation, robot families and robotics plant | Long-range feasibility/design program, not an operating plant or deployed manufacturing control system |
| Global business/product incubation and manufacturing handoff | Business operations, vendor, products, IP release and production specifications | Planning/workflow foundations; supplier onboarding, production, quality release and fulfillment not live |
| Funding, AI Strategy Lab and trading-bot progression | Funding page, finance data helpers, revenue calculations and strategy specifications | Non-transactional research prototype; no verified strategy fleet, live market data, broker, custody or trade execution |
| Investor training and AI learning pipeline | Agent-training and strategy research plans | Specification only; no governed production training/evaluation pipeline |
| Payment and 5% participation | Commission calculation, commercial ledger and payment research | Calculation/policy foundations; no live checkout, transaction attribution, settlement, split payments or payouts |

## 1.2 Shared-product integration rule

- Every member-facing capability should enter through the same GreenCo account and unified navigation wherever technically appropriate.
- Initiatives that remain separate (including Open Discovery) must be clearly labeled as linked but not integrated; do not pretend shared authentication or data exchange exists.
- Each program must be classified as **implemented**, **tested**, **integrated**, **deployed**, **live-verified**, or **blocked**. A source module or visual preview alone is not a finished workflow.
- Health, device, voice, investment, manufacturing and emergency capabilities require their own privacy, safety, legal, human-approval and infrastructure gates before any live operation.

### Shared platform and identity services

- Individual member identity, separate user and Concierge identifiers, commercial/license records and identity-event ledger.
- Password authentication, account recovery and one-time backup codes; WebAuthn passkey support is conditional on correct HTTPS/RP configuration and exact-browser tests.
- Member-owned project CRUD, lifecycle events, license checks and approval-gated transitions.
- Concierge routing, personalization, conversational personality, character customization and voice-consent foundations.
- Member-scoped access grant registry with default-deny policy, task grants, expiry, revocation and audit records.
- Business tenants, matrices, federation queue, signed transport and worker source.
- File signature checks, size limits, SHA-256 integrity and fail-closed ClamAV adapter.
- IP/security release gate, independent-review API, billing/participation ledger and financial-data foundations.

Source presence is not proof that an external provider, worker, passkey relying party, device, payment rail, scanner or industrial connector is connected or operational.

## 2. Virtual acceptance evidence

The detailed test register is [docs/VIRTUAL_ACCEPTANCE_TEST_1.md](docs/VIRTUAL_ACCEPTANCE_TEST_1.md).

Earlier exact revisions have verified:
- Python compilation and regression tests.
- Browser smoke tests, including responsive layout, navigation, extension behavior, Program Studio consent gates, Concierge widget and interruption recovery.
- CodeQL security analysis.
- Disposable PostgreSQL member registration, distinct user/Concierge IDs, preference isolation, session revocation, re-login, account deletion and backup-code recovery.

These earlier passes do not certify later source changes. The member project workspace UI/API and recent identity/access-control changes still require a passing test run on the exact final candidate.

Latest candidate workflows must complete regression, browser smoke, disposable member acceptance and CodeQL on the exact head SHA. A queued workflow is not a pass.

## 3. Remaining acceptance queue

| Group | Scope | Current status |
|---|---|---|
| A–B | Homepage, all navigation, responsive layout, Concierge widget and conversation recovery | Partial pass; expand per-control assertions |
| C–D | Registration, login, account recovery, passkeys, profile, preferences, device lifecycle and two-member isolation | Partial pass; passkeys/device lifecycle and exact-head rerun outstanding |
| E | Member projects, create/read/update/delete, approvals, history and assignment | Implemented; exact-head CI and dedicated DB/browser acceptance pending |
| F | File intake, image/media upload, scanning, download, artifact versioning, backup and restore | Not accepted; scanner is unconfigured and real restore drill pending |
| G | Program Studio generation, artifact ownership, sandbox execution, polling, cancellation and cleanup | Code integrated; exact-head CI pending; provider and paid sandbox remain disabled |
| H | Creator Studio, visual/spec intake, CAD/workflow adapters and automation | Planning/export foundation only; connector tests not run |
| I | Game Creator, quote, bidding, release and revenue preview | Partial source; end-to-end workflow not run |
| J | Business Operations, vendor network, tenant federation and matrix exchange | Partial source; two-tenant live/disposable acceptance not run |
| K | Email, emergency, notifications and complaint reporting | Partial source; provider/scanner dependencies blocked |
| L | IP clearance, independent reviewer and release enforcement | Fail-closed foundations; independent reviewer deployment and full negative-path tests pending |
| M | Commission, payment rails, webhook signatures, refunds and reconciliation | Simulation/design only; live payment collection and payouts disabled |
| N | Investment research, paper trading, risk controls and agent governance | Research/simulation only; no live brokerage or trade execution |
| O | Admin identity, roles, grants, revocation and audit | Partial; separate privileged access/MFA acceptance pending |
| P | Malware guard, integrity monitoring, backup, restore, rollback and incident response | Partial; ClamAV and real restore drill pending |
| Q | Performance, concurrency, queue retries, rate limiting and resilience | Not accepted; load/soak tests pending |
| R | Release branch parity, Render configuration, live health and production recovery | Blocked; production stays suspended |
| S | Central Concierge orchestrator, agent registry, durable workflows and 24/7 coordination | Scaffold/specification; no verified model-backed autonomous task engine or persistent recovery |
| T | Open Discovery Initiative, social/science feed and jobs marketplace | Separate initiative and UI foundations; shared auth/data, ingestion, moderation and full job lifecycle not integrated |
| U | Health/wellness center, critical event detection, human connection and private voice | Partial source/specification; no clinical validation, production health monitoring or secure live voice service |
| V | Personal device command center, piggyback connectivity, signal finder and video evolution | Staged architecture/source; no live carrier/device/video adapters or end-to-end media production |
| W | 12,000-acre recycling/manufacturing campus, seven-plus building lines and robotics plant | Long-range feasibility/design program only; no deployed plant, production facility or physical control system |

## 4. Integration and source-line management

- The incoming member/virtual-acceptance branch had a divergent history and overlapping edits in `app.py`, `database.py`, `model_gateway.py`, `sandbox_runner.py`, tests and documentation. It was not safe to merge wholesale.
- This candidate is based on the incoming feature branch and reapplies the unified navigation, current payment research, and asynchronous Program Studio cancellation implementation as a controlled integration sequence.
- Draft PR #80 remains an earlier conflict-bearing review record; it is not merged.
- The candidate was reconciled with the current `main` head using a two-parent merge commit; GitHub comparison now reports zero commits behind `main`. This establishes ancestry parity, not production readiness or passing acceptance tests.
- No branch merge or deployment to `main` is authorized by this work.

## 5. Non-negotiable safety and financial boundaries

- No purchases, subscriptions, paid API calls, sandbox charges, provider commitments, trades, payments or payouts without explicit owner approval.
- The $300 initial capital ceiling is a limit, not spending authorization. The $1 million working-bot baseline is not a deposit or spending budget.
- The intended 5% participation is not an active payment rail. Written scope, attribution, refunds, chargebacks, settlement, tax/accounting and provider review are required.
- Customer funds, GreenCo treasury and brokerage assets remain segregated. GreenCo does not custody customer brokerage deposits.
- No external connector may access member resources without a valid member-scoped grant. The access grant registry is ready as a foundation, but connector-wide enforcement is explicitly incomplete.
- Browser automation, model execution, isolated sandbox, federation worker, email delivery, live financial execution, IP release and physical plant/device control remain disabled until their separate technical and owner-approval gates pass.
- Do not collect real customer data during virtual acceptance. Use synthetic accounts and disposable databases.
- Render production service remains suspended. Do not resume or deploy during private acceptance.

## 6. Definition of done

The product is accepted only when:
1. All branches and feature dependencies are reconciled into one release candidate with no unresolved conflicts.
2. Regression, browser, disposable member/PostgreSQL, security and dependency checks pass on the exact final candidate SHA.
3. Every visible route, button, form and API-backed workflow has an individual acceptance record with expected and actual result.
4. Cross-member and cross-tenant negative tests prove unauthorized access is denied.
5. Every external connector enforces member authorization immediately before each operation.
6. Security scanning, backup/restore, rollback, alerting and recovery are demonstrated in isolated infrastructure.
7. Provider-dependent capabilities have protected credentials, bounded spend and owner-approved enablement—or are clearly marked disabled.
8. Payment, licensing and IP release have written agreements and verified technical controls—or remain disabled.
9. Public claims match actual tested capabilities.
10. The owner explicitly authorizes production deployment and public launch.

**Current decision: NOT YET A FINISHED DELIVERABLE.** Continue from this register. Do not restart the project, overstate previews as live services, or bypass external approval and infrastructure blockers.


## 7. Latest unified candidate checkpoint — 2026-12-04

- Active candidate branch: `integration/unified-product-acceptance`; exact head SHA is always shown on [draft PR #81](https://github.com/KingGreenland/GreenCo-concierge/pull/81).
- PR #81 is a draft, unmerged and undeployed. GitHub reports it mergeable; candidate ancestry is reconciled with current `main` (zero commits behind at the last comparison).
- PR #80 (conflict-bearing feature reconciliation) and PR #79 (Program Studio-only changes) were closed without merging because their changes were reapplied to the unified candidate.
- This candidate includes the incoming member identity/project/recovery foundations, unified Concierge/homepage navigation, asynchronous Program Studio sandbox execution/cancellation, a cancellation-aware runner, browser tests for funding, bidding, file hashing and sandbox cancellation, and the complete additional-program catalogue.
- A browser test exposed a missing polling delay helper in Program Studio. The helper and explicit run-ID initialization were added; the browser test now mocks generation/status/cancellation and verifies the cancel endpoint is actually called before the terminal cancelled state.
- Regression CI runs `python -m unittest discover -s tests -v`. Active root-level suites (IP guard, infrastructure, participation ledger, revenue share and program creation) are mirrored into `tests/`; the obsolete root `test_app.py` is intentionally excluded in favor of the newer `tests/test_app.py`. Browser smoke, disposable PostgreSQL member acceptance and CodeQL are also enabled. Workflows are scoped to `main` and `integration/**` and use concurrency cancellation to supersede stale queued runs.
- Exact-head regression, browser smoke, disposable member/PostgreSQL acceptance and CodeQL remain pending/queued. Previous runs were cancelled when newer commits superseded them; no exact-head pass is claimed.
- Repository visibility remains public; Render production remains suspended. No production deployment, paid provider use, sandbox provisioning, customer data, payment, payout, trade, email delivery or physical machine control was activated.

## 8. Final completion decision

**Not yet accepted as a finished deliverable.** The source is consolidated into one candidate application and the remaining program catalogue is recorded in this register. Completion still requires exact-head CI to finish, any failures to be repaired, the remaining live infrastructure/security/provider gates to be completed or explicitly kept disabled, and owner authorization before any production launch.
