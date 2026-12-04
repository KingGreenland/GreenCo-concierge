import unittest

from investment_bots import (
    InvestmentBotInputError,
    RiskLimits,
    investment_bot_status,
    run_paper_backtest,
)


def rising_bars(count=45):
    return [
        {"timestamp": f"2026-01-{i + 1:02d}", "open": 100 + i, "high": 101 + i,
         "low": 99 + i, "close": 100 + i, "volume": 1000}
        for i in range(count)
    ]


class InvestmentBotTests(unittest.TestCase):
    def test_status_is_paper_only_and_live_execution_is_disabled(self):
        status = investment_bot_status()
        self.assertTrue(status["backtesting"])
        self.assertTrue(status["paper_trading"])
        self.assertFalse(status["live_order_execution"])
        self.assertFalse(status["customer_funds_access"])
        self.assertFalse(status["live_trading_unlock"])
        self.assertEqual(len(status["bot_roles"]), 6)

    def test_sma_backtest_is_deterministic_and_marks_trades_simulated(self):
        first = run_paper_backtest(rising_bars(), "sma_crossover")
        second = run_paper_backtest(rising_bars(), "sma_crossover")
        self.assertEqual(first, second)
        self.assertEqual(first["mode"], "paper_only")
        self.assertGreater(first["trade_count"], 0)
        self.assertGreaterEqual(first["profit_factor"], 0)
        self.assertTrue(all(t["simulated_only"] for t in first["trades"]))
        self.assertEqual(len(first["equity_curve"]), 45)

    def test_all_supported_strategy_families_run(self):
        bars = rising_bars()
        for strategy in ("sma_crossover", "momentum", "mean_reversion"):
            result = run_paper_backtest(bars, strategy)
            self.assertEqual(result["strategy"], strategy)
            self.assertGreater(result["ending_equity_simulation_units"], 0)

    def test_rejects_unknown_strategy_and_short_data(self):
        with self.assertRaises(InvestmentBotInputError):
            run_paper_backtest(rising_bars(), "magic")
        with self.assertRaises(InvestmentBotInputError):
            run_paper_backtest(rising_bars(2))

    def test_rejects_inconsistent_bars(self):
        bars = rising_bars()
        bars[3]["high"] = 1
        with self.assertRaises(InvestmentBotInputError):
            run_paper_backtest(bars)

    def test_rejects_excessive_position_and_drawdown_limits(self):
        with self.assertRaises(InvestmentBotInputError):
            run_paper_backtest(rising_bars(), limits=RiskLimits(max_position_fraction=0.9))
        with self.assertRaises(InvestmentBotInputError):
            run_paper_backtest(rising_bars(), limits=RiskLimits(max_drawdown_fraction=0.9))

    def test_order_size_is_capped_by_limit(self):
        bars = rising_bars()
        result = run_paper_backtest(
            bars, "sma_crossover",
            limits=RiskLimits(max_position_fraction=0.20, max_order_fraction=0.02)
        )
        for trade in result["trades"]:
            # Approximate order notional is capped at 2% of starting equity on the first fills.
            self.assertLessEqual(trade["quantity"] * trade["price"], 210.0)

    def test_daily_loss_guard_halts_and_exits_simulated_position(self):
        bars = [
            {"timestamp": "1", "close": 100},
            {"timestamp": "2", "close": 110},
            {"timestamp": "3", "close": 120},
            {"timestamp": "4", "close": 130},
            {"timestamp": "5", "close": 100},
        ]
        result = run_paper_backtest(
            bars, "momentum",
            limits=RiskLimits(momentum_window=2, max_drawdown_fraction=0.50,
                              max_daily_loss_fraction=0.005, max_order_fraction=0.05)
        )
        self.assertTrue(result["halted_by_daily_loss_or_drawdown"])
        self.assertEqual(result["equity_curve"][-1]["position_value"], 0.0)

    def test_drawdown_guard_halts_simulated_new_positions(self):
        bars = [
            {"timestamp": "1", "close": 100},
            {"timestamp": "2", "close": 110},
            {"timestamp": "3", "close": 120},
            {"timestamp": "4", "close": 130},
            {"timestamp": "5", "close": 80},
        ]
        result = run_paper_backtest(
            bars, "momentum", limits=RiskLimits(momentum_window=2, max_drawdown_fraction=0.05, max_order_fraction=0.20)
        )
        self.assertTrue(result["halted_by_drawdown_limit"])


if __name__ == "__main__":
    unittest.main()
