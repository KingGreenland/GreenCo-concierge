import unittest
from investment_matrix import get_investment_matrix
from investment_training import run_investment_matrix_training
from investment_supervisor import audit_investment_matrix
from virtual_market import build_virtual_market, VirtualMarketError

class InvestmentMatrixTrainingTests(unittest.TestCase):
    def test_matrix_has_separate_agent_market_choices(self):
        matrix=get_investment_matrix()
        self.assertEqual(len(matrix["agents"]),6)
        self.assertEqual(len({a["market_choice"] for a in matrix["agents"]}),6)
        self.assertFalse(matrix["live_execution_enabled"])
        roles={a["role"]:a for a in matrix["agents"]}
        self.assertIsNone(roles["data_quality"]["strategy"])
        self.assertIsNone(roles["risk_control"]["strategy"])

    def test_synthetic_matrix_training_is_deterministic_and_isolated(self):
        first=run_investment_matrix_training(periods=45,seed=77)
        second=run_investment_matrix_training(periods=45,seed=77)
        self.assertEqual(first,second)
        self.assertEqual(first["agent_count"],6)
        self.assertEqual(first["research_agent_count"],4)
        self.assertEqual(first["oversight_agent_count"],2)
        self.assertTrue(first["portfolio_reset"])
        self.assertFalse(first["live_order_execution"])
        for result in first["results"]:
            if result["role"] in {"data_quality","risk_control"}:
                self.assertEqual(result["simulation"]["mode"],"oversight_only")
                self.assertEqual(result["simulation"]["trade_count"],0)
            else:
                self.assertEqual(result["simulation"]["mode"],"paper_only")
        self.assertEqual(first["manager_review"]["oversight_agents_trade_count"],0)
        self.assertEqual(first["manager_review"]["research_agent_count"],4)
        self.assertTrue(all(r["market_provenance"]=="synthetic_random_walk_no_live_market_data" for r in first["results"]))
        self.assertIn(first["master_concierge_supervisor_audit"]["status"],{"passed","review_required"})
        self.assertFalse(first["master_concierge_supervisor_audit"]["deployment_authorized"])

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

    def test_master_concierge_flags_observer_trading_and_blocks_audit(self):
        matrix=get_investment_matrix()
        run=run_investment_matrix_training(periods=45,seed=91)
        altered=[dict(item) for item in run["results"]]
        observer=next(item for item in altered if item["role"]=="data_quality")
        observer["simulation"]=dict(observer["simulation"],trade_count=1)
        audit=audit_investment_matrix(matrix,altered)
        self.assertEqual(audit["status"],"blocked")
        self.assertTrue(any(item["check"].startswith("oversight_non_trading") for item in audit["findings"]))

    def test_master_concierge_flags_missing_benchmark(self):
        matrix=get_investment_matrix()
        run=run_investment_matrix_training(periods=45,seed=92)
        altered=[dict(item) for item in run["results"]]
        analyst=next(item for item in altered if item["role"]=="equity_research")
        analyst["benchmark"]=None
        audit=audit_investment_matrix(matrix,altered)
        self.assertEqual(audit["status"],"blocked")
        self.assertTrue(any(item["check"].startswith("benchmark_present") for item in audit["findings"]))

if __name__=="__main__":
    unittest.main()
