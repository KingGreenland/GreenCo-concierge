# GreenCo Digital Payment, Currency Conversion and Investment Funding
Updated: 2026-12-03

## Product
Physical cash acceptance, cash deposits and cash pickup are excluded. Customers may authorize digital payments through supported provider accounts (for example PayPal or another approved provider). The intended workflow is provider authorization -> verified settlement to an approved customer-funds destination -> GreenCo transaction/receipt ledger -> customer-authorized currency conversion -> customer-authorized investment allocation through an approved broker/custodian.

GreenCo must not treat a checkout redirect or payment authorization as received funds. Actual receipt requires authenticated provider confirmation and reconciliation against the designated destination account. Customer principal must not be routed into GreenCo's ordinary operating account. The account structure must be approved by the bank/custodian and counsel; an FBO label alone does not create a licensing exemption.

The 5% is a proposed GreenCo service fee, not a tax. Current code calculates it against the gross source amount for an indicative quote only. It does not collect or settle funds.

## Provider research
- PayPal and other digital payment providers are candidates only; no provider is selected or connected. Written approval is required for the exact investment-funding, customer-funds and fee model.
- Coinme was researched for crypto on/off-ramp capabilities, but its cash-oriented widget is not the intended GreenCo payment design. No Coinme account or contract is in place.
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
- Cash-to-digital, crypto execution, custody, transfers and actual fee payout remain disabled.\n\n## Revised owner direction\nSee `DIGITAL_ACCOUNT_PAYMENT_AND_INVESTMENT_FUNDING_PLAN.md` for the full verified-receipt sequence, safeguarded customer-funds account requirements, provider settlement, conversion and investment-allocation gates. See `digital_payment_flow.py` and `GET /api/finance/digital-payment-flow` for the fail-closed readiness status.\n