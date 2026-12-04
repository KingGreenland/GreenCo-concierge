# GreenCo Currency Monetization and Cash-to-Digital Integration
Updated: 2026-12-03

## Product
Build one currency experience for fiat reference conversion, digital-asset conversion through an approved provider, and cash-to-digital on-ramp through an authorized cash network. GreenCo earns a disclosed 5% service fee on eligible completed conversions only if the provider and legal structure permit the platform fee and settlement split.

The 5% is a GreenCo service fee, not a tax. Current code calculates it against the gross source amount, deducts it before the indicative net destination amount, and identifies a notional GreenCo fee receivable. It does not collect or settle funds.

## Provider research
- Coinme Crypto-as-a-Service documents partner APIs for customer onboarding/KYC, informative and transactional quotes, buy/sell transactions, cash locations and cash on/off-ramp order templates. Its documentation describes a US partner platform and licensing footprint. GreenCo must obtain written confirmation of Pennsylvania coverage, partner eligibility, pricing, fee-sharing and the legal agent/partner structure before integration.
- Coinme's widget guide currently describes cash on-ramp as the live payment method; other methods/features may be staged. Do not assume every payment method is available.
- Onramper aggregates multiple on/off-ramp providers. Its published Essentials price is $199/month, a recurring commitment requiring explicit approval and inconsistent with a no-purchase default.
- Stripe Crypto Onramp is documented as public preview and handles KYC/compliance for its crypto-buy flow. It is not a physical cash acceptance network.
- Existing GreenCo Stripe merchant setup does not itself authorize crypto exchange, cash acceptance, custody or money transmission.

## Regulatory gate
Pennsylvania Act 7 of 2025 amended the Money Transmission Business Licensing Law to expressly cover paid virtual-currency transmission. FinCEN guidance says persons exchanging or administering convertible virtual currency may be money transmitters under federal BSA rules. Obtain specialist legal advice and written provider confirmation before handling or directing customer value. Provider-agent arrangements must be documented and meet statutory conditions; do not assume using a vendor automatically exempts GreenCo.

## Architecture
1. GreenCo owns user experience, fee calculation, receipt presentation, attribution and audit metadata.
2. Partner owns regulated onboarding, KYC/AML, sanctions/risk controls, quote/execution, custody and settlement where agreed.
3. A server-side adapter validates jurisdiction, identity/eligibility, quote expiry, amount/asset/network limits, provider fee and final user consent.
4. A signed, idempotent webhook confirms completion before GreenCo records a fee receivable.
5. Provider settlement split or partner invoice remits the fee to GreenCo's verified business account. Never infer a bank account or route funds to an unverified destination.
6. Reconciliation matches partner transaction ID, gross amount, currency, provider charges, GreenCo fee, refunds/chargebacks and net settlement.

## Fee policy
- Proposed rate: 5% of gross source amount for eligible completed conversions.
- The fee is a service fee, not a tax.
- Display gross input, fee amount/currency, provider fees, FX rate/spread, net input and estimated output before consent.
- Refund/reversal treatment and fee base must be explicit in customer terms and partner agreement.
- Do not double-charge where provider pricing already embeds a platform fee.
- Fee is payable only when the partner confirms completion and agreements permit collection.
- GreenCo's internal fee receivable is not customer money or a bank balance.

## Candidate implementation status
- finance_monetization.py: 5% fee quote calculator for fiat reference conversions.
- GET /api/finance/monetized-quote: read-only indicative quote endpoint.
- GET /api/finance/provider-capabilities: fail-closed provider capability status.
- tests/test_finance_monetization.py: unit tests for fee arithmetic and disabled settlement.
- Cash-to-digital, crypto execution, custody, transfers and actual fee payout remain disabled.