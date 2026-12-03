# GreenCo Network, Jobs, Marketplace and Shipping

## Product decision
Social networking is a first-class product, equal in importance to business incubation. The platform is not a business dashboard with a social feed bolted on.

## Tier 1 member experience
- Member identity and profile: display name, handle, biography, location at user-selected granularity, skills, interests, portfolio links, visibility controls.
- Connections and following: requests, accept/decline, follow/unfollow, block, mute, report.
- Daily network feed: text, links, images/media references, project updates, questions, science discoveries and member announcements.
- Interactions: comments, reactions, bookmarks, repost/share with attribution, edit/delete own posts.
- Direct and group messaging with message requests, blocking, reporting, delivery/read controls and retention settings.
- Groups and communities: topic, science, local, professional and project groups with moderation roles.
- Discovery: people, topics, groups, projects, opportunities and curated news/science collections.
- Personalization: explicit follows/interests and feedback; explainable controls, chronological option, mute/reset; no sensitive-trait inference or covert use of private messages.

## Jobs and collaboration
- Member skill/portfolio profiles and searchable opportunity listings.
- Job, contract, internship, volunteer and project-collaboration categories.
- Employer/creator verification, application workflow, status tracking and anti-scam reporting.
- Applications and private contact details visible only to authorized parties.
- No guarantee that a listing or employer is legitimate; report/review process and clear provenance required.

## Marketplace and shipping
A separate marketplace module is required, with its own seller/buyer workflows:
1. Seller onboarding, identity/business verification and accepted seller terms.
2. Storefront and product catalogue: title, description, images, condition, SKU, inventory, price, currency, tax/shipping attributes and fulfillment origin.
3. Buyer cart and checkout session; order confirmation only after trusted payment-provider confirmation.
4. Shipping profile: ship-from address held privately, package dimensions/weight, carrier/service selection, delivery estimate and shipping cost quote.
5. Label creation through a supported carrier/shipping aggregator only after authorized checkout and seller confirmation; label purchase is a financial action requiring configured provider and authorization.
6. Tracking number, carrier events, dispatch, delivery, cancellation, return/refund and dispute state.
7. Seller/buyer order history, notifications, receipts and auditable transaction ledger.
8. Vendor participation and GreenCo commission rules must be disclosed and accepted before listing activation. The proposed 5% fee must have a defined calculation base and legal/accounting review. No commission is charged by this scaffold.

Do not store payment-card data, bank credentials, carrier credentials or provider secrets in member-facing records. Use provider-hosted/tokenized payment and shipping APIs, server-side secret storage, signed webhooks, idempotency, reconciliation and least-privilege service accounts. Do not expose seller ship-from addresses publicly.

## Security and trust
- Tier 1 identity and Tier 2 Business Development remain separate trust boundaries.
- Tier 1 cannot grant Tier 2 access or authorize payouts, purchases, contracts, transfers or other irreversible actions.
- Passwords must be hashed with a current password-hashing algorithm; use MFA/passkeys and secure server-side sessions.
- Message and post abuse controls: block, mute, report, rate limits, spam/scam detection, human appeal.
- User-generated content must be escaped/sanitized; validate uploads and use safe media storage.
- Prevent IDOR by enforcing ownership and relationship checks server-side on every object.
- Audit privileged actions; minimize collected data and define retention/deletion/export workflows.
- Defensive security work is limited to authorized systems and documented scope.

## Implementation phases
### Phase A — data and identity foundation
Member registration/login, verified contact, session lifecycle, profile privacy, database migrations, authorization tests, account recovery and abuse controls. Until this is complete, no public user-generated content or messaging is enabled.

### Phase B — social network
Persistent posts/feed, follows/connections, comments/reactions, group memberships, media pipeline, messaging, notification preferences and moderation queues. Test ownership, privacy, rate limits, deletion and blocking.

### Phase C — jobs and collaboration
Employer/member roles, verified listings, search/filter, applications, status changes, anti-fraud reporting and privacy boundaries.

### Phase D — marketplace and shipping
Seller onboarding, catalog/inventory, cart/order state machine, provider-hosted checkout, webhook reconciliation, shipping quote/label/tracking adapter, returns/refunds, tax and dispute handling. Use sandbox credentials and test carriers first.

### Phase E — release
Security review, privacy/legal review, accessibility, load/abuse tests, backup/restore, operational monitoring, incident response, staged rollout and rollback. Production payments, payouts, carrier label purchases and live fulfillment require separate explicit owner activation after review.

## Honest current state
This document defines the approved product and implementation gates. It does not mean these modules are already live. The current repository has a prototype social homepage and Program Studio planning endpoint; persistent member accounts, feed storage, messaging, jobs, marketplace checkout, carrier integrations and production fulfillment remain unimplemented. Tier 2 remains closed until its independent authentication and authorization boundary is built.
