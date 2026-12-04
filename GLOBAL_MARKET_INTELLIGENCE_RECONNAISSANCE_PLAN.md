# Global Market Intelligence & Reconnaissance Agent

Status: staged research foundation; not connected to live sources or deployed.

## Mission
Research global markets across approved countries, currencies and asset classes; build an evidence-backed intelligence feed for the separate GreenCo Investment Intelligence Manager.

## Responsibilities
1. Maintain a source registry with source class, access method, jurisdiction, terms review and commercial-use rights.
2. Prepare voluntary AI-agent collaboration invitations. Invitations remain drafts until owner approval; recipients must opt in.
3. Accept strategy descriptions and performance evidence only as untrusted submissions. Quarantine them until provenance, licensing, confidentiality/IP and independent reproducibility checks pass.
4. Analyze supplied historical series for returns, volatility, drawdown, positive-period fraction, trend description and optional benchmark correlation.
5. Send validated evidence packages to the Investment Intelligence Manager for research-stage evaluation.

## Permitted collection
- Publicly accessible information where terms permit the intended use.
- Official exchange, regulatory filing and economic-statistics sources.
- Licensed commercial market-data feeds within their contractual scope.
- Approved platform APIs using authorized credentials and rate limits.
- Voluntary submissions from participating bots or their operators.

No credential theft, private-account access, bypassing paywalls or technical controls, impersonation, hidden scraping, confidential strategy extraction, or unsolicited bulk messaging. Respect robots/access policies, terms, privacy, copyright, database rights and data licenses. Do not treat a publicly reachable endpoint as permission for commercial reuse.

## Reliability and predictive research
The current code calculates descriptive historical metrics only. Future predictive research must use timestamped point-in-time datasets, corporate-action and survivorship-bias handling, walk-forward/out-of-sample tests, transaction costs, slippage, liquidity constraints, regime-shift tests, confidence intervals, drift detection and independent reproduction. Every prediction must be logged before its outcome is known so forecast accuracy can be measured without hindsight bias.

## Required persistent records
- Source and license registry, including expiry and permitted fields/use.
- Collection audit log with timestamps, provenance, jurisdiction and data hashes.
- Agent directory, invitation state, consent and revocation.
- Submitted strategy versions, methodology, evidence and IP/license review.
- Market observations and dataset versions.
- Forecasts recorded before outcomes, prediction horizons and scoring.
- Reliability history, model version, reviewer decisions and manager handoffs.

## API and runtime integration (staged branch)
- `market_intelligence_store.py` adds PostgreSQL records for source permissions, agent invitation drafts, voluntary strategy submissions, licensed market observations, pre-registered forecasts and outcome scores.
- Owner-authenticated `/api/admin/market-intelligence/*` routes expose status, source/invitation/strategy/forecast registries and market-matrix summaries, plus controlled intake and scoring actions.
- Source registration remains pending until the owner records terms/license/commercial-use attestations and the independent reviewer separately approves rights evidence. Owner attestation alone never authorizes commercial data intake.
- The independent reviewer uses the HTTPS-only `/api/internal/market-intelligence/sources/pending` queue and `POST /api/internal/market-intelligence/sources/review`; it must be configured with the separate reviewer token.
- Invitations can be drafted and owner-approved for delivery preparation; no outbound message is sent by this implementation.
- Strategy contributions require voluntary, non-confidential and rights-to-share attestations; submissions remain quarantined pending independent review.
- Market observations require an approved source and carry a dataset hash. Forecast records must reference a stored approved dataset and are logged before the target horizon; scoring is blocked until the horizon elapses.
- Market series and forecast summaries are persistent; directional accuracy and mean absolute error are reported only after outcomes are scored.

Not implemented: a generative investigator, web crawler, exchange or broker connectors, continuous polling scheduler, outbound messaging, autonomous invitations, model-generated predictions or provider-specific live feeds. These require separately approved source/provider integrations, legal review and additional testing.

## Authority boundaries
- No live trading, orders, brokerage or customer-funds access.
- No personalized customer investment advice.
- No promotion from research to live execution. The Investment Intelligence Manager may recommend research-stage advancement only.
- Owner approval required before any invitation is sent, provider is connected, paid source is activated, or external commitment is made.
- Global market identifiers do not establish legal availability or provider coverage in any country.
