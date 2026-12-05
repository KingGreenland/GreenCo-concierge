"""GreenCo investment-bot research and paper-trading engine.

This module is deliberately non-custodial and non-executing. It accepts caller-supplied
historical OHLCV bars, runs deterministic simulations, and returns research metrics.
It contains no broker adapter, credentials, order endpoint, wallet, scheduler or live
market-data connector. Never use simulated results as a promise of future performance.
"""
from __future__ import annotations

from dataclasses import asdict, dataclass
from math import isfinite, sqrt
from statistics import mean, pstdev
from typing import Iterable
from trading_costs import TradingCostModel


BOT_ROLES = (
    {"level": 0, "name": "Observer", "purpose": "Validate and label supplied market data"},
    {"level": 1, "name": "Research Analyst", "purpose": "Summarize trends and volatility"},
    {"level": 2, "name": "Strategy Analyst", "purpose": "Generate rule-based research signals"},
    {"level": 3, "name": "Portfolio Planner", "purpose": "Apply position and exposure limits in simulation"},
    {"level": 4, "name": "Paper Trader", "purpose": "Simulate orders, costs and portfolio equity"},
    {"level": 5, "name": "Risk Supervisor", "purpose": "Monitor simulated drawdown and halt conditions"},
)

STRATEGIES = ("sma_crossover", "momentum", "mean_reversion")


class InvestmentBotInputError(ValueError):
    """Raised when supplied simulation data or parameters are invalid."""


@dataclass(frozen=True)
class RiskLimits:
    max_position_fraction: float = 0.20
    max_drawdown_fraction: float = 0.15
    fee_bps: float = 5.0
    slippage_bps: float = 5.0
    fast_window: int = 5
    slow_window: int = 20
    momentum_window: int = 10
    mean_reversion_window: int = 20
    mean_reversion_entry_z: float = -1.5

    def validate(self) -> None:
        if not 0 < self.max_position_fraction <= 0.25:
            raise InvestmentBotInputError("max_position_fraction must be > 0 and <= 0.25")
        if not 0 < self.max_drawdown_fraction <= 0.50:
            raise InvestmentBotInputError("max_drawdown_fraction must be > 0 and <= 0.50")
        if not 0 <= self.fee_bps <= 500 or not 0 <= self.slippage_bps <= 500:
            raise InvestmentBotInputError("fee and slippage must be between 0 and 500 bps")
        for name in ("fast_window", "slow_window", "momentum_window", "mean_reversion_window"):
            value = getattr(self, name)
            if not isinstance(value, int) or value < 2 or value > 500:
                raise InvestmentBotInputError(f"{name} must be an integer from 2 to 500")
        if self.fast_window >= self.slow_window:
            raise InvestmentBotInputError("fast_window must be smaller than slow_window")
        if not -5 <= self.mean_reversion_entry_z < 0:
            raise InvestmentBotInputError("mean_reversion_entry_z must be between -5 and 0")


def _validated_bars(bars: Iterable[dict]) -> list[dict]:
    if not isinstance(bars, (list, tuple)) or not 3 <= len(bars) <= 10000:
        raise InvestmentBotInputError("Supply between 3 and 10000 daily bars")
    cleaned = []
    previous_time = None
    for index, bar in enumerate(bars):
        if not isinstance(bar, dict):
            raise InvestmentBotInputError(f"bar {index} must be an object")
        try:
            close = float(bar["close"])
            open_price = float(bar.get("open", close))
            high = float(bar.get("high", max(open_price, close)))
            low = float(bar.get("low", min(open_price, close)))
            volume = float(bar.get("volume", 0))
        except (KeyError, TypeError, ValueError) as exc:
            raise InvestmentBotInputError(f"bar {index} has invalid OHLCV values") from exc
        values = (open_price, high, low, close, volume)
        if not all(isfinite(v) for v in values) or min(open_price, high, low, close) <= 0 or volume < 0:
            raise InvestmentBotInputError(f"bar {index} contains non-finite or non-positive prices")
        if high < max(open_price, close, low) or low > min(open_price, close, high):
            raise InvestmentBotInputError(f"bar {index} has inconsistent high/low values")
        timestamp = str(bar.get("timestamp", f"{index:08d}"))
        if previous_time is not None and timestamp <= previous_time:
            raise InvestmentBotInputError("bar timestamps must be strictly increasing")
        previous_time = timestamp
        cleaned.append({"timestamp": timestamp, "open": open_price, "high": high,
                        "low": low, "close": close, "volume": volume})
    return cleaned


def _signal(strategy: str, history: list[float], limits: RiskLimits) -> bool:
    """Return a long/cash target using history that ends before the execution bar."""
    if strategy == "sma_crossover":
        if len(history) < limits.slow_window:
            return False
        fast = mean(history[-limits.fast_window:])
        slow = mean(history[-limits.slow_window:])
        return fast > slow
    if strategy == "momentum":
        window = limits.momentum_window
        return len(history) > window and history[-1] > history[-window - 1]
    if strategy == "mean_reversion":
        window = limits.mean_reversion_window
        if len(history) < window:
            return False
        sample = history[-window:]
        deviation = pstdev(sample)
        if deviation == 0:
            return False
        z_score = (sample[-1] - mean(sample)) / deviation
        return z_score <= limits.mean_reversion_entry_z
    raise InvestmentBotInputError(f"Unsupported strategy: {strategy}")


def run_paper_backtest(
    bars: Iterable[dict],
    strategy: str = "sma_crossover",
    starting_cash: float = 10000.0,
    limits: RiskLimits | None = None,
    cost_model: TradingCostModel | None = None,
) -> dict:
    """Run a long-only, single-instrument, close-to-close paper simulation."""
    if strategy not in STRATEGIES:
        raise InvestmentBotInputError(f"strategy must be one of: {', '.join(STRATEGIES)}")
    limits = limits or RiskLimits()
    limits.validate()
    try:
        starting_cash = float(starting_cash)
    except (TypeError, ValueError) as exc:
        raise InvestmentBotInputError("starting_cash must be a positive number") from exc
    if not isfinite(starting_cash) or not 100 <= starting_cash <= 100000000:
        raise InvestmentBotInputError("starting_cash must be between 100 and 100000000 simulation units")

    data = _validated_bars(bars)
    cash = starting_cash
    shares = 0.0
    peak_equity = starting_cash
    halted = False
    total_fees = 0.0
    trades = []
    equity_curve = []
    cost_rate = (limits.fee_bps + limits.slippage_bps) / 10000.0
    cost_totals = {"commission": 0.0, "spread": 0.0, "slippage": 0.0, "sec_section31": 0.0, "finra_trading_activity": 0.0, "fixed_ticket": 0.0}
    if cost_model is not None:
        cost_model.validate()
        cost_rate = (cost_model.commission_bps + cost_model.spread_bps / 2.0 + cost_model.slippage_bps) / 10000.0

    for index, bar in enumerate(data):
        price = bar["close"]
        equity_before = cash + shares * price
        drawdown = 0.0 if peak_equity <= 0 else max(0.0, (peak_equity - equity_before) / peak_equity)
        if drawdown >= limits.max_drawdown_fraction:
            halted = True
        desired_fraction = 0.0
        if not halted and index > 0 and _signal(strategy, [b["close"] for b in data[:index]], limits):
            desired_fraction = limits.max_position_fraction
        target_value = equity_before * desired_fraction
        target_shares = target_value / price
        delta = target_shares - shares
        if abs(delta) > 1e-12:
            if delta > 0:
                if cost_model is None:
                    affordable = max(0.0, cash / (price * (1.0 + cost_rate)))
                else:
                    low, high = 0.0, min(delta, cash / price)
                    for _ in range(48):
                        candidate = (low + high) / 2.0
                        candidate_notional = candidate * price
                        candidate_fee = cost_model.estimate_order(
                            notional=candidate_notional, quantity=candidate, side="BUY"
                        )["total"]
                        if candidate_notional + candidate_fee <= cash:
                            low = candidate
                        else:
                            high = candidate
                    affordable = low
                delta = min(delta, affordable)
                if delta > 1e-12:
                    notional = delta * price
                    side = "BUY"
                    parts = cost_model.estimate_order(notional=notional, quantity=delta, side=side) if cost_model else {"total": notional * cost_rate}
                    fee = parts["total"]
                    cash -= notional + fee
                    shares += delta
                else:
                    parts = {"total": 0.0}
                    fee = 0.0
                    side = None
            else:
                delta = max(delta, -shares)
                notional = abs(delta) * price
                side = "SELL"
                parts = cost_model.estimate_order(notional=notional, quantity=abs(delta), side=side) if cost_model else {"total": notional * cost_rate}
                fee = parts["total"]
                cash += notional - fee
                shares += delta
            if side is not None:
                total_fees += fee
                if cost_model is not None:
                    for component in cost_totals:
                        cost_totals[component] += parts.get(component, 0.0)
                trades.append({"timestamp": bar["timestamp"], "side": side,
                               "quantity": round(abs(delta), 8), "price": price,
                               "estimated_cost": round(fee, 6),
                               "cost_breakdown": {key: round(value, 6) for key, value in parts.items()},
                               "simulated_only": True})
        equity = cash + shares * price
        peak_equity = max(peak_equity, equity)
        current_drawdown = 0.0 if peak_equity <= 0 else (peak_equity - equity) / peak_equity
        equity_curve.append({"timestamp": bar["timestamp"], "equity": round(equity, 6),
                             "cash": round(cash, 6), "position_value": round(shares * price, 6),
                             "drawdown_fraction": round(current_drawdown, 8)})

    gross_final_equity = cash + shares * data[-1]["close"]
    transfer_cost = cost_model.withdrawal_cost() if cost_model is not None else 0.0
    final_equity = gross_final_equity - transfer_cost
    total_fees += transfer_cost
    returns = [equity_curve[i]["equity"] / equity_curve[i - 1]["equity"] - 1
               for i in range(1, len(equity_curve)) if equity_curve[i - 1]["equity"] > 0]
    max_drawdown = max((point["drawdown_fraction"] for point in equity_curve), default=0.0)
    volatility = pstdev(returns) * sqrt(252) if len(returns) > 1 else 0.0
    total_return = final_equity / starting_cash - 1
    return {
        "mode": "paper_only",
        "strategy": strategy,
        "starting_cash_simulation_units": starting_cash,
        "ending_equity_simulation_units": round(final_equity, 6),
        "total_return_fraction": round(total_return, 8),
        "annualized_volatility_estimate": round(volatility, 8),
        "maximum_drawdown_fraction": round(max_drawdown, 8),
        "estimated_transaction_costs": round(total_fees, 6),
        "gross_ending_equity_before_transfer": round(gross_final_equity, 6),
        "estimated_transfer_costs": round(transfer_cost, 6),
        "cost_model": cost_model.as_dict() if cost_model is not None else {"name": "legacy aggregate fee_bps/slippage_bps", "fee_bps": limits.fee_bps, "slippage_bps": limits.slippage_bps},
        "cost_component_totals": {key: round(value, 6) for key, value in cost_totals.items()},
        "trade_count": len(trades),
        "halted_by_drawdown_limit": halted,
        "risk_limits": asdict(limits),
        "trades": trades,
        "equity_curve": equity_curve,
        "disclaimer": "Historical simulation only; not a forecast, recommendation, brokerage order or live investment.",
    }


def investment_bot_status() -> dict:
    return {
        "subsystem": "GreenCo Investment Bot Research Fleet",
        "source_status": "paper_trading_engine_available",
        "bot_roles": list(BOT_ROLES),
        "strategies": list(STRATEGIES),
        "historical_data_input": "caller_supplied_only",
        "backtesting": True,
        "paper_trading": True,
        "live_market_feed": False,
        "brokerage_connection": False,
        "custody_or_wallet": False,
        "live_order_execution": False,
        "automated_money_movement": False,
        "persistent_portfolio_ledger": False,
        "scheduler_or_always_on_bots": False,
        "customer_funds_access": False,
        "live_trading_unlock": False,
        "required_next_gates": [
            "licensed commercial market-data source and data-quality controls",
            "persistent isolated per-customer paper portfolios and audit history",
            "walk-forward and out-of-sample validation with benchmark comparisons",
            "independent risk review and owner-approved risk policy",
            "legal and provider review for any compensated or personalized investment service",
            "approved broker/custodian, customer authorization and separate owner approval before any live execution",
        ],
    }
