# GreenCo Funding & Markets — Product and Safety Specification

## Purpose
Provide a customer-facing discovery and planning environment connecting market research, manually customer-directed investing, controlled AI strategy research/testing, and funding plans for customer-owned product creation.

## Four separate activities
1. **General market information:** educational research, public data, market categories and source-linked summaries. Do not present general information as personalized recommendations.
2. **Customer-directed investing:** any future order placement or brokerage connectivity is performed only through an appropriately authorized provider, with required customer eligibility, disclosures, account permissions and legal review. GreenCo must not take custody or transmit orders before this pathway is approved.
3. **AI strategy research:** internal research, historical backtesting and forward paper trading. Strategy labels must distinguish experimental, failed, paper-tested, independently reviewed and live-authorized. No return guarantees.
4. **Product creation funding:** customer-owned project budget planning, milestone allocations, invoice/receipt records and approved project expenses. Keep this separate from securities, commodities and third-party venture investments.

## AI strategy validation gates
- Hypothesis, model/strategy version, intended market/instrument and time horizon documented.
- Dataset provenance, license, point-in-time availability, timestamps and transformations recorded.
- Reproducible baseline and benchmark comparisons.
- Historical testing with holdout and walk-forward periods; controls against look-ahead, survivorship, leakage and overfitting.
- Realistic fees, spreads, slippage, market impact, liquidity, latency, rejected orders and tax assumptions as applicable.
- Forward paper-trading with immutable decisions and observed results.
- Risk measures include volatility, drawdown, tail loss, leverage, concentration, liquidity and exposure.
- Stress tests include regime shifts, gaps, outages, missing/corrupt data, model drift and emergency shutdown.
- Independent reviewer sign-off and conflicts disclosure before a strategy can advance.
- Any live strategy requires a separate regulatory, provider, legal, security and operational authorization process; test results alone do not authorize live deployment.
- Preserve failed strategies and results in the audit record; do not cherry-pick or delete unfavorable periods.
- Display sample size, period, benchmark, gross/net treatment, costs, assumptions, limitations and uncertainty with every performance display.

## Customer controls
- No automatic account linking, order execution, deposits, withdrawals, transfers or asset custody.
- Manual customer action remains external to GreenCo until approved provider integration is complete.
- AI strategy access is informational/simulation only unless a separately approved service is authorized.
- No pooled customer capital, investment clubs, funds, tokens, securities offerings, revenue-share investments or private venture investments without separate legal structuring and review.
- No guarantee of income, returns, principal preservation or profitability.
- Customers can revoke future optional permissions; retain legally required audit records.
- No use of customer financial data for cross-customer model training without explicit permission and privacy/legal review.

## Market coverage
Discovery taxonomy may include listed equity, funds/ETFs, fixed income, commodities, FX, digital assets, rates/macro indicators, real estate/real assets and private business opportunities. Country, asset, provider and customer eligibility restrictions must be explicit. "All markets" means broad discovery taxonomy, not universal trading availability.

## Project funding ledger
- Each budget linked to customer, project, product ID, agreement version and currency.
- Separate approved budget, committed amount, paid amount, refunds, remaining amount and forecast.
- Each expenditure linked to milestone, invoice/receipt, provider transaction confirmation and approver.
- Budget changes require customer approval and immutable event record.
- Product development revenue participation terms remain separate from investment return, interest, equity or profit-sharing.
- No GreenCo access to customer investment account balances or credentials by default.

## Regulatory gate
Before offering personalized securities advice, recommendations, compensated research, order routing, trade execution, custody, pooled investment, derivatives/commodity advice or fundraising:
- Obtain jurisdiction-specific counsel and written activity classification.
- Determine applicable SEC/state investment adviser, broker-dealer, exchange/ATS, FINRA, CFTC/CTA/CPO, money transmission, custody, commodities, digital asset, securities offering, crowdfunding, AML/KYC, sanctions, privacy, consumer-protection and tax obligations as applicable.
- Use appropriately registered/licensed entities and approved contracts where required.
- Confirm partner's permitted activities, jurisdictional coverage, customer eligibility, compensation model and supervisory obligations.
- Implement disclosures, conflicts, suitability/best-interest duties where applicable, complaint handling, records, cybersecurity and incident response.
- Obtain separate owner approval before enabling any live transaction path.

## Current implementation status
The website market page is a non-transactional prototype. No live prices, market data provider, broker connection, AI trading runtime, customer account link, deposits, withdrawals, orders, custody, pooling or fundraising is enabled. Payment and agent runtime feature flags remain disabled.
