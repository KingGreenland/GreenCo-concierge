"""Read-only Yahoo Finance chart-data adapter for the 24-hour paper observation."""
from __future__ import annotations
import json
import time
import urllib.parse
import urllib.request
from datetime import datetime, timezone

SYMBOLS = {
    "SPY": "broad_equity_index",
    "QQQ": "large_cap_equities",
    "EURUSD=X": "foreign_exchange",
    "GLD": "commodities",
    "BTC-USD": "digital_assets",
}

class MarketDataError(RuntimeError):
    pass

def fetch_quote(symbol: str, timeout: int = 15) -> dict:
    encoded = urllib.parse.quote(symbol, safe="")
    url = f"https://query1.finance.yahoo.com/v8/finance/chart/{encoded}?range=1d&interval=1m"
    request = urllib.request.Request(url, headers={"User-Agent": "GreenCoVirtualResearch/1.0"})
    try:
        with urllib.request.urlopen(request, timeout=timeout) as response:
            payload = json.loads(response.read().decode("utf-8"))
    except Exception as exc:
        raise MarketDataError(f"Market-data request failed for {symbol}: {type(exc).__name__}") from exc
    chart = payload.get("chart", {})
    if chart.get("error"):
        raise MarketDataError(f"Market-data provider returned an error for {symbol}.")
    results = chart.get("result") or []
    if not results:
        raise MarketDataError(f"No market data returned for {symbol}.")
    result = results[0]
    meta = result.get("meta", {})
    indicators = result.get("indicators", {}).get("quote", [{}])[0]
    closes = [float(x) for x in (indicators.get("close") or []) if x is not None]
    if not closes:
        price = meta.get("regularMarketPrice")
        if price is None:
            raise MarketDataError(f"No usable price returned for {symbol}.")
        closes = [float(price)]
    timestamp = meta.get("regularMarketTime")
    if timestamp is None:
        stamps = result.get("timestamp") or []
        timestamp = stamps[-1] if stamps else int(time.time())
    price = float(closes[-1])
    previous = meta.get("chartPreviousClose") or meta.get("previousClose")
    return {
        "observed_at": datetime.now(timezone.utc).isoformat(),
        "market_timestamp": datetime.fromtimestamp(int(timestamp), timezone.utc).isoformat(),
        "symbol": symbol,
        "market_choice": SYMBOLS[symbol],
        "price": price,
        "previous_close": float(previous) if previous is not None else None,
        "change_fraction": (price / float(previous) - 1.0) if previous else None,
        "provider": "Yahoo Finance chart endpoint",
        "source_type": "external_market_quote",
        "is_live_order": False,
    }
