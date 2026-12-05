# GreenCo Master Concierge Financial Matrix Oversight

## Purpose
The Master Concierge supervisory layer reviews the financial-agent matrix before results are accepted. It is a deterministic control/audit component, not a claim that an independent language-model agent is currently running or communicating.

## Responsibilities
- Enforce the Market Observer and Risk Supervisor as non-trading roles.
- Verify every research agent remains paper-only and every simulated trade is marked simulated.
- Require cost-adjusted passive benchmarks.
- Flag drawdown-stop events, material cost drag, missing data-quality evidence and benchmark underperformance.
- Produce evidence-linked evolution recommendations for walk-forward and out-of-sample testing.
- Preserve no-live-execution, no-brokerage, no-customer-funds boundaries.

## Evolution rules
1. The concierge may identify defects and prepare isolated code/test changes on the feature branch.
2. Each proposed change must include a rationale, tests and rollback path.
3. Protected areas (security, credentials, privacy, payments, permissions, financial execution and production release) remain approval-gated.
4. A single 24-hour run cannot justify automatic strategy parameter tuning. Candidate changes require separate training/validation periods and untouched out-of-sample evaluation.
5. Passing tests authorize only the tested isolated build. They do not authorize production deployment or live trading.

## Current implementation
The investment_supervisor.py module supplies the audit. investment_training.py attaches its output to every matrix training result. Unit tests inject a role-boundary violation and missing benchmark to verify that the audit blocks acceptance.
