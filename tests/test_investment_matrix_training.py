import unittest
from investment_matrix import get_investment_matrix
from investment_training import run_investment_matrix_training
from virtual_market import build_virtual_market, VirtualMarketError

class InvestmentMatrixTrainingTests(unittest.TestCase):
    def test_matrix_has_separate_agent_market_choices(self):
        matrix=get_investment_matrix()
        self.assertEqual(len(matrix["agents"]),6)
        self.assertEqual(len({a["market_choice"] for a in matrix["agents"]}),6)
        self.assertFalse(matrix["live_execution_enabled"])

    def test_synthetic_matrix_training_is_deterministic_and_isolated(self):
        first=run_investment_matrix_training(periods=45,seed=77)
        second=run_investment_matrix_training(periods=45,seed=77)
        self.assertEqual(first,second)
        self.assertEqual(first["agent_count"],6)
        self.assertFalse(first["live_order_execution"])
        self.assertTrue(all(r["simulation"]["mode"]=="paper_only" for r in first["results"]))
        self.assertTrue(all(r["market_provenance"]=="synthetic_random_walk_no_live_market_data" for r in first["results"]))

    def test_reference_history_is_mirrored_as_transformed_virtual_market(self):
        source=[{"timestamp":f"2026-01-{i+1:02d}","close":100+i*2} for i in range(10)]
        market=build_virtual_market(market_id="agent-test",reference_symbol="TEST",reference_bars=source,starting_price=50)
        self.assertEqual(market["provenance"],"transformed_user_supplied_reference_history")
        self.assertEqual(market["bars"][0]["close"],50)
        self.assertEqual(len(market["bars"]),len(source))
        self.assertFalse(market["is_tradable"])

    def test_invalid_reference_history_rejected(self):
        with self.assertRaises(VirtualMarketError):
            build_virtual_market(market_id="bad",reference_symbol="BAD",reference_bars=[{"close":1}])

if __name__=="__main__":
    unittest.main()
