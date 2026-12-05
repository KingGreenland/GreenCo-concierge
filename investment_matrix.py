"""GreenCo Investment Matrix: role assignments and independent virtual-market choices.

Oversight roles observe and supervise; only the four research analysts run paper simulations.
All choices are research scenarios, not investment advice.
"""
from copy import deepcopy

MATRIX_VERSION = "1.1.0"

AGENTS = (
    {"agent_id":"observer-01","name":"Market Observer","role":"data_quality","market_choice":"broad_equity_index","strategy":None,"mandate":"Validate reference-data provenance, timestamps, gaps, price continuity and market-session caveats. Never place simulated trades."},
    {"agent_id":"research-02","name":"Equity Research Analyst","role":"equity_research","market_choice":"large_cap_equities","strategy":"momentum","mandate":"Study trend, dispersion, drawdowns and regime changes using supplied history; compare net results with a cost-adjusted passive benchmark."},
    {"agent_id":"macro-03","name":"Macro Research Analyst","role":"macro_research","market_choice":"foreign_exchange","strategy":"mean_reversion","mandate":"Study currency-pair volatility and mean-reversion behavior in a simulated venue; report turnover and cost drag."},
    {"agent_id":"commodity-04","name":"Commodity Research Analyst","role":"commodity_research","market_choice":"commodities","strategy":"sma_crossover","mandate":"Compare simulated commodity-linked price paths and sensitivity to volatility; report turnover and cost drag."},
    {"agent_id":"digital-05","name":"Digital Asset Research Analyst","role":"digital_asset_research","market_choice":"digital_assets","strategy":"momentum","mandate":"Study high-volatility synthetic digital-asset scenarios under the hard 15% drawdown stop; no wallets or exchange access."},
    {"agent_id":"risk-06","name":"Risk Supervisor","role":"risk_control","market_choice":"cross_asset_stress","strategy":None,"mandate":"Independently review all research simulations, drawdowns, costs, concentration and stop conditions. Never trade or generate a portfolio."},
)

MARKET_PROFILES = {
    "broad_equity_index":{"asset_class":"equities","reference_symbol":"SPY","volatility_multiplier":1.0,"drift_multiplier":1.0,"description":"Broad US equity index proxy profile"},
    "large_cap_equities":{"asset_class":"equities","reference_symbol":"QQQ","volatility_multiplier":1.15,"drift_multiplier":1.0,"description":"Large-cap growth equity proxy profile"},
    "foreign_exchange":{"asset_class":"foreign_exchange","reference_symbol":"EURUSD=X","volatility_multiplier":0.65,"drift_multiplier":0.4,"description":"Major FX pair proxy profile"},
    "commodities":{"asset_class":"commodities","reference_symbol":"GLD","volatility_multiplier":1.25,"drift_multiplier":0.7,"description":"Commodity-linked proxy profile"},
    "digital_assets":{"asset_class":"digital_assets","reference_symbol":"BTC-USD","volatility_multiplier":2.0,"drift_multiplier":1.0,"description":"High-volatility digital-asset proxy profile"},
    "cross_asset_stress":{"asset_class":"cross_asset","reference_symbol":"MULTI","volatility_multiplier":2.25,"drift_multiplier":0.0,"description":"Cross-asset stress-test profile used for supervisory review only"},
}

def get_investment_matrix():
    """Return a defensive copy of the current matrix configuration."""
    return {"version":MATRIX_VERSION,"mode":"virtual_training_only","agents":deepcopy(list(AGENTS)),"market_profiles":deepcopy(MARKET_PROFILES),"live_execution_enabled":False,"customer_funds_access":False}
