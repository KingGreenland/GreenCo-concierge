# GreenCo Investment Matrix — Virtual Training

## Current operating mode
The matrix runs six independent research roles in isolated virtual markets. Each agent receives its own market profile, strategy assignment, reproducible seed, simulated cash balance and benchmark comparison. All results are simulation units only.

## Agent assignments
| Agent | Assignment | Selected scenario | Initial strategy |
|---|---|---|---|
| Market Observer | Data quality and provenance | Broad equity index proxy | Moving-average crossover |
| Equity Research Analyst | Equity trends and drawdowns | Large-cap equity proxy | Momentum |
| Macro Research Analyst | FX volatility study | EUR/USD proxy | Mean reversion |
| Commodity Research Analyst | Commodity-linked scenarios | Gold proxy | Moving-average crossover |
| Digital Asset Research Analyst | High-volatility scenario | Bitcoin proxy | Momentum |
| Risk Supervisor | Cross-asset stress | Stress-test profile | Mean reversion |

These are research scenario choices, not recommendations or actual holdings.

## How the mock market mirrors a real market
The engine accepts caller-supplied historical OHLCV bars. It transforms their return sequence to a virtual starting price and applies profile-specific volatility/drift scaling. It records the reference symbol, observation count and provenance. If no reference history is supplied, it creates a deterministic synthetic random walk and labels it as synthetic. It never claims generated prices are live or tradable.

No third-party market-data feed is connected. Data licensing and provider review are required before using external market histories in a commercial customer-facing feature.

## Training loop
1. Validate data provenance, timestamps and positive prices.
2. Create one isolated virtual market for each agent.
3. Run its assigned paper strategy with fixed conservative simulation limits.
4. Compare against a buy-and-hold virtual benchmark.
5. Record ending equity, return, costs, trade count, volatility and drawdown.
6. Risk Supervisor reviews divergence, drawdown and data-quality flags before any strategy is proposed for another test.

## Explicit boundaries
No broker, wallet, exchange, custody, deposit, withdrawal, live order, automatic money movement, always-on process or live market feed is implemented by this training layer. It does not provide personalized investment advice. Simulated results are not forecasts and do not guarantee future performance.
