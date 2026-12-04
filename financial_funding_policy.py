"""Fail-closed pre-funded investment account policy.

This module is a policy/readiness gate only. It does not open accounts,
receive funds, store balances, move money, convert currency or place trades.
Sales checkout is a separate product domain and is not controlled here.
"""
from decimal import Decimal, InvalidOperation
from typing import Dict

INVESTMENT_FUNDING_ALLOWED_METHODS = {
    "approved_digital_payment_account",
    "approved_provider_account_transfer",
}

INVESTMENT_FUNDING_PROHIBITED_METHODS = {
    "direct_bank_debit",
    "ach_pull",
    "credit_card",
    "debit_card",
    "credit_line",
    "buy_now_pay_later",
    "physical_cash",
}

def evaluate_funding_eligibility(
    payment_method: str,
    provider_settlement_verified: bool = False,
    approved_customer_funds_destination: bool = False,
    reconciled_customer_ledger: bool = False,
    compliance_clear: bool = False,
) -> Dict[str, object]:
    """Return eligibility only; never initiate or execute a payment."""
    method = str(payment_method or "").strip().lower()
    allowed_method = method in INVESTMENT_FUNDING_ALLOWED_METHODS
    prohibited_method = method in INVESTMENT_FUNDING_PROHIBITED_METHODS
    verified = all((
        allowed_method,
        provider_settlement_verified,
        approved_customer_funds_destination,
        reconciled_customer_ledger,
        compliance_clear,
    ))
    blockers = []
    if not allowed_method:
        blockers.append("payment method is not an approved digital funding-account method")
    if not provider_settlement_verified:
        blockers.append("provider settlement is not verified")
    if not approved_customer_funds_destination:
        blockers.append("approved customer-funds destination is not configured")
    if not reconciled_customer_ledger:
        blockers.append("customer subledger is not reconciled")
    if not compliance_clear:
        blockers.append("compliance review is not clear")
    return {
        "eligible_for_funded_status": verified,
        "account_status": "funded_verified" if verified else "registered_unfunded_or_pending",
        "payment_method_accepted_by_policy": allowed_method,
        "payment_method_prohibited": prohibited_method,
        "funds_available_for_conversion": verified,
        "funds_available_for_investment": False,
        "investment_allocation_requires_separate_customer_authorization": True,
        "customer_principal_may_enter_greenco_operating_account": False,
        "blockers": blockers,
        "execution_enabled": False,
        "note": "This is a policy gate only. It does not verify a real provider event or move funds.",
    }

def sales_checkout_policy() -> Dict[str, object]:
    """Sales checkout is intentionally separate from investment funding."""
    return {
        "domain": "sales_and_marketplace_checkout",
        "may_support_customer_authorized_bank_payment": True,
        "may_support_debit_and_credit_cards": True,
        "may_support_digital_wallets": True,
        "provider_onboarding_required": True,
        "implementation_live_status": "not_asserted_by_this_policy_module",
    }

def investment_funding_policy() -> Dict[str, object]:
    return {
        "domain": "higher_risk_investment_funding",
        "pre_funded_account_required": True,
        "physical_cash_allowed": False,
        "direct_bank_debit_allowed": False,
        "credit_card_allowed": False,
        "debit_card_allowed": False,
        "credit_or_borrowed_funds_allowed": False,
        "approved_digital_account_required": True,
        "verified_settlement_required": True,
        "approved_customer_funds_destination_required": True,
        "reconciled_customer_subledger_required": True,
        "separate_customer_conversion_authorization_required": True,
        "separate_customer_investment_authorization_required": True,
        "greenco_operating_account_may_hold_customer_principal": False,
        "execution_enabled": False,
    }
