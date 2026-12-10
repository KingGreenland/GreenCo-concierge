import unittest
from unittest.mock import patch
import finance_data


class FakeResponse:
    def __init__(self, payload): self.payload = payload
    def __enter__(self): return self
    def __exit__(self, *args): return False
    def read(self, limit): return self.payload[:limit]


class FakeOpener:
    def __init__(self, response): self.response = response; self.request = None; self.timeout = None
    def open(self, request, timeout): self.request = request; self.timeout = timeout; return self.response

class FinanceDataTests(unittest.TestCase):
    def setUp(self):
        finance_data._FX_CACHE.clear()

    def test_identity_conversion_does_not_call_provider(self):
        with patch.object(finance_data, "build_opener") as opener:
            result = finance_data.convert_currency("12.50", "usd", "USD")
        opener.assert_not_called()
        self.assertEqual(result["converted_amount"], "12.50")
        self.assertFalse(result["is_executable_quote"])

    def test_decimal_conversion_and_rate_date(self):
        payload = b'{"date":"2026-12-02","base":"USD","quote":"EUR","rate":0.9}'
        opener = FakeOpener(FakeResponse(payload))
        with patch.object(finance_data, "build_opener", return_value=opener):
            result = finance_data.convert_currency("100.00", "USD", "EUR")
        self.assertEqual(opener.request.full_url, "https://api.frankfurter.dev/v2/rate/USD/EUR")
        self.assertEqual(opener.timeout, 8)
        self.assertEqual(result["converted_amount"], "90.00")
        self.assertEqual(result["rate_date"], "2026-12-02")
        self.assertEqual(result["rate"], "0.9")

    def test_fx_opener_disables_proxy_and_redirect_following(self):
        captured = {}
        class FakeOpener:
            def open(self, request, timeout):
                return FakeResponse(b'{"date":"2026-12-02","rate":0.9}')
        def build(*handlers):
            captured["handlers"] = handlers
            return FakeOpener()
        with patch.object(finance_data, "build_opener", side_effect=build):
            finance_data.get_reference_rate("USD", "EUR")
        self.assertTrue(any(isinstance(h, finance_data.ProxyHandler) and h.proxies == {} for h in captured["handlers"]))
        self.assertTrue(any(isinstance(h, finance_data._RejectRedirects) for h in captured["handlers"]))
        self.assertTrue(any(isinstance(h, finance_data.HTTPSHandler) for h in captured["handlers"]))

    def test_fx_redirect_handler_refuses_redirects(self):
        handler = finance_data._RejectRedirects()
        request = finance_data.Request("https://api.frankfurter.dev/v2/rate/USD/EUR")
        self.assertIsNone(handler.redirect_request(
            request, None, 302, "Found", {"Location": "https://evil.example/collect"},
            "https://evil.example/collect"
        ))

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
