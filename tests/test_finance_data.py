import unittest
from unittest.mock import patch
import finance_data

class FinanceDataTests(unittest.TestCase):
    def setUp(self):
        finance_data._FX_CACHE.clear()

    def test_identity_conversion_does_not_call_provider(self):
        with patch.object(finance_data, "urlopen") as opener:
            result = finance_data.convert_currency("12.50", "usd", "USD")
        opener.assert_not_called()
        self.assertEqual(result["converted_amount"], "12.50")
        self.assertFalse(result["is_executable_quote"])

    def test_decimal_conversion_and_rate_date(self):
        payload = b'{"date":"2026-12-02","base":"USD","quote":"EUR","rate":0.9}'
        class Response:
            def __enter__(self): return self
            def __exit__(self, *args): return False
            def read(self, limit): return payload
        with patch.object(finance_data, "urlopen", return_value=Response()):
            result = finance_data.convert_currency("100.00", "USD", "EUR")
        self.assertEqual(result["converted_amount"], "90.00")
        self.assertEqual(result["rate_date"], "2026-12-02")
        self.assertEqual(result["rate"], "0.9")

    def test_rejects_bad_currency(self):
        with self.assertRaises(finance_data.FinanceDataError):
            finance_data.convert_currency("1", "US", "EUR")

    def test_rejects_nan_amount(self):
        with self.assertRaises(finance_data.FinanceDataError):
            finance_data.convert_currency("NaN", "USD", "EUR")

    def test_market_feed_fails_closed(self):
        with patch.dict("os.environ", {}, clear=True):
            status = finance_data.market_data_status()
        self.assertEqual(status["status"], "not_configured")
        self.assertFalse(status["streaming"])
        self.assertFalse(status["live_quotes"])

if __name__ == "__main__":
    unittest.main()
