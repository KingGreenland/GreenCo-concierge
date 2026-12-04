import unittest
from investment_bots import RiskLimits, run_paper_backtest
from trading_costs import COST_PROFILES, TRANSFER_SCENARIOS, TradingCostModel
from investment_training import _buy_and_hold

class TradingCostTests(unittest.TestCase):
    def test_equity_sell_includes_section31_and_finra_taf(self):
        model=COST_PROFILES["equities"]
        result=model.estimate_order(notional=10000.0,quantity=100,side="SELL")
        self.assertAlmostEqual(result["sec_section31"],0.206)
        self.assertAlmostEqual(result["finra_trading_activity"],0.0195)
        self.assertGreater(result["spread"],0)
        self.assertGreater(result["slippage"],0)

    def test_crypto_taker_costs_and_withdrawal_are_included(self):
        model=COST_PROFILES["digital_assets"]
        result=model.estimate_order(notional=1000.0,quantity=0.02,side="BUY")
        self.assertAlmostEqual(result["commission"],6.0)
        self.assertAlmostEqual(result["spread"],0.5)
        self.assertAlmostEqual(result["slippage"],1.0)
        self.assertEqual(model.withdrawal_cost(),10.0)

    def test_transfer_scenarios_are_explicit_and_configurable(self):
        self.assertEqual(TRANSFER_SCENARIOS["ach"]["fee"],0.0)
        self.assertEqual(TRANSFER_SCENARIOS["domestic_wire"]["fee"],25.0)
        self.assertEqual(TRANSFER_SCENARIOS["crypto_network"]["fee"],10.0)

    def test_backtest_deducts_configured_withdrawal_fee(self):
        bars=[{"timestamp":f"2026-01-{i:02d}","close":100.0} for i in range(1,31)]
        model=TradingCostModel(name="test withdrawal",asset_class="test",
            spread_bps=0,slippage_bps=0,transfer_fee_per_withdrawal=7.5)
        result=run_paper_backtest(bars,strategy="mean_reversion",
            starting_cash=1000,limits=RiskLimits(fast_window=3,slow_window=5,
                momentum_window=3,mean_reversion_window=5),cost_model=model)
        self.assertEqual(result["estimated_transfer_costs"],7.5)
        self.assertEqual(result["ending_equity_simulation_units"],992.5)
        self.assertEqual(result["gross_ending_equity_before_transfer"],1000.0)

    def test_buy_and_hold_benchmark_uses_same_cost_model(self):
        bars=[{"timestamp":"2026-01-01","close":100.0},
              {"timestamp":"2026-01-02","close":110.0},
              {"timestamp":"2026-01-03","close":120.0}]
        model=TradingCostModel(name="benchmark cost",asset_class="test",
            commission_bps=10,spread_bps=4,slippage_bps=5,
            transfer_fee_per_withdrawal=2)
        result=_buy_and_hold(bars,1000,model)
        self.assertTrue(result["cost_adjusted"])
        self.assertEqual(result["estimated_transfer_cost"],2)
        self.assertLess(result["ending_equity_simulation_units"],1200)
        self.assertGreater(result["gross_ending_equity_before_costs"],result["ending_equity_simulation_units"])

    def test_fixed_ticket_fee_cannot_create_negative_cash_or_zero_quantity_trade(self):
        bars=[{"timestamp":f"2026-01-{i:02d}","close":100.0+i} for i in range(1,21)]
        model=TradingCostModel(name="unaffordable ticket",asset_class="test",
            spread_bps=0,slippage_bps=0,fixed_order_fee=1000)
        result=run_paper_backtest(bars,strategy="sma_crossover",
            starting_cash=100,limits=RiskLimits(max_position_fraction=0.2,
                fast_window=2,slow_window=3,momentum_window=2,mean_reversion_window=3),
            cost_model=model)
        self.assertEqual(result["trade_count"],0)
        self.assertTrue(all(point["cash"]>=0 for point in result["equity_curve"]))
        self.assertEqual(result["ending_equity_simulation_units"],100.0)

    def test_cost_model_rejects_negative_assumptions(self):
        model=TradingCostModel(name="invalid",asset_class="test",commission_bps=-1)
        with self.assertRaises(ValueError):
            model.validate()

if __name__=="__main__": unittest.main()
