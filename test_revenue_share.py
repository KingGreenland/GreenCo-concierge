import unittest

from revenue_share import calculate_product_participation


class ProductRevenueParticipationTests(unittest.TestCase):
    def test_standard_transaction(self):
        result = calculate_product_participation(10_000)
        self.assertEqual(result["qualifying_base_minor"], 10_000)
        self.assertEqual(result["greenco_share_minor"], 500)
        self.assertEqual(result["customer_share_before_processing_fees_minor"], 9_500)

    def test_excludes_sales_tax_and_ex_tax_refunds(self):
        result = calculate_product_participation(
            gross_amount_minor=10_800,
            sales_tax_minor=800,
            refunded_ex_tax_minor=2_000,
        )
        self.assertEqual(result["qualifying_base_minor"], 8_000)
        self.assertEqual(result["greenco_share_minor"], 400)
        self.assertEqual(result["customer_share_before_processing_fees_minor"], 7_600)

    def test_processing_fees_do_not_reduce_base(self):
        result = calculate_product_participation(5_000)
        self.assertFalse(result["processing_fees_deducted_before_calculation"])
        self.assertEqual(result["greenco_share_minor"], 250)

    def test_half_up_rounding(self):
        result = calculate_product_participation(1)
        self.assertEqual(result["greenco_share_minor"], 0)
        result = calculate_product_participation(10)
        self.assertEqual(result["greenco_share_minor"], 1)

    def test_full_refund_creates_zero_share(self):
        result = calculate_product_participation(10_000, refunded_ex_tax_minor=10_000)
        self.assertEqual(result["qualifying_base_minor"], 0)
        self.assertEqual(result["greenco_share_minor"], 0)

    def test_currency_neutral_minor_units(self):
        # The calculation is unit-agnostic; the adapter supplies the right exponent.
        jpy = calculate_product_participation(1_000)
        self.assertEqual(jpy["greenco_share_minor"], 50)
        satoshis = calculate_product_participation(100_000_000)
        self.assertEqual(satoshis["greenco_share_minor"], 5_000_000)

    def test_rejects_invalid_amounts(self):
        with self.assertRaises(ValueError):
            calculate_product_participation(100, sales_tax_minor=101)
        with self.assertRaises(ValueError):
            calculate_product_participation(100, refunded_ex_tax_minor=101)
        with self.assertRaises(ValueError):
            calculate_product_participation(-1)
        with self.assertRaises(TypeError):
            calculate_product_participation(100.0)

    def test_rejects_invalid_rate(self):
        with self.assertRaises(ValueError):
            calculate_product_participation(100, rate_basis_points=10_001)


if __name__ == "__main__":
    unittest.main()
