# GreenCo Payment-Rail Research — 2026-12-03

**Status: research only. No methods enabled, routing changed, funds moved, keys accessed, payouts approved or trades placed.** Assumes U.S. corporation; all merchant services remain subject to underwriting and account-specific terms.

## Executive recommendations

- **GreenCo service payments:** Stripe remains the intended primary processor because onboarding is already underway. Do not activate until merchant approval, website/address verification, accurate business disclosures, signed 5% terms and reconciliation/refund controls are complete.
- **Lowest-cost processor ACH:** Stripe ACH Direct Debit or PayPal Online ACH: 0.8%, $5 cap. Stripe describes confirmation typically in four business days and settlement up to four business days (eligible faster settlement may be offered). ACH debit has return/unauthorized-debit exposure.
- **Lowest-cost bank-originated invoice option:** payer-initiated ACH credit push, or RTP/FedNow if both banks support it. Provider rail fee may be zero but each bank sets its own fees. Require unique invoice references and verified bank receipt.
- **Cards/wallets:** Stripe domestic cards 2.9% + $0.30. Apple Pay/Google Pay and Link are checkout methods riding underlying rails, not inherently free. PayPal/Venmo checkout is 3.49% + $0.49. PayPal Expanded Checkout card pricing is 2.89% + $0.29.
- **Crypto checkout:** PayPal Pay with Crypto is 1.5% from Aug. 1, 2026, with local-currency settlement advertised for U.S. merchants. Stripe's current pricing page shows 1.5% in its general Payments section but also a separate 0.8% promotional line through Jan. 1, 2027 elsewhere; get written account-specific clarification before modeling the lower rate. Crypto is not a reversible card rail.
- **Company treasury:** use GreenCo-owned bank accounts; routine ACH push, urgent RTP/FedNow where available, Fedwire for time-critical large transfers after beneficiary verification.
- **Customer funds/brokerage:** customer-owned and customer-controlled only. Each customer funds their own broker directly from a same-name bank account. GreenCo must not pool, custody, transmit, invest, sweep or withdraw customer funds.
- **Crypto investment transfers:** separate from crypto checkout; remain outside Concierge and use customer's own eligible exchange/broker/wallet.

## U.S. merchant payment fees

| Provider/rail | Published fee | Timing / settlement | Return, reversal and fraud profile |
|---|---:|---|---|
| Stripe domestic cards | 2.9% + $0.30 | Payout schedule depends on account | Chargebacks; Stripe lists $15 received-dispute fee |
| Stripe ACH debit | 0.8%, $5 cap | Confirmation typically 4 business days; settlement up to 4 business days; eligible faster option | Returns, unauthorized debit claims, insufficient funds; delayed finality |
| Stripe Instant Bank Payments | 2.6% + $0.30 | Instant confirmation; 2 business days settlement shown | Provider terms apply; not identical to an irrevocable RTP push |
| PayPal Expanded Checkout card | 2.89% + $0.29 | PayPal account payout schedule | Card disputes/chargebacks |
| PayPal/Venmo checkout | 3.49% + $0.49 | PayPal account payout schedule | Payment reversals/disputes; reserves may apply |
| PayPal Online ACH Services | 0.8%, $5 cap | Provider/bank timing; verify account dashboard | ACH debit returns and authorization risk |
| Square ACH API/payment link | 1%, $1 minimum, $5 cap | Provider/bank dependent | ACH returns |
| PayPal Pay with Crypto | 1.5% from Aug. 1, 2026 | Automatic local-currency settlement advertised | Crypto transfer itself not card-chargeback; refunds supported in PYUSD per docs |
| Stripe stablecoin | Public page displays 1.5% and a separate 0.8% promotional line through Jan. 1, 2027 | Standard payout timing | Stripe terms: no disputes; cannot cancel/modify/reverse after submission |

**Invoice-specific distinction:** PayPal's separate invoice Pay by Bank rate is 1% capped at $10; do not confuse this with PayPal Online ACH Services at 0.8% capped at $5. Square ACH invoice pricing has a $1 minimum and $10 cap; the table uses its API/payment-link price.

## Fee examples — successful domestic USD transactions

Processor fee only; excludes tax, FX, optional services, bank fees, disputes, refunds and payout fees. Rounded to cents.

| Amount | Stripe card | Stripe ACH | PayPal Expanded card | PayPal/Venmo | PayPal Online ACH | Square ACH API/link | PayPal crypto |
|---:|---:|---:|---:|---:|---:|---:|---:|
| $10 | $0.59 | $0.08 | $0.58 | $0.84 | $0.08 | $1.00 | $0.15 |
| $50 | $1.75 | $0.40 | $1.74 | $2.24 | $0.40 | $1.00 | $0.75 |
| $250 | $7.55 | $2.00 | $7.52 | $9.22 | $2.00 | $2.50 | $3.75 |
| $1,000 | $29.30 | $5.00 | $29.19 | $35.39 | $5.00 | $5.00 | $15.00 |
| $5,000 | $145.30 | $5.00 | $144.79 | $174.99 | $5.00 | $5.00 | $75.00 |

For a bank push, the exact total cannot be stated without the sender and receiver bank's business fee schedule. Do not represent it as guaranteed free.

## Bank networks and treasury

| Rail | Cost | Speed | Reversibility/risk | Reconciliation |
|---|---|---|---|---|
| ACH credit push | Bank-specific; often low-cost, not universally free | Usually 1–3 banking days; Same Day ACH possible | Push reduces debit-pull return exposure; mistaken/fraudulent transfer recovery still difficult | Manual invoice reference and bank trace if no API |
| FedNow | Bank/provider-specific | Near real-time, 24/7/365 | Verify bank's recovery/return process; wrong-payee risk remains | Bank statement/API, immediate matching |
| RTP | Bank/provider-specific | Real time, 24/7/365 | Network settlement final/irrevocable; bank can request return but cannot force it | Good payment reference messaging where supported |
| Fedwire | Sending/receiving bank fees vary | Same-day within wire business window | Final/irrevocable; beneficiary substitution/social engineering risk | Strong trace data; callback controls |
| Stripe Treasury ACH funding | Included for eligible Stripe Financial Accounts, per Stripe | Up to 3 business days | Product-specific | Not assumed enabled; separate product |

## Wallets

Apple Pay, Google Pay and Link are checkout experiences over card/bank rails; apply the underlying processor fee unless a provider publishes a distinct price. PayPal/Venmo are separate wallet checkout methods with their own fees. A wallet balance is not equivalent to settled bank funds and should not be used as a brokerage funding source by GreenCo.

## Brokerage funding examples — customer accounts only

- **Fidelity:** EFT has no Fidelity fee, typically 1–3 business days; bank wire typically same day before 4 p.m. ET and Fidelity says it charges no wire fee, but sender/receiver banks may. Holds and trading availability vary.
- **Interactive Brokers:** published USD deposits via ACH, direct ACH and Request for Payment are free at IBKR; direct ACH typically one business day or less after setup, linked ACH initial deposit may take four business days, RFP may be immediate to a few hours if bank supports it. Bank wire speed/cost depends on banks. IBKR says deposits should come from a bank account in the account holder's name; processor/wallet deposits can be delayed or rejected.
- IBKR currently lists USDC funding via its provider at 0.3%, $1 minimum, with a 30-business-day withdrawal hold for that method. This is broker account funding, not GreenCo checkout.
- The broker's own fee may be $0 while the customer's bank may still charge. No exact all-in cost without the customer's bank tariff and account eligibility.

## Risk and operations

- **Cards:** chargeback, stolen card, friendly fraud and refund exposure. Retain checkout consent, product/service scope, delivery and acceptance evidence; use appropriate authentication and velocity checks.
- **ACH debit:** insufficient funds, closed account, revoked mandate and unauthorized debit returns. Nacha states unauthorized debits from consumer accounts may be returned within 60 calendar days; non-consumer unauthorized debits generally have a two-banking-day return window. These are network timeframes, not a promise of when GreenCo receives notice. Regulation E applies to qualifying consumer accounts, not automatically to business accounts.
- **ACH credit/RTP/FedNow/wire:** confirm payer, beneficiary, amount and invoice reference from bank records; screenshots and emailed receipts are not settlement evidence. Push-payment scams can be hard to recover.
- **Crypto:** wrong network/address, compromised wallet, sanctions screening, depeg, tax/accounting and refund conversion risk. Stripe stablecoin terms say no disputes and no cancellation/modification/reversal after submission. Use processor-mediated screened settlement if ever approved; no GreenCo self-custody default.
- **Reconciliation:** match invoice/order → provider transaction → provider balance/payout → bank statement. Preserve transaction ID, customer/project, gross, discount, tax, shipping, currency/FX, processor fee, refund/chargeback, net payout, payout ID, bank trace, date and signed 5% basis. Daily three-way match, immutable event history and human exception queue.
- **GreenCo's 5%:** only eligible completed product sales facilitated through GreenCo under signed terms. Never apply to brokerage deposits, customer capital, investment gains, loans, grants or unrelated digital services. Define fee base, taxes, shipping, discounts, marketplace fees, FX, refunds and chargebacks contractually.

## Regulatory / provider changes

1. PayPal Pay with Crypto rose from 0.99% through July 31, 2026 to 1.5% from Aug. 1, 2026.
2. Stripe stablecoin pricing is ambiguous across its public pricing page (1.5% and a separate 0.8% promotional line); obtain written account-specific confirmation.
3. Federal Reserve finalized a FedNow intermediary-use rule on Dec. 1, 2026. It becomes effective 30 days after Federal Register publication; this may expand cross-border correspondent-bank use but does not prove GreenCo's bank supports it.
4. FinCEN's payment processor exemption is conditional and fact-specific. Taking possession of customer funds, pooled balances, escrow, crypto exchange/custody or transmitting funds may trigger federal and state licensing analysis.
5. SEC Rule 15c3-3 governs broker-dealer customer protection; GreenCo must not hold customer brokerage funds or represent itself as a broker/custodian.

## Proposed AI-agent routing policy change — 2026-12-03

**Proposed only; not deployed or activated.**

1. Classify every intent as SERVICE_PAYMENT, COMPANY_TREASURY, CUSTOMER_PROJECT_BUDGET, CUSTOMER_BROKERAGE_FUNDING, CRYPTO_MERCHANT_PAYMENT or CRYPTO_INVESTMENT_TRANSFER. Establish beneficial owner and purpose before routing.
2. SERVICE_PAYMENT: intended primary Stripe after merchant approval. Offer ACH debit for cost-sensitive invoices where mandate and delay are acceptable; cards/wallets for preference and conversion. Offer payer-initiated ACH credit/RTP/FedNow only when supported, with bank-specific fees and unique invoice references.
3. COMPANY_TREASURY: only verified GreenCo-owned accounts. ACH push for routine transfers; RTP/FedNow for urgent supported transfers; wire for time-critical larger transfers after dual approval and out-of-band beneficiary callback.
4. CUSTOMER_PROJECT_BUDGET: direct development fee first. Optional incubation remains customer-controlled. Customer funds their own same-name brokerage account directly. GreenCo records only independently settled customer contributions via approved payment routes.
5. CRYPTO_MERCHANT_PAYMENT: disabled pending separate approval. If approved, prefer processor-mediated screening and fiat settlement; disclose irreversibility/no-dispute and refund limitations.
6. CRYPTO_INVESTMENT_TRANSFER: not routed by Concierge. Customer uses own eligible exchange/broker/wallet; GreenCo does not custody, exchange, transmit, trade or charge 5% on investment capital/gains.
7. Never silently debit, convert, split, reroute, payout or trade. Unknown settlement, identity mismatch, beneficiary change, suspicious activity, sanction alert, provider webhook mismatch or unresolved dispute → hold and human escalation.
8. Daily reconciliation and explicit human approval for provider activation, bank changes, payouts, refunds above limits, crypto enablement, brokerage connection, custody, stored balances, split settlement and investment services.

## Human approval checklist

- [ ] Complete Stripe merchant approval and website/address verification.
- [ ] Confirm actual Stripe product rates, settlement and reserve terms in GreenCo's dashboard/contract.
- [ ] Decide whether PayPal is worth the extra integration and reconciliation burden.
- [ ] Confirm GreenCo bank's ACH/FedNow/RTP/wire support and fee schedule.
- [ ] Obtain counsel review of 5% participation, agency/merchant-of-record model, payment processor exemption, state money-transmitter exposure, tax and cross-border requirements.
- [ ] Keep customer funds, brokerage assets, crypto and company treasury in separate ownership/accounting structures.
- [ ] Decide whether crypto merchant payments should be evaluated later; no activation now.
- [ ] Approve the proposed routing policy before implementation.

## Official source register (retrieved 2026-12-03)

- Stripe pricing: https://stripe.com/pricing
- Stripe U.S. bank payments: https://stripe.com/payments/us-bank-payments
- Stripe stablecoin terms: https://stripe.com/legal/stablecoin-payments
- PayPal merchant fees: https://www.paypal.com/us/business/paypal-business-fees
- PayPal crypto checkout docs (updated Oct. 14, 2026): https://developer.paypal.com/platforms/checkout/apm/crypto/
- Square U.S. fees: https://squareup.com/help/us/en/article/5068-what-are-square-s-fees
- Federal Reserve FedNow: https://www.federalreserve.gov/paymentsystems/fednow_about.htm
- FedNow intermediary rule, Dec. 1, 2026: https://www.federalreserve.gov/newsevents/pressreleases/other20261201a.htm
- RTP network finality: https://www.theclearinghouse.org/payment-systems/rtp/institution
- Fedwire: https://www.federalreserve.gov/paymentsystems/fedfunds_about.htm
- Nacha ACH facts: https://www.nacha.org/content/ach-payments-fact-sheet
- Nacha unauthorized debit return timing: https://www.nacha.org/rules/limitation-warranty-claims
- CFPB Regulation E: https://www.consumerfinance.gov/rules-policy/regulations/1005/3/
- Fidelity EFT/wire: https://www.fidelity.com/customer-service/choose-eft-or-bank-wire
- Fidelity deposits: https://www.fidelity.com/customer-service/deposit-money
- IBKR USD deposits/withdrawals: https://www.interactivebrokers.com/support/faq/content/usd-deposits-withdrawals-1315480207
- IBKR payment processor restrictions: https://www.interactivebrokers.com/support/faq/content/64186978
- FinCEN virtual currency guidance: https://www.fincen.gov/resources/statutes-regulations/guidance/application-fincens-regulations-persons-administering
- FinCEN payment processor exemption ruling: https://www.fincen.gov/resources/statutes-regulations/administrative-rulings/application-money-services-business/
- FinCEN MSB registration: https://www.fincen.gov/resources/money-services-business-msb-registration
- SEC broker-dealer/customer protection: https://www.sec.gov/about/divisions-offices/division-trading-markets/division-trading-markets-compliance-guides/guide-broker-dealer-registration
- Investor.gov broker selection: https://www.investor.gov/introduction-investing/getting-started/working-investment-professional/brokers
- Investor.gov SIPC protection: https://www.investor.gov/introduction-investing/general-resources/news-alerts/alerts-bulletins/investor-bulletins/investor-bulletin-sipc-protection-part-1-sipc-basics
