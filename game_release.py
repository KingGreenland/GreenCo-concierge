"""Release readiness gates and GreenCo game-sale commission preview.

This module evaluates submitted evidence flags; it does not certify a title,
grant platform access, publish a game, collect money, or issue payouts.
"""
from decimal import Decimal, InvalidOperation, ROUND_HALF_UP
import re
from game_platforms import PLATFORM_CATALOG

KNOWN_PLATFORMS = {item["id"]: item for item in PLATFORM_CATALOG}

GREENCO_COMMISSION_RATE = Decimal("0.05")
COMMON_RELEASE_GATES = (
    "source_project_archived",
    "build_artifact_verified",
    "automated_qa_passed",
    "security_privacy_review_passed",
    "ip_and_asset_rights_cleared",
    "age_rating_and_store_metadata_complete",
    "creator_publishing_agreement_signed",
    "human_release_approval",
)
PLATFORM_GATES = {
    "playstation5": (
        "platform_partner_approved",
        "platform_agreement_executed",
        "authorized_ps5_sdk_and_hardware",
        "native_ps5_build_verified",
        "sony_platform_certification_passed",
    ),
    "xbox_series": (
        "platform_partner_approved",
        "platform_agreement_executed",
        "authorized_xbox_gdk_and_hardware",
        "native_xbox_build_verified",
        "xbox_platform_certification_passed",
    ),
    "nintendo_switch2": (
        "platform_partner_approved",
        "platform_agreement_executed",
        "authorized_nintendo_sdk_and_hardware",
        "native_nintendo_build_verified",
        "nintendo_platform_certification_passed",
    ),
    "nintendo_switch": (
        "platform_partner_approved",
        "platform_agreement_executed",
        "authorized_nintendo_sdk_and_hardware",
        "native_nintendo_build_verified",
        "nintendo_platform_certification_passed",
    ),
}


class GameReleaseError(ValueError):
    pass


def evaluate_release_readiness(payload):
    """Return blockers for a proposed release; evidence flags are not verified here."""
    if not isinstance(payload, dict):
        raise GameReleaseError("Provide a release checklist.")
    platforms = payload.get("platforms")
    if not isinstance(platforms, list) or not platforms or len(platforms) > 20:
        raise GameReleaseError("Select at least one supported target platform.")
    if any(not isinstance(item, str) or not item.strip() for item in platforms):
        raise GameReleaseError("Platform identifiers must be non-empty strings.")
    if len(set(platforms)) != len(platforms):
        raise GameReleaseError("Duplicate target platforms are not allowed.")

    evidence = payload.get("evidence")
    if not isinstance(evidence, dict):
        raise GameReleaseError("Provide release evidence status flags.")
    required = list(COMMON_RELEASE_GATES)
    for platform in platforms:
        if platform not in KNOWN_PLATFORMS:
            raise GameReleaseError(f"Unknown game platform: {platform}")
        target = KNOWN_PLATFORMS[platform]
        required.extend(PLATFORM_GATES.get(platform, ()))
        if platform == "web_html5":
            required.append("web_build_verified")
        else:
            required.append("platform_build_verified")
        if target.get("approval_required"):
            required.append("platform_publishing_approval")
        if target.get("generation") == "legacy":
            required.append("legacy_release_path_verified")
    blockers = [gate for gate in required if evidence.get(gate) is not True]
    return {
        "kind": "game_release_readiness",
        "status": "blocked" if blockers else "evidence_complete_pending_independent_verification",
        "selected_platforms": platforms,
        "missing_gates": blockers,
        "evidence_flags_are_self_reported": True,
        "independent_verification_required": True,
        "publishing_authorized": False,
        "payment_collection_authorized": False,
        "note": (
            "A completed checklist is not platform certification or legal clearance. "
            "GreenCo must independently verify the evidence and a human must approve release."
        ),
    }


def calculate_greenmail_commission(payload):
    """Preview the 5% transaction share; never collects or transfers money."""
    if not isinstance(payload, dict):
        raise GameReleaseError("Provide a settled sale breakdown.")
    if payload.get("settlement_confirmed") is not True:
        raise GameReleaseError("Commission can only be calculated after settlement is confirmed.")

    exponent = payload.get("currency_exponent", 2)
    if type(exponent) is not int or not 0 <= exponent <= 18:
        raise GameReleaseError("currency_exponent must be an integer from 0 to 18.")
    quantum = Decimal(1).scaleb(-exponent)

    def amount(key):
        value = payload.get(key, "0")
        value_text = str(value)
        if len(value_text) > 64:
            raise GameReleaseError(f"{key} exceeds the supported amount length.")
        try:
            result = Decimal(value_text)
            if not result.is_finite() or result < 0:
                raise GameReleaseError(f"{key} must be a valid non-negative amount.")
            return result.quantize(quantum, rounding=ROUND_HALF_UP)
        except InvalidOperation:
            raise GameReleaseError(f"{key} is outside the supported currency precision.") from None

    def display(value):
        return f"{value:.{exponent}f}"

    gross = amount("gross_sales")
    tax = amount("sales_tax")
    refunds = amount("refunds")
    chargebacks = amount("final_chargebacks")
    store_fees = amount("platform_store_fees")
    payment_fees = amount("payment_processing_fees")

    # The approved calculation excludes sales tax, refunds and final chargebacks.
    # Platform/store and payment-processing fees are disclosed separately and do
    # not reduce GreenCo's 5% transaction base.
    deductions = tax + refunds + chargebacks
    if deductions > gross:
        raise GameReleaseError("Taxes, refunds and final chargebacks cannot exceed gross sales.")
    commission_base = (gross - deductions).quantize(quantum, rounding=ROUND_HALF_UP)
    commission = (commission_base * GREENCO_COMMISSION_RATE).quantize(quantum, rounding=ROUND_HALF_UP)
    creator = (commission_base - commission).quantize(quantum, rounding=ROUND_HALF_UP)
    currency = payload.get("currency") or "USD"
    if not isinstance(currency, str) or not re.fullmatch(r"[A-Za-z]{3}", currency):
        raise GameReleaseError("currency must be a three-letter currency code.")
    currency = currency.upper()
    return {
        "kind": "game_sale_commission_preview",
        "currency": currency,
        "currency_exponent": exponent,
        "gross_sales": display(gross),
        "deductions": {
            "sales_tax": display(tax),
            "refunds": display(refunds),
            "final_chargebacks": display(chargebacks),
        },
        "fees_disclosed_separately": {
            "platform_store_fees": display(store_fees),
            "payment_processing_fees": display(payment_fees),
        },
        "commissionable_settled_receipts": display(commission_base),
        "settled_net_receipts": display(commission_base),
        "greenco_commission_rate": "5.00%",
        "greenco_commission": display(commission),
        "creator_net_before_other_contractual_adjustments": display(creator),
        "calculation_basis": "5% of confirmed settled receipts after sales tax, refunds and final chargebacks; platform/store and payment-processing fees are disclosed separately and are not deducted from the commission base.",
        "automatic_collection": False,
        "automatic_payout": False,
        "payment_provider_connected": False,
    }
