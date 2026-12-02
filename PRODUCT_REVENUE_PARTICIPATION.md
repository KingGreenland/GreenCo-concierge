# Product-specific revenue participation policy

**Policy version:** 1.0  
**Status:** Commercial rule approved for product design; payment collection remains inactive until provider integration, agreements and launch gates are complete.

## Core rule

GreenCo charges no upfront creation or program-use fee under this model. In exchange, the customer agrees that GreenCo receives **5% of qualifying income attributable solely to the specific GreenCo-created and delivered product(s)** covered by that customer's accepted product agreement.

This is product-specific participation, not a share of the customer's general income or business.

## In-scope revenue

A transaction is eligible only when all of the following are true:

1. It is payment income from the sale, subscription, licensing, paid access, or other monetization of an identified product created and delivered by GreenCo.
2. The product is registered with a unique GreenCo product ID and linked to the customer/rights holder.
3. The customer accepted the applicable product-specific participation agreement before the transaction was processed under the agreement.
4. The payment provider confirms the transaction as successfully captured/paid (not merely initiated, pending, authorized, or reported by the customer).
5. The transaction is not otherwise excluded by the agreement or law.

**Explicit exclusions:** unrelated products or services, pre-existing customer business revenue, employment/wages, consulting not delivered through the covered product, personal income, gifts, donations not tied to the product, investment returns, securities/crypto trading gains, transfers between accounts, customer deposits, loans, taxes, and any other income not attributable to the covered GreenCo product.

A customer may own several products. Each product must have its own product ID and agreement linkage. Revenue from one product must never be used to calculate participation for another product.

## Calculation

For each successfully paid transaction:

- Start with the amount charged for the covered product.
- Exclude separately stated sales taxes and similar taxes collected for a government authority.
- Subtract refunds attributable to the covered product (excluding any refunded tax already excluded from the base).
- Do **not** deduct payment-processing fees before calculating GreenCo's share.
- Apply the 5% rate to the resulting non-negative qualifying amount.
- The customer's share is the remaining 95% before payment-processing fees and any other separately disclosed charges.

Amounts are calculated in integer minor units appropriate to the currency or asset; the provider adapter must apply the correct precision (some currencies use zero or three decimal places, and digital assets may use different base units). The backend uses half-up rounding to the nearest cent. A refund or chargeback must create a corresponding adjustment/reversal so GreenCo does not retain a share of revenue the customer did not ultimately keep. Partial refunds reduce the qualifying base proportionally to the ex-tax refund amount.

Example: a $100.00 covered-product payment with $0.00 sales tax and no refund creates a $5.00 GreenCo participation amount and $95.00 customer amount, before processing fees. If the payment processor charges a fee, that fee is accounted for separately and does not reduce the 5% calculation base.

## Product registration and transaction controls

The backend must maintain, at minimum:

- immutable product ID, product name/version, customer/rights-holder ID and delivery record;
- accepted agreement version, acceptance timestamp and the product IDs covered;
- permitted monetization types and agreement term/effective dates;
- provider, provider account, currency, provider transaction ID and unique event ID;
- gross amount, tax amount, ex-tax refunds, qualifying base, 5% share and customer remainder;
- payment status, settlement status, refund/dispute/reversal status and reconciliation timestamps;
- audit history for corrections, with no silent overwrites.

Use provider event IDs and transaction IDs for idempotency. Duplicate webhooks must not create duplicate participation entries. Only verified, signed provider events may change payment status. Pending or failed transactions accrue nothing. Refunds, disputes, chargebacks and reversals must generate auditable adjustments. Do not collect or hold customer funds outside a properly approved payment-provider flow.

## Agreements and customer transparency

Before a covered product is monetized, show the customer:
- exactly which GreenCo-created product(s) are covered;
- the 5% rate and calculation example;
- excluded revenue categories;
- whether the agreement applies to gross product receipts less taxes/refunds, before processing fees;
- agreement start/end, termination, product modification, resale, transfer, sublicensing and post-termination treatment;
- reporting, payout, refund, dispute and record-access procedures;
- treatment of third-party components, customer-supplied IP and open-source licenses.

No agreement term, perpetual participation, assignment, automatic renewal, or participation in derivative products should be inferred. Those terms must be explicitly stated and accepted in the product-specific agreement, reviewed for applicable law, and made clear before acceptance. Customers must be able to distinguish GreenCo's participation from processor fees and taxes.

## Payment flow and safety

The intended payment flow is a provider-supported marketplace/platform split or connected-account transfer, where available and approved. Do not assume a standard merchant checkout automatically supports a compliant split or payout arrangement. Verify Stripe account eligibility, Connect requirements, funds flow, tax/reporting obligations, dispute handling and contract terms before implementation. Do not route the customer's 95% or GreenCo's 5% through an improvised manual custody arrangement.

No live collection, payout, connected-account onboarding, or automatic transfer is active. Do not activate until the merchant/provider setup, product agreements, privacy/terms, accounting, tax and legal review are complete and the owner explicitly approves launch. No API keys or bank credentials may be stored in source code or chat.

## Operating principle

GreenCo earns only when the covered GreenCo-created product earns. The 5% rule must never attach to a user's unrelated income, and the backend must enforce the product linkage rather than relying only on descriptive text or a customer's general account balance.


## Customer participation registration

The customer-facing setup form is served at `/participation`. It collects:
- customer name and email;
- optional business/organization name;
- country code;
- GreenCo product reference and product name;
- optional public product/sales URL;
- sales platform (Stripe, Shopify, Gumroad, Etsy, WooCommerce, or other);
- optional non-secret platform account/merchant reference;
- transaction currency;
- acknowledgement of the product-only 5% disclosure and acknowledgement that registration is setup-only.

The form must never request passwords, API keys, secret tokens, bank credentials, card details, seed phrases or private keys. A registration creates a **pending setup request**, not a customer account, final contract, billing mandate, connected payment account or payout authorization. GreenCo must verify that the submitted product ID corresponds to a product it actually created and delivered. The customer must then separately accept a complete product-specific agreement defining term, termination, modifications, transfers, sublicensing, reporting, disputes and refunds before any participation is billed.

The API is `POST /api/participation/enrollments`; administrator retrieval is `GET /api/admin/participation-enrollments` with the existing admin bearer token. The database table is `participation_enrollments`. The endpoints are gated by `PARTICIPATION_INTAKE_ENABLED=true` and a configured database. Keep the flag false until the privacy contact, retention schedule, security review and public disclosures are approved.

## Real-time transaction billing integration

Registration only identifies the customer, product and sales platform. It does not itself provide real-time sales events. A later provider adapter must:
1. verify provider ownership/connection through a provider-hosted OAuth or connected-account onboarding flow;
2. map the provider account and product/price identifiers to the verified GreenCo product ID and accepted agreement;
3. receive signed provider webhooks and verify signatures against a secret stored only in the deployment secret manager;
4. process captured/paid events idempotently using provider event and transaction IDs;
5. calculate the 5% using the verified ex-tax amount and apply later refunds/disputes as auditable adjustments;
6. reconcile provider settlement and platform split records;
7. expose transaction-level statements to the customer and GreenCo administrator.

No generic browser form submission, customer-supplied transaction report or unverified webhook may trigger a charge. Prefer provider-supported platform/connected-account split settlement; do not improvise custody of customer proceeds. Provider eligibility, Connect configuration, legal/tax reporting, dispute liability and payout flow require review before activation. The current code contains enrollment collection only; it does not yet implement provider OAuth, webhooks, a transaction ledger, live billing or payouts.


## Worldwide customer eligibility and provider coverage

Customer registration is open-ended: the form accepts any country or territory, any sales platform or payment provider entered by the customer, and any currency or asset code entered by the customer. The registration database stores the country/territory name, platform/provider name and currency/asset code as customer-supplied text; it does not restrict customers to a hard-coded list of countries, providers or currencies.

This is a worldwide intake rule, **not a claim that every payment provider or currency is currently supported for live settlement**. After registration, GreenCo must verify the provider's country availability, merchant eligibility, supported presentment and settlement currencies, connected-account or marketplace split capability, sanctions/territorial restrictions, tax/reporting requirements and any applicable local rules. Unsupported combinations remain recorded as pending and cannot be billed until a compliant provider path exists. Never imply a live integration is available solely because the form accepts a value.


## Product registry, agreement gating and ledger implementation

Each submitted enrollment now creates a separate product-registry record with a unique product ID and initial states of product verification `pending`, provider coverage `pending`, and agreement `not_accepted`. Administrator product/provider reviews are restricted to verification and coverage states and are recorded in an audit table. They cannot mark an agreement accepted.

The database includes versioned product-specific agreement records with a terms hash, acceptance timestamp, effective date and optional expiry. A transaction is eligible only when the product is verified, the provider/country/currency combination is marked supported, the product's agreement is accepted and effective on the event date, and the transaction currency matches the registered product currency.

The protected ledger stores provider, provider account, unique provider event ID, provider transaction ID, event type, product and agreement IDs, currency, gross/tax/refund amounts, qualifying base, GreenCo share, customer remainder, payment/settlement states and event timestamps. Provider event IDs are unique per provider for idempotency. Refunds, disputes, chargebacks and reversals are appended as separate adjustment records with their own idempotency keys and calculated GreenCo/customer reversal portions; original transaction rows are not silently overwritten.

A server-side ledger writer requires the provider adapter to pass an explicit verified-event result and independently checks product, provider-coverage, currency and agreement eligibility. **No public endpoint accepts customer-supplied transactions as proof of payment.** A provider-specific adapter must verify each provider's signature/authentication before calling the ledger writer.

The administrator portal can review products/providers and inspect transactions/adjustments. It does not allow administrators to bypass agreement acceptance. Provider OAuth/connected-account onboarding, signed webhook adapters, customer statements/login, live split settlement, payment collection and payouts remain future integration work. Payment flags remain disabled. This is a global customer-intake model, not a guarantee that every provider supports every currency or jurisdiction.


The global enrollment form also accepts optional non-secret provider-side merchant/account, product/catalog, and price/subscription-plan identifiers. These identifiers help a future adapter map the exact provider event back to the GreenCo product. Customers must never enter API keys, access tokens, passwords, bank credentials or card details in these fields.


The enrollment now distinguishes the sales marketplace/storefront from the payment processor/provider. This matters because a product may be sold through one platform while payments are processed by another. Provider account, catalog/product and price/plan identifiers are matched against the payment provider's authenticated events, not merely the storefront name.


For a future real-time event match, the enrollment separates the sales marketplace/storefront from the payment processor. Optional non-secret provider account, provider product/catalog and price/plan identifiers are captured. A ledger event is not eligible unless the server adapter can match the provider, merchant account and provider product reference exactly; if the required mapping is missing, the product remains ineligible even if registration was accepted.

An open dispute is recorded as an auditable dispute event with no immediate GreenCo-share reversal. A final provider-confirmed chargeback or refund is recorded as a separate adjustment. Duplicate event IDs are accepted only when their transaction/amount data exactly match the original event; conflicting retries are rejected. Cumulative refund/chargeback adjustments cannot exceed the original qualifying base.


The registration records transaction currency and preferred payout currency separately. The 5% is calculated in the exact transaction currency using the provider-confirmed currency exponent. A different payout/settlement currency is only a provider-reported settlement choice; no exchange rate or conversion is assumed in the participation calculation.
