# GreenCo Concierge — build plan

## Current verified scope

The repository currently contains a public informational website, privacy and terms pages, health/status endpoints, a draft-only inquiry form, baseline HTTP security headers, and an HTTP smoke-test suite.

The website is not yet a customer portal. It does not currently accept or store inquiries, authenticate users, run specialist agents, process payments, or execute tasks.

## Product structure

Build the platform as separable modules so each can be tested and enabled independently:

1. Public website — service information, contact path, policies, status.
2. Intake — validated inquiry submission, consent notice, spam controls, acknowledgement.
3. Concierge operations — human-reviewed requests, status, priority, assignment, due dates, audit trail.
4. Specialist agents — isolated research, drafting, analysis and workflow assistants with explicit tool permissions.
5. Knowledge workspace — project records, source links, uploaded materials, version history and access controls.
6. Client portal — authenticated customer access to only their own requests and deliverables.
7. Commerce — approved service catalog, checkout, invoices and refunds through a payment provider.
8. Marketplace and reporting — contributor profiles, task offers, moderation, performance and finance dashboards.

## First working application milestone

The first application milestone should be a private admin workspace plus a real inquiry intake path. Do not expose customer registration or payments before the intake and admin controls are secure.

### Proposed core records

- users: identity, verified email, role, account status.
- organizations: customer or operating organization.
- memberships: user-to-organization role assignments.
- inquiries: contact details, request summary, consent, status, timestamps.
- projects: approved work created from inquiries.
- tasks: owner, assignee, status, priority, due date, dependencies.
- agent_runs: agent type, task reference, model/provider, status, usage metadata.
- artifacts: output metadata, storage reference, version and review status.
- audit_events: actor, action, target, timestamp and non-secret change summary.
- payments: provider reference, amount, currency and state; never store card numbers or security codes.

## Required controls

- Role-based access and organization-level data isolation.
- Human approval before external messages, purchases, payments, contracts or irreversible actions.
- Secrets stored only in provider-managed environment variables; never committed to Git.
- Input validation, request-size limits, spam/rate controls and safe error messages.
- Audit trail for administrative and agent actions.
- Retention and deletion policy before collecting personal data.
- Clear separation of verified information, assumptions and AI-generated proposals.
- No agent may grant itself additional permissions or approve its own consequential action.

## Delivery sequence and acceptance criteria

### Phase 0 — public foundation
- Website and policies render.
- Health/status endpoints report actual enabled capabilities.
- Automated smoke tests pass.
- Latest Git commit is confirmed live on Render.

### Phase 1 — inquiry intake and admin queue
- Form submits to a server endpoint.
- Input is validated and spam-protected.
- Submission is stored in an approved database.
- Authorized admin can view, assign, update and close inquiries.
- Customer data is not exposed publicly.
- Privacy notice describes the actual data flow.

### Phase 2 — concierge task engine
- Approved inquiries can become projects and tasks.
- Status transitions and assignment are recorded.
- Notifications are opt-in and human-reviewed.
- Every external action has an approval gate.

### Phase 3 — specialist AI assistants
- Provider and model are explicitly selected.
- Usage limits and budget alerts are configured.
- Agents receive least-privilege tools.
- Outputs are marked as AI-assisted and reviewed before delivery.
- No automatic financial or contractual actions.

### Phase 4 — accounts and commerce
- Follow `PAYMENT_RAILS_POLICY.md` for the researched payment-method portfolio and agent routing rules.
- Stripe is the initial primary payment processor; add bank rails and wallets only when enabled and eligible for the merchant account.
- Owner creates and authorizes the merchant account.
- Service prices, fulfillment terms, cancellation and refund policies are approved.
- Checkout uses the provider's hosted or tokenized flow.
- Test transactions, webhook signature verification, idempotency and reconciliation pass before live payments.
- AI agents may compare methods and reconcile records, but cannot approve payments, payouts, refunds, transfers, investment transactions or live routing changes.
- Bitcoin, stablecoin custody, customer-to-customer transfers and brokerage/investment features are separate later phases requiring provider approval and compliance review.

### Phase 5 — marketplace and analytics
- Identity, moderation, dispute and fraud controls are defined.
- Financial reporting reconciles to the payment provider.
- Contributor access is permissioned and auditable.

## Owner approvals required later

The owner must provide or approve: public business contact email; final public business identity and policy wording; data retention and customer privacy choices; AI provider credentials and spending limits; payment-provider account, pricing and refund terms; and any paid infrastructure above the agreed budget ceiling.

## Cost and authorization rule

Keep development on existing/free resources where practical. The initial spending ceiling is $300. Do not create paid resources, upgrade plans, buy domains, subscribe to providers, activate live payments or incur other charges without explicit owner approval.
