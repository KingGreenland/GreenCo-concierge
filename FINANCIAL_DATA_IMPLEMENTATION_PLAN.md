# GreenCo Financial Data Implementation Plan
Updated: 2026-12-03

## Scope and operating boundary
This phase implements informational FX reference conversion and a fail-closed market-data adapter boundary. It does not implement brokerage, investment-account opening, custody, order routing, FX execution, wallet functionality, transfers, deposits, withdrawals, payment collection or payouts. No API key, paid plan, provider account, trade or transfer is authorized.

## Provider research and selection
### Currency conversion — Frankfurter v2 (selected for prototype)
- Public HTTPS API; no API key required; latest and historical reference rates.
- Use server-side calls, bounded cache, Decimal arithmetic, provider date/source labels, input validation and timeouts.
- Rates are indicative reference data, not executable retail quotes. Banks, card networks and remittance providers may apply spreads/fees. No transfer is initiated.
- Recheck current data-source terms, commercial reuse conditions and attribution before public commercial launch.

### Market data — provider-neutral adapter (not activated)
- Twelve Data: broad REST/WebSocket coverage and a free Basic tier, but its published individual Basic tier is for personal/internal use, not customer-facing public display. Commercial plans are separate and paid.
- Alpha Vantage: broad endpoints; published free usage is limited to 25 requests/day; real-time and 15-minute delayed US stock data are premium, and commercial use requires contacting sales.
- Decision: do not use personal/free credentials for GreenCo customer-facing market displays. Obtain written commercial licensing and redistribution terms before selecting a production provider.
- Evaluate US equities/ETFs, FX, crypto if later approved, history, WebSocket/SSE, timestamps/corrections, redistribution rights, per-user fees, exchange coverage, uptime, rate limits and termination/export rights.

## Charting
TradingView Lightweight Charts is a strong candidate for the chart layer (Apache 2.0 open source). It draws supplied data but does not provide market data, a feed, indicator calculations or a full watchlist interface. GreenCo must implement those parts and retain license notices. Do not assume TradingView Advanced Charts/Trading Platform libraries are freely available.

## Stages
1. FX reference converter: GET /api/finance/fx, Decimal calculations, source/date labels, timeout, validation, 6-hour server cache.
2. Market dashboard shell: quote cards, adjustable time range, chart series, persistent user watchlists, stale-data badges, source/time labels, reconnect state and tenant preferences.
3. Licensed market adapter: provider agreement, server-side credentials, cache/rate limits, WebSocket/SSE fanout, entitlement checks and redistribution approval.
4. Analysis/alerts: sourced factual summaries, configurable indicators, alert thresholds, provenance and confidence labels. Avoid personalized buy/sell/hold recommendations until qualified legal advice and required registration/authorization.
5. Investment-specific onboarding: informational interest/profile intake only until a qualified provider handles regulated identity verification, eligibility and account opening.
6. Paper research: reproducible backtests, walk-forward/out-of-sample tests, realistic costs, forward paper logs, risk metrics, independent review and hard live-trading kill switch.
7. Money movement remains disabled: no trading, FX execution, wallet, custody, deposits, withdrawals or transfers without legal/provider clearance, security assessment and explicit owner approval.

## Regulatory caution
SEC Investor.gov describes investment advisers broadly to include persons/firms who, for compensation, are in the business of providing securities advice or issuing securities analyses as a regular business. GreenCo needs qualified legal advice on its exact activities, compensation model and jurisdictions before offering personalized investment analysis/advice or account services.

## Acceptance criteria
- FX validates codes and amount; rejects NaN, infinity and oversized values.
- Uses Decimal, never float, for conversion calculations.
- Shows source and rate date; labels results non-executable.
- Provider errors fail safely without exposing upstream internals.
- Market data reports inactive unless configured and reviewed; it still does not claim streaming/live quotes until runtime validation exists.
- No brokerage, account, transaction, trading or money-movement capability is enabled.
