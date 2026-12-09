# GreenCo Concierge Daily Payment-Rail Research — 2026-12-05

**Retrieval date:** December 5, 2026. **Scope:** U.S. business baseline; public provider/network/regulator materials. **Status:** research and proposed policy only. No activation, routing change, account/key access, funds movement, payout approval or trading.

## Executive decision
Keep Stripe as intended primary service-payment provider, but onboarding remains unresolved and Stripe must not be represented as active. For eligible domestic service invoices, Stripe ACH Direct Debit is the lowest published Stripe cost (0.8%, $5 cap); offer cards and card-backed wallets for convenience. Instant bank payment is materially more expensive than ACH debit but faster to confirm. For GreenCo treasury, use bank-originated ACH credit for routine transfers where the bank tariff is low; RTP/FedNow for urgent transfers if the business bank supports them and its fee is acceptable; Fedwire for urgent/high-value transfers when needed. Customers fund their own project suppliers or same-name brokerage accounts directly. Do not pool or custody customer funds. Defer crypto acceptance pending product-specific pricing, tax/accounting, custody and regulatory review.

## Domestic payment cost examples
USD fee estimates from published headline pricing, rounded to cents. Excludes bank fees, FX, dispute/return fees, taxes, reserves, discounts, custom pricing and other add-ons. A provider may change pricing or require account approval.

| Method | Published pricing | $10 | $50 | $250 | $1,000 | $5,000 |
|---|---:|---:|---:|---:|---:|---:|
| Stripe domestic card | 2.9% + $0.30 | $0.59 | $1.75 | $7.55 | $29.30 | $145.30 |
| Stripe ACH Direct Debit | 0.8%, $5 cap | $0.08 | $0.40 | $2.00 | $5.00 | $5.00 |
| Stripe Instant Bank Payments | 2.6% + $0.30 | $0.56 | $1.60 | $6.80 | $26.30 | $130.30 |
| PayPal Expanded Checkout card | 2.89% + $0.29 | $0.58 | $1.74 | $7.52 | $29.19 | $144.79 |
| PayPal/Venmo wallet checkout | 3.49% + $0.49 | $0.84 | $2.24 | $9.22 | $35.39 | $174.99 |
| PayPal online ACH service | 0.8%, $5 cap | $0.08 | $0.40 | $2.00 | $5.00 | $5.00 |
| PayPal invoice Pay by Bank | 1%, $10 cap | $0.10 | $0.50 | $2.50 | $10.00 | $10.00 |
| PayPal Pay with Crypto | 1.5% | $0.15 | $0.75 | $3.75 | $15.00 | $75.00 |
| Stripe stablecoin (public promo) | 0.8% through 2027-01-01; +0.2 percentage points thereafter | $0.08 | $0.40 | $2.00 | $8.00 | $40.00 |
| Stripe stablecoin after promo (if stated rate applies) | 1.0% | $0.10 | $0.50 | $2.50 | $10.00 | $50.00 |

**Wallet note:** Apple Pay/Google Pay/Link presented as card-backed wallets generally use the underlying card pricing, not a separate wallet percentage. Eligibility and the exact wallet funding source can change the applicable fee. PayPal's expanded checkout pricing differs from PayPal/Venmo wallet pricing. PayPal's invoice ACH pricing is distinct from its general online ACH service schedule; choose the product contract before relying on either rate.

**Crypto pricing conflict:** Stripe's public pricing currently shows stablecoin 0.8% promotional pricing through January 1, 2027 with +0.2 percentage points thereafter. PayPal publishes Pay with Crypto at 1.5% on/after August 1, 2026. These are not all-in costs: blockchain/network fees, conversion/spread, refund conversion, custody, tax/accounting and operational costs may apply. Do not route until Stripe confirms which stablecoin product and rate apply to GreenCo's actual account.

## Rail comparison and use-case routing
| Rail / purpose | U.S. availability and timing | Reversibility / risk | Reconciliation and eligibility |
|---|---|---|---|
| Stripe ACH debit — GreenCo service invoices | U.S. bank accounts; Stripe lists 4 business days default confirmation/settlement, faster 2-day settlement for eligible businesses | ACH returns and unauthorized-debit claims remain possible; don't treat initiation as settled cash | Moderate: mandate, bank verification, payment/return status, invoice matching; Stripe underwriting/account approval required |
| Stripe cards and Apple/Google Pay/Link — service payments | U.S. eligible merchants; card authorization generally rapid, payout schedule account-dependent | Chargebacks, stolen-card fraud, refunds and disputes | Moderate; card/wallet tokens and provider event reconciliation; merchant approval required |
| Stripe Instant Bank Payments — service payments | Instant customer confirmation; Stripe says 2 business days settlement | Bank-payment authorization/fraud risk; distinct from a settled RTP credit | Moderate; Financial Connections/product eligibility and account terms |
| PayPal/Venmo — optional service alternative | U.S. merchant eligibility/application; buyer wallet or expanded checkout | Disputes, chargebacks, account holds and reversals under provider terms | Moderate to high if multi-provider; separate payout and fee reconciliation |
| ACH credit push — company treasury or direct customer-to-vendor payment | Typically same or next banking day; Nacha says 80% of ACH payments settle in one banking day or less | Credit push avoids merchant debit return model but mistaken/fraudulent beneficiary transfers can be hard to recover | Low to moderate with unique invoice/reference and bank statement feed; bank-specific fee/limits |
| RTP — urgent treasury/vendor transfer | 24/7/365, funds available in seconds at participating institutions | Credit-push; sender cannot revoke after submission; request for return is not guaranteed recovery | Low to moderate with ISO 20022 remittance data; bank participation and business product access required |
| FedNow — urgent treasury/vendor transfer | 24/7/365 real-time gross settlement; bank participation required | Final settlement; recovery generally requires cooperation, not a simple reversal | Low to moderate; bank product/limits/controls and bank-specific tariff |
| Fedwire — high-value urgent treasury | Bank cutoff and bank processing dependent; typically same-day when submitted within cutoff | Final bank transfer; recall/recovery difficult | Moderate; wire templates, dual authorization, beneficiary verification; bank fees vary |
| Customer project funds | Prefer customer pays GreenCo under a defined service invoice or pays contracted supplier directly | Avoid GreenCo holding/transmitting funds for unrelated parties | Keep customer/project ledger separate; no pooled wallet, escrow or stored-value balance without legal/provider approval |
| Brokerage funding | Customer initiates transfer from their own same-name U.S. bank account to their own eligible brokerage | Bank/broker holds, return and withdrawal restrictions; not GreenCo cash | Customer reconciles directly with broker; GreenCo must not collect credentials or direct investment decisions |
| Crypto investment transfer | Customer's own wallet/exchange/broker only | Blockchain transfers generally irreversible; wrong network/address can permanently lose assets | High operational burden; customer handles network, wallet and tax records; never commingle with merchant receipts |

## Treasury and brokerage cost details
- FedNow 2027 network participant pricing effective January 1, 2027: $0.045 per customer credit transfer and $0.01 per request for payment; general $25/month participant fee is discounted to $0 in 2027. These are charges to participating institutions, not a guaranteed GreenCo business-bank tariff.
- RTP network pricing is institution-facing and The Clearing House describes equal participant pricing; GreenCo's bank or service provider determines what it charges business customers. No defensible all-in GreenCo amount can be quoted without its bank tariff.
- Fedwire bank fees are institution-specific. Obtain GreenCo's schedule before comparing wire with instant payments.
- Fidelity publishes no Fidelity fee for EFT, generally 1–3 business days; same-day bank wire timing if before its cutoff, with possible receiving/sending bank charges.
- Interactive Brokers publishes no deposit fee for ACH/RFP/Direct ACH; initial linked ACH can take 4 business days to trade, subsequent deposits may be faster subject to eligibility/history; direct ACH can arrive in 1 business day or less after setup. Bank wire averages 1–4 business days and sender-bank fees vary. Withdrawal holds and limits apply.
- IBKR stablecoin deposits: current detailed FAQ lists USDC, PYUSD and RLUSD on supported networks, zerohash tiered conversion pricing: first $5,000 at 0.35% with $1 minimum, next $15,000 at 0.20%, above $20,000 at 0.10%, plus network gas. Examples: $10 = $1 minimum; $50 = $1 minimum; $250 = $1 minimum; $1,000 = $3.50; $5,000 = $17.50, plus gas. Availability is account/entity/region specific. Funds can be immediately tradable after arrival but IBKR states a 30-business-day withdrawal hold for stablecoin deposits. This is a customer brokerage-funding rail, not GreenCo crypto acceptance.
- IBKR ACH withdrawal pricing: two free withdrawals per calendar month, then published U.S. USD ACH/EFT $1 per subsequent withdrawal; bank charges may apply. The customer must check current account-specific terms.

## Lowest-cost suitable method by use case
1. GreenCo service invoice: Stripe ACH Direct Debit at 0.8%, capped $5, if customer authorizes it and GreenCo's approved Stripe account supports it. Offer card/wallet as a convenience alternative, not the lowest-cost default. Consider ACH credit push for larger invoices only if bank tariffs and invoice matching make it cheaper and payment can be confirmed.
2. Company treasury: bank-originated ACH credit for planned routine movements; RTP/FedNow for time-critical movement if bank fee/limits justify; Fedwire for high-value urgency. No generic total-cost example possible without GreenCo's bank contract.
3. Customer project budget: direct customer payment to the contracted recipient; do not use GreenCo as a pass-through balance. If customer pays GreenCo for a contracted GreenCo service, use the service-payment rules and a separate project ledger.
4. Wallets: card-backed Apple Pay/Google Pay/Link under Stripe card pricing if supported; PayPal/Venmo only when buyer preference/conversion benefit justifies higher wallet fee.
5. Crypto merchant acceptance: defer. If later approved, compare Stripe stablecoin and PayPal Pay with Crypto on exact contract rate, supported assets, conversion, refund route, settlement currency, network fee, tax/accounting and custody. Do not assume on-chain settlement equals bank cash.
6. Brokerage funding: customer direct ACH/RFP or direct ACH push to their own brokerage. Fidelity EFT and IBKR ACH/RFP are published no-fee deposit options, but provider holds and bank costs still matter. Customer selects their own regulated broker; GreenCo makes no investment recommendation and does not touch funds.

## Material changes and regulatory flags
- Federal Reserve's 2027 FedNow fee schedule is published and effective January 1, 2027. It includes conditional discounts for financial institutions; not a GreenCo rebate entitlement.
- Federal Register final rule published December 4, 2026 amends Regulation J to permit FedNow participants to use intermediary banks; effective January 4, 2027. This affects participating banks' network architecture, not a new direct GreenCo account entitlement.
- PayPal Pay with Crypto rate changed to 1.5% on August 1, 2026.
- Stripe stablecoin public pricing shows a promotional 0.8% rate through January 1, 2027 and +0.2 percentage points thereafter; confirm product-specific applicability with Stripe.
- FinCEN's payment-processor exemption is fact-specific and requires qualifying goods/services payment processing through appropriate regulated clearance/settlement systems and formal agreements. Holding/transmitting customer balances, escrow, marketplace splits or crypto may change analysis; federal and state money-transmission review is required.
- Brokerage integrations, personalized securities recommendations, automated trading, custody or transaction-based compensation require separate securities/commodities and state-law analysis. Keep brokerage assets in customer-owned accounts and use authorized broker APIs only after legal and compliance approval.

## Proposed dated AI-agent routing policy change — 2026-12-05
**Status: proposed; not approved or activated.** Agents must classify each payment by legal owner and purpose before routing: SERVICE_PAYMENT, COMPANY_TREASURY, CUSTOMER_PROJECT_BUDGET, CUSTOMER_BROKERAGE_FUNDING, CRYPTO_MERCHANT_PAYMENT, CRYPTO_INVESTMENT_TRANSFER. For each proposed rail, compare total provider fee, bank/network fee, FX, settlement delay, return/chargeback exposure, refund capability, provider eligibility, reconciliation burden and jurisdiction. Use Stripe ACH as lowest-cost service-payment default only after merchant approval; preserve card/wallet options. Treasury uses bank-originated ACH for routine payments and RTP/FedNow for urgent payments only when bank tariffs and verified beneficiary controls support them. Customer brokerage and crypto investment flows remain entirely outside GreenCo custody. No agent may open accounts, accept terms, collect credentials, initiate transfers, split/route payouts, hold funds, change beneficiaries, approve refunds or trade. Unknown purpose/owner, unmatched beneficiary, unverified settlement, dispute, suspicious signal or unsupported eligibility must fail closed and escalate to a human. 5% GreenCo participation remains limited to eligible completed product sales facilitated through GreenCo under signed terms; it never applies to deposits, brokerage funding, trading gains, grants, loans or unrelated service payments.

## Explicit human approvals
- Complete existing Stripe merchant review; request written reason for unresolved verification, exact enabled products, fees, payout schedule, reserves, dispute/ACH return pricing and stablecoin applicability. Stripe remains intended primary but is not active.
- Obtain GreenCo bank's actual ACH origination/receipt, RTP, FedNow, Fedwire, wire, limits, cutoff, return and fraud-control tariff.
- Decide whether PayPal is worth a second processor and extra reconciliation.
- Decide whether to research crypto merchant acceptance further after legal/tax/provider review.
- Obtain legal/accounting review before customer money movement, marketplace split settlement, escrow, custody, stored balances or crypto handling.
- Approve or reject this policy before implementation.

## Official source register (accessed 2026-12-05)
- Stripe U.S. pricing: https://stripe.com/pricing
- Stripe U.S. bank payments: https://stripe.com/payments/us-bank-payments
- Stripe ACH details: https://stripe.com/payments/us-bank-debits
- PayPal U.S. business pricing: https://www.paypal.com/us/business/fees
- PayPal business fee schedule: https://www.paypal.com/us/business/paypal-business-fees
- PayPal crypto merchant fee schedule: https://www.paypal.com/business/paypal-business-fees
- Federal Reserve FedNow 2027 fee schedule: https://www.frbservices.org/resources/service-fees/fednow-2027/
- Federal Reserve 2027 fees announcement: https://www.frbservices.org/news/communications/111226-general-announcing-2027-fees/
- Federal Register FedNow intermediary final rule: https://www.govinfo.gov/content/pkg/FR-2026-12-04/xhtml/FR-2026-12-04.html
- The Clearing House RTP overview: https://www.theclearinghouse.org/payment-systems/rtp
- RTP participant information and finality: https://www.theclearinghouse.org/payment-systems/rtp/institution
- RTP participant directory: https://www.theclearinghouse.org/payment-systems/rtp/rtp-participating-financial-institutions
- Nacha ACH settlement: https://www.nacha.org/content/how-ach-payments-work
- Nacha unauthorized debit returns: https://www.nacha.org/rules/limitation-warranty-claims
- FinCEN payment processor ruling: https://www.fincen.gov/resources/statutes-regulations/administrative-rulings/application-money-services-business
- FinCEN virtual currency payment processor ruling: https://www.fincen.gov/resources/statutes-regulations/administrative-rulings/request-administrative-ruling-application
- Fidelity EFT/wire comparison: https://www.fidelity.com/customer-service/choose-eft-or-bank-wire
- Fidelity processing and hold times: https://www.fidelity.com/customer-service/processing-and-hold-times
- IBKR USD deposit/withdrawal methods: https://www.interactivebrokers.com/support/faq/content/usd-deposits-withdrawals-1315480207
- IBKR stablecoin deposit details: https://www.interactivebrokers.com/support/faq/content/1331500535
- IBKR other fees: https://portal.interactivebrokers.com/en/pricing/other-fees.php
- Investor.gov brokerage accounts: https://www.investor.gov/introduction-investing/investing-basics/investment-accounts/brokerage-accounts
- Investor.gov brokers: https://www.investor.gov/introduction-investing/getting-started/working-investment-professional/brokers

**Method note:** Network prices are not merchant-bank tariffs. Where providers do not publish a GreenCo-specific price (ACH credit, RTP, FedNow, Fedwire), no invented fee is supplied. Published processing fees are not a complete economic cost; include expected fraud, returns, holds, manual reconciliation and support workload when selecting a rail.
