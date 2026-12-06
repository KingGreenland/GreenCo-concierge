# Proposed AI-Agent Payment Routing Policy — 2026-12-04

**Status: Proposed for human approval only.** No methods enabled, live routing changed, accounts accessed, funds moved, payouts approved, keys accessed or trades placed. Stripe merchant onboarding remains pending; Stripe is intended primary processor but is not assumed active.

## Classify by purpose and beneficial owner
SERVICE_PAYMENT; COMPANY_TREASURY; CUSTOMER_PROJECT_BUDGET; CUSTOMER_BROKERAGE_FUNDING; CRYPTO_MERCHANT_PAYMENT; CRYPTO_INVESTMENT_TRANSFER. Unknown owner, unclear purpose, unsupported jurisdiction or mismatch fails closed.

## Proposed routing hierarchy
- **Service payments:** Stripe after merchant approval. Lowest published eligible domestic fee: ACH Direct Debit 0.8%, $5 cap, only with mandate, verification, return monitoring and settlement-aware fulfillment. Stripe domestic card and card-backed Apple Pay/Google Pay/Link: 2.9% + $0.30. Instant Bank Payments: 2.6% + $0.30, instant confirmation and two-business-day settlement. PayPal Expanded Checkout card 2.89% + $0.29 or PayPal/Venmo 3.49% + $0.49 is an optional unapproved alternative.
- **Stripe stablecoin:** public pricing conflict on 2026-12-04: one page says 0.8% promotional through 2027-01-01 then +0.2%; another current page shows 1.5%. Do not quote, code or route until Stripe confirms product-specific GreenCo account terms.
- **PayPal Pay with Crypto:** current published 1.5% since 2026-08-01; US merchant/global buyer support and PYUSD refunds documented. Still disabled pending owner, provider and legal approval.
- **Company treasury:** only verified GreenCo-owned accounts. Routine bank ACH credit push; urgent RTP/FedNow only if both banks support and actual bank fee is known; Fedwire for urgent/high-value after dual approval and independent beneficiary verification. Network participant pricing is not the business customer's bank tariff.
- **Customer project budget:** customer pays GreenCo's approved invoice or contracted vendor directly. No pooled balances, stored value, escrow or automatic sweep. Customer investment/incubation capital stays with customer and their broker.
- **Brokerage funding:** customer initiates directly to own eligible broker from same-name bank account. Fidelity EFT is published no-fee/1–3 business days; IBKR ACH/direct ACH/RFP is published free with initial holds; IBKR stablecoin deposit is a separate broker-specific path with 0.3%/$1 minimum, $10 minimum and 30-business-day withdrawal hold. Concierge does not debit brokerage accounts, route deposits or place trades.
- **Crypto separation:** merchant checkout only through a separately approved processor with screening, refund, fiat-settlement and accounting procedures. Investment transfers remain customer-to-own provider. No GreenCo self-custody, private keys, pooled wallets or automatic conversion.

## Risk and reconciliation
Cards/wallets can be disputed/charged back. ACH debit can return; retain mandate and bank-verification evidence; authorization/initiation is not settled funds. ACH credit/RTP/FedNow/wire require verified beneficiaries; misdirected push payments may be unrecoverable. Crypto may be irreversible at chain level. Reconcile invoice/order → provider event → fees/refunds/chargebacks → payout → bank statement with immutable entries, idempotent provider IDs and human exception queue.

## 5% participation boundary
5% applies only to eligible completed product sales facilitated through GreenCo under signed terms. Not brokerage deposits, customer capital, investment gains, loans, grants, or unrelated service revenue. Contract must define fee base and treatment of tax, shipping, discounts, provider fees, FX, refunds and chargebacks.

## Regulatory controls
FinCEN payment-processor exemption is conditional and fact-specific. It does not automatically cover stored balances, escrow, marketplace split settlement, crypto transmission or third-party fund handling. State money-transmitter, BSA/AML, sanctions, consumer, privacy, tax and securities/investment adviser analysis requires qualified review before activation.

## Human approvals
Provider activation; bank changes; beneficiary changes; crypto checkout; connected brokerage; custody/stored value/escrow; split settlement; automatic payouts/billing; investment services/trading; material fee/contract changes; financial commitments. Dual control and out-of-band callback for beneficiary changes. Any reconciliation variance, sanctions alert, identity mismatch or suspicious activity fails closed.

## Revalidation
Recheck official pricing, eligibility, settlement and return rules before release and after provider notices. Public rates are indicative until confirmed in GreenCo's approved account and signed terms. See PAYMENT_RAIL_RESEARCH_2026-12-04.md.


## 2027 FedNow notice (researched 2026-12-04)
The FedNow 2027 fee schedule is published and effective 2027-01-01. Core origination/RFP charges remain $0.045/$0.01 at the participant level; the general $25 monthly participation fee is discounted to $0 in 2027. New statement-credit discounts are conditional on bank participant enablement, subscribed fraud/exception services and volume qualifications. These do not establish GreenCo's bank tariff or customer price. Source: https://www.frbservices.org/resources/service-fees/fednow-2027/.


## Daily evidence refresh — 2026-12-05
The dated research report `PAYMENT_RAIL_RESEARCH_2026-12-05.md` supersedes older fee examples where product pricing differs. Current comparisons distinguish Stripe ACH Direct Debit (0.8%, $5 cap), Stripe Instant Bank Payments (2.6% + $0.30), Stripe card (2.9% + $0.30), PayPal Expanded card (2.89% + $0.29), PayPal/Venmo wallet checkout (3.49% + $0.49), PayPal online ACH service (0.8%, $5 cap), and PayPal invoice Pay by Bank (1%, $10 cap). The two PayPal ACH products are not interchangeable.

Apple Pay, Google Pay and Link should be treated as wallet interfaces with underlying funding-source pricing, not automatically assigned a separate wallet fee. Treasury network fees are bank-specific and must not be represented as the Federal Reserve or RTP participant tariff charged directly to GreenCo.

Stripe stablecoin public pricing is flagged as 0.8% promotional through 2027-01-01 with +0.2 percentage points thereafter; no assumption that the offer applies to GreenCo until Stripe confirms product/account terms. PayPal Pay with Crypto is 1.5% on/after 2026-08-01. IBKR's detailed stablecoin FAQ lists a 0.35% first-$5,000 tier with $1 minimum, not a flat 0.3% assumption; network gas and 30-business-day withdrawal hold apply.

Federal Reserve FedNow 2027 participant schedule is published and effective 2027-01-01. A Federal Register final rule published 2026-12-04 allows FedNow intermediaries effective 2027-01-04. Neither change guarantees GreenCo bank access or pricing.

**Proposed 2026-12-05 routing refinement:** ACH is the cost-sensitive default only for eligible GreenCo service invoices after Stripe approval; instant bank payment is a convenience/faster-confirmation option, not the low-cost default. Routine treasury uses bank-originated ACH subject to actual bank pricing; urgent treasury may use RTP/FedNow with verified beneficiaries and human authorization. Customer brokerage funding remains direct to same-name customer accounts. Crypto acceptance remains disabled pending product-specific provider terms and legal/accounting review. No customer funds custody, account credentials, payout actions or trades are permitted.


## 2026-12-06 research refresh
Current Stripe pricing page now visibly states 1.5% stablecoin pricing, while another promotional pricing element continues to show 0.8% through 2027-01-01 and +0.2% thereafter. Treat as unresolved and require written GreenCo account-specific confirmation. Stripe card rate 2.9% + $0.30; ACH Direct Debit 0.8% capped at $5; Instant Bank Payments 2.6% + $0.30. PayPal's current U.S. business schedule lists Advanced card 2.89% + $0.29, PayPal/Venmo 3.49% + $0.49, ACH Services 0.8% capped at $5, and Pay with Crypto 1.5% from Aug 1, 2026. A separate PayPal invoice Pay by Bank price is 1% capped at $10; do not conflate it with ACH Services.

New FedNow material: the 2027 schedule lists $0.045 per customer credit transfer, $0.01 per RFP and a $25 participant monthly fee discounted to zero in 2027; these are institutional prices, not GreenCo's bank tariff. FRFS announced Dec 4 that cross-border domestic-leg functionality and the Regulation J intermediary-bank rule take effect Jan 4, 2027. Neither establishes GreenCo eligibility.

IBKR's current funding page distinguishes linked ACH (up to $100k in four business days, up to $25k instantly in eligible cases), direct ACH (one business day), stablecoin (up to $25k, minutes), and other methods. IBKR stablecoin deposit via Zerohash is 0.3%, $1 minimum, $10 transaction minimum and 30-business-day withdrawal hold. Brokerage transfers remain customer-owned and outside GreenCo.

See PAYMENT_RAIL_RESEARCH_2026-12-06.md for full examples, risk comparison, source URLs, and human approval register.
