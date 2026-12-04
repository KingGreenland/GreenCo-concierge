import unittest
from decimal import Decimal
from unittest.mock import patch
import finance_data
import finance_monetization

class ConversionMonetizationTests(unittest.TestCase):
    def test_fee_and_net_conversion_quote(self):
        rate = {"date":"2026-12-02","base":"USD","quote":"EUR","rate":Decimal("0.90"),"source":"test rate"}
        with patch.object(finance_data, "get_reference_rate", return_value=rate):
            quote = finance_monetization.create_fiat_conversion_quote("100.00","USD","EUR")
        self.assertEqual(quote["greenco_service_fee"], "5.00")
        self.assertEqual(quote["net_source_amount_for_conversion"], "95.00")
        self.assertEqual(quote["estimated_destination_amount_after_fee"], "85.50")
        self.assertEqual(quote["fee_settlement_status"], "not_settled_provider_integration_required")
        self.assertFalse(quote["cash_acceptance_enabled"])

    def test_zero_decimal_currency_rounding(self):
        rate = {"date":"2026-12-02","base":"USD","quote":"JPY","rate":Decimal("150"),"source":"test rate"}
        with patch.object(finance_data, "get_reference_rate", return_value=rate):
            quote = finance_monetization.create_fiat_conversion_quote("100","USD","JPY")
        self.assertEqual(quote["estimated_destination_amount_after_fee"], "14250")

    def test_three_decimal_currency_rounding(self):
        rate = {"date":"2026-12-02","base":"USD","quote":"KWD","rate":Decimal("0.30"),"source":"test rate"}
        with patch.object(finance_data, "get_reference_rate", return_value=rate):
            quote = finance_monetization.create_fiat_conversion_quote("10","USD","KWD")
        self.assertEqual(quote["estimated_destination_amount_after_fee"], "2.850")

    def test_invalid_amount_rejected(self):
        for value in ("0","-1","NaN","Infinity","not-money"):
            with self.subTest(value=value), self.assertRaises(finance_monetization.ConversionQuoteError):
                finance_monetization.create_fiat_conversion_quote(value,"USD","EUR")

    def test_provider_routes_fail_closed(self):
        caps = finance_monetization.provider_capabilities()
        self.assertFalse(caps["cash_acceptance"])
        self.assertFalse(caps["wallet_custody"])
        self.assertFalse(caps["greenco_fee_settlement"])

if __name__ == "__main__":
    unittest.main()