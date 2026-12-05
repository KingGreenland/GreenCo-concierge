"""Orchestrate isolated virtual research agents and non-trading oversight roles."""
from __future__ import annotations

from math import isfinite
from investment_bots import run_paper_backtest, RiskLimits
from investment_matrix import AGENTS, MARKET_PROFILES, get_investment_matrix
from virtual_market import build_virtual_market
from trading_costs import COST_PROFILES
from investment_supervisor import audit_investment_matrix

OVERSIGHT_ROLES = {"data_quality", "risk_control"}
MAX_DRAWDOWN_LIMIT = 0.15


def _buy_and_hold(bars, starting_cash=10000.0, cost_model=None):
    first=float(bars[0]["close"]); last=float(bars[-1]["close"])
    if cost_model is None:
        ending=float(starting_cash)*last/first
        return {"ending_equity_simulation_units":round(ending,6),
                "total_return_fraction":round(ending/float(starting_cash)-1,8),
                "label":"buy_and_hold_virtual_benchmark","cost_adjusted":False}
    rate=(cost_model.commission_bps+cost_model.spread_bps/2+cost_model.slippage_bps)/10000.0
    fixed=cost_model.fixed_order_fee+cost_model.minimum_commission_per_order
    quantity=max(0.0,(float(starting_cash)-fixed)/(first*(1+rate)+cost_model.commission_per_share))
    entry_notional=quantity*first
    entry_cost=cost_model.estimate_order(notional=entry_notional,quantity=quantity,side="BUY")["total"]
    residual_cash=float(starting_cash)-entry_notional-entry_cost
    exit_notional=quantity*last
    exit_cost=cost_model.estimate_order(notional=exit_notional,quantity=quantity,side="SELL")["total"]
    transfer=cost_model.withdrawal_cost()
    ending=residual_cash+exit_notional-exit_cost-transfer
    return {"ending_equity_simulation_units":round(ending,6),
            "total_return_fraction":round(ending/float(starting_cash)-1,8),
            "gross_ending_equity_before_costs":round(float(starting_cash)*last/first,6),
            "estimated_entry_cost":round(entry_cost,6),
            "estimated_exit_cost":round(exit_cost,6),
            "estimated_transfer_cost":round(transfer,6),
            "label":"buy_and_hold_virtual_benchmark","cost_adjusted":True}


def _oversight_record(role, market, agent):
    bars=market["bars"]
    timestamps=[str(bar["timestamp"]) for bar in bars]
    prices=[float(bar["close"]) for bar in bars]
    monotonic=all(timestamps[i] > timestamps[i-1] for i in range(1,len(timestamps)))
    valid_prices=all(isfinite(price) and price > 0 for price in prices)
    return {
        "mode":"oversight_only","oversight_role":role,"trade_count":0,"orders_enabled":False,
        "market_observations":len(bars),"timestamps_strictly_increasing":monotonic,
        "prices_finite_and_positive":valid_prices,"market_provenance":market["provenance"],
        "data_quality_pass":bool(len(bars)>=3 and monotonic and valid_prices),
        "reviewed_agent_ids":[],"alerts":[],"halted_by_drawdown_limit":False,
        "note":("Data-quality review only; no strategy execution." if role=="data_quality"
                else "Risk supervision only; no portfolio or trade generation.")
    }


def _manager_review(results):
    research=[item for item in results if item["role"] not in OVERSIGHT_ROLES]
    breached=[item["agent_id"] for item in research
              if item["simulation"].get("halted_by_drawdown_limit")
              or item["simulation"].get("maximum_drawdown_fraction",0) >= MAX_DRAWDOWN_LIMIT]
    total_trades=sum(item["simulation"].get("trade_count",0) for item in research)
    total_costs=round(sum(item["simulation"].get("estimated_transaction_costs",0) for item in research),6)
    return {
        "review_type":"deterministic_matrix_supervisory_review",
        "research_agents_reviewed":[item["agent_id"] for item in research],
        "oversight_agents_trade_count":sum(item["simulation"].get("trade_count",0) for item in results if item["role"] in OVERSIGHT_ROLES),
        "research_agent_count":len(research),"oversight_agent_count":sum(1 for item in results if item["role"] in OVERSIGHT_ROLES),
        "research_trade_count":total_trades,"estimated_research_transaction_costs":total_costs,
        "drawdown_limit_fraction":MAX_DRAWDOWN_LIMIT,"agents_halted_or_at_limit":breached,
        "recommendations":[
            "Keep Market Observer and Risk Supervisor strictly non-trading.",
            "Compare every research strategy with its cost-adjusted passive benchmark.",
            "Review turnover and estimated costs before interpreting gross or net returns.",
            "Retain the 15% hard drawdown stop; any stop event requires review before another strategy run.",
            "Treat transformed reference histories as research only, not live-price performance."
        ],
        "status":"review_complete_with_alerts" if breached else "review_complete",
        "live_execution_authorized":False
    }


def run_investment_matrix_training(*, reference_history=None, periods=252, starting_virtual_cash=10000.0, seed=20261205):
    """Reset each paper portfolio and run only research roles; oversight agents never trade."""
    results=[]
    matrix=get_investment_matrix()
    for index,agent in enumerate(AGENTS):
        profile=MARKET_PROFILES[agent["market_choice"]]
        ref=(reference_history or {}).get(agent["market_choice"])
        market=build_virtual_market(market_id=f'{agent["agent_id"]}-{agent["market_choice"]}',
            reference_symbol=profile["reference_symbol"],reference_bars=ref,periods=periods,
            starting_price=100.0,volatility_multiplier=profile["volatility_multiplier"],
            drift_multiplier=profile["drift_multiplier"],seed=seed+index)
        asset_class=profile["asset_class"]
        cost_model=COST_PROFILES.get(asset_class,COST_PROFILES["cross_asset"])
        if agent["role"] in OVERSIGHT_ROLES:
            simulation=_oversight_record(agent["role"],market,agent)
            benchmark=None
        else:
            simulation=run_paper_backtest(market["bars"],strategy=agent["strategy"],
                starting_cash=starting_virtual_cash,limits=RiskLimits(max_drawdown_fraction=MAX_DRAWDOWN_LIMIT),
                cost_model=cost_model)
            benchmark=_buy_and_hold(market["bars"],starting_virtual_cash,cost_model)
        results.append({"agent_id":agent["agent_id"],"agent_name":agent["name"],
            "role":agent["role"],"mandate":agent["mandate"],"market_choice":agent["market_choice"],
            "market_profile":profile,"market_provenance":market["provenance"],
            "market_reference_symbol":market["reference_symbol"],"market_seed":market["seed"],
            "market_observations":len(market["bars"]),"strategy":agent["strategy"],
            "simulation":simulation,"benchmark":benchmark,
            "cost_assumptions":cost_model.as_dict() if benchmark is not None else None})

    risk_agent=next(item for item in results if item["role"]=="risk_control")
    risk_agent["simulation"]["reviewed_agent_ids"]=[item["agent_id"] for item in results if item["role"] not in OVERSIGHT_ROLES]
    risk_agent["simulation"]["alerts"]=_manager_review(results)["agents_halted_or_at_limit"]
    review=_manager_review(results)
    supervisor_audit=audit_investment_matrix(matrix,results,
        starting_virtual_cash=starting_virtual_cash,drawdown_limit=MAX_DRAWDOWN_LIMIT,
        live_execution=False)
    return {"matrix":matrix,"training_run_id":f"virtual-matrix-{seed}",
        "mode":"virtual_training_only","starting_virtual_cash":float(starting_virtual_cash),
        "portfolio_reset":True,"portfolio_reset_scope":"fresh isolated simulation balance for each research agent",
        "agent_count":len(results),"research_agent_count":4,"oversight_agent_count":2,
        "results":results,"manager_review":review,"master_concierge_supervisor_audit":supervisor_audit,
        "live_market_data_connected":False,"brokerage_connected":False,"live_order_execution":False,
        "customer_funds_access":False,
        "disclaimer":"Simulated training only. Synthetic or transformed historical paths are not live quotes, recommendations or forecasts. Results do not guarantee future performance."}
