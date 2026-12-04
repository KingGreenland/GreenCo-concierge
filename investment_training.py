"""Orchestrate independent Investment Matrix agents in isolated virtual markets."""
from __future__ import annotations
from investment_bots import run_paper_backtest, RiskLimits
from investment_matrix import AGENTS, MARKET_PROFILES, get_investment_matrix
from virtual_market import build_virtual_market
from trading_costs import COST_PROFILES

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

def run_investment_matrix_training(*, reference_history=None, periods=252, starting_virtual_cash=10000.0, seed=20261203):
    """Run each assigned research role independently; no live services are called."""
    results=[]
    for index,agent in enumerate(AGENTS):
        profile=MARKET_PROFILES[agent["market_choice"]]
        ref=(reference_history or {}).get(agent["market_choice"])
        market=build_virtual_market(market_id=f'{agent["agent_id"]}-{agent["market_choice"]}',
            reference_symbol=profile["reference_symbol"],reference_bars=ref,periods=periods,
            starting_price=100.0,volatility_multiplier=profile["volatility_multiplier"],
            drift_multiplier=profile["drift_multiplier"],seed=seed+index)
        # Keep the matrix's risk mandate conservative and consistent across agents.
        asset_class=profile["asset_class"]
        cost_model=COST_PROFILES.get(asset_class,COST_PROFILES["cross_asset"])
        simulation=run_paper_backtest(market["bars"],strategy=agent["strategy"],
            starting_cash=starting_virtual_cash,limits=RiskLimits(),cost_model=cost_model)
        results.append({"agent_id":agent["agent_id"],"agent_name":agent["name"],
            "role":agent["role"],"mandate":agent["mandate"],"market_choice":agent["market_choice"],
            "market_profile":profile,"market_provenance":market["provenance"],
            "market_reference_symbol":market["reference_symbol"],"market_seed":market["seed"],
            "market_observations":len(market["bars"]),"strategy":agent["strategy"],
            "simulation":simulation,"benchmark":_buy_and_hold(market["bars"],starting_virtual_cash,cost_model),
            "cost_assumptions":cost_model.as_dict()})
    return {"matrix":get_investment_matrix(),"training_run_id":f"virtual-matrix-{seed}",
        "mode":"virtual_training_only","starting_virtual_cash":float(starting_virtual_cash),
        "agent_count":len(results),"results":results,"live_market_data_connected":False,
        "brokerage_connected":False,"live_order_execution":False,"customer_funds_access":False,
        "disclaimer":"Simulated training only. Synthetic or transformed historical paths are not live quotes, recommendations or forecasts. Results do not guarantee future performance."}
