"""Deterministic virtual market builder.

When reference OHLCV bars are supplied, the scenario mirrors their close-to-close return
sequence with configurable volatility scaling and a virtual starting price. It does not
fetch quotes or imply that transformed prices are tradable. Without reference bars it
creates an explicitly synthetic geometric random-walk scenario.
"""
from __future__ import annotations
import hashlib
import random
from math import exp, isfinite, log, sqrt

class VirtualMarketError(ValueError):
    pass

def _valid_reference_bars(bars):
    if not isinstance(bars,(list,tuple)) or len(bars)<3 or len(bars)>10000:
        raise VirtualMarketError("Provide between 3 and 10000 reference OHLCV bars.")
    closes=[]
    timestamps=[]
    previous=None
    for i,bar in enumerate(bars):
        if not isinstance(bar,dict):
            raise VirtualMarketError(f"Reference bar {i} must be an object.")
        try: close=float(bar["close"])
        except (KeyError,TypeError,ValueError): raise VirtualMarketError(f"Reference bar {i} has no valid close.") from None
        if not isfinite(close) or close<=0: raise VirtualMarketError("Reference closes must be finite and positive.")
        stamp=str(bar.get("timestamp",i))
        if previous is not None and stamp<=previous: raise VirtualMarketError("Reference timestamps must increase.")
        previous=stamp
        timestamps.append(stamp); closes.append(close)
    return timestamps,closes

def build_virtual_market(*, market_id, reference_symbol, reference_bars=None,
                         periods=252, starting_price=100.0, volatility_multiplier=1.0,
                         drift_multiplier=1.0, seed=None):
    """Build an isolated, reproducible market path for one agent's selected profile."""
    market_id=str(market_id or "").strip()
    reference_symbol=str(reference_symbol or "SYNTHETIC").strip().upper()
    if not market_id: raise VirtualMarketError("market_id is required.")
    try:
        starting_price=float(starting_price); volatility_multiplier=float(volatility_multiplier); drift_multiplier=float(drift_multiplier)
        periods=int(periods)
    except (TypeError,ValueError): raise VirtualMarketError("Invalid virtual market parameters.") from None
    if not isfinite(starting_price) or starting_price<=0 or not 3<=periods<=10000:
        raise VirtualMarketError("starting_price must be positive and periods between 3 and 10000.")
    if not isfinite(volatility_multiplier) or not 0<=volatility_multiplier<=5 or not isfinite(drift_multiplier) or not 0<=drift_multiplier<=3:
        raise VirtualMarketError("Scenario multipliers are outside safe supported bounds.")
    if seed is None: seed=int.from_bytes(hashlib.sha256(market_id.encode()).digest()[:8],"big")
    rng=random.Random(int(seed))
    bars=[]
    if reference_bars is not None:
        stamps,closes=_valid_reference_bars(reference_bars)
        returns=[log(closes[i]/closes[i-1]) for i in range(1,len(closes))]
        if not returns: raise VirtualMarketError("Reference series has no returns.")
        scaled=[r*volatility_multiplier*drift_multiplier for r in returns]
        # Centered volatility component is added separately so drift can be damped
        # without changing the source series' volatility characteristics.
        mean_return=sum(returns)/len(returns)
        scaled=[(r-mean_return)*volatility_multiplier + mean_return*drift_multiplier for r in returns]
        price=starting_price
        bars.append({"timestamp":stamps[0],"open":price,"high":price,"low":price,"close":price,"volume":0})
        for i,r in enumerate(scaled,1):
            next_price=price*exp(r)
            hi=max(price,next_price); lo=min(price,next_price)
            bars.append({"timestamp":stamps[i],"open":price,"high":hi,"low":lo,"close":next_price,"volume":0})
            price=next_price
        provenance="transformed_user_supplied_reference_history"
        source_count=len(closes)
    else:
        price=starting_price
        bars.append({"timestamp":"SIM-0000","open":price,"high":price,"low":price,"close":price,"volume":0})
        for i in range(1,periods):
            shock=rng.gauss(0.0002*drift_multiplier,0.012*volatility_multiplier)
            next_price=price*exp(shock)
            bars.append({"timestamp":f"SIM-{i:04d}","open":price,"high":max(price,next_price),"low":min(price,next_price),"close":next_price,"volume":0})
            price=next_price
        provenance="synthetic_random_walk_no_live_market_data"
        source_count=0
    return {"market_id":market_id,"reference_symbol":reference_symbol,"mode":"virtual_only",
            "provenance":provenance,"reference_observations":source_count,"seed":int(seed),
            "starting_price":starting_price,"volatility_multiplier":volatility_multiplier,
            "drift_multiplier":drift_multiplier,"bars":bars,
            "is_live_quote":False,"is_tradable":False}
