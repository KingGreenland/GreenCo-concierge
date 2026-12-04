# GreenCo Investment Bot Research Fleet — Implementation Plan

## Purpose

Provide a modular research and simulation layer for the GreenCo investment area. The initial fleet is six coordinated roles:

| Level | Bot | Responsibility |
|---|---|---|
| 0 | Observer | Validate caller-supplied market bars and flag data-quality issues |
| 1 | Research Analyst | Calculate trend and volatility context |
| 2 | Strategy Analyst | Evaluate deterministic strategy rules |
| 3 | Portfolio Planner | Apply position and exposure limits in simulation |
| 4 | Paper Trader | Simulate long-only positions, costs and portfolio equity |
| 5 | Risk Supervisor | Monitor simulated drawdown and halt new simulated exposure |

## Initial strategies

- Simple moving-average crossover
- Price momentum
- Mean reversion

All strategies are research examples, not recommendations. They are deliberately long-only and single-instrument in this first implementation. The backtester uses only prior bars to calculate each signal and applies the resulting target to the current bar, avoiding use of future bars for the signal.

## Risk controls in the initial engine

- Maximum simulated position size is capped at 25% of simulated portfolio equity.
- Maximum drawdown stop is configurable up to 50%; once tripped, the simulation does not initiate new exposure.
- Fees and slippage are included as configurable basis-point assumptions.
- No leverage, short selling, margin, options, derivatives or borrowed funds.
- Input size and numeric values are bounded and validated.
- Every simulated fill is labeled `simulated_only`.

These are engineering defaults for testing, not owner-approved investment policy and not appropriate for every asset or market.

## Current implementation boundary

`investment_bots.py` provides deterministic backtesting over caller-supplied historical bars and a truthful subsystem capability report. It does not fetch market data, store customer portfolios, schedule continuously running bots, connect to a broker/custodian, access customer funds, convert currency, submit orders or move money.

## Next development phases

1. Add licensed commercial market data with source timestamps, stale-feed detection, corporate-action handling and provider-specific redistribution permissions.
2. Add tenant-isolated paper portfolios, durable audit records, idempotent simulation jobs and owner-visible monitoring.
3. Add benchmark comparison, walk-forward testing, out-of-sample validation, parameter sensitivity and realistic spreads/fees.
4. Add multi-asset allocation simulations, concentration limits, liquidity checks and portfolio-level risk metrics.
5. Add an independent risk-review service and owner-configurable limits.
6. Obtain qualified legal review of GreenCo's exact service model, jurisdictions, compensation and any personalized securities recommendations.
7. Only after provider/custodian approval, legal clearance, customer authorization and separate owner approval may a separately designed live-execution adapter even be considered. The paper-trading module must never silently become a live broker.

## Safety and release policy

The live-execution switch is not implemented. Funding-account verification is not permission to trade. A customer must separately authorize each investment instruction under any future approved design. The current investment funding rules remain separate from sales checkout, and this engine cannot read or debit any customer-funds account.

Backtest performance is historical simulation and does not predict future results. Do not advertise a simulated return as expected, guaranteed or achieved customer income.
