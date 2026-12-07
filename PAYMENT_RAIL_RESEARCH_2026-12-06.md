# GreenCo Concierge — Daily Payment Rail Research
**Retrieval date: December 6, 2026**  
**Scope: U.S. business; published provider/network terms; USD examples.**  
**Status: Research and proposed policy only. No methods enabled, routing changed, keys accessed, funds moved, payouts approved or trades placed. Stripe merchant onboarding remains unresolved and Stripe is not assumed active.**

## Executive recommendation
- **GreenCo service invoices:** after merchant approval, Stripe ACH Direct Debit is the lowest published general-purpose domestic invoice fee among the compared processor options: 0.8%, capped at $5. Use only with a valid mandate and return/settlement controls. Cards and card-backed wallets are convenience alternatives.
- **Company treasury:** use bank-originated ACH credit for routine transfers, subject to GreenCo's actual bank tariff. For urgent transfers use RTP or FedNow only when both banks support the rail and the bank quotes are known; Fedwire is a bank-quoted high-value alternative.
- **Customer project funds:** customer pays GreenCo's approved invoice or the contracted vendor directly. Do not create pooled balances, escrow or stored value.
- **Crypto merchant acceptance:** defer. Stripe's current public pricing page now shows 1.5% stablecoin pricing, while an additional page element/search rendering continues to show a 0.8% promotional line through Jan 1, 2027. Treat this as a pricing presentation conflict and obtain written GreenCo-specific confirmation. PayPal Pay with Crypto is listed at 1.5% from Aug 1, 2026.
- **Brokerage funding:** customer initiates directly from a same-name bank account to their own eligible brokerage. It is not GreenCo revenue, custody or project funding.

## Published processing-fee examples
Rounded to cents; assumes successful domestic USD transaction and no special plan. Excludes refunds, disputes, return fees, bank charges, FX, taxes and risk costs.

| Method and published rate | $10 | $50 | $250 | $1,000 | $5,000 |
|---|---:|---:|---:|---:|---:|
| Stripe domestic card 2.9% + $0.30 | $0.59 | $1.75 | $7.55 | $29.30 | $145.30 |
| Stripe ACH Direct Debit 0.8%, $5 cap | $0.08 | $0.40 | $2.00 | $5.00 | $5.00 |
| Stripe Instant Bank Payments 2.6% + $0.30 | $0.56 | $1.60 | $6.80 | $26.30 | $130.30 |
| PayPal Advanced card 2.89% + $0.29 | $0.58 | $1.74 | $7.52 | $29.19 | $144.79 |
| PayPal/Venmo 3.49% + $0.49 | $0.84 | $2.24 | $9.22 | $35.39 | $174.99 |
| PayPal ACH Services 0.8%, $5 cap | $0.08 | $0.40 | $2.00 | $5.00 | $5.00 |
| PayPal invoice Pay by Bank 1%, $10 cap | $0.10 | $0.50 | $2.50 | $10.00 | $10.00 |
| PayPal Pay with Crypto 1.5% | $0.15 | $0.75 | $3.75 | $15.00 | $75.00 |
| Stripe stablecoin if 1.5% applies | $0.15 | $0.75 | $3.75 | $15.00 | $75.00 |
| Stripe stablecoin promotional 0.8% if confirmed eligible | $0.08 | $0.40 | $2.00 | $8.00 | $40.00 |

Stripe card pricing and ACH/instant-bank rates: https://stripe.com/pricing and https://stripe.com/payments/us-bank-payments  
PayPal fee schedule: https://www.paypal.com/us/business/paypal-business-fees  
PayPal public business pricing: https://www.paypal.com/us/business/fees

Wallet distinction: Apple Pay, Google Pay and Link should not be presumed cheaper than the underlying card funding method; apply the processor's eligible underlying payment-method rate. PayPal/Venmo wallet checkout has its own published wallet rate above. Eligibility and product availability remain subject to provider application and approval.

## Bank rails and company treasury
| Rail | Cost evidence | Timing / finality | Risk and reconciliation |
|---|---|---|---|
| ACH credit push | GreenCo bank tariff unknown; Federal Reserve wholesale ACH pricing is not the customer tariff | Batch/bank schedule; commonly same/next banking day depending service | Lower card-dispute exposure; wrong beneficiary and bank fraud still serious; reconcile bank statement and remittance reference |
| RTP credit push | Bank tariff unknown; network price is participant-level | Seconds, 24/7; network settlement final/irrevocable, return request is not a reversal | Verify beneficiary independently; low return burden but high recovery difficulty if misdirected; ISO 20022 data supports reconciliation |
| FedNow credit push | 2027 FRFS participant fee $0.045 per item; not GreenCo's tariff | Real-time, 24/7 subject to bank offering | Similar finality and beneficiary-fraud concern; bank tariff and limits unknown |
| Fedwire | Sending/receiving bank tariff unknown | Generally same-day within bank cutoff | High-value transfer controls, beneficiary callback/dual approval; difficult recovery once executed |

RTP: https://www.theclearinghouse.org/payment-systems/rtp/institution and https://www.theclearinghouse.org/payment-systems/rtp  
FedNow 2027 fees: https://www.frbservices.org/resources/service-fees/fednow-2027/  
Fed Reserve 2027 pricing notice: https://www.federalreserve.gov/newsevents/pressreleases/other20261112a.htm

## Brokerage funding — customer-owned accounts only
- Fidelity EFT: Fidelity publishes no fee; generally 1–3 business days. Wire may be same business day before cutoff; receiving bank may charge. https://www.fidelity.com/customer-service/choose-eft-or-bank-wire
- Interactive Brokers: its funding page describes linked ACH up to $100,000 in four business days and up to $25,000 instantly in eligible cases; direct ACH is typically one business day; RFP availability depends on bank. https://www.interactivebrokers.com/en/support/fund-my-account.php
- IBKR stablecoin funding: Zerohash fee 0.3%, minimum $1; $10 minimum transaction; max $25,000 per transaction/day and $250,000 monthly; trading availability after arrival and 30-business-day withdrawal hold. Illustrative fee at $10/$50/$250/$1,000/$5,000: $1/$1/$1/$3/$15 (rounding to cents; blockchain/network fees may add). https://www.interactivebrokers.com/support/faq/content/usd-deposits-withdrawals-1315480207

Brokerage funding is not a GreenCo service-payment rail. No investment recommendation, brokerage selection, account linking, credential collection or trade is authorized.

## Risk, reversibility and compliance
- ACH debit: Stripe states default confirmation/settlement up to four business days, with faster settlement for eligible businesses. A debit authorization and return monitoring are essential; initiation is not settled cash. https://stripe.com/payments/us-bank-payments
- Cards: chargebacks, fraud, dispute fees and reserves can materially increase effective cost; Stripe currently publishes a $15 dispute received fee. https://stripe.com/pricing
- RTP: sender cannot revoke after submission; return-of-funds request is a separate request to receiver. https://www.theclearinghouse.org/payment-systems/rtp/institution
- Crypto: on-chain transfer errors are generally difficult or impossible to reverse; wallet custody, conversion, AML/sanctions, tax/accounting and state/federal licensing questions require counsel/provider review.
- FinCEN payment-processor exemption is fact-specific and conditional; merchant processing is not blanket permission to operate customer wallets, escrow, pooled balances or payment transmission. https://www.fincen.gov/resources/statutes-regulations/administrative-rulings/application-money-services-business and https://www.fincen.gov/resources/statutes-regulations/guidance/application-fincens-regulations-persons-administering
- Investor.gov warns that investment scams often request crypto or wires to unrelated parties and that crypto asset custodians can fail or restrict withdrawals. https://www.investor.gov/introduction-investing/general-resources/news-alerts/alerts-bulletins/investor-alerts/fraudsters-posing-brokers-or-investment-advisers-investor-alert and https://www.investor.gov/introduction-investing/general-resources/news-alerts/alerts-bulletins/investor-alerts/crypto-asset-securities

## Material changes since prior report
1. **Stripe stablecoin pricing display:** current pricing page shows 1.5%, but an additional page element continues to show 0.8% promotional through Jan 1, 2027 and +0.2% thereafter. This is unresolved; do not use either as an account-specific quote without written confirmation.
2. **FedNow 2027 schedule:** $0.045 customer credit origination, $0.01 RFP, $25 monthly participant fee discounted to $0 in 2027, plus conditional statement-credit programs. Institutional prices, not GreenCo bank pricing. Effective Jan 1, 2027. https://www.frbservices.org/resources/service-fees/fednow-2027/
3. **FedNow cross-border domestic-leg functionality:** announced Dec 4, 2026, effective Jan 4, 2027; requires participating financial institutions/intermediaries and does not itself make GreenCo eligible for cross-border instant payments. https://www.frbservices.org/news/press-releases/fednow-enables-cross-border-capabilities/
4. **Regulation J final rule:** FedNow participants may use intermediary banks other than Reserve Banks, effective Jan 4, 2027. https://www.govinfo.gov/content/pkg/FR-2026-12-04/xhtml/FR-2026-12-04.html
5. **PayPal crypto merchant rate:** 1.5% on or after Aug 1, 2026. https://www.paypal.com/us/business/paypal-business-fees

## Proposed AI-agent routing policy change — 2026-12-06
Status: proposed, not activated.
1. Classify every transaction before routing: GreenCo service payment; GreenCo treasury; customer project funds; customer brokerage funding; crypto merchant payment; crypto investment transfer.
2. Verify beneficial owner, transaction purpose, jurisdiction, counterparty, authorization and eligible provider product. Unknown or mismatched classification fails closed.
3. For GreenCo invoices, prefer approved Stripe ACH Direct Debit when suitable; offer cards/card-backed wallets for convenience. Do not assume wallet pricing is lower than underlying card pricing.
4. For company treasury, use bank-originated ACH credit for routine transfers. RTP/FedNow/Fedwire only after actual bank fee, supported rail, limits and beneficiary controls are confirmed.
5. Customers pay their own brokerage accounts directly from same-name bank accounts. Concierge must never ask for brokerage passwords, MFA codes or withdrawal credentials.
6. No customer pooled balances, escrow, stored value, automatic sweep, unauthorized split settlement, crypto custody, investment account linking, trading or payout initiation.
7. Treat initiated, authorized, pending, settled, returned, disputed, refunded and charged-back as separate ledger states. Only confirmed settlement counts as available funds.
8. Keep the 5% product-sales participation separate from service fees, customer deposits, brokerage funding, investment gains, grants and loans; apply only under signed terms to eligible completed sales.
9. Human approval required for provider onboarding, fee acceptance, beneficiary changes, refunds outside policy, payouts, customer-fund handling, crypto acceptance, brokerage integrations and live routing changes.

## Human-approval register
- Stripe onboarding: obtain written reason for the unresolved verification, confirmation of enabled products, exact account pricing, payout timing, reserves and supported wallet/ACH products.
- GreenCo business bank: obtain written ACH/RTP/FedNow/Fedwire customer fee schedule, limits, cutoff, fraud controls and beneficiary verification.
- Decide whether PayPal is approved as secondary provider.
- Decide whether crypto checkout should be explored only after legal/provider/tax review.
- Obtain legal review before any escrow, stored value, pooled funds, marketplace split settlement, payment facilitation for third-party sellers or crypto transmission.
- Approve this dated routing policy before implementation.

**No methods enabled, live routing changed, keys accessed, funds moved, payouts approved, investment recommendations made or trades placed.**
