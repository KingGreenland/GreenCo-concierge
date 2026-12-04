# Optional AI Autonomous Investing

Status: governance foundation staged; no broker connection, live trading, customer-funds access or execution is active.

## Product experience
Offer three explicit modes:
- **Off** — default; no autonomous investing.
- **Autonomous paper trading** — AI researches and runs simulated strategies, tracks performance and produces reports with simulated funds.
- **Live autonomous investing** — future, separately activated service. Only after legal/provider eligibility, customer identity and account checks, signed terms, explicit consent and release review.

Live mode must never be silently enabled by using the Concierge, accepting general website terms, or enabling paper trading. Customer must separately choose the mode, review the strategy mandate and limits, accept disclosures, and be able to pause, revoke and close the authorization.

## User-defined mandate
Before any future live activation, collect and confirm:
- Account owner and eligible jurisdiction.
- Approved brokerage/custody provider and account.
- Permitted asset classes, instruments and markets.
- Maximum position size, order size, daily loss and total drawdown.
- Whether margin, leverage, derivatives or short selling are allowed. Default all off.
- Rebalancing scope, trading hours, liquidity restrictions and excluded assets.
- Fees, conflicts, tax/currency risks, reporting frequency and withdrawal process.
- Emergency contacts, kill-switch behavior and revocation instructions.

Risk limits must be enforced server-side and independently of the AI model. The model must not be able to raise its own limits, add asset classes, change permissions or bypass the stop system.

## Required disclosures
Explain plainly that:
- The customer can lose some or all invested capital.
- AI predictions, gains, returns and results are not guaranteed.
- Past performance and simulated results do not guarantee future performance.
- Models can be wrong; markets can gap, become illiquid or behave unexpectedly.
- Fees, taxes, foreign-exchange movements, outages, broker failures and execution slippage can affect results.
- Autonomous actions may occur within the specific mandate the customer approved.
- The customer can pause or revoke authorization and must understand how positions and withdrawals are handled.

Disclosure acceptance is necessary but not sufficient. It does not waive legal duties or replace eligibility, suitability where applicable, provider approval, customer-funds safeguards or operational controls.

## Live release gates
Require all of:
1. Explicit opt-in to live autonomous mode and separate confirmation.
2. Verified identity, account ownership and eligibility.
3. Jurisdiction-by-jurisdiction legal/regulatory clearance.
4. Approved broker/custodian and scoped API permissions.
5. Legally reviewed customer-funds custody, segregation/safeguarding and reconciliation.
6. Customer-specific risk policy, asset allowlist and immutable limits.
7. Independent out-of-sample strategy validation, stress testing and risk review.
8. Continuous monitoring, audit log, alerting, kill switch and incident response.
9. Transparent fees/conflicts and customer agreements.
10. Separate GreenCo platform-owner release authorization.

The software checklist returns only a readiness assessment. It never issues an execution token or enables orders. Actual live execution requires a separate reviewed broker integration and activation.

## Governance and model evolution
Bots and matrices may evolve through evidence, paper trials, reproducible validation and reviewed strategy releases. They may not self-authorize live capital, relax risk limits, change user mandates, or infer consent. Performance degradation, drift, missing data, provider outages, breached limits or model uncertainty should trigger safe pause and human review.

## Current implementation
autonomous_investing_governance.py provides fail-closed readiness evaluation for off, autonomous paper and future live modes. It has no broker or money-movement integration. tests/test_autonomous_investing_governance.py covers default-off behavior, paper/live separation, disclosure and risk gates. The module is not yet wired into app.py or the customer interface.
