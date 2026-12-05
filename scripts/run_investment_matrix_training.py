"""Execute one reproducible, synthetic Investment Matrix training session."""
import argparse
import json
import sys
from pathlib import Path as _Path
sys.path.insert(0, str(_Path(__file__).resolve().parents[1]))
from datetime import datetime, timezone
from pathlib import Path
from investment_training import run_investment_matrix_training

def main():
    parser=argparse.ArgumentParser()
    parser.add_argument("--output",default="artifacts/investment-matrix/latest.json")
    parser.add_argument("--periods",type=int,default=252)
    parser.add_argument("--seed",type=int,default=20261203)
    args=parser.parse_args()
    result=run_investment_matrix_training(periods=args.periods,seed=args.seed)
    result["generated_at_utc"]=datetime.now(timezone.utc).isoformat()
    target=Path(args.output)
    target.parent.mkdir(parents=True,exist_ok=True)
    target.write_text(json.dumps(result,indent=2,sort_keys=True)+"\\n",encoding="utf-8")
    print(json.dumps({"output":str(target),"agent_count":result["agent_count"],"mode":result["mode"],"live_order_execution":result["live_order_execution"]},indent=2))

if __name__=="__main__":
    main()
