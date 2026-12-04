# GreenCo Financial Area Separation and Pre-Funded Account Policy
Updated: 2026-12-04

## Owner-approved distinction

GreenCo has two deliberately separate financial domains.

### A. Sales and marketplace checkout
Ordinary purchases of products and services may use customer-authorized payment methods supported by the approved sales processor, including bank-account payments, debit cards, credit cards and digital wallets. These payment methods belong to the sales checkout only and remain subject to sales-provider onboarding, fraud controls, refunds, chargebacks and the applicable terms.

### B. Investment and funding area
This is a higher-risk, pre-funded account system. The customer must establish and fund an account before investment-related functions can be used.

- No direct bank-account debit/pull initiated by GreenCo.
- No credit-card funding, credit line, buy-now-pay-later or borrowed funds.
- No investment transaction on an unfunded, pending, provisional or unreconciled balance.
- The customer initiates payment through an approved digital payment account/provider.
- Provider authorization or a checkout success redirect is not proof of receipt.
- Funding is credited only after authenticated provider settlement confirmation and reconciliation against the approved customer-funds destination.
- The approved destination must be a bank/custodian/provider structure legally permitted to hold the customer's funds. GreenCo's ordinary operating account must not be used to hold or commingle customer principal.
- Customer balance must be individually attributed, safeguarded, reconciled and auditable.
- Currency conversion requires a separate customer instruction and a live, disclosed quote.
- Investment allocation/trading requires a separate customer instruction and an approved broker/custodian. No automatic trade occurs simply because the account is funded.
- Withdrawals, refunds, reversals, disputes and chargebacks must be handled under the custodian/provider's rules and shown in the ledger.
- The 5% GreenCo charge is a proposed disclosed service fee, not a tax. Its basis, collection point, refund treatment and legal permissibility require signed customer terms, provider agreement and legal review.

## Account lifecycle and hard gates

Statuses:
1. `not_registered`
2. `registered_unfunded`
3. `funding_initiated`
4. `provider_authorized_pending_settlement`
5. `settlement_confirmed_pending_reconciliation`
6. `funded_verified`
7. `conversion_requested`
8. `conversion_completed`
9. `investment_allocation_requested`
10. `investment_allocated`
11. `withdrawal_or_refund_pending`
12. `restricted_compliance_hold`
13. `reversed_or_closed`

Only `funded_verified` may unlock the currency-conversion request. Only a separately authorized and approved allocation workflow may proceed after that. Pending, provisional, disputed, reversed, refunded, compliance-held or unreconciled funds are unavailable.

## Segregation requirements
Sales revenue, GreenCo operating cash, GreenCo service fees and customer investment principal are four different ledger/accounting categories. Never count customer principal as GreenCo revenue. Never use customer principal to pay operating expenses. Provider settlement and bank/custodian statements must reconcile to the customer subledger. If the provider's legal structure requires the provider or custodian to hold customer funds directly, use that arrangement; GreenCo may receive only its separately earned, contractually authorized fee.

## Implementation status
Current code is design/readiness only. It does not implement a provider checkout, account opening, settlement webhook, custody, FBO account, safeguarded ledger, money movement, conversion execution, brokerage or trading. All remain disabled until provider, legal, custody and owner approvals are in place. No payment method is connected or enabled by this document.
