# Digital Account Payment, Verified Receipt and Investment Funding
Updated: 2026-12-04

## Owner-approved product direction
Customers may fund a GreenCo investment-funding workflow using an existing digital payment account (for example PayPal or another approved provider). GreenCo does not accept physical cash. Customers initiate and authorize payments through the provider; GreenCo must not collect bank login credentials or initiate an unauthorized bank debit.

Required order:
1. Customer selects a supported digital payment provider and authorizes the payment with that provider.
2. Provider sends a signed, authenticated event and settlement evidence.
3. GreenCo verifies the provider transaction ID, merchant/beneficiary account, amount, currency, status, event authenticity, idempotency and settlement/reconciliation record.
4. Funds are recognized as received only after the provider confirms final settlement to the specifically designated, legally approved GreenCo customer-funds destination. A checkout success page, authorization, pending payment, or unverified webhook is not receipt.
5. The system records a customer-specific liability/available balance in a persistent, reconciled ledger only if the account structure and legal approvals permit GreenCo to recognize customer funds.
6. Customer chooses an eligible destination investment currency/product/account. The quote must disclose FX rate, timestamp, provider spread/fees, GreenCo's proposed 5% service fee, and net amount.
7. Conversion and investment-account allocation are performed by the authorized bank, custodian, broker or regulated provider. No automatic investment purchase or trade occurs without the customer's separate informed authorization and any required suitability/onboarding controls.
8. GreenCo reconciles provider settlement, conversion, destination allocation, fee, refunds, chargebacks and reversals.

## Critical account-structure distinction
Do not route customer investment money into GreenCo's ordinary operating/merchant account and then treat it as GreenCo revenue or freely spendable company cash. The intended receipt destination must be a bank/custodian/provider-approved safeguarded or FBO (for-benefit-of) customer-funds structure, with clear beneficial ownership, segregation, withdrawal/return rules and daily reconciliation. Whether an FBO account is sufficient, and who is legally the custodian/transmitter, must be confirmed in writing by the bank/provider and Pennsylvania financial-regulatory counsel. An FBO label alone does not create a licensing exemption.

If the approved structure instead requires the payment provider or broker/custodian to receive and hold customer funds directly, use that model and let GreenCo receive only its contractually earned fee. The customer still sees a GreenCo-controlled transaction record, but GreenCo does not possess or control the principal.

## Provider integration requirements
- Provider-hosted checkout/authorization; never store customer PayPal/bank passwords.
- Provider account must be approved for the exact marketplace/investment funding business model and jurisdictions.
- Signed webhook verification using raw request bytes, provider signature scheme, timestamp/replay checks and secret rotation.
- Idempotent processing keyed by provider transaction/event ID; duplicate events must never duplicate customer balances or fees.
- Settlement verification against provider reports/account balance or bank reconciliation; do not trust browser redirects.
- Explicit statuses: created, customer_action_required, authorized, pending_settlement, settled_to_approved_customer_funds_account, reversed, refunded, disputed, failed, compliance_hold, conversion_pending, converted, allocation_pending, allocated.
- No conversion/allocation while pending, disputed, reversed, refunded, compliance-held or unreconciled.
- Persistent append-only audit ledger; double-entry accounting; daily reconciliation; immutable links between payment, conversion, investment allocation and fee.
- Refund/chargeback handling must reverse unallocated balances and follow the custodian/broker's rules for allocated funds.
- Customer consent and clear disclosures before payment, conversion and investment allocation.
- No pooled or commingled customer funds; no use of customer principal for GreenCo operating expenses.
- The proposed 5% is a GreenCo service fee, not a tax. Fee base, collection point, refund treatment and whether it is permitted must be approved in signed customer terms and provider agreement. No fee is collected by the current code.

## Legal and provider gate
Pennsylvania's Money Transmission and Virtual Currency Transmission Business Licensing Law requires a license for covered money or virtual-currency transmission for a fee, subject to statutory exemptions. Act 7 of 2025 amended the law; its agent provisions require a written agreement and place significant responsibility on the licensee/exempt person. Do not assume PayPal, a bank, broker or crypto provider's license automatically covers GreenCo. Obtain specialist Pennsylvania and federal counsel's written analysis of the exact funds flow, custody, investment activity, fee and agent structure before receiving or controlling customer funds.

Official sources:
- Pennsylvania Department of Banking and Securities: https://www.pa.gov/content/dam/copapwp-pagov/en/dobs/documents/non-bank-licensees/forms/non-bank%20licensee%20act%207%20letter%20081225.pdf
- Pennsylvania Money Transmission and Virtual Currency Transmission Business Licensing Law: https://www.legis.state.pa.us/WU01/LI/LI/US/HTM/1965/0/0249..HTM
- Pennsylvania Department of Banking and Securities Act 7 announcement: https://www.pa.gov/agencies/dobs/newsroom/dobs-regulating-virtual-currency-transmitters-thanks-to-new-bipa

## Current implementation status
- Existing fiat converter is an indicative reference quote only.
- Provider checkout, PayPal connection, signed webhooks, settlement verification, safeguarded/FBO account, persistent customer-funds ledger, FX execution, brokerage/custody, investment allocation and GreenCo fee settlement are all DISABLED / NOT IMPLEMENTED.
- No customer money has been accepted or moved by this feature.
- No provider account, bank account, wallet, broker, or custodian has been connected.
- No purchase, paid plan, contract, account creation, trade, transfer or payout is authorized by this code change.
- The implementation branch exposes explicit fail-closed capability flags so the UI/backend cannot represent these features as live.
