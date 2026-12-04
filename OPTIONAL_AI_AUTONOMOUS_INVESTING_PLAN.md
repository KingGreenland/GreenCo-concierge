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

## Current implementation (staged branch)
- `autonomous_investing_governance.py` provides fail-closed mode and live-readiness evaluation. Live readiness never returns an execution authorization.
- `autonomous_investing_store.py` persists member-scoped mode, risk mandate, disclosure version/acceptance, paper run history, dataset hashes and audit events in PostgreSQL.
- `app.py` exposes member-authenticated endpoints: GET `/api/member/autonomous-investing`; POST `/api/member/autonomous-investing/mode`, `/disable`, and `/paper-run`; public capability status at `/api/autonomous-investing/status`.
- `funding.html` has a member control panel, explicit paper disclosures, risk-limit inputs, market-category allowlist, caller-supplied historical bars, run results and saved history.
- Paper engine supports long-only, single-instrument historical simulations with per-order, daily-loss and total-drawdown guards, estimated fees/slippage and simulated fills only.
- Paper results can be sent to the deterministic Investment Intelligence Manager for research-stage evaluation when market metadata is supplied. Data-license, jurisdiction, out-of-sample and independent-review gates remain false unless separately evidenced.
- Tests cover governance, member-store validation, paper limits and market-intelligence validation.

Not implemented: generative AI portfolio manager, licensed market feeds, continuous monitoring scheduler, portfolio allocation across instruments, asset-specific derivatives/futures mechanics, broker integration, live order execution, custody, customer-funds access, identity/KYC or legal/provider activation. This branch is not merged or deployed.


## Hardening pass — December 2026

- Risk fractions must be finite numeric values within their documented bounds; NaN and infinities are rejected.
- Asset allowlists must be explicit lists/tuples of supported identifiers, contain no duplicates and cannot be supplied as a string.
- Margin and short-selling controls must be explicit booleans and remain disabled in this paper-only implementation.
- Disclosure payloads must contain strings; malformed objects and unknown paper-disclosure identifiers are rejected.
- Member persistence rejects malformed modes and disclosure payloads before writing preferences or audit records.
- Independent market-source review is now a state-changing HTTPS POST operation with same-origin checking, a separate reviewer bearer credential, rate limiting and audit recording. GET no longer performs source-review mutations.
- Regression tests cover malformed risk policies, non-finite values, invalid disclosure payloads, and HTTP method/authentication boundaries.

## Remaining work before a true autonomous-investing beta

1. Connect a model-backed strategy reasoning service only after a provider, data handling terms, scoped credentials and prompt-injection controls are approved. The current bot/manager are deterministic, not a generative investment AI.
2. Add licensed market-data connectors after explicit approval of commercial rights, cost and jurisdiction coverage. The current system uses user-supplied bars and manually approved source intake.
3. Build a continuous, restart-safe scheduler with idempotent jobs, drift checks, stale-data detection, alerts and tested emergency pause. No continuous market monitoring is active.
4. Expand from single-instrument long-only simulations to portfolio-level allocation only after independent testing for correlations, liquidity, corporate actions, spreads, rejected orders, taxes and realistic execution assumptions.
5. Add walk-forward/out-of-sample datasets, stress tests, benchmark comparison and independent reproducibility evidence. A manager-stage label is not certification or a prediction of returns.
6. Complete deployment/database migration, backups, retention, monitoring and tenant-isolation testing on the actual hosted environment.
7. Keep live mode blocked until separate legal/provider approval, identity and eligibility checks, regulated broker/custodian integration, customer-funds safeguards, signed terms, customer mandate, independent risk review and explicit owner release are all completed.

No live broker, execution, custody, customer-funds access, paid data feed or spending is enabled by this hardening pass.
