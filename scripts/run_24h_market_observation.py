"""Collect a six-hour segment of real-market reference observations; never trades."""
from __future__ import annotations
import argparse, json, signal, sys, time
from datetime import datetime, timezone
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from market_data_feed import SYMBOLS, fetch_quote, MarketDataError

STOP = False
def stop_signal(_signum, _frame):
    global STOP
    STOP = True

def main():
    parser=argparse.ArgumentParser()
    parser.add_argument("--duration-seconds",type=int,default=21600)
    parser.add_argument("--interval-seconds",type=int,default=60)
    parser.add_argument("--segment",type=int,required=True)
    parser.add_argument("--output",default="artifacts/market-observation")
    args=parser.parse_args()
    if not 60 <= args.interval_seconds <= 900 or not 60 <= args.duration_seconds <= 21600:
        raise SystemExit("Duration must be <= 6 hours and interval 60-900 seconds.")
    signal.signal(signal.SIGTERM,stop_signal)
    signal.signal(signal.SIGINT,stop_signal)
    out=Path(args.output); out.mkdir(parents=True,exist_ok=True)
    path=out/f"segment-{args.segment}.jsonl"
    start=time.monotonic(); deadline=start+args.duration_seconds
    observations=0; errors=0
    with path.open("a",encoding="utf-8") as stream:
        while time.monotonic()<deadline and not STOP:
            cycle=time.monotonic()
            for symbol in SYMBOLS:
                try:
                    record=fetch_quote(symbol)
                    record.update({"segment":args.segment,"mode":"read_only_market_observation"})
                    observations+=1
                except MarketDataError as exc:
                    record={"observed_at":datetime.now(timezone.utc).isoformat(),
                            "symbol":symbol,"segment":args.segment,"error":str(exc),
                            "source_type":"market_data_gap","mode":"read_only_market_observation"}
                    errors+=1
                stream.write(json.dumps(record,sort_keys=True)+"\n")
                stream.flush()
            remaining=args.interval_seconds-(time.monotonic()-cycle)
            if remaining>0 and not STOP:
                time.sleep(min(remaining,max(0,deadline-time.monotonic())))
    summary={"segment":args.segment,"started_at":datetime.fromtimestamp(time.time()-(time.monotonic()-start),timezone.utc).isoformat(),
             "finished_at":datetime.now(timezone.utc).isoformat(),"elapsed_seconds":round(time.monotonic()-start,2),
             "observations":observations,"data_gaps":errors,"symbols":list(SYMBOLS),
             "live_trading":False,"broker_connected":False,"customer_funds_access":False}
    (out/f"segment-{args.segment}-summary.json").write_text(json.dumps(summary,indent=2),encoding="utf-8")
    print(json.dumps(summary))
if __name__=="__main__": main()
