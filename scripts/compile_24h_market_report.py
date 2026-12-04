"""Compile the four six-hour market observation segments into one audit report."""
import json
from pathlib import Path
from datetime import datetime, timezone
root=Path("artifacts/market-observation")
records=[]; summaries=[]
for p in sorted(root.glob("segment-*.jsonl")):
    with p.open(encoding="utf-8") as f:
        for line in f:
            if line.strip(): records.append(json.loads(line))
for p in sorted(root.glob("segment-*-summary.json")):
    summaries.append(json.loads(p.read_text(encoding="utf-8")))
valid=[r for r in records if "price" in r]
by_symbol={}
for r in valid: by_symbol.setdefault(r["symbol"],[]).append(r)
performance={}
for symbol, rows in by_symbol.items():
    rows.sort(key=lambda x:x["observed_at"])
    first,last=rows[0],rows[-1]
    performance[symbol]={"first_observed_price":first["price"],"last_observed_price":last["price"],
        "observed_change_fraction":last["price"]/first["price"]-1 if first["price"] else None,
        "observations":len(rows),"first_observed_at":first["observed_at"],"last_observed_at":last["observed_at"],
        "provider":last["provider"]}
report={"report_type":"greenco_24h_real_market_reference_observation","compiled_at":datetime.now(timezone.utc).isoformat(),
    "segments":summaries,"segment_count":len(summaries),"market_quote_records":len(valid),
    "data_gap_records":sum(1 for r in records if "error" in r),"performance_by_symbol":performance,
    "raw_observations":records,"limitations":["Quotes are provider snapshots and may be delayed or unavailable.",
    "Markets may be closed during portions of the 24-hour window; unchanged or absent quotes are not simulated returns.",
    "This is observation and paper research only, not a recommendation or forecast."],
    "live_trading":False,"broker_connected":False,"customer_funds_access":False}
root.mkdir(parents=True,exist_ok=True)
(root/"24-hour-market-report.json").write_text(json.dumps(report,indent=2),encoding="utf-8")
print(json.dumps({k:v for k,v in report.items() if k!="raw_observations"},indent=2))
