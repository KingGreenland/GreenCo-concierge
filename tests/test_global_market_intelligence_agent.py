import unittest

import global_market_intelligence_agent as agent


class GlobalMarketIntelligenceTests(unittest.TestCase):
    def test_source_is_quarantined_without_commercial_rights(self):
        result = agent.register_source({
            "source_id": "source-1", "source_class": "public_web", "access_method": "public",
            "url_or_provider": "https://example.org/research", "jurisdiction": "US",
        })
        self.assertEqual(result["status"], "quarantined_pending_rights_review")
        self.assertFalse(result["automatic_collection_enabled"])

    def test_source_requires_license_and_terms(self):
        result = agent.register_source({
            "source_id": "source-2", "source_class": "licensed_market_data",
            "access_method": "licensed_api", "url_or_provider": "Provider X",
            "jurisdiction": "GB", "license_reference": "contract-123",
            "terms_reviewed": True, "permitted_for_commercial_research": True,
        })
        self.assertEqual(result["status"], "approved_for_research_intake")

    def test_invitation_is_draft_and_requires_opt_in(self):
        result = agent.create_agent_invitation({
            "platform": "Example AI network", "agent_id": "agent-01",
            "public_contact_or_endpoint": "https://example.org/agent",
        })
        self.assertEqual(result["state"], "draft")
        self.assertFalse(result["sent"])
        self.assertTrue(result["requires_recipient_opt_in"])

    def test_strategy_submission_is_quarantined(self):
        result = agent.validate_strategy_submission({
            "strategy_id": "strategy-1", "source_id": "source-1",
            "asset_class": "equities", "methodology": "Moving average crossover",
            "performance_evidence": [{"return": 0.01}],
        })
        self.assertEqual(result["state"], "quarantined")
        self.assertFalse(result["eligible_for_paper_trial"])

    def test_series_analysis_reports_drawdown_and_return(self):
        result = agent.analyze_market_series([100, 110, 105, 120])
        self.assertAlmostEqual(result["cumulative_return"], 0.20)
        self.assertAlmostEqual(result["maximum_drawdown"], 1 - 105 / 110)
        self.assertFalse(result["live_data_connected"])

    def test_benchmark_correlation(self):
        result = agent.analyze_market_series([100, 101, 103, 102], benchmark=[200, 202, 206, 204])
        self.assertAlmostEqual(result["benchmark_correlation"], 1.0)

    def test_rejects_invalid_series(self):
        with self.assertRaises(agent.ReconnaissanceInputError):
            agent.analyze_market_series([100, 0, 101])

    def test_status_does_not_claim_live_monitoring(self):
        result = agent.reconnaissance_status()
        self.assertFalse(result["continuous_monitoring_active"])
        self.assertFalse(result["financial_authority"]["live_trading"])


if __name__ == "__main__":
    unittest.main()
