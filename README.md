## Master program audit and discrepancy control

> **Current Clone audit:** [docs/CLONE_FULL_PROGRAM_AUDIT_2026-12-11.md](docs/CLONE_FULL_PROGRAM_AUDIT_2026-12-11.md). The full Clone audit and branch reconciliation are still in progress; only exact-head verified work may be marked complete.
> Unified application map, module status and release gates: [MASTER_PRODUCT_INDEX.md](MASTER_PRODUCT_INDEX.md). Full virtual acceptance evidence: [docs/VIRTUAL_ACCEPTANCE_TEST_1.md](docs/VIRTUAL_ACCEPTANCE_TEST_1.md). Features marked blocked or not live must not be represented as operational.


**Clone execution source of truth:** [CLONE_TASK_EXECUTION_REGISTER.md](CLONE_TASK_EXECUTION_REGISTER.md) is the single chronological, dependency-ordered task register for all Clone work. The system-wide [Human Autonomy and Device Recovery Charter](HUMAN_AUTONOMY_AND_DEVICE_RECOVERY_CHARTER.md) is a mandatory cross-cutting safety requirement (CLONE-TASK-047). The master build plan, architecture order, completion ledger, product index and development logs are retained as specifications/evidence; they are not separate execution backlogs.

The controlling five-way audit rule is [MASTER_AUDIT_DISCREPANCY_RULE.md](MASTER_AUDIT_DISCREPANCY_RULE.md). The current cross-conversation and repository inventory is [MASTER_PROGRAM_RECONCILIATION.md](MASTER_PROGRAM_RECONCILIATION.md). The audit is in progress; neither document represents a declaration that all features are operational. Financial Page and Investment Platform implementation is sequenced after the audit completion checklist.

# GreenCo Concierge

A responsive business website and staged concierge application foundation.

## Run locally

```bash
pip install -r requirements.txt
python app.py
```

Open http://localhost:10000.

## Run regression tests

```bash
pip install -r requirements.txt
python -m unittest -v
```

The tests cover the homepage, private admin page, privacy and terms routes, health/status capabilities, database connectivity reporting, disabled public intake, authentication boundaries, 404 handling and HTTP security headers.

## Current website features

- Responsive desktop and mobile layout
- Service descriptions with expandable detail panels
- Operating principles and staged delivery process
- Expandable-platform roadmap for future AI, research, marketplace and commerce capabilities
- FAQ, privacy notice and website terms
- Inquiry form that currently prepares an email draft in the visitor's email application
- Health endpoint at `/health` and JSON status at `/api/status` (includes a read-only `SELECT 1` database connectivity check; reports only a boolean)
- Baseline HTTP security headers and no-store handling for private/admin responses

## Human-centered creation studio, product evolution and discovery

The public homepage now includes a customer-facing prototype experience:
- An adaptive creation-studio brief builder that accepts plain-language goals and previews a staged project brief locally in the visitor's browser.
- A human collaboration model for customer needs, creative changes, corrections, constraints, feedback, research objectives and approvals.
- A product evolution section describing the three-month research/review cycle and evidence-backed upgrade or incubation offers.
- Development pathways for GreenCo-coordinated work, a customer's own developer, or a future opt-in independent-specialist directory.
- A discovery-feed preview for research, tools and technology, product examples, business incubation, permission-based community discoveries and developer opportunities.

The brief builder is a browser-only demonstration. It does not create an account, transmit an inquiry, create a project, contact a developer or start work. The feed is a set of planned categories, not a live feed. The outside-developer directory is not active. Customer workspaces, authenticated project records, live agent orchestration, research ingestion, quarterly scheduling and notification controls remain implementation work. Do not represent these prototype elements as active backend capabilities.

## Create All Needs — coordinated end-to-end delivery

The public service catalog now includes Create All Needs, a proposed universal project concierge. It is designed to discover existing programs and services, coordinate specialist agents and approved integrations, create or adapt components, combine them into one deliverable, validate the result and prepare a customer-ready handoff. The design includes a versioned tool registry, project dependency graph, quality gates and governed self-improvement loop. See [AGENT_PLATFORM_PLAN.md](AGENT_PLATFORM_PLAN.md).

This is a product direction and public service description, not a claim that the autonomous orchestration engine is active. Tool discovery, agent coordination, code execution, client accounts and checkout require implementation and testing before launch.

## Business Operations — custom software department for businesses

The public service catalog now includes a distinct Business Operations offer at `/business-operations`. It describes GreenCo as a custom development department: map a company's needs, design from scratch, build tailored internal software and automations, validate them, and continue evolving them as operations change. The intended subscription is business-workspace access with authorized employee roles and user-based capacity; ordinary internal programs are included without a separate per-program development fee within agreed usage/hosting limits. Exact prices, seat definitions and quotas remain undecided.

Internal-use tools do not automatically enter the commercial marketplace or require the full sale-readiness package. A business that later chooses to sell/license a product through GreenCo must use the separate commercial rights/release and listing process. A first authenticated project-workspace backend is now implemented: signed-in members can submit business briefs, create tenant-scoped business workspaces, and retrieve only their own project list/details. The database-backed intake requires the existing PostgreSQL connection and member-account tables. The workspace stores the brief, an initial `submitted` status and a deterministic, reviewable development plan using the existing Program Creation planning engine. This plan is not model-generated code. The workspace does not yet provide model-backed code generation, project-stage administration, a coding sandbox, employee seats/roles, subscriptions, billing or production deployment.

## Research and custom software development concierge

The public service catalog now includes custom software and application development, code repair/modernization, and research/technical feasibility request categories. The intended customer workflow is requirements discovery, cited web research, scoped quote, customer approval, isolated code generation/adaptation, automated testing, security review and documented delivery. See [AGENT_PLATFORM_PLAN.md](AGENT_PLATFORM_PLAN.md) for the architecture, security controls, commercial workflow and activation gates.

This is currently a service-request pathway, not an active self-service AI coding agent. The Render status endpoint continues to report the AI agent runtime as disabled until a model provider, web-search integration, isolated execution environment, usage limits and customer project controls are configured and tested.


## Program Creation and Integration AI

The Program Studio now has a connected, server-side planning endpoint at `POST /api/programs/plan`. It accepts a bounded plain-language brief and returns a structured, reviewable software-development plan for accounting, workflow, inventory, integrations, repairs, research and other legitimate software needs. The initial Python module includes input validation, category recognition and a conservative first-pass malicious-intent screen.

This is **not yet a model-backed coding agent**. It does not generate source code, execute code, persist briefs, access external accounts, use customer credentials, or deploy. The runtime reports program planning as available while code generation, code execution and deployment remain disabled. The safety screen is not a complete security classifier. The next stage requires an approved model provider, isolated sandbox, tenant-isolated project storage, reviewed connectors, adversarial safety testing, dependency/secret scanning and human release approval. See [PROGRAM_CREATION_AND_INTEGRATION_AI.md](PROGRAM_CREATION_AND_INTEGRATION_AI.md).

## Creator Agent — Global Automation and CAD Beta Foundation

The new Creator Studio at `/creator-studio` exposes creation paths for from-scratch software, visual references, technical specifications, business workflow automation, CAD automation and industrial/plant integration. The capability API and adapter registry catalog REST/webhooks, ERP/MES/WMS, AutoCAD, FreeCAD, OpenSCAD, Fusion, SOLIDWORKS, neutral CAD formats and industrial protocols. The initial parametric model exporter can create a basic OpenSCAD starter from explicit box/cylinder dimensions. See [CREATOR_AGENT_GLOBAL_AUTOMATION_BETA.md](CREATOR_AGENT_GLOBAL_AUTOMATION_BETA.md).

The current beta is a planning and starter-export foundation, not a globally connected automation runtime. Image pixel analysis, native CAD adapters, workflow execution, industrial read connectors, controller program retrieval, code generation and sandbox testing are not connected. Live plant/controller writes and safety-system control are explicitly blocked. Anonymous collective learning counters require explicit opt-in and exist only in process memory; they are not model training or durable learning.

## Tier 1 Social Network and Tier 2 Business Development

The homepage has been rebuilt as a responsive Tier 1 social discovery and collaboration interface: categorized feed, science/news/community/business discovery streams, topic controls, search, sample post interactions and a local draft preview. These are interface demonstrations only. Live member accounts, profiles, social graph, publishing, source ingestion, recommendations, moderation operations and persistent personalization are not active. See TIER1_SOCIAL_NETWORK_AND_TIER2_BUSINESS_DEVELOPMENT.md.

The left navigation exposes a separate Tier 2 Business Development entry. The /business-development route currently fails closed with HTTP 503 until dedicated privileged authentication, phishing-resistant MFA, step-up authorization, role separation and audit controls are implemented. The existing owner Google OIDC session is not accepted as Tier 2. The workspace is intended for legitimate build-anything business development under strict safety, legal, privacy and human-approval rules.

## Member identity, licensing and billing attribution

The member portal provisions a private GreenCo User ID and separate Concierge ID at registration. The signed member session scopes licenses, permissions, workspaces, creations, communications and attributable commercial records to that identity. A least-privilege free member license is provisioned automatically. Additional licenses require trusted server-side authorization and approval evidence. The commercial ledger supports idempotent attribution and a 5% commission preview on a supplied eligible base; it does not charge customers or issue payouts. Payment collection, commission collection and payouts remain disabled. See [MEMBER_COMMERCIAL_IDENTITY.md](MEMBER_COMMERCIAL_IDENTITY.md).

## Application foundation added

- PostgreSQL data-access layer for inquiries
- Public inquiry API at `POST /api/inquiries`, disabled by default
- Private inquiry queue at `/admin`
- Authenticated admin API at `GET /api/admin/inquiries` and `PATCH /api/admin/inquiries/{id}`
- Inquiry validation, basic per-process rate limiting, a honeypot field, parameterized SQL and status workflow
- Approved 365-day inquiry retention, enforced by automatic deletion on the first database access after the retention deadline
- Feature flags so intake and admin queue are not reported as active unless configured

## Current activation status and limitations

- Public inquiry storage is **disabled by default**. It requires `INTAKE_ENABLED=true`, a configured `DATABASE_URL`, and an `ADMIN_TOKEN`.
- The public website form remains draft-only until the privacy notice, 365-day retention policy, database connection and owner privacy contact process are configured and tested.
- The admin page is a private tool surface; its API requires a bearer token configured as a secret environment variable.
- Inquiry storage does not currently send email notifications. An administrator must review the queue.
- Basic individual member registration, sign-in, preference settings and encrypted optional emergency profiles are implemented in the development branch. They are not yet production-ready: email verification, recovery, MFA, export, independent security/privacy review and required encryption-key configuration remain outstanding. Payments, subscriptions and a model-backed AI agent runtime are not connected.
- The public homepage includes a payment-method launch matrix. It describes planned options without implying they are currently available.
- `/api/status` reports each payment rail separately under `payment_methods`; every method remains disabled until its provider integration, eligibility, security tests and launch approval are complete.
- Planned first payment rail: Stripe Checkout for cards and eligible wallets. ACH Direct Debit and Instant Bank Payments are conditional on Stripe account and transaction eligibility. Bank transfer/wire may be offered by verified invoice workflow.
- Stablecoin payments require Stripe's explicit crypto-product approval. Direct Bitcoin acceptance requires a separately approved wallet/custody and compliance design. RTP/FedNow require an eligible financial partner.
- Brokerage deposits, investment funding and customer-to-customer transfers are not service checkout methods and are not enabled.
- Do not collect payment details, passwords or confidential information through this website.

## Payment-method launch plan

See [PAYMENT_RAILS_POLICY.md](PAYMENT_RAILS_POLICY.md) for the researched method comparison, agent routing rules, fee checks, daily research requirements and financial safety boundaries. Public payment availability is driven by explicit server-side launch flags; no checkout method is marked active merely because it appears in the roadmap.

## Render deployment

Configured for the existing Render Python web service:

- Build: `pip install -r requirements.txt`
- Start: `python app.py`
- Reads Render's `PORT` environment variable.
- Render is configured to deploy commits from the `main` branch.

For a controlled prototype, set the service environment variables only after owner approval:
- `DATABASE_URL`: the database's **Internal Database URL** (keep it secret).
- `ADMIN_TOKEN`: a long random secret (keep it secret).
- `INTAKE_ENABLED`: set to `true` only after the privacy notice and data-retention policy are finalized; otherwise leave unset or `false`.

The currently provisioned Render free PostgreSQL database is temporary and expires on 2027-01-01. It must not be treated as permanent customer-record storage. Arrange a durable database plan before relying on it for live business operations.

## Delivery gates

1. Confirm the deployed commit and run live route checks.
2. Owner approves the public inquiry destination and data-retention policy.
3. Configure a database connection and admin secret without placing credentials in Git.
4. Test inquiry submission, admin authentication and status updates before enabling public intake.
5. Add projects/tasks and audit history with human approval gates.
6. Connect an AI provider only after credentials, model/provider choice, usage limits and human approval boundaries are configured.
7. Connect payment processing only after the owner creates and authorizes the merchant account and approves pricing, service terms and refund policy.

No paid service, financial integration or external commitment is activated by this repository.


## Current platform commission and product-release rule (2026-12-02)

The current design supersedes the earlier GreenCo-created-product-only description: GreenCo's planned **5% platform commission** applies to qualifying product sales through the GreenCo marketplace/site and approved, connected outside-vendor sales channels, for both GreenCo-created products and approved third-party vendor listings. It does not attach to unrelated vendor income or unconnected off-platform sales. The complete calculation, vendor consent, transaction evidence, refund treatment and activation gates are in [PLATFORM_COMMISSION_AND_IP_RELEASE_POLICY.md](PLATFORM_COMMISSION_AND_IP_RELEASE_POLICY.md).

Every new GreenCo product, and vendor product requiring GreenCo design, integration, modification or production work, must pass the fail-closed IP/security release gate before production or public release. The independent reviewer source is separate from product-creation code, but the reviewer worker is not yet confirmed deployed or operational. A patent application is not a granted patent; qualified patent counsel remains necessary.


## Product participation enrollment

A customer-facing registration page is available at `/participation`. It collects only contact, product identification, sales-platform and currency details needed to review a possible marketplace/vendor transaction integration. It explicitly warns customers not to submit credentials, API keys, bank logins or payment details. Submission is a setup request only; it is not a final revenue-share contract or billing authorization.

The enrollment table and endpoints are gated by `PARTICIPATION_INTAKE_ENABLED=true` plus a configured database. Leave this flag false until the privacy contact and retention policy are finalized and approved. Admins can retrieve requests at `/api/admin/participation-enrollments` using the existing administrator bearer token. Provider transaction webhooks, verified product-to-transaction mapping, split payments and payouts are not implemented by this registration feature.


Worldwide participation registration accepts any country or territory, any customer-entered sales platform/payment provider, and any currency or asset code. Acceptance by the form does not mean the selected provider supports payouts or split settlement in that location; provider and legal eligibility are checked separately before activation.


## Product verification and transaction ledger foundation

Every participation enrollment now creates a separate product registry record with a unique GreenCo product ID, customer enrollment link, country, platform, currency, product-verification status, provider-coverage status, and fixed 500-basis-point (5%) platform commission rate. Product and provider reviews are administrator-only and audit logged. Agreement acceptance is deliberately separate and cannot be inferred from product approval.

The database schema includes versioned product/vendor agreements, idempotent provider-event transaction records, and append-only refund/dispute/chargeback adjustments. The ledger writer accepts only provider events already signature-verified by a provider-specific server adapter; it then checks that the product is verified, provider coverage is supported, the currency matches, and an accepted agreement is effective for the event date. Duplicate provider event IDs are idempotent.

The administrator portal includes product/provider review and transaction/adjustment ledger views. Amounts are displayed in the currency's minor units because currency precision differs (for example, zero-decimal currencies and digital assets).

**Not yet live:** provider OAuth/onboarding, provider-specific signed webhook adapters, real payment splitting/collection, customer accounts/statements, and payouts are not enabled or implemented. The database ledger is a protected foundation, not a payment processor. All payment capability flags remain false.


The registration also distinguishes the sales marketplace/storefront from the payment processor. Customers can optionally supply non-secret merchant-account, provider product/catalog, and provider price/plan references. These references are essential for exact transaction matching. Live ledger insertion requires a verified provider account reference and provider product reference; missing mappings leave the product ineligible.

The admin workspace now includes product/provider verification, review audit history, transaction events and adjustment records. The database ledger writer is idempotent by provider event ID, rejects conflicting retries, checks provider/account/product/price mapping and agreement effectiveness, and records refunds/chargebacks as append-only adjustments. An open dispute is recorded without reversing the 5% share until a final chargeback is confirmed.

A draft agreement template is provided in [PRODUCT_PARTICIPATION_AGREEMENT_DRAFT.md](PRODUCT_PARTICIPATION_AGREEMENT_DRAFT.md); it is intentionally not signable while required legal/business terms remain bracketed. Provider-specific integration requirements are in [PROVIDER_ADAPTER_CONTRACT.md](PROVIDER_ADAPTER_CONTRACT.md).

The registration page checks the server's capability flag and keeps submission disabled while participation intake is closed. No payment webhooks, provider OAuth, split settlement, customer accounts or payouts are active. Do not enable the intake flag until the public privacy contact and retention policy are finalized.


The transaction and adjustment ledgers also persist the provider-confirmed currency exponent (0–18). Integer amounts are not interpreted as two-decimal currency values by default; each provider adapter must supply the exact smallest-unit precision, and adjustments must match the original transaction's currency and precision.


### Provider mapping administration

The administrator product registry now allows the operator to add or correct the non-secret provider merchant/account ID, provider catalog/product ID and optional price/plan ID after initial registration. Each mapping change is stored in a dedicated append-only audit table with its previous and new values, timestamp and review note. These exact references are required before a transaction event can match the product.


### Product agreement acceptance evidence

The administrator workspace can record a final, externally signed product-specific agreement after verifying the customer email against the registration, product verification, supported provider coverage, final terms SHA-256, signature method and external signed-document reference. The record stores acceptance/effective/optional expiry timestamps and an audit event, then marks only that product's agreement status accepted. This is an administrator evidence-registration step, not an online signature service and not a substitute for completing or reviewing the draft contract. No agreement should be recorded against the current bracketed draft.


Customer enrollment records the product's transaction/sales currency separately from the preferred payout currency. The preferred payout currency defaults to the sales currency when omitted. Product eligibility and the 5% calculation always use the provider-confirmed transaction currency; payout conversion is never assumed or silently applied.


The registration disclosure is now version `setup-disclosure-1.2`. It distinguishes the product's sales/transaction currency from the customer's preferred payout currency. If no payout currency is entered, it defaults to the sales currency. The transaction currency is the basis for the 5% calculation; provider conversion to a different payout currency is never assumed.


## Master implementation backlog and release test plan

The consolidated audit and ordered P0–P8 implementation checklist is maintained in [MASTER_IMPLEMENTATION_BACKLOG.md](MASTER_IMPLEMENTATION_BACKLOG.md). It distinguishes designed, coded, tested and deployed capabilities and records the acceptance criteria for controlled finished-product testing. The checklist is the current cross-conversation work queue; do not treat its planned features as live.

## Current release checkpoint

See [CURRENT_RELEASE_STATUS.md](CURRENT_RELEASE_STATUS.md) for the latest tested commit, Render deployment state and exact remaining steps.


## Artifact malware scanning and integrity protection

The Creator/security stack now includes `artifact_security.py`, a fail-closed upload inspection layer. It validates filenames and declared media types against file signatures, rejects active-content/executable file extensions and path traversal, computes SHA-256 integrity metadata, and streams evidence bytes to a separately managed ClamAV daemon using its INSTREAM protocol. Complaint evidence is not persisted unless the scanner returns a clean result. If the scanner is absent, unreachable or returns an error, the upload is rejected. The health/status endpoint reports whether scanner configuration is present without exposing host details.

**Not live yet:** no ClamAV daemon is configured in Render, no scanner service has been deployed or health-tested, and complaint intake remains disabled by default. This is a scanner integration, not a claim that malware scanning is active or that all threats can be detected. Blocked files are rejected rather than placed in a persistent quarantine. Production activation still requires scanner deployment, EICAR/clean-file tests, alerting, retention, restore testing and owner approval.

## Guarded browser automation foundation

The Creator Agent now includes `browser_automation.py`, a provider-neutral browser task policy and injected-driver contract. It supports allow-listed HTTPS navigation, controlled page interaction, text extraction and screenshots, with per-step human approval for interactive actions. It rejects embedded credentials, private/loopback/reserved IP destinations, password/payment fields and prohibited actions such as purchases, submissions, downloads, uploads, deletion and publishing. Browser tasks require owner approval, user approval and an isolated runtime.

**Not live yet:** no isolated browser worker or browser driver is connected. DNS-rebinding prevention, worker-level network egress restrictions, session isolation, artifact handling and live browser acceptance tests remain required. Browser execution is disabled.

## December 2 design update

The public homepage now describes the 5% platform commission and the mandatory independent IP/security release gate. The product marketplace page explains that the same planned 5% rule applies to qualifying GreenCo and approved outside-vendor listings. Both pages clearly state that payment processing, vendor settlement and payouts are not active. See [PLATFORM_COMMISSION_AND_IP_RELEASE_POLICY.md](PLATFORM_COMMISSION_AND_IP_RELEASE_POLICY.md).

The repository currently contains `ip_guard_service.py`, a separately authenticated least-privilege reviewer worker. It is source code only until a separate worker service, valid model credentials, cost limits, health monitoring and end-to-end tests are configured. Do not describe it as a running independent GPT until those checks pass.

## Growth AI program demonstrations and commercialization research

The /programs page includes three browser-local demonstrations: Business Workflow Planner, Research Question Builder and Scientific Pattern Explorer. They generate local templates/calculations only; they do not call an AI API, submit user inputs, save customer data, create accounts or collect payments. They are not a production AI service.

- [Growth AI collaboration and revenue plan](GROWTH_AI_COLLABORATION_REVENUE_PLAN.md)
- [AI programs and paid-access plan](AI_PROGRAMS_PAID_ACCESS_PLAN.md)

Paid AI access remains gated on authentication, customer data isolation, usage metering, privacy/security review, provider credentials and explicit spend approval. The $300 initial capital ceiling remains in force.


## Step One reliability monitoring

GitHub Actions workflow [uptime-monitor.yml](.github/workflows/uptime-monitor.yml) checks the public site routes, application health, the application's PostgreSQL connectivity probe, and the unauthenticated admin API boundary every 15 minutes and on manual dispatch. A failed check is recorded as a failed workflow run; owner alert delivery depends on GitHub notification settings. This is interval-based monitoring from a GitHub runner, not continuous multi-region monitoring or a 24/7 availability guarantee.

See [STEP_ONE_COMPLETION_LOG_2026-12-03.md](STEP_ONE_COMPLETION_LOG_2026-12-03.md) for the current Step One status and the connection, backup, health-check configuration and recovery items to revisit. Step One remains open until those checks are completed.

## Owner-only administrator authentication

The administrator workspace and IP clearance console now use Google OpenID Connect owner sign-in with an exact allowlist stored in private Render environment variables. Shared bearer-token authentication has been removed from administrator routes. Setup and activation steps are documented in [OWNER_AUTH_SETUP.md](OWNER_AUTH_SETUP.md). The owner allowlist and session-signing secret are configured in Render and the code is deployed. Google OAuth client ID and client secret still need to be configured before owner sign-in can be activated and live-tested. Regression tests and the live uptime/security boundary checks pass.

## Database and data security checkpoint

Step Two audit findings and remaining verification tasks are recorded in [STEP_TWO_DATA_SECURITY_AUDIT_2026-12-03.md](STEP_TWO_DATA_SECURITY_AUDIT_2026-12-03.md). Initial verification succeeded: CodeQL analysis run #7, regression test run #319, and public uptime monitor run #2 all passed. The monitor confirmed application health, PostgreSQL connectivity (`database_connected: true`) and the unauthenticated admin boundary. Dependabot is configured for weekly Python and GitHub Actions checks. GitHub secret-scanning settings/history scan, Dependabot alert review, database backup/restore, database role permissions and additional privacy safeguards remain open. The hosted management connection is blocked by the database's empty external IP allowlist; preserve that restriction.


## Infrastructure Growth & Resource Management

The repository now includes an advisory capacity policy module and a staged
implementation plan for cost-guarded scaling, traffic distribution, recovery
and future multi-provider support. See
[INFRASTRUCTURE_GROWTH_PLAN.md](INFRASTRUCTURE_GROWTH_PLAN.md).

The current module only evaluates supplied telemetry and returns a
recommendation. It does not connect to Render/provider APIs, provision
instances, move traffic or spend money. Live scaling remains disabled until
shared rate limiting, durable monitoring, database recovery, multi-instance
safety, owner approvals and deployment tests are complete.


## Complaint reporting and evidence preservation

The complaint-report section is available at `/report`. It accepts reports of scams, impersonation, payment fraud, account takeover, phishing, non-delivery, extortion and other concerns. Reporters can provide a timeline, transaction/payment references, claimed loss and up to four evidence files (2 MB each; 5 MB combined). Evidence bytes are stored in PostgreSQL with SHA-256 integrity metadata; administrator downloads are access-logged. The protected review queue is at `/admin/complaints`, using the existing administrator session.

Financial-loss reports receive high triage priority; immediate-risk reports receive critical priority. Priority is not a finding of guilt. Reporters can consent to lawful authority disclosure. The admin workflow records authority, legal basis and approving reviewer, but **does not automatically transmit reports or evidence to any agency**. Human review, verified authority, lawful basis, minimization and audit are required. The reporter is given FBI IC3 and financial-provider guidance.

The feature requires `DATABASE_URL` and `COMPLAINT_INTAKE_ENABLED=true`; the flag defaults to false and public evidence storage remains closed until explicit owner activation. It creates its complaint tables on first use. It has not been enabled or tested against the live Render database. A production privacy/retention policy, durable storage, configured malware-scanner service, distributed rate limiting, operational alerting and independent security review remain launch gates.

## Automated browser verification

The repository includes an isolated Playwright/Chromium browser smoke suite in `browser_tests/`, run by `.github/workflows/browser-smoke.yml`. It launches the application locally with intake disabled and checks public route responses, primary navigation, browser JavaScript errors, health/status JSON and mobile viewport overflow. This is a repeatable browser smoke layer, not a full exhaustive test of every interactive workflow, authenticated user journey, payment provider, or production browser environment. Those require additional test fixtures and provider sandboxes.

## Individual member Concierge

The member portal is available at `/member`. It provides individual password accounts, private preference settings, member-approved preference evolution proposals, encrypted emergency profile storage, and member-controlled emergency profile/account deletion. The emergency dispatcher preparation page at `/emergency-call` reads only the signed-in member's own saved emergency name/address for review and keeps one-time GPS coordinates local to the browser.

See [MEMBER_ACCOUNT_SETUP.md](MEMBER_ACCOUNT_SETUP.md) for the required Render environment configuration and current limitations. Member emergency profile storage requires `MEMBER_DATA_ENCRYPTION_KEY`; do not commit this secret. Account email verification, password recovery, MFA, export, and full model-backed adaptive behavior are not yet implemented.


## Greenmail — GreenCo email service

- Open `/greenmail` (also available at `/email`) for the Greenmail-branded message composer.
- Greenmail user identities are intended to use `username@greenmail.com`. The composer previews a requested address; it does not reserve or provision a mailbox.
- The shared message contract produces plain-text and HTML messages, including a formal GreenCo correspondence template.
- Until Greenmail hosting is activated, draft handoff opens the device's configured email application. It does not connect to an external mailbox or claim to be Greenmail webmail.
- `email_service.py` validates Greenmail usernames and formats `@greenmail.com` addresses, and provides a provider-neutral message contract plus STARTTLS SMTP transport.
- The authenticated owner-only `POST /api/email/send` endpoint is rate-limited; public visitors cannot use GreenCo as an open email relay. `GET /api/email/status` reports readiness without exposing credentials.
- **Mailbox provisioning, inbound mail, per-user authentication, mailbox storage, spam/abuse controls, DNS, MX, SPF, DKIM, DMARC and operational mail hosting are not active yet.** They require verified ownership/control of `greenmail.com` and a selected mail-hosting infrastructure provider.
- Microsoft 365 and other technology adapters may be added behind the same provider interface after security review. The Code Creator can assist with implementation, but no external account connection or mailbox is represented as active.
- Account recovery and security notices use the shared SMTP adapter, but delivery is not operational until the Greenmail mail transport is configured and tested.


**Domain/brand clearance gate:** A public domain lookup result indicates that `greenmail.com` is already registered, with existing DNS/mail records reported; a historical U.S. trademark record also shows Greenmail, Inc. in electronic mail transmission, although that listed registration later expired. These are warning signals, not a legal ownership determination. GreenCo has not established control of the domain or clearance to use the name. Do not create or advertise live `@greenmail.com` accounts until the owner verifies domain control and qualified counsel completes a trademark/brand clearance review. See the ICANN lookup tool for authoritative current registration data.

## Game Creator and Advanced Bidding

The Concierge now includes two provider-neutral planning modules and browser interfaces:

- `/game-creator` and `POST /api/games/plan`: validate a game brief and produce a structured game-production plan covering design, mechanics, engine/platform selection, assets, QA, accessibility, compatibility and release gates.
- `/advanced-bidding` and `POST /api/bidding/plan`: create structured plans for sealed bids, open ascending auctions, reverse auctions, requests for quotes and requests for proposals, including fair-process controls and auditable award criteria.
- Both endpoints enforce same-origin requests, bounded JSON payloads and separate rate limits. The planning modules are deterministic and do not call paid providers.
- Game Creator also generates a downloadable, self-contained HTML5 Canvas starter game (a simple playable 2D collect-the-stars scaffold) for web/cross-platform briefs. This is deterministic template generation, not model-generated custom gameplay. Native mobile/desktop/console builds, custom gameplay generation, original art/audio generation, automated builds and publishing remain inactive.
- Bidding creates event plans and supports owner-only advisory bid comparison at `POST /api/admin/bidding/evaluate`, using explicit weighted price/quality/delivery/sustainability scores. Evaluation returns a ranked comparison but never awards a contract. Live bid collection, bidder verification, secure sealed-bid storage, automated awards, contracts, escrow and payments remain inactive. These require tenant-isolated workspaces, authenticated participants, independent audit controls, security/legal review and explicit approvals.

### Multi-platform exports and market-based pricing (2026-12-03)

- Added `game_platforms.py` with target catalog entries for HTML5/web, Windows storefronts, macOS, Linux, Steam Deck, iOS/iPadOS, Android, Xbox Series X|S and Xbox One, PlayStation 5 and 4, Nintendo Switch 2 and Switch, Meta Quest VR, PC VR/SteamVR, and selected historical PlayStation, Xbox, Nintendo and Sega systems.
- Added `GET /api/games/platforms`, `POST /api/games/quote`, multi-target selection on `/game-creator`, and market estimates included in `POST /api/games/plan`.
- The pricing model separates indicative full-game production budgets from platform-porting budgets. Published market ranges used: small 2D $30K–$400K; mid-scale $400K–$3M; high-end 3D/multiplatform $3M–$15M; multiplayer/live-service $500K–$3M. Porting ranges: simple $10K–$40K; 3D/multiplayer/first console $40K–$120K; complex engine/multi-console $180K–$600K+. Additional platforms are modeled at 33%–50% of the first port. High-end 3D and multiplayer ranges are open-ended above their displayed upper benchmarks. These are third-party market benchmarks, not GreenCo's approved prices or guaranteed quotes.
- Known public distribution/developer charges are itemized separately: Steam Direct $100 per app; Apple Developer Program $99/year; Google Play Console $25 one-time; Nintendo developer portal registration/tools $0. Other console access, SDK, development-kit, hardware and certification charges are not assumed to be free or known.
- Brand names identify compatibility targets only. No platform logos, trade dress, implied endorsements or brand licences are included. Official brand assets require permission. Console build adapters require partner approval, confidential SDKs, authorized development hardware and certification.
- Only the HTML5 starter currently creates a downloadable game file. The other targets are selectable, catalogued and cost-estimated, but native platform adapters, builds and publishing are not active. The legacy list is a selected historical catalog, not every console ever manufactured; unsupported/closed legacy systems are explicitly marked and must not be promised as releasable.
- No automatic billing or payment is enabled. Customers must receive and accept a separate GreenCo quote before paid production or porting work starts.

Market reference links used by the estimator:
- Indie production budgets: https://www.innovecsgames.com/blog/indie-game-development-cost/
- Porting budgets and additional-platform cost assumptions: https://www.innovecsgames.com/blog/game-porting-cost/
- Steam Direct fee: https://partner.steamgames.com/doc/gettingstarted/appfee
- Apple Developer Program membership: https://developer.apple.com/programs/
- Google Play Console registration: https://support.google.com/googleplay/android-developer/answer/6112435
- Nintendo developer access and review: https://developer.nintendo.com/the-process
- Xbox ID@Xbox approval and development process: https://developer.microsoft.com/en-us/games/articles/2023/11/publishing-pathways-id-at-xbox/
- PlayStation Partners: https://partners.playstation.net/
- The quote now breaks the platform-adaptation benchmark into a separate line for each selected target: the first target carries the base porting band and each additional target carries the modeled 33%–50% incremental band. The sum matches the displayed adaptation estimate. These are planning allocations, not platform-brand licensing fees.

## Game release and marketplace revenue share

The Game Creator now includes a PS5 release-readiness checklist and a decimal-safe preview of GreenCo's proposed 5% share from confirmed settled game-sale receipts. The model separates GreenCo QA/IP/human release approval from Sony's required developer-partner approval, authorized SDK/hardware access and platform certification. It also distinguishes direct GreenCo checkout from sales settled through PlayStation Store. See [GAME_RELEASE_AND_MARKETPLACE.md](GAME_RELEASE_AND_MARKETPLACE.md).

These are planning/checking and accounting-preview capabilities only. There is no model-backed source-code generation, native PS5 build, Sony partner account, platform certification, persistent release dossier, live marketplace checkout, commission collection or creator payout enabled. The preview endpoints cannot move money.


## Governed Code-Writing Agent evolution

The site exposes a bounded learning and improvement workflow:
- `POST /api/agent/learning/observe` records minimized task outcomes and lessons; PostgreSQL persistence is used when `DATABASE_URL` is configured.
- `GET /api/agent/evolution/status` reports capability-gap signals, persistence state and runtime limitations.
- Administrator-only `POST /api/admin/agent/evolution/proposals` creates reviewable improvement proposals.
- Administrator-only `GET /api/admin/agent/evolution/proposals` lists proposals.
- Administrator-only `POST /api/admin/agent/evolution/review` approves a proposal for isolated-build preparation or rejects it.

Provider-backed code generation and sandbox execution remain separately gated by owner-managed credentials and usage settings. Source execution, merging and production deployment are not automatically authorized. See [CODE_WRITING_AGENT_EVOLUTION.md](CODE_WRITING_AGENT_EVOLUTION.md).

## Concierge specialist AI handoff

The signed-in member workspace at `/concierge-chat` includes:
- Personal task management.
- Consent-gated external model chat at `POST /api/member/concierge/chat`.
- Local specialist handoffs at `POST /api/member/concierge/handoff`: Program Creation AI planning, Fix Coding AI source review, and a chained review-to-repair-plan workflow.

Specialist handoffs do not call external providers, write source, execute code, or deploy. External chat requires explicit external-processing and cost approval for each message, and consent resets after each submission. See [CONCIERGE_AI_HANDOFF.md](CONCIERGE_AI_HANDOFF.md).

## Platform-wide GreenCo participation scope

GreenCo's intended 5% participation is per transaction on income attributable to programs/products created or materially adapted through GreenCo, including verifiable monetization through outside sales channels, and on sales through or attributable to the GreenCo site, Concierge, marketplace or vendor network, whether produced internally or supplied by an outside vendor. Unrelated and unattributed income is excluded. Exact covered transaction types, attribution, reporting, evidence, refunds/disputes and settlement require accepted written agreements. This is not active collection: payment processing, transaction tracking, split settlement and payouts remain disabled pending legal/provider review, signed terms, technical verification and explicit owner approval.


## Concierge Evolution & Conflict Resolution

The active site navigation links to `/concierge-evolution`. The authenticated `POST /api/concierge/evolution/assess` endpoint accepts a bounded set of documented discrepancy records, validates the discrepancy class and current lifecycle stage, ranks review priority using declared impact/urgency/evidence-confidence/effort scores, and proposes a specialist work package (requirements, architecture, security, QA, integration, reliability, release, documentation or software development). This is a planning-only coordinator. It does not discover repository discrepancies automatically, persist an issue queue, create branches/PRs, modify source, execute generated programs, award monetary bids, change permissions, spend, or deploy. Proposed work remains unassigned until human approval. The API requires a signed-in member and same-origin request. See `concierge_evolution_coordinator.py` and `tests/test_concierge_evolution_coordinator.py`.


## Site-to-clone workforce reconciliation (2026-12-06)

The isolated clone now includes the site's nine-role universal/specialized work-contract catalog and a read-only bridge to the clone's existing AI registry. The authenticated founder endpoint `GET /api/admin/coordination/workforce-roles` reports logical roles, mapped component IDs, and fresh registry signals. It does not create workers or claim a role is a separately running AI. The Integration & Deployment role now maps to a dedicated source component and coordinator adapter, but is not a separately verified running worker until a real runtime instance and fresh heartbeat are recorded.

Cross-specialization candidate planning is available as a pure validation module in `cross_specialization.py`; it does not execute downloaded code, promote capabilities, or modify live agents. The existing clone registry, work-order queue, coordinator runtime, and knowledge matrix remain the only runtime systems. See [SITE_CONCIERGE_SYNC_AUDIT.md](SITE_CONCIERGE_SYNC_AUDIT.md) for the exact comparison, imported site-only material, and remaining integration gates.

The follow-up clone build now includes the dedicated `greenco-integration-deployment-ai` component and a capability-filtered `engineering` adapter in the existing coordinator. It validates component metadata and release evidence; it does not run tests, execute source, migrate production data, change traffic, or deploy. Specialist lifecycle notes are stored in `greenco_ai_worker_notes` and reported to the existing Librarian `knowledge_access_audit` stream. Owner-only read endpoints expose notes and advancement reviews, and the owner console provides proposal and approve/reject controls with an evidence-review attestation. The advancement classification policy is included in every worker build contract; investment-agent rank proposals are sequential and human-reviewed, with evidence references and no authority or permission escalation. These changes remain source-only on the isolated clone branch pending CI and runtime verification.


## Safety and failure containment architecture

The Clone's mandatory safety-case and failure-containment specification is [SAFETY_CASE_AND_FAILURE_CONTAINMENT_ARCHITECTURE.md](SAFETY_CASE_AND_FAILURE_CONTAINMENT_ARCHITECTURE.md). It defines use classes, independent action authorization, approval binding, failure containment, recovery, AI-specific threat tests, and evidence gates. The companion [INTERNAL_TEST_SYSTEM_ARCHITECTURE.md](INTERNAL_TEST_SYSTEM_ARCHITECTURE.md) defines the test progression. These are committed design requirements; runtime enforcement, independent acceptance, and any domain-specific certification remain outstanding. The general-purpose Clone is not authorized for life-critical control.
