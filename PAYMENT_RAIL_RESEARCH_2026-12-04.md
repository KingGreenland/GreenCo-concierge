# GreenCo Concierge — Daily Payment-Rail Research
**Retrieval date:** 2026-12-04  
**Jurisdiction baseline:** United States business; actual account/provider eligibility must be confirmed.

## Executive summary
- Stripe remains the intended primary GreenCo service processor, but merchant onboarding is still pending. No method was enabled and no live routing was changed.
- Lowest published processor cost for eligible domestic service invoices is Stripe ACH Direct Debit: 0.8%, capped at $5. It is not instant and can be returned.
- Lowest card/wallet convenience route in the Stripe stack is card-backed Apple Pay/Google Pay/Link at the ordinary card rate, 2.9% + $0.30. Wallet branding does not make the payment free.
- Stripe's public pricing currently presents conflicting stablecoin displays: the main pricing page lists 0.8% promotional pricing through Jan. 1, 2027 (then +0.2%); another current pricing locale lists 1.5%. Do not configure a crypto price assumption until Stripe confirms product, account eligibility and contractual rate.
- PayPal Pay with Crypto is listed at 1.5% from Aug. 1, 2026. PayPal merchant expanded card processing is 2.89% + $0.29; PayPal/Venmo checkout is 3.49% + $0.49.
- For GreenCo-owned treasury, bank-originated ACH credit is the low-cost default; actual customer price is the bank's tariff. RTP/FedNow can settle in seconds and are generally final, but participant-bank fees and access are not the same as the network's institutional fees.
- Brokerage funding must remain customer-to-broker, from a same-name account. It is not GreenCo revenue or a GreenCo payment rail.

## Published fee comparison (USD)
Fees below are provider-published domestic headline rates, excluding optional add-ons, bank fees, taxes, FX, disputes, returns and negotiated pricing.

| Method | Published fee | $10 | $50 | $250 | $1,000 | $5,000 |
|---|---:|---:|---:|---:|---:|---:|
| Stripe domestic card | 2.9% + $0.30 | $0.59 | $1.75 | $7.55 | $29.30 | $145.30 |
| Stripe ACH Direct Debit | 0.8%, $5 cap | $0.08 | $0.40 | $2.00 | $5.00 | $5.00 |
| Stripe Apple Pay / Google Pay / Link, card-backed | 2.9% + $0.30 | $0.59 | $1.75 | $7.55 | $29.30 | $145.30 |
| Stripe Instant Bank Payment | 2.6% + $0.30 | $0.56 | $1.60 | $6.80 | $26.30 | $130.30 |
| Stripe stablecoin, public page promotional rate | 0.8% through Jan. 1, 2027 | $0.08 | $0.40 | $2.00 | $8.00 | $40.00 |
| Stripe stablecoin, separate public pricing display | 1.5% | $0.15 | $0.75 | $3.75 | $15.00 | $75.00 |
| PayPal Expanded Checkout card | 2.89% + $0.29 | $0.58 | $1.74 | $7.52 | $29.19 | $144.79 |
| PayPal/Venmo checkout | 3.49% + $0.49 | $0.84 | $2.24 | $9.22 | $35.39 | $174.99 |
| PayPal Pay with Crypto | 1.5% from Aug. 1, 2026 | $0.15 | $0.75 | $3.75 | $15.00 | $75.00 |
| IBKR stablecoin brokerage deposit provider fee | 0.3%, $1 minimum | $1.00 | $1.00 | $1.00 | $3.00 | $15.00 |

Calculations round to cents. Stripe stablecoin rate conflict is intentionally shown rather than silently resolved. IBKR's 0.3% provider fee is for eligible deposits to a customer's own IBKR LLC account; it is not a merchant-payment fee and other conditions/holds apply.

## Rail-by-rail assessment

### GreenCo service-payment acceptance
**Proposed default:** Stripe ACH Direct Debit for eligible domestic invoices where customer mandate, delayed settlement and return controls are acceptable. Stripe cards for customers who value immediate authorization/convenience. Do not represent an authorization as settled cash. Stripe ACH page says confirmation may take 4 business days, with eligible faster settlement in 2 business days; two-day settlement does not eliminate return risk. Instant Bank Payments are published at 2.6% + $0.30, confirm instantly and settle in 2 business days. Stripe cards are 2.9% + $0.30; international cards +1.5%, currency conversion +1%.

**Wallets:** Apple Pay, Google Pay and Link use the underlying payment method pricing; card-backed wallet fees are 2.9% + $0.30. Wallet authentication may improve customer experience but does not eliminate card disputes/fraud or make the rail free.

**Reversibility/risk:** Cards are dispute/chargeback capable; Stripe lists $15 dispute received fee. ACH debit may be returned for insufficient funds, stop payment, unauthorized or other return reasons; mandate evidence and return monitoring required. Instant bank payment via Stripe is not the same as a payer bank push; it is a processor product with its own fee and settlement schedule.

### Company treasury
Use GreenCo's own verified business bank account. Routine ACH credit push is expected to be cheapest, but bank-specific fees are not publicly determinable without GreenCo's actual bank tariff. FedNow's 2026 institutional fee schedule lists $0.045 per customer credit transfer origination, $0.01 per Request for Payment, and participant fees discounted to $0 in 2026; these are fees billed at network participant level, not a guaranteed GreenCo customer price. FedNow participants support real-time payments within seconds, 24/7. RTP states final/irrevocable settlement; requests for return are messages, not a unilateral reversal. Fedwire is suitable for urgent high-value transfers; customer-facing bank wire fees must be obtained from GreenCo's bank.

### Customer funds and project budgets
Direct development fee is the ordinary commercial payment. A separate customer-funded project budget remains customer-owned until paid to the contracted provider under agreed terms. No pooled customer balances, stored value, escrow or automatic sweep. Each customer's ledger must distinguish estimated, authorized, settled, committed, refunded and disputed amounts. GreenCo should not receive customer investment funds.

### Crypto merchant acceptance
Do not enable. Stripe's current pricing pages disagree on stablecoin headline rates (0.8% promotional vs 1.5% elsewhere). PayPal's developer documentation confirms US merchant availability with global buyers, local-currency settlement and refunds in PYUSD; PayPal's merchant fee schedule says 1.5% from Aug. 1, 2026. Crypto transfers may be irreversible at the chain layer; processor-mediated refund policies do not guarantee chargeback-like protections. Provider screening, token/network compatibility, wallet custody allocation, AML/sanctions, refunds, tax/accounting and legal review required. Avoid a GreenCo-controlled wallet.

### Brokerage / investment funding
Keep outside GreenCo. Fidelity publishes no-fee EFT, typically 1–3 business days, with daily deposit limits; wires can be same business day and receiving-bank charges may apply. IBKR publishes free ACH/direct ACH/RFP options; initial ACH may take 4 business days, subsequent transfers depend on tenure/history; RFP may be immediate to hours. IBKR requires US bank account in the customer's name for ACH and imposes credit/withdrawal holds. IBKR LLC also documents stablecoin deposits via zerohash at 0.3% (minimum $1), with $10 minimum, $25,000 transaction/daily cap, $250,000 monthly cap and 30-business-day withdrawal hold. This is an account-specific brokerage funding option, not a GreenCo crypto checkout method.

## Total cost recommendations
1. Domestic service invoices: Stripe ACH Direct Debit when eligible and customer accepts timing/return exposure; Stripe card/wallet for convenience or where authorization friction matters.
2. Company treasury: bank ACH credit push; request actual account schedule. RTP/FedNow for urgent transfers only where supported and bank fee is acceptable; Fedwire for large/time-critical transfers.
3. Customer project budgets: direct payment to contracted supplier/provider via an approved merchant rail; do not hold balances.
4. Crypto merchant payments: defer; if later approved, compare final contractual Stripe and PayPal rates, fiat settlement, refunds and screening. Do not infer Stripe's fee from inconsistent public displays.
5. Brokerage funding: customer direct same-name ACH/EFT to their own eligible broker. For speed, customer may choose broker-supported RFP/wire after considering fees/holds; GreenCo must not select or execute an investment.

## Fraud, returns and reconciliation
- Cards/wallets: monitor fraud score, disputes, refunds, duplicate events, fulfillment proof and chargeback evidence.
- ACH debit: retain mandate, bank verification evidence, invoice identity, return codes, settlement and retry history; do not deliver high-risk irreversible services solely on a pending debit.
- ACH credit/RTP/FedNow/wire: verify beneficiary via independent callback, use unique invoice references, screen changes, treat misdirected transfers as difficult to recover.
- Crypto: verify asset, network, amount, transaction hash, screening result and confirmed settlement; don't assume reversal.
- Reconcile invoice/order → provider transaction → payout/settlement → GreenCo bank statement. Use idempotent provider event IDs, immutable ledger entries and manual exception queues. Distinguish gross charge, provider fee, refunds/chargebacks, reserves, net payout and bank receipt.

## Regulatory and material changes flagged
- FinCEN's payment-processor exemption is conditional and fact-specific: facilitation of goods/services, operation through qualifying BSA-regulated clearing/settlement systems, formal agreement, and agreement at minimum with the seller/creditor receiving funds. GreenCo must not assume marketplace split settlement, holding third-party balances or crypto transfers fall within this exemption. State money-transmitter analysis is separate.
- RTP rules currently listed effective Nov. 1, 2026; RTP credit-push payments are final/irrevocable with return requests rather than unilateral reversals.
- FedNow 2026 schedule effective Jan. 1, 2026: $0.045 customer credit transfer, $0.01 RFP, participant discounts; banks set their own customer pricing and eligibility.
- IBKR ACH rules: same-name US bank account; 4–5 business-day credit holds in some flows and longer withdrawal holds for non-originating bank destinations. IBKR stablecoin funding has a distinct 30-business-day withdrawal hold.
- PayPal Pay with Crypto rate increased to 1.5% on Aug. 1, 2026.
- Stripe stablecoin pricing presentation is inconsistent across public pages on retrieval date. Confirm in GreenCo's actual account and signed terms before pricing or coding.

## Human approval items
- Stripe merchant approval and account-specific pricing/settlement confirmation (currently pending).
- GreenCo bank fee schedule and supported ACH/RTP/FedNow/wire capabilities.
- Whether to offer PayPal as a secondary provider.
- Whether to pursue any crypto checkout after legal/provider eligibility review.
- Any connected brokerage, customer fund custody, split settlement, payout, live payment or trading function.
- Legal review of marketplace agency, fee collection, money transmission, crypto and investment-related activities.
- Approval of proposed routing policy before any live change.

## Official source register (retrieved 2026-12-04)
- Stripe pricing: https://stripe.com/pricing
- Stripe US bank payments / ACH: https://stripe.com/payments/us-bank-payments
- Stripe local methods (Apple Pay, Google Pay, Link): https://stripe.com/pricing/local-payment-methods
- Stripe stablecoin terms: https://stripe.com/legal/stablecoin-payments
- PayPal US merchant fees: https://www.paypal.com/us/business/fees
- PayPal crypto fee schedule: https://www.paypal.com/us/business/paypal-business-fees
- PayPal developer crypto merchant availability: https://developer.paypal.com/platforms/checkout/apm/crypto/
- FedNow 2026 fee schedule: https://www.frbservices.org/resources/service-fees/fednow-2026/
- FedNow participant list: https://www.frbservices.org/financial-services/fednow-service/fednow-service-participants-service-providers/
- RTP participant/rules/settlement: https://www.theclearinghouse.org/payment-systems/rtp/institution
- RTP rules library: https://www.theclearinghouse.org/payment-systems/rtp/document-library
- FinCEN merchant processor guidance: https://www.fincen.gov/resources/statutes-regulations/administrative-rulings/application-money-services-business
- FinCEN virtual currency payment-system ruling: https://www.fincen.gov/resources/statutes-regulations/administrative-rulings/request-administrative-ruling-application
- Fidelity EFT/wire comparison: https://www.fidelity.com/customer-service/choose-eft-or-bank-wire
- IBKR USD deposits/withdrawals: https://www.interactivebrokers.com/support/faq/content/usd-deposits-withdrawals-1315480207
- IBKR ACH restrictions: https://www.interactivebrokers.com/support/faq/content/restrictions-linked-bank-account-ach-64184577
- IBKR ACH hold: https://www.interactivebrokers.com/support/faq/content/credit-hold-period-ach-deposits-41556596
- Investor.gov brokerage account transfers: https://www.investor.gov/introduction-investing/investing-basics/glossary/transferring-your-brokerage-account

## Scope and limitations
Public headline pricing is not an offer or confirmation of GreenCo account eligibility. Some network fees are institutional rather than customer fees. No bank account details, GreenCo-specific negotiated fees, Stripe dashboard status, PayPal account eligibility or brokerage account were accessed. No keys, funds, routing, payouts, payment methods or trades were changed.


## Additional 2027 network change confirmed on 2026-12-04
The Federal Reserve has published the FedNow 2027 fee schedule, effective January 1, 2027. Core participant charges remain $0.045 per customer credit transfer origination and $0.01 per Request for Payment; the general $25 monthly participation fee is discounted to $0 in 2027. A new participant discount program offers conditional statement credits for send/receive enablement and qualifying volume, subject to service subscriptions, fraud-mitigation requirements, six-month conditions and other criteria. These are financial-institution participant discounts, not a direct GreenCo business-customer rebate or guaranteed bank pricing. Source: https://www.frbservices.org/resources/service-fees/fednow-2027/ (retrieved 2026-12-04; effective 2027-01-01).
