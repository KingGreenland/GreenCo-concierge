import unittest

from investment_intelligence_manager import (
    InvestmentManagerInputError,
    PromotionPolicy,
    evaluate_trial,
    manager_status,
    validate_global_scope,
)


def trial(**overrides):
    data = {
        "trial_id": "trial-001",
        "market_id": "NYSE",
        "asset_class": "equities",
        "base_currency": "USD",
        "quote_currency": "USD",
        "jurisdiction": "US",
        "observations": 300,
        "data_license_verified": True,
        "jurisdiction_review_complete": True,
        "out_of_sample_review_complete": True,
        "independent_risk_review_complete": True,
        "current_stage": "sandbox",
        "backtest_report": {
            "mode": "paper_only",
            "total_return_fraction": 0.12,
            "maximum_drawdown_fraction": 0.06,
            "annualized_volatility_estimate": 0.20,
            "trade_count": 40,
            "profit_factor": 1.4,
        },
    }
    data.update(overrides)
    return data


class InvestmentIntelligenceManagerTests(unittest.TestCase):
    def test_manager_status_has_global_scope_but_no_live_authority(self):
        status = manager_status()
        self.assertFalse(status["live_trading_authority"])
        self.assertFalse(status["customer_funds_access"])
        self.assertIn("foreign_exchange", status["global_scope_model"]["asset_classes"])
        self.assertEqual(status["status"], "research_governance_engine_available")

    def test_global_scope_accepts_multiple_currency_and_country_codes(self):
        result = validate_global_scope("LSE", "equities", "GBP", "EUR", "GB")
        self.assertEqual(result["base_currency"], "GBP")
        self.assertEqual(result["quote_currency"], "EUR")
        self.assertFalse(result["market_access_verified"])

    def test_complete_trial_recommends_only_next_research_stage(self):
        result = evaluate_trial(trial())
        self.assertEqual(result["recommended_stage"], "extended_paper")
        self.assertTrue(result["promotion_recommended"])
        self.assertFalse(result["authority"]["can_authorize_live_trading"])

    def test_missing_data_license_holds_trial(self):
        result = evaluate_trial(trial(data_license_verified=False))
        self.assertEqual(result["decision"], "HOLD_AND_REMEDIATE")
        self.assertIn("data_license_verified", result["failed_gates"])
        self.assertTrue(any("data provider" in item for item in result["improvement_recommendations"]))

    def test_country_review_and_out_of_sample_are_mandatory(self):
        result = evaluate_trial(trial(jurisdiction_review_complete=False,
                                      out_of_sample_review_complete=False))
        self.assertIn("jurisdiction_review_complete", result["failed_gates"])
        self.assertIn("out_of_sample_review_complete", result["failed_gates"])

    def test_promotion_is_sequential(self):
        second = evaluate_trial(trial(current_stage="extended_paper"))
        self.assertEqual(second["recommended_stage"], "shadow_review")
        third = evaluate_trial(trial(current_stage="shadow_review"))
        self.assertEqual(third["recommended_stage"], "research_approved")
        final = evaluate_trial(trial(current_stage="research_approved"))
        self.assertFalse(final["promotion_recommended"])

    def test_live_or_unlabelled_report_rejected(self):
        with self.assertRaises(InvestmentManagerInputError):
            evaluate_trial(trial(backtest_report={"mode": "live"}))

    def test_invalid_currency_and_jurisdiction_rejected(self):
        with self.assertRaises(InvestmentManagerInputError):
            validate_global_scope("NYSE", "equities", "USDX", "USD", "US")
        with self.assertRaises(InvestmentManagerInputError):
            validate_global_scope("NYSE", "equities", "USD", "USD", "USA")

    def test_promotion_policy_bounds_are_enforced(self):
        with self.assertRaises(InvestmentManagerInputError):
            evaluate_trial(trial(), PromotionPolicy(max_drawdown_fraction=0.9))


if __name__ == "__main__":
    unittest.main()
