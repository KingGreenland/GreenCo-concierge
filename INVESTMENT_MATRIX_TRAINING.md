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

## Real-world execution-cost model

The matrix now applies an itemized cost schedule to each simulated order and to the buy-and-hold comparison. Costs are deducted from simulated cash/equity before strategy performance is reported.

Included cost components:
- Broker commission: percentage, per-share, minimum-per-order and fixed ticket charges.
- Bid/ask spread: charged as half the quoted full spread on each execution.
- Slippage: an additional adverse execution allowance per order.
- US listed-equity sell-side regulatory pass-through estimates: SEC Section 31 at 0.206 basis points of covered sale value from April 4, 2026, and FINRA Trading Activity Fee at $0.000195/share, capped at $9.79 per covered trade.
- Transfer/withdrawal charges: one configurable account withdrawal at the end of the simulated run.

Asset presets are illustrative rather than universal: US listed equities assume zero broker commission plus spread/slippage and the cited sell-side pass-throughs; an alternate IBKR Pro tiered example uses $0.0035/share with a $0.35 minimum; FX uses an assumed spread/slippage allowance; digital assets use an illustrative low-volume taker rate of 60 bps plus spread/slippage and a $10 placeholder withdrawal/network fee. The digital-asset provider's maker/taker schedule varies by tier and product. ACH ($0), domestic wire ($25), and crypto network ($10) are exposed as configurable transfer scenarios; the latter two are placeholders, not a claim about any particular bank or blockchain.

**Important:** spread, slippage, FX, cross-asset and transfer assumptions are stress-test inputs, not verified executable quotes. Actual charges depend on broker, account tier, venue, order type, instrument, route, jurisdiction, transfer method and network conditions. For a real broker-specific simulation, replace the preset with the exact fee schedule and actual spread/slippage observations. Fees that do not apply to a particular instrument or sale should be set to zero. The 24-hour market observation itself does not validate fee assumptions or guarantee future results.

Every agent report now includes its cost model, itemized costs, gross equity before transfer, transfer deduction and net ending equity. Buy-and-hold benchmarks receive the same entry, exit and transfer treatment so comparisons are like-for-like.
