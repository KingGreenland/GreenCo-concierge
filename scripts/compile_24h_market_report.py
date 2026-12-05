"""Compile this run and prior-run reference observations for isolated paper analysis."""
import json, sys
from math import sqrt
from pathlib import Path
from datetime import datetime, timezone
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from investment_matrix import AGENTS, MARKET_PROFILES
from investment_training import run_investment_matrix_training
from market_data_feed import SYMBOLS

root=Path("artifacts/market-observation")
records=[]; summaries=[]
for p in sorted(root.glob("segment-*.jsonl")):
    with p.open(encoding="utf-8") as stream:
        for line in stream:
            if line.strip(): records.append(json.loads(line))
for p in sorted(root.glob("segment-*-summary.json")):
    summaries.append(json.loads(p.read_text(encoding="utf-8")))

current_records=list(records)
prior_report_path=Path("artifacts/prior-run/24-hour-market-report.json")
prior_records=[]
prior_run_loaded=False
if prior_report_path.exists():
    try:
        prior_report=json.loads(prior_report_path.read_text(encoding="utf-8"))
        prior_records=[row for row in prior_report.get("raw_observations",[]) if isinstance(row,dict)]
        prior_run_loaded=bool(prior_records)
    except (OSError, ValueError, TypeError):
        prior_records=[]
        prior_run_loaded=False

records=prior_records+current_records
valid=[r for r in records if "price" in r]
current_valid=[r for r in current_records if "price" in r]
by_symbol={}
for record in valid:
    by_symbol.setdefault(record["symbol"],[]).append(record)

def market_stats(rows):
    rows=sorted(rows,key=lambda item:item["observed_at"])
    prices=[float(row["price"]) for row in rows]
    changes=[prices[i]/prices[i-1]-1 for i in range(1,len(prices)) if prices[i-1]>0]
    peak=prices[0]; max_drawdown=0.0
    for price in prices:
        peak=max(peak,price)
        if peak>0: max_drawdown=min(max_drawdown,price/peak-1)
    mean=sum(changes)/len(changes) if changes else 0.0
    variance=sum((value-mean)**2 for value in changes)/max(1,len(changes)-1)
    first,last=rows[0],rows[-1]
    return {
        "first_observed_price":prices[0],"last_observed_price":prices[-1],
        "observed_change_fraction":prices[-1]/prices[0]-1 if prices[0] else None,
        "sample_return_volatility_fraction":sqrt(variance),
        "maximum_observed_peak_to_trough_drawdown_fraction":max_drawdown,
        "observed_high":max(prices),"observed_low":min(prices),
        "positive_intervals":sum(1 for value in changes if value>0),
        "negative_intervals":sum(1 for value in changes if value<0),
        "observations":len(rows),"first_observed_at":first["observed_at"],
        "last_observed_at":last["observed_at"],"provider":last["provider"],
        "market_timestamps":[first.get("market_timestamp"),last.get("market_timestamp")]
    }

performance={symbol:market_stats(rows) for symbol,rows in by_symbol.items()}
reference_history={}
for symbol, market_choice in SYMBOLS.items():
    rows=sorted(by_symbol.get(symbol,[]),key=lambda item:item["observed_at"])
    bars=[{"timestamp":row["market_timestamp"],"close":row["price"]} for row in rows]
    dedup={bar["timestamp"]:bar for bar in bars}
    ordered=[dedup[key] for key in sorted(dedup)]
    if len(ordered)>=3:
        reference_history[market_choice]=ordered

matrix_training=None
if reference_history:
    matrix_training=run_investment_matrix_training(
        reference_history=reference_history,
        periods=max(3,min(10000,max(len(v) for v in reference_history.values()))),
        starting_virtual_cash=10000.0,
        seed=20261205
    )

agent_reference_map=[]
for agent in AGENTS:
    profile=MARKET_PROFILES[agent["market_choice"]]
    agent_reference_map.append({
        "agent_id":agent["agent_id"],"agent_name":agent["name"],
        "market_choice":agent["market_choice"],"reference_symbol":profile["reference_symbol"],
        "market_observations_available":profile["reference_symbol"] in performance,
        "role_mandate":agent["mandate"],"assigned_function":"oversight_only" if agent["strategy"] is None else "research_paper_simulation"
    })

report={
    "report_type":"greenco_24h_reference_observation_and_matrix_paper_analysis",
    "compiled_at":datetime.now(timezone.utc).isoformat(),
    "target_observation_seconds":86400,
    "segments":summaries,"segment_count":len(summaries),
    "cumulative_observation_seconds":sum(item.get("elapsed_seconds",0) for item in summaries),
    "current_run_market_quote_records":len(current_valid),
    "prior_run_market_quote_records":len([r for r in prior_records if "price" in r]),
    "prior_run_reference_loaded":prior_run_loaded,
    "market_quote_records":len(valid),
    "data_gap_records":sum(1 for item in records if "error" in item),
    "performance_by_symbol":performance,"matrix_agent_reference_map":agent_reference_map,
    "matrix_paper_training":matrix_training,
    "reference_history_market_choices":sorted(reference_history),
    "raw_observations":records,
    "limitations":[
        "Quotes are provider snapshots and may be delayed, sparse, or unavailable.",
        "Markets may be closed during portions of the observation period; unchanged or absent quotes are not simulated returns.",
        "Virtual strategy results use transformed observed reference returns, not tradable live prices.",
        "The volatility and drawdown measures are descriptive statistics over sampled observations, not validated risk forecasts.",
        "The second-run training set includes prior-run observations when the prior artifact is available.",
        "Provider availability, latency, and commercial redistribution rights require separate review."
    ],
    "live_trading":False,"broker_connected":False,"customer_funds_access":False
}
root.mkdir(parents=True,exist_ok=True)
(root/"24-hour-market-report.json").write_text(json.dumps(report,indent=2),encoding="utf-8")
print(json.dumps({key:value for key,value in report.items() if key!="raw_observations"},indent=2))
