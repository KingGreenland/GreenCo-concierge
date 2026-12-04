import json
import unittest
from unittest.mock import patch
from market_data_feed import fetch_quote, MarketDataError

class MarketDataFeedTests(unittest.TestCase):
    @patch("market_data_feed.urllib.request.urlopen")
    def test_fetch_quote_uses_provider_price_and_timestamp(self, mocked):
        payload={"chart":{"result":[{"meta":{"regularMarketPrice":101.5,"regularMarketTime":1700000000,
            "chartPreviousClose":100.0},"timestamp":[1700000000],
            "indicators":{"quote":[{"close":[100.0,101.5]}]}}],"error":None}}
        class Response:
            def __enter__(self): return self
            def __exit__(self,*args): return False
            def read(self): return json.dumps(payload).encode()
        mocked.return_value=Response()
        result=fetch_quote("SPY")
        self.assertEqual(result["price"],101.5)
        self.assertAlmostEqual(result["change_fraction"],0.015)
        self.assertEqual(result["source_type"],"external_market_quote")
        self.assertFalse(result["is_live_order"])

    @patch("market_data_feed.urllib.request.urlopen")
    def test_provider_failure_is_explicit_gap(self, mocked):
        mocked.side_effect=TimeoutError()
        with self.assertRaises(MarketDataError):
            fetch_quote("SPY")

    @patch("market_data_feed.urllib.request.urlopen")
    def test_empty_provider_result_is_rejected(self, mocked):
        payload={"chart":{"result":[],"error":None}}
        class Response:
            def __enter__(self): return self
            def __exit__(self,*args): return False
            def read(self): return json.dumps(payload).encode()
        mocked.return_value=Response()
        with self.assertRaises(MarketDataError):
            fetch_quote("SPY")

if __name__=="__main__": unittest.main()
