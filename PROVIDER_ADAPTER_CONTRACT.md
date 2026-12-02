# GreenCo Provider Adapter Contract

**Status:** Integration specification. No provider adapter is currently live.

The customer intake is deliberately provider-neutral: customers may enter any country or territory, payment/sales platform, and currency or asset code. Actual transaction processing must use a separate adapter for each provider and verify availability for each merchant account, country, currency and settlement route.

## Required adapter interface

Every provider adapter must implement these server-side operations:

1. **Merchant connection:** use the provider's official OAuth or connected-account onboarding. Store provider secrets only in the deployment secret manager. Never collect passwords, API keys or access tokens in the customer form.
2. **Capability check:** verify merchant eligibility, supported countries, transaction/presentment currencies, the customer's preferred settlement/payout currency, marketplace/split-payment capability, refund and dispute event support, and payout availability.
3. **Catalog mapping:** bind the GreenCo product ID to the exact provider merchant/account ID, provider product/catalog ID, price/plan ID, currency and product URL. Do not match transactions by product title alone. A verified merchant/account reference and provider product/catalog ID are mandatory for ledger eligibility; a registered price/plan ID must also match when one is recorded.
4. **Event authentication:** verify the provider's signature or equivalent authentication against the raw request body using that provider's documented algorithm and a secret stored outside source control.
5. **Normalization:** return a normalized event containing provider, provider account reference, unique provider event ID, provider transaction ID, event type, product and price IDs, transaction currency, settlement/payout currency when distinct, currency exponent (0–18), integer minor-unit amounts, separately stated tax, ex-tax refund amount, payment status and event timestamp.
6. **Ledger insertion:** call `database.record_verified_participation_transaction` only for provider-confirmed `paid` or `captured` events after setting the verified flag only as the result of successful provider signature verification.
7. **Adjustments:** append verified refund, chargeback, dispute and correction events with unique event IDs using `database.record_verified_participation_adjustment`. For refunds and final chargebacks, pass the ex-tax amount so the share reversal is calculated on the same basis as the original 5% calculation. An open dispute is logged with zero share reversal; record the financial adjustment only when the provider confirms the final outcome. Provider-specific reversal semantics must be reviewed before they are mapped to a correction event. Never rewrite the original transaction row.
8. **Reconciliation:** reconcile provider events, settlement reports, split amounts, fees, refunds, disputes and payout records. Flag any difference for human review.

## Mandatory rejection conditions

Reject or quarantine events when:
- signature/authentication fails;
- event ID is missing or duplicated with conflicting content;
- payment is pending, failed, merely authorized or not captured;
- merchant/account, provider product ID or price/plan ID does not match the registered GreenCo product;
- product verification is not `verified`;
- provider/country/currency coverage is not `supported`;
- currency differs from the registered product currency;
- no accepted, effective, unexpired product-specific agreement exists;
- amounts are negative, inconsistent or exceed the provider's authoritative event data.

A duplicate event with the same provider and event ID must be idempotent only when all material transaction fields match. A duplicate event ID with different transaction data must be quarantined and alerted, not silently treated as a harmless retry.

## Currency handling

The adapter must know the provider's currency exponent or asset precision. Store integer minor units consistently for the transaction currency. Do not assume every currency uses two decimal places. Persist the provider-confirmed exponent on every transaction and adjustment. For assets with non-fiat precision, document the provider's smallest unit and conversion rule. Never silently convert currencies for the 5% calculation. The 5% is calculated in the transaction currency; any settlement conversion is provider-reported and separately reconciled.

## Settlement and safety

Prefer provider-supported marketplace split settlement or connected-account flows. The platform must not improvise custody of customer proceeds. If a provider cannot support compliant per-transaction split settlement in the customer's country/currency, mark that product's coverage `unsupported` or `review_required`; do not turn on billing. Any alternative collection route requires a separate approved provider-hosted authorization and legal review.

## Current implementation boundary

The database now contains product, agreement, transaction and adjustment tables, idempotent ledger writers, and administrator-only registry/ledger views. The writers enforce product verification, provider coverage, currency match and agreement effectiveness. **Provider-specific OAuth, signed webhook verification, live collection/split settlement, customer statements and payouts are not implemented.** No payment route is exposed to the public and all payment capability flags remain false.
