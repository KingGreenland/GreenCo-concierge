import unittest

import market_intelligence_store as store


class MarketIntelligenceStoreValidationTests(unittest.TestCase):
    def test_global_scope_accepts_valid_identifiers(self):
        scope = store._scope("NYSE:ABC", "equities", "USD", "USD", "US")
        self.assertEqual(scope["market_id"], "NYSE:ABC")
        self.assertFalse(scope["market_access_verified"])

    def test_global_scope_rejects_bad_currency(self):
        with self.assertRaises(store.MarketIntelligenceStoreError):
            store._scope("NYSE:ABC", "equities", "US", "USD", "US")

    def test_global_scope_rejects_unknown_asset_class(self):
        with self.assertRaises(store.MarketIntelligenceStoreError):
            store._scope("NYSE:ABC", "unlisted", "USD", "USD", "US")

    def test_forecast_rejects_missing_evidence_hash(self):
        with self.assertRaises(store.MarketIntelligenceStoreError):
            store.record_forecast({
                "market_id": "NYSE:ABC", "asset_class": "equities",
                "base_currency": "USD", "quote_currency": "USD", "jurisdiction": "US",
                "direction": "up", "predicted_return": 0.02,
                "horizon_hours": 24, "model_version": "test-v1",
                "evidence_sha256": "not-a-sha",
            })

    def test_forecast_requires_valid_direction_and_horizon(self):
        with self.assertRaises(store.MarketIntelligenceStoreError):
            store.record_forecast({
                "market_id": "NYSE:ABC", "asset_class": "equities",
                "base_currency": "USD", "quote_currency": "USD", "jurisdiction": "US",
                "direction": "maybe", "predicted_return": 0.02,
                "horizon_hours": 24, "model_version": "test-v1",
                "evidence_sha256": "a" * 64,
            })


if __name__ == "__main__":
    unittest.main()
