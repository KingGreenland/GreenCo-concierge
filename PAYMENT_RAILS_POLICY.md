# GreenCo payment and financial-rail policy

**Policy version:** 1.0  
**Research baseline:** 2026-12-02  
**Status:** Design guidance only. No payment, wallet, brokerage or money-movement integration is active.

## Objective
Offer customers familiar, low-friction ways to pay while selecting the lowest *total expected cost* that satisfies their preferred speed, availability, refundability and risk requirements. Keep payment acceptance, company treasury, customer funds and investments as separate ledgers and permission domains.

## Default payment-method portfolio

| Method | Intended use | Cost / speed characteristics | Initial treatment |
|---|---|---|---|
| Stripe cards (credit/debit) | Broad consumer and business acceptance; fallback | US domestic standard pricing currently 2.9% + $0.30; immediate authorization, card dispute/chargeback exposure | First-class Stripe Checkout option |
| Apple Pay / Google Pay / Stripe Link | Fast mobile and saved-payment checkout | Usually underlying card/bank rail pricing; reduce entry friction, not automatically lower fees | Enable when supported by Stripe account and checkout configuration |
| Stripe ACH Direct Debit | Lower-cost US invoices, subscriptions and larger service payments | Stripe currently lists 0.8% per successful charge, capped at $5; confirmation/settlement slower than cards (typically several business days) | Preferred low-cost default when customer accepts delayed confirmation |
| Stripe Instant Bank Payments / Link bank pay | Faster bank-funded checkout | Stripe currently lists 2.6% + $0.30; instant confirmation and typically two-business-day settlement; availability/terms depend on account | Offer when speed is worth the premium |
| Bank transfer / ACH credit | B2B invoices and larger payments where payer initiates transfer | Often economical; settlement and reconciliation depend on bank and provider | Offer with unique invoice/reference matching where supported |
| RTP / FedNow | Eligible US bank-to-bank instant transfers and approved payouts | 24/7, seconds, push-only and generally final; bank participation and provider pricing vary | Future option through an approved bank/payment partner; never assume universal reach |
| Wire / Fedwire | High-value or time-critical B2B transfers | Same-day during bank operating windows; sending/receiving bank fees can apply | Manual/invoice option for large transactions, not routine checkout |
| Stripe Pay with Crypto / stablecoins | Customers who prefer crypto while GreenCo wants fiat settlement | Eligibility and merchant approval required; Stripe documents USDC/other supported stablecoins settling in USD; availability changes | Check account eligibility; prefer provider-managed conversion over direct custody |
| Direct Bitcoin wallet receipt | Optional BTC acceptance only if customers demonstrate demand | Network fee, confirmation delay, volatility, custody, accounting and compliance costs; not automatically cheapest | Later phase; dedicated wallet provider or secure wallet infrastructure, separate from Stripe |

Prices and capabilities are indicative research snapshots, not promises. Recheck provider pricing and the actual GreenCo account's available terms before activation. A payment method's advertised processing fee is not its total cost: include refunds, disputes, fraud, failed payments, FX, settlement delay, reconciliation, provider fees and support burden.

## Routing policy for payment agents
1. Ask the customer to choose among methods actually enabled for their region, currency and invoice. Do not silently downgrade or change the customer's selected method.
2. If the customer has no preference, rank enabled methods by **total expected cost**, then successful-payment probability, settlement speed, reversibility/refund process, fraud exposure and operational burden.
3. For ordinary US service invoices, present Stripe ACH as the lower-cost choice when the customer accepts delayed settlement; present card / wallet as the convenient immediate option; present Instant Bank Payments only when faster confirmation is worth its higher listed fee.
4. For high-value B2B invoices, offer bank transfer/ACH credit; consider wire only when timing or bank limits justify its fee. Reconcile using provider transaction IDs and invoice references.
5. Do not mark ACH, bank transfer, wire or crypto orders as paid merely because a customer says they sent funds. Wait for trusted provider confirmation and the required settlement/confirmation state.
6. Never retry a payment in another rail automatically after a timeout or ambiguous result. First query the original provider transaction to avoid duplicate charges.
7. Never store card PAN/CVV, bank passwords, seed phrases or private keys. Use Stripe-hosted checkout/tokenization and provider-hosted bank authorization.
8. Refunds, payouts, wallet withdrawals, account transfers, currency conversion and changes to routing configuration require explicit authorization according to role and amount limits. AI agents may prepare, compare and reconcile; they may not approve their own financial actions.
9. Show fees transparently where passed to the customer; do not add surcharges or convenience fees without owner approval and legal review.
10. Keep separate books for GreenCo revenue, processor clearing balances, operating cash, customer-held funds (if ever legally authorized), crypto assets and investment assets. Customer deposits are not company revenue.

## Investment and brokerage rails — separate from checkout
Investment account funding is not a payment method for buying GreenCo services. If GreenCo later offers an investment-related feature, agents may provide general research and explain funding mechanics, but may not take custody of investor funds, pool customer money, recommend individualized investments, place trades or move assets between customers.

Common account-funding / asset-transfer mechanisms to research with the selected regulated broker:
- ACH bank transfer for routine cash funding (lower cost, slower; broker-specific holds and limits apply).
- Wire transfer for time-sensitive or large cash funding (bank fees and fraud controls apply).
- ACATS for eligible in-kind brokerage account transfers between participating firms; it is not a checkout rail and forms must be validated by the receiving broker.
- Broker-specific bank sweep or cash-management programs only after review of fees, liquidity, deposit insurance and applicable protections.

Any investment execution, personalized investment advice, custody, securities marketplace or customer-to-customer money movement requires a separately scoped compliance review and appropriately registered/authorized partners. Do not infer permission from having an account or an API.

## Bitcoin and digital-asset safeguards
- Prefer an approved payment processor that handles address generation, confirmations, screening, refunds and conversion. Confirm the exact GreenCo use case is supported and approved first.
- If direct BTC is later approved, generate a unique invoice address through a wallet provider; keep signing keys outside the web application (ideally hardware/MPC custody); use watch-only monitoring in the app; require multiple confirmations according to amount/risk; reconcile txid, network, amount, exchange rate and timestamp.
- Never reuse deposit addresses where avoidable, never accept funds on an unsupported chain/token, and never let an AI agent access seed phrases or private signing keys.
- Do not offer customer balances, transfers between customers, exchange, conversion or withdrawal services until specialist legal/compliance review confirms licensing, registrations, sanctions/AML controls and state/federal requirements.

## Daily research and agent-policy refresh
Each daily review must:
1. Check official pricing, docs, service status and eligibility pages for Stripe, relevant bank rails, wallet providers and any approved crypto processor.
2. Record source URL, retrieval date, geography, currency, transaction type, published fee, settlement estimate, reversibility, account eligibility and confidence.
3. Compare realistic example tickets ($10, $50, $250, $1,000, $5,000) using current fee schedules; label estimates and exclude methods unavailable to GreenCo.
4. Note material fee, availability, fraud, settlement, policy or regulatory changes; distinguish provider marketing claims from contractual account terms.
5. Update a dated recommendation table and provide a concise change log to the concierge administrator.
6. Never automatically enable a payment method, change live routing, move funds, place trades or accept new terms. Human owner approval is required.

## Regulatory and safety boundary
FinCEN guidance explains that certain business activities exchanging or accepting and transmitting convertible virtual currency for others can constitute money transmission; exact treatment depends on facts and applicable federal/state law. Do not launch customer-to-customer transfers, custody or exchange functionality without qualified legal review. Brokerage and securities activity has separate registration and conduct requirements. This policy is operational design guidance, not legal, tax or investment advice.

## Official research references
- Stripe standard pricing: https://stripe.com/pricing
- Stripe US bank payments and ACH pricing: https://stripe.com/payments/us-bank-payments
- Stripe payment-method selection guide: https://stripe.com/guides/payment-methods-guide
- Stripe crypto supportability and availability: https://support.stripe.com/questions/crypto-supportability-and-availability-by-region
- Stripe stablecoin payments onboarding: https://support.stripe.com/questions/get-started-with-stablecoin-payments
- Stripe FedNow vs RTP: https://stripe.com/resources/more/fednow-vs-rtp
- FinCEN convertible virtual currency guidance: https://www.fincen.gov/resources/statutes-regulations/guidance/application-fincens-regulations-persons-administering
- FinCEN MSB registration: https://www.fincen.gov/resources/money-services-business-msb-registration
- Investor.gov brokerage account transfers / ACATS: https://www.investor.gov/introduction-investing/investing-basics/glossary/transferring-your-brokerage-account

## Activation checklist
- [ ] Owner confirms service catalog, prices, currencies and refund/cancellation terms.
- [ ] Stripe merchant account is approved; live payment methods are confirmed in the Dashboard.
- [ ] Hosted checkout, webhook signature verification, idempotency and reconciliation are implemented and tested.
- [ ] Public website, business identity, contact and privacy/terms pages are verification-ready.
- [ ] No customer intake or live payments until security, privacy and operational gates are passed.
- [ ] Any BTC, stablecoin custody, payout or brokerage functionality receives separate owner and compliance approval.
\n\n## GreenCo product-specific revenue participation\n\nThe Create All Needs commercial model is no-upfront creation/use fee plus 5% participation in qualifying income from each specific GreenCo-created and delivered product. It is not a share of the customer's general income. Only a product ID covered by an accepted product-specific agreement may generate participation. Unrelated products, pre-existing business income, employment, personal income, investments, transfers, loans, taxes and other unrelated receipts are excluded.\n\nThe qualifying base is the covered product's successful paid transaction amount, less separately stated sales taxes and ex-tax refunds. Payment-processing fees are not deducted before the 5% calculation. Refunds, disputes and chargebacks require corresponding adjustments. The customer receives the remaining 95% before processing fees and other separately disclosed charges. See [PRODUCT_REVENUE_PARTICIPATION.md](PRODUCT_REVENUE_PARTICIPATION.md) for the complete rule, product registration requirements, agreement disclosures, audit fields and controls.\n\nDo not assume a normal Stripe Checkout account can split and pay out both shares. Confirm Stripe Connect/platform eligibility, onboarding, funds flow, tax reporting, disputes, fees and contractual requirements before implementing collection or payouts. No live revenue participation or funds movement is active. The calculation helper in `revenue_share.py` is not a payment processor or ledger.\n