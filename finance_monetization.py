"""GreenCo conversion fee quotes.
Calculates a disclosed 5% service fee and net fiat conversion estimate.
No cash acceptance, custody, execution, debit or settlement is performed.
"""
from decimal import Decimal, InvalidOperation, ROUND_HALF_UP
import finance_data

GREENCO_FEE_RATE = Decimal("0.05")
_CURRENCY_MINOR_UNITS = {"BHD":3,"IQD":3,"JOD":3,"KWD":3,"LYD":3,"OMR":3,"TND":3,
    "CLP":0,"DJF":0,"GNF":0,"ISK":0,"JPY":0,"KMF":0,"KRW":0,"PYG":0,"RWF":0,
    "UGX":0,"VND":0,"VUV":0,"XAF":0,"XOF":0,"XPF":0}

class ConversionQuoteError(ValueError):
    """Safe conversion quote error."""

def _unit(currency):
    return Decimal("1").scaleb(-_CURRENCY_MINOR_UNITS.get(currency, 2))

def _money(value, currency):
    return value.quantize(_unit(currency), rounding=ROUND_HALF_UP)

def _positive_amount(value):
    try:
        amount = Decimal(str(value))
    except (InvalidOperation, TypeError, ValueError):
        raise ConversionQuoteError("Enter a valid amount.") from None
    if not amount.is_finite() or amount <= 0 or amount > Decimal("1000000000000"):
        raise ConversionQuoteError("Amount must be positive and within the supported limit.")
    return amount

def create_fiat_conversion_quote(amount, source_currency, destination_currency):
    """Calculate fee and indicative net FX quote; no value is moved."""
    source = str(source_currency or "").strip().upper()
    destination = str(destination_currency or "").strip().upper()
    gross = _positive_amount(amount)
    try:
        rate_info = finance_data.get_reference_rate(source, destination)
    except finance_data.FinanceDataError as exc:
        raise ConversionQuoteError(str(exc)) from None
    fee = _money(gross * GREENCO_FEE_RATE, source)
    net_source = _money(gross - fee, source)
    if net_source <= 0:
        raise ConversionQuoteError("Amount is too small after the GreenCo service fee.")
    estimated_destination = _money(net_source * rate_info["rate"], destination)
    gross_destination = _money(gross * rate_info["rate"], destination)
    return {
        "quote_type": "indicative_fiat_conversion",
        "source_currency": source, "destination_currency": destination,
        "gross_source_amount": str(_money(gross, source)),
        "greenco_fee_rate": str(GREENCO_FEE_RATE),
        "greenco_service_fee": str(fee), "greenco_fee_currency": source,
        "net_source_amount_for_conversion": str(net_source),
        "reference_rate": str(rate_info["rate"]), "rate_date": rate_info["date"],
        "rate_source": rate_info["source"],
        "estimated_destination_amount_before_fee": str(gross_destination),
        "estimated_destination_amount_after_fee": str(estimated_destination),
        "fee_recipient_ledger": "GreenCo Global conversion-fee receivable",
        "fee_settlement_status": "not_settled_provider_integration_required",
        "execution_status": "quote_only_no_conversion",
        "cash_acceptance_enabled": False, "digital_asset_conversion_enabled": False,
        "customer_funds_custodied": False,
        "disclosure": "GreenCo service fee: 5% of the source amount, deducted before the indicative currency conversion. This is a GreenCo fee, not a government tax. Provider charges, bank/card fees and exchange spreads may be additional. This quote is not executable and no cash, currency or digital asset is accepted, held, converted or transferred."
    }

def provider_capabilities():
    return {
        "fiat_reference_conversion": "available_as_indicative_quote",
        "digital_account_payment": "design_only_provider_integration_required",
        "provider_settlement_verification": "disabled_signed_webhook_and_reconciliation_required",
        "customer_funds_receipt_account": "disabled_regulated_fbo_or_custodian_required",
        "customer_funds_ledger": "disabled_persistent_safeguarded_ledger_required",
        "investment_funding_allocation": "disabled_broker_custodian_and_legal_approval_required",
        "cash_to_digital": "not_supported_no_physical_cash_acceptance",
        "digital_to_cash": "not_supported_no_physical_cash_acceptance",
        "digital_asset_to_digital_asset": "disabled_provider_and_asset_review_required",
        "cash_acceptance": False, "wallet_custody": False, "bank_transfers": False,
        "provider_checkout": False, "provider_webhooks": False,
        "customer_funds_received": False, "customer_funds_ledger": False,
        "investment_funding": False, "crypto_execution": False,
        "greenco_fee_settlement": False
    }