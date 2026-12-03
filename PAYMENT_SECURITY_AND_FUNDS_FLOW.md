# GreenCo payment security and funds-flow requirements

**Status:** Approved product requirement; implementation and compliance verification are not complete.  
**Approval record:** Product-owner sign-off was requested and recorded in the project conversation on 2026-12-03. This is a project decision record, not a cryptographic or legal signature.  
**Scope:** All payments, fees, commissions, refunds, disputes, vendor/customer payouts, and financial administration conducted through GreenCo.

## 1. Two-tier system applies to money

### Tier 1 — Common-use customer
- Customers may purchase approved services and view only their own orders, invoices, receipts, subscriptions, and transaction status.
- Customers cannot view other customers' transactions, internal balances, payment credentials, payout instructions, commission rules, reconciliation records, or financial administration.
- Payment entry and processing must be handled by a PCI DSS-validated payment provider using its hosted checkout/redirect or another explicitly reviewed integration. GreenCo must not collect or store raw card numbers, CVC/CVV, bank login credentials, or payment-provider secrets.
- Store only the minimum provider-issued references and transaction metadata needed for receipts, support, accounting, and reconciliation.

### Tier 2 — Protected business and financial operations
- Restrict merchant configuration, connected-account onboarding decisions, fee/commission configuration, refunds, disputes, payout destinations, payout release, financial reports, reconciliation, payment API credentials, webhook secrets, and bank/payment-provider settings to explicitly authorized privileged users.
- Require phishing-resistant MFA for privileged financial access where feasible, plus fresh step-up authentication for changing payout destinations, changing commission rates, issuing high-value refunds, releasing or reversing payouts, exporting financial data, or changing payment credentials.
- Separate the financial operator role from ordinary customer and collaborator roles. Use least privilege and dual approval for high-risk payouts, account changes, or exceptions when the system supports it.
- Never expose secret values in browser responses, logs, support tickets, customer workspaces, or source control. Use restricted secret storage and rotate compromised credentials.

## 2. Payment processing and custody boundaries
- Prefer provider-hosted checkout and provider-managed payment methods. GreenCo stores provider tokens/IDs, not raw payment credentials.
- Use a provider-supported marketplace/connected-account model for vendor proceeds and GreenCo fees if the merchant's legal and commercial model qualifies. Do not assume GreenCo may hold, pool, transmit, or custody customer/vendor funds. Confirm the correct Stripe product, account structure, merchant-of-record responsibilities, tax treatment, and applicable money-transmission/payment regulations before enabling live flows.
- Do not represent a payment as settled merely because a browser redirects to a success page. Confirm status from authenticated provider events and provider API state.
- Verify webhook signatures against the raw request body, reject invalid signatures, make event processing idempotent, tolerate duplicate and out-of-order delivery, and retain a minimal audit trail.
- Use idempotency keys for payment creation, refunds, transfers, and other supported write operations. Reconcile provider balances and transaction records against GreenCo's internal ledger.
- Use an append-only, double-entry financial ledger (or equivalent accounting-grade journal) with immutable transaction IDs, currency, gross amount, fee, GreenCo commission, vendor/customer net amount, provider fees, status, timestamps, and links to the provider's records. Never calculate balances from mutable UI fields.
- Model refunds, chargebacks, disputes, reversals, failed transfers, partial payments, taxes, and currency conversion explicitly. Reverse or adjust the related ledger entries; never silently overwrite history.
- No automatic payout or movement of funds without an approved rule, risk checks, available-balance verification, and required human authorization. Investment deposits, investment gains, loans, grants, and unrelated revenue are excluded from the previously stated 5% service commission unless separately approved in writing.



## 2A. Other financial and value-bearing workflows covered by this policy

The same Tier 1/Tier 2 boundary and financial controls apply to every GreenCo module that can create, spend, receive, transfer, trade, commit, or change ownership of money or other valuable assets. This scope includes:

### Purchasing and procurement
- Purchases of equipment, software, materials, inventory, subscriptions, services, and vendor work.
- Purchase requests, purchase orders, recurring commitments, vendor onboarding, refunds, and cancellations.
- Enforce per-transaction and cumulative spending limits, approved vendor lists where appropriate, and explicit approval before a binding commitment or purchase. Do not treat an AI recommendation as purchasing authority.

### Product creation, sales, licensing, and royalties
- Sales of products or programs created by GreenCo, its customers, collaborators, or outside vendors through GreenCo.
- Digital downloads, subscriptions, usage charges, licensing, royalties, renewals, affiliate/referral revenue, and revenue sharing.
- Track product owner, seller/merchant of record, buyer, license scope, sale status, applicable commission rule, refund rights, and settlement status.
- Apply the agreed 5% GreenCo commission only to qualifying transactions under the approved contract and commission-basis rules. Do not apply it to unrelated revenue by assumption.

### Trading and investment operations
- Any module that can place, modify, cancel, or settle trades involving securities, commodities, foreign exchange, derivatives, digital assets, or other investments.
- Separate market research, simulation/paper trading, recommendations, and live execution into distinct permissions and environments.
- Live execution requires explicit authorization, pre-trade risk checks, configured exposure/loss limits, position and concentration limits, an auditable order trail, and post-trade reconciliation.
- A model, agent, or strategy may not grant itself trading authority, raise its own limits, transfer funds to a broker, or bypass a stop condition. Human approval remains required unless a separately approved mandate explicitly defines narrow automated authority and its limits.
- Never treat investment deposits, gains, loan proceeds, grants, or unrelated portfolio activity as 5%-commission revenue unless separately agreed in writing.

### Internal transfers, balances, and credits
- Transfers between GreenCo accounts, business units, projects, approved users, vendors, and customer accounts.
- Stored-value balances, credits, refunds, withdrawals, adjustments, and account closures.
- Use ledger-backed balances, authorized source/destination checks, transaction limits, dual approval for high-risk transfers, and reconciliation. Do not create withdrawable customer balances or hold funds without legal/provider review and explicit approval.

### Contracts and financial commitments
- Vendor contracts, leases, purchase commitments, licensing agreements, financing arrangements, and other obligations that can create present or future liability.
- Require authorized signatories, approval thresholds, versioned terms, counterparty identity checks, and retained acceptance evidence. AI-generated contract language or recommendations do not constitute authority to sign.

### People, payroll, and operating expenses
- Contractor/vendor payments, payroll if introduced, commissions, reimbursements, expense claims, bonuses, and employee benefits.
- Separate submitter, reviewer, and approver roles where feasible; verify payee changes independently; retain receipts and approval trails; and apply appropriate tax and employment controls before activation.

### Digital assets and intellectual property
- Any future cryptocurrency or token purchase, sale, transfer, custody, wallet connection, or exchange integration.
- Private keys, seed phrases, signing credentials, and withdrawal permissions are Tier 2 restricted secrets. Do not collect seed phrases in ordinary site forms or store them in customer records.
- Product ownership, licensing rights, royalty entitlements, and transfers or assignments of intellectual property must have explicit owner authorization, documented terms, and an auditable chain of rights. Patent filing or purchasing decisions remain human-approved.

### Accounting, tax, and financial reporting
- Invoices, tax calculations, tax remittances, financial statements, financial close, audit exports, and regulatory/provider reports.
- Restrict organization-wide reporting and exports to authorized roles; preserve source transaction references and immutable audit history; apply retention and privacy controls.

## 2B. Universal financial action control

Before any module performs a value-bearing action, it must:
1. Identify the actor (human, service, or AI agent), the owner of the funds/assets, and the requested action.
2. Verify the actor's role, scope, current authorization, and applicable approval limit server-side.
3. Check available funds/assets, transaction limits, risk rules, sanctions/fraud/provider restrictions where applicable, and any active stop condition.
4. Present the exact action, amount, currency/asset, destination/counterparty, fees, and consequences for approval when approval is required.
5. Use idempotent execution and a durable transaction/order/commitment identifier.
6. Record the request, decision, approver, execution result, provider/exchange reference, and reconciliation status without logging secrets.
7. Reconcile the outcome and alert on failures, exceptions, unexpected changes, or unauthorized attempts.

AI agents may research, draft, compare, forecast, prepare purchase orders, or stage transactions within their permissions. They may not infer permission from a user's general request to build the system, modify their own limits, bypass approval, or execute an irreversible value-bearing action without the required authorization.

## 2C. Shared launch gate

No module may conduct live purchases, sales settlement, trading, payouts, internal transfers, payroll, crypto transfers, contract commitments, or other irreversible value-bearing actions until its specific provider/legal requirements, role checks, limits, approvals, logging, idempotency, reconciliation, recovery, and negative authorization tests have passed and the product owner has explicitly activated that module. Sandbox and simulation environments must be clearly separated from live systems.

## 3. GreenCo 5% service commission
- The stated 5% commission is a business rule for qualifying income generated through GreenCo-created programs/services, subject to the final customer/vendor contract and legal/accounting review.
- The commission must be calculated server-side from the agreed eligible transaction base, currency, and event state; never trust a client-supplied amount or rate.
- Define whether the 5% applies before or after tax, discounts, refunds, provider fees, and shipping before launch. Do not guess or silently choose a basis.
- Record the exact rule/version used for each transaction so later rate changes do not rewrite prior transactions.
- Apply commission only to eligible completed/settled transactions. Handle partial refunds and chargebacks through explicit proportional reversals/adjustments.
- Display the commission and customer/vendor net amounts transparently before transaction confirmation where required by contract and law.
- No live 5% collection, transfer, or payout is enabled by this specification.

## 4. Security and operational controls
- Separate payment provider credentials by environment and purpose; use restricted keys and least-privilege access. Never commit credentials to Git or expose them to frontend code.
- Validate webhook signature, event account/context, event type, amount, currency, connected account, and expected internal order reference before posting ledger entries.
- Protect against replay, duplicate events, forged success redirects, amount tampering, currency mismatch, account substitution, privilege escalation, and unauthorized refund/payout requests.
- Apply transaction velocity limits, amount thresholds, anomaly alerts, reconciliation exception queues, and manual review for suspicious or high-risk activity.
- Audit actor, action, transaction ID, approval, outcome, timestamp, and correlation ID. Do not log card data, bank credentials, API secrets, webhook secrets, or authentication factors.
- Encrypt restricted financial records and backups; separate key material from encrypted data and test restore and key recovery.
- Provide customer-visible receipts/status and a documented support/dispute path without exposing internal financial controls.

## 5. Launch gates — all must pass before live money movement
1. Merchant account and business verification completed with the payment provider.
2. Legal/accounting review confirms the merchant-of-record model, 5% fee basis, tax/refund/dispute treatment, and whether any funds-flow structure creates licensing or regulatory obligations.
3. Provider integration selected and tested in sandbox; PCI DSS scope and applicable validation method confirmed with the acquirer/provider. Hosted checkout can reduce card-data exposure but does not automatically remove all merchant website obligations.
4. Webhook signature, idempotency, duplicate/out-of-order event handling, replay protection, and reconciliation tests pass.
5. Ledger, refunds, chargebacks, partial refunds, failed payouts, and multi-currency behavior pass end-to-end tests.
6. Tier 1/Tier 2 authorization tests prove customers cannot access other customers' payment data or any internal financial controls/secrets.
7. Privileged MFA, step-up checks, dual approvals where required, audit logging, secret rotation, backup/restore, and incident response are tested.
8. No live payments, commission deductions, transfers, or payouts until the product owner explicitly authorizes activation after reviewing test evidence.

## 6. Current state
This file records approved requirements only. It does not implement payment processing, a financial ledger, Stripe Connect, webhooks, MFA, encryption, payout controls, or PCI validation. GreenCo live payment collection and payouts remain disabled. No funds have been moved by this change.

## References
- PCI Security Standards Council, FAQ 1588: SAQ A eligibility for embedded third-party payment pages and script-attack protection: https://www.pcisecuritystandards.org/faqs/1588/
- PCI Security Standards Council, FAQ on SAQ A eligibility and payment-page elements: https://www.pcisecuritystandards.org/faqs/if-a-merchant-s-e-commerce-implementation-meets-the-criteria-that-all-elements-of-payment-pages-originate-from-a-pci-security-compliant-third-party-service-provider-is-the-merchant-eligible-to-complete-saq-a-or-saq-a-ep/
- PCI Security Standards Council, FAQ 1604: external vulnerability scanning applicability for SAQ A: https://www.pcisecuritystandards.org/faqs/1604/

The appropriate PCI validation path depends on the exact integration and merchant environment; confirm it with the acquirer/payment provider rather than assuming a questionnaire category.
