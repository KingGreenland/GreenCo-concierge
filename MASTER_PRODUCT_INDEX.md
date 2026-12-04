# GreenCo Global — Unified Product Index and Acceptance Register

**Candidate branch:** `integration/unified-private-acceptance`  
**Candidate lineage before this index update:** PR #79 Program Studio hardening, stacked on the existing consolidated Concierge feature chain  
**Public release:** blocked; Render service remains suspended  
**Repository visibility:** public at last verified check; this branch is not a private repository  
**Status:** integrated source candidate; not yet accepted as a finished or production-ready product

## Product structure

GreenCo is one web application with a common Python application/router, one primary homepage, one embedded Concierge navigation experience, shared member/account services, shared database and permission checks. Specialized workspaces are presented as modules of that application rather than separate standalone websites.

### User-facing workspaces

| Workspace | Route | Current source status |
|---|---|---|
| Community and discovery | `/` | Homepage prototype; feed, profiles and social activity still use sample/preview content |
| My Concierge and member account | `/member` | Member account source and APIs exist; live email verification and full account acceptance remain open |
| Program Studio | `/programs` | Plan/generation/artifact flow coded; provider and sandbox disabled pending credentials, owner approval and CI |
| Creator Agent and Automation | `/creator-studio` | Creator plan and OpenSCAD source generation foundations; external CAD/browser/plant connectors are not live |
| Extension Manager | `/extensions` | Extension catalog/manager prototype; third-party execution and marketplace lifecycle not live |
| Game Creator | `/game-creator` | Game planning and HTML5 starter prototype; native builds, publishing and monetization not live |
| Advanced Bidding | `/advanced-bidding` | Bid planning/evaluation foundation; no live marketplace transactions |
| Vendor and creator network | `/vendor-network` | Vendor discovery/workflow foundation; onboarding, contracts and fulfillment not live |
| Business Operations | `/business-operations` | Business project planning and matrix foundations; external system and plant controls not live |
| Products and marketplace | `/products` | Product interface; complete checkout, inventory, shipping and returns not live |
| Funding and markets | `/funding` | Advisory/research foundations; no brokerage, trading, custody or money movement |
| Email Studio | `/email` | Owner-authenticated SMTP route; provider credentials and customer mailbox integrations remain gated |
| Safety and emergency handoff | `/emergency-call` | Handoff UI and safety logic; no verified live calling/dispatch |
| Report a concern | `/report` | Complaint intake code exists; intake remains disabled until scanner/privacy/rate-limit gates pass |
| IP clearance | `/ip-clearance` | Internal clearance console; independent reviewer worker and end-to-end release enforcement not live |
| Protected Business Development | `/business-development` | Deliberately fails closed until separate Tier 2 identity, MFA, step-up authorization and audit controls exist |

### Shared service modules

- Authentication, owner authorization, member accounts, preferences and account recovery.
- Concierge intent routing, navigation, preference-aware presentation and member-scoped controls.
- Program planning, source-generation gateway, artifact ownership/checksum/expiry, async sandbox run records and cancellation.
- Creator Agent, automation policy, browser-task policy and project planning.
- Business tenants, matrices, signed secure transport, federation queue and worker source.
- Health/safety context, emergency handoff, adaptive learning and device-command contracts.
- Vendor, product, bidding, game, email, funding and revenue-participation foundations.
- Artifact validation, malware-scanner adapter, IP clearance and governed self-improvement controls.

Source presence does not prove that a provider, worker, device, payment rail or external integration is connected or operational.

## Unified navigation work in this candidate

- The Concierge now maps direct requests to the Creator Studio, vendor network, member account, Email Studio, emergency handoff, Extension Manager, Business Operations, Advanced Bidding and Game Creator routes in addition to the existing Program Studio, Products, Funding and Report routes.
- The homepage navigation exposes Email Studio, Products/Marketplace, Funding/Markets and Safety/Emergency alongside existing workspaces.
- Tier 2 Business Development continues to return a restricted response; client-supplied membership claims do not grant access.
- Regression coverage was added for the new Concierge route mappings. Exact-head CI is pending; no pass is claimed yet.

## Mandatory release gates

1. Keep the candidate reconciled with `main`; the current verified comparison is 574 commits ahead and 0 behind. Recheck this before any merge.
2. Obtain passing regression, browser smoke and CodeQL runs on the exact final candidate SHA.
3. Resolve any remaining failing tests, dependency alerts, secret-scanning findings and route/UI/backend capability mismatches.
4. Verify owner and member authentication, tenant isolation, account recovery and MFA requirements.
5. Configure and verify database migrations, encrypted backup, non-production restore, retention and recovery before the current free database expiry.
6. Configure Render health check at `/health`, monitor, alert ownership and rollback/recovery procedure.
7. Configure ClamAV privately and pass clean/malware/unavailable scanner tests before enabling evidence uploads.
8. Obtain explicit owner approval and cost limits before enabling a model provider or paid isolated sandbox; never put secrets in source or chat.
9. Complete two-tenant federation, DNS/IP egress protections, key rotation/revocation, replay/retry and TLS tests before enabling the worker.
10. Complete independent IP reviewer deployment and prove every publish/manufacture/order-release path fails closed without clearance.
11. Complete Stripe merchant verification, signed webhook/idempotency, accounting ledger, refunds/chargebacks/reconciliation and qualified legal/tax/provider review before any live billing or payout.
12. Complete end-to-end browser acceptance for every visible button and route, including authorized and unauthorized journeys, before public launch.
13. Review public claims and terms so each advertised capability matches demonstrated live behavior.
14. Obtain explicit owner authorization for production deployment and public launch.

## Safety and financial boundaries

- No purchases, subscriptions, paid APIs, provider commitments, upgrades, payments, payouts, trades, brokerage connections or machine-control actions are authorized by this integration work.
- The $300 initial capital ceiling remains a limit, not spending authorization.
- The $1 million working-bot baseline remains a target reference, not a deposit or spending budget.
- The 5% participation calculation is not a live payment rail; contractual scope, attribution, settlement, refunds and legal/provider review remain required.
- Customer funds, GreenCo treasury, brokerage assets and investment capital remain segregated. GreenCo does not custody or route customer brokerage deposits.
- Browser automation, sandbox execution, federation worker, plant/device control and self-release remain disabled until their separate approvals and technical safety gates pass.
- Render production service remains suspended. Do not resume or deploy as part of this private acceptance phase.

## Current completion verdict

**Not yet a finished deliverable.** The candidate contains a substantial integrated source stack and unified navigation, and it is reconciled with `main` (574 ahead, 0 behind). Exact-head regression, browser smoke and CodeQL runs remain queued, repository visibility is public, Render remains suspended, and external/provider/operational gates remain open. Continue from this register; do not restart the project or claim unavailable capabilities are live.


## Latest verified checkpoint — 2026-12-04

- Candidate branch: `integration/unified-private-acceptance`; latest source candidate before this documentation refresh: `69f89581cfe25a0cea197b1fff8d9b6d2a2d156b`.
- GitHub comparison: 574 commits ahead of `main`, 0 behind; merge base is `f561b814e14e8c708c293a93f99ab0be98751500`.
- Repository visibility is **public**. The branch name does not make the repository private.
- Exact-SHA Actions runs are queued, with no conclusion: regression run `47396812139`, browser smoke run `47396811947`, CodeQL run `47396811823`. Jobs are likewise queued; no pass is claimed.
- Render service `greenco-concierge` (`srv-dc83l9tg1s2s738k9cfg`) is verified suspended by the user. It remains configured for `main`, auto-deploy enabled, health-check path blank and public inbound allowlist `0.0.0.0/0`. Do not resume it or push changes to `main`.
- Render Postgres `greenco-concierge-db` is available on the Free plan and reports expiry `2027-01-01T16:10:58Z`; backup/restore evidence has not been verified.
- The runtime release checklist remains open for CI, auth/tenant isolation, database backup and restore, ClamAV, provider/sandbox, federation, IP review, Stripe test-mode verification, full browser acceptance, and owner-approved deployment.
- No live payment, paid provider usage, paid sandbox, purchase, trade, machine control, production deploy or public launch has been performed.

## Current completion verdict

**Not accepted / not production-ready.** Continue from this checkpoint. Source presence and route prototypes are not evidence that external services are connected or that all user journeys work.
