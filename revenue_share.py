"""Pure calculation rules for GreenCo product-specific revenue participation.

This module does not initiate payments or move funds. It calculates the
participation amount for a verified, paid transaction after the caller has
validated product eligibility and provider event authenticity.
"""

RATE_BASIS_POINTS = 500  # 5.00%
BASIS_POINT_DENOMINATOR = 10_000


def calculate_product_participation(
    gross_amount_minor: int,
    sales_tax_minor: int = 0,
    refunded_ex_tax_minor: int = 0,
    rate_basis_points: int = RATE_BASIS_POINTS,
) -> dict:
    """Return the auditable 5% split in integer minor units for the selected currency or asset.

    Payment-processing fees are intentionally not deducted from the
    qualifying base. Refunds are supplied excluding any tax already excluded.
    Call only for a provider-confirmed successful payment linked to an
    eligible GreenCo-created product and an accepted product agreement.
    """
    values = (gross_amount_minor, sales_tax_minor, refunded_ex_tax_minor, rate_basis_points)
    if any(not isinstance(value, int) or isinstance(value, bool) for value in values):
        raise TypeError("All amounts and the rate must be integer values")
    if gross_amount_minor < 0 or sales_tax_minor < 0 or refunded_ex_tax_minor < 0:
        raise ValueError("Amounts cannot be negative")
    if sales_tax_minor > gross_amount_minor:
        raise ValueError("Sales tax cannot exceed the gross amount")
    if refunded_ex_tax_minor > gross_amount_minor - sales_tax_minor:
        raise ValueError("Ex-tax refunds cannot exceed the ex-tax transaction amount")
    if not 0 <= rate_basis_points <= BASIS_POINT_DENOMINATOR:
        raise ValueError("Rate must be between 0% and 100%")

    qualifying_base_minor = gross_amount_minor - sales_tax_minor - refunded_ex_tax_minor
    # Integer half-up rounding to the nearest minor unit.
    greenco_share_minor = (
        qualifying_base_minor * rate_basis_points + BASIS_POINT_DENOMINATOR // 2
    ) // BASIS_POINT_DENOMINATOR
    return {
        "currency_unit": "minor",
        "gross_amount_minor": gross_amount_minor,
        "sales_tax_minor": sales_tax_minor,
        "refunded_ex_tax_minor": refunded_ex_tax_minor,
        "qualifying_base_minor": qualifying_base_minor,
        "rate_basis_points": rate_basis_points,
        "greenco_share_minor": greenco_share_minor,
        "customer_share_before_processing_fees_minor": (
            qualifying_base_minor - greenco_share_minor
        ),
        "processing_fees_deducted_before_calculation": False,
    }
