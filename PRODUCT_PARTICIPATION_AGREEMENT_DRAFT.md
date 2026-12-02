# GreenCo Product-Specific Revenue Participation Agreement

**Status: DRAFT TEMPLATE — NOT A LIVE OFFER OR SIGNABLE CONTRACT**

> **Scope warning (2026-12-02):** This legacy template covers only a single GreenCo-created product. It is not a vendor marketplace agreement and does not implement the current platform-wide 5% commission for approved outside-vendor listings. Do not use it to enroll third-party vendors. A separate vendor/platform agreement must be prepared, legally reviewed and accepted before any covered vendor listing is activated. The current commercial design is in [PLATFORM_COMMISSION_AND_IP_RELEASE_POLICY.md](PLATFORM_COMMISSION_AND_IP_RELEASE_POLICY.md).


This template is for review and completion by GreenCo and the customer. Do not enable billing or ask a customer to accept it until all bracketed fields are completed, the final wording has been reviewed for the relevant jurisdictions, and the provider payment flow has been approved.

## 1. Parties and covered product

- GreenCo legal entity: [LEGAL ENTITY NAME AND ADDRESS]
- Customer / rights holder legal name: [LEGAL NAME]
- Customer country / territory: [COUNTRY OR TERRITORY]
- Customer contact: [EMAIL]
- GreenCo product ID: [UNIQUE PRODUCT ID]
- Product name and version: [NAME / VERSION]
- Delivery record and date: [DELIVERY REFERENCE / DATE]
- Sales marketplace / storefront: [PLATFORM]
- Payment processor / provider: [PROVIDER]
- Provider merchant account reference: [ACCOUNT]
- Provider product/catalog ID and price/plan ID: [PROVIDER IDS]
- Transaction / sales currency or asset: [CURRENCY / ASSET CODE]
- Preferred settlement / payout currency (if different): [CURRENCY / ASSET CODE OR SAME AS TRANSACTION CURRENCY]

Only the exact product identified above is covered. A separate product requires its own product ID and separately accepted agreement.

## 2. Consideration and participation rate

GreenCo charges no upfront creation or program-use fee under this arrangement. In exchange, the customer agrees to pay GreenCo a participation amount equal to **5% (500 basis points) of qualifying receipts attributable solely to the covered GreenCo-created product**.

This is not a share of the customer's general income, business revenue, unrelated products, employment, consulting, investments, trading, gifts, loans, transfers, or other excluded income.

## 3. Calculation for each transaction

For each provider-confirmed successful payment for the covered product:

1. Start with the gross amount attributable to the covered product.
2. Exclude separately stated sales taxes and similar government-collected transaction taxes.
3. Subtract ex-tax refunds attributable to that product.
4. Do not deduct payment-processing fees before calculating GreenCo's 5%.
5. Apply 5% to the remaining non-negative qualifying amount.

The customer retains the remaining 95% before payment-processing fees and other separately disclosed charges. Calculations use integer minor units appropriate to the transaction currency or asset. Currency precision must be confirmed for the selected provider and asset. Any different payout/settlement currency is provider-reported separately; no exchange rate or conversion is assumed in the 5% calculation.

Example: a 100.00-unit qualifying sale with no tax or refund produces a 5.00-unit GreenCo participation amount and a 95.00-unit customer remainder, before processing fees.

## 4. Transaction confirmation, reporting and adjustments

Only payment events confirmed by the selected provider and verified through that provider's authenticated server integration count. An authorization, pending payment, customer-supplied spreadsheet, screenshot or unverified notification is not proof of a successful transaction.

GreenCo will maintain a transaction-level record identifying the covered product, provider, provider transaction/event references, currency, gross amount, excluded tax, refunds, qualifying base, GreenCo share, customer remainder and settlement status. The customer will be provided access to statements and a process to raise discrepancies once the customer reporting interface is available.

Refunds, chargebacks, reversals and resolved disputes will be recorded as separate, auditable adjustments. The original transaction record will not be silently overwritten. An open dispute is not treated as a final chargeback until the provider reports its disposition.

## 5. Payment method and provider availability

The parties will use a lawful provider-supported marketplace split, connected-account or other expressly approved payment flow. GreenCo will not collect or hold customer funds through an improvised custody arrangement.

The parties acknowledge that registration can be submitted for any country or territory, platform/provider, and currency/asset code, but this does not guarantee that the provider supports merchant onboarding, the relevant currency, automatic split settlement or payouts in that jurisdiction.

If the selected provider combination cannot lawfully and technically support the agreed per-transaction flow, automated billing remains disabled. Any alternative collection method requires a separate written agreement and provider-hosted authorization. No bank credentials, card details, passwords, API keys or secret tokens are to be submitted through the GreenCo registration form.

## 6. Product scope, modifications and third-party rights

The participation applies only to the exact covered product and versions expressly listed in this agreement. New products, unrelated products, independently created products and derivative products are excluded unless the parties identify them by separate product ID and accept a separate written agreement.

The customer represents that they have authority to commercialize the covered product and will disclose material third-party components, licenses and restrictions. This agreement does not transfer ownership of intellectual property or grant rights beyond those separately documented in the product delivery and license terms.

## 7. Term, termination and transfers — MUST BE COMPLETED

- Effective date: [DATE]
- Initial term: [FIXED TERM OR OTHER AGREED TERM]
- Renewal: [NONE / DETAILS]
- Termination notice: [NOTICE PERIOD AND METHOD]
- Effect of termination on new sales: [DETAILS]
- Treatment of refunds/chargebacks relating to pre-termination sales: [DETAILS]
- Sale or transfer of the covered product/business: [DETAILS]
- Assignment or successor obligations: [DETAILS]

No perpetual participation, automatic renewal, assignment to a purchaser, or post-termination participation is implied by this template. These matters must be expressly completed and accepted.

## 8. Records, privacy and tax responsibilities

Each party will keep records reasonably necessary to reconcile covered-product transactions and adjustments. Personal information will be handled under the published GreenCo privacy notice and applicable law. The parties will separately determine their tax reporting and invoicing responsibilities with qualified advisers; this agreement does not determine tax treatment in every jurisdiction.

## 9. Disputes and governing law — MUST BE COMPLETED

- Governing law: [JURISDICTION]
- Dispute notice and response process: [DETAILS]
- Court / arbitration / other forum: [DETAILS]
- Mandatory consumer or local-law rights: [PRESERVE AS REQUIRED]

## 10. Separate acceptance

The customer must be shown the completed agreement, product ID, rate, calculation example, exclusions, term, termination provisions, transfer treatment, payment method and privacy information before acceptance.

- Customer legal name: [NAME]
- Customer acceptance method and evidence: [PROVIDER-HOSTED E-SIGN / APPROVED ACCEPTANCE FLOW]
- Agreement version and terms SHA-256: [VERSION / HASH]
- Accepted timestamp: [UTC TIMESTAMP]
- GreenCo authorized representative: [NAME / ROLE]
- GreenCo acceptance timestamp: [UTC TIMESTAMP]

**No transaction may be enrolled for live billing unless the product is verified, provider/country/currency coverage is marked supported, and this completed agreement is separately accepted and effective.**


## Implementation note

GreenCo's administrator workspace can record an externally executed agreement only after the final, jurisdiction-reviewed agreement has been signed outside this setup form. The administrator must provide the final terms SHA-256, customer email matching the registration, signature method, external document reference, acceptance time and effective time. This administrative record is evidence tracking only; it does not execute or replace the agreement, and the current bracketed draft must not be recorded as an accepted agreement.
