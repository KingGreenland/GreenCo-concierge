# Global Investment Intelligence Manager

## Mission

The GreenCo Investment Intelligence Manager is a separate supervisory AI service above the strategy bots. It coordinates trial intake, checks evidence quality, compares strategy performance, explains failed gates, and recommends advancement through research stages.

It is designed for an extensible global universe: equities, fixed income, funds/ETFs, foreign exchange, digital assets, commodities, indices and derivatives; three-letter currency identifiers; and country-scoped regulatory review. These identifiers make the data model extensible. They do not mean every market, instrument, currency pair, provider, or country is currently connected or legally available.

## Manager responsibilities

1. Collect strategy trial reports with market, instrument class, currency pair, jurisdiction, dataset size and source provenance.
2. Validate trial format and reject non-paper reports.
3. Evaluate return, drawdown, volatility, trade count, profit factor and minimum observation requirements.
4. Require documented data licensing, jurisdiction review, out-of-sample validation and independent risk review before recommending advancement.
5. Return a decision, recommended research stage, passed/failed gates and human-readable explanation.
6. Keep a structured record suitable for a future persistent, immutable experiment registry.
7. Provide explicit improvement recommendations tied to failed evaluation gates.

## Research advancement ladder

| Stage | Meaning |
|---|---|
| Sandbox | Initial strategy experiments and data-quality checks |
| Extended paper | Longer paper simulations and expanded market regimes |
| Shadow review | Independent comparison against benchmarks and out-of-sample evidence |
| Research approved | Eligible for owner-reviewed research release; not live trading approval |

Promotion is sequential. The current manager is a deterministic supervisory evaluation engine, not yet a generative/LLM-backed AI agent. It returns structured improvement recommendations and research-stage decisions based on supplied evidence. The current implementation does not persist trial history or autonomously rewrite a strategy. A separately permissioned AI reasoning layer, persistent experiment registry and human review workflow remain future integration work.

## Global-market controls

A market trial identifies:
- market identifier
- asset class
- base and quote currency
- country/jurisdiction
- data licensing evidence
- jurisdiction review status

The current code validates identifier formats only. It does not resolve a symbol against an exchange catalogue, fetch live quotes, validate legal availability, perform sanctions screening, calculate tax, or prove that a provider grants commercial display/redistribution rights. Those need dedicated adapters and reviewed country/provider records.

## API surface

- `GET /api/investment-intelligence-manager/status`
- `POST /api/investment-intelligence-manager/evaluate` — owner-authenticated; accepts one trial report and optional promotion policy.

The manager uses a paper-backtest report from the bot engine. Promotion thresholds are engineering defaults, not approved investment policy. They should be calibrated with out-of-sample tests and independent review before being used as a production gate.

## Authority boundary

The manager can recommend strategy-development promotions only. It cannot:
- provide personalized customer investment advice
- authorize live trading
- submit brokerage orders
- access or move customer funds
- open accounts or change allocations
- bypass customer consent, provider approval, jurisdiction restrictions or owner controls

A strategy that reaches `research_approved` is approved for further owner-reviewed research only. It is not cleared for live investing.
