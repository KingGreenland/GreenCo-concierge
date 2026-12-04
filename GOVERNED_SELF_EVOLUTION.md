# GreenCo Governed Self-Evolution

**Status:** implementation scaffold; proposal validation is code-backed, but persistent proposal storage, UI, isolated code execution, and deployment automation are not active.

## Governed improvement loop

1. Collect only consented feedback, operational quality metrics, defects, and support signals.
2. Produce a proposal containing the problem, evidence, affected areas, risk, proposed change, required tests, and rollback plan.
3. Validate the proposal using `evolution_governance.py`.
4. Build changes only in an isolated branch or sandbox using least-privilege credentials and synthetic or explicitly authorized data.
5. Run unit, integration, regression, security, privacy, accessibility, abuse, and performance checks appropriate to the change.
6. Require a distinct human approver for sensitive, non-low-risk, or irreversible changes.
7. Permit a low-risk canary only when the change is reversible, all tests pass, monitoring and rollback are verified, and the owner has explicitly pre-authorized that narrowly defined class of change.
8. Monitor outcomes, record the release, and roll back when acceptance criteria fail.

## Protected areas

The following always require explicit human approval and may not be auto-released: authentication, authorization, permissions, security, privacy, moderation, finance, payments, legal terms, intellectual property, data retention, secrets, production release controls, and safety.

Agents cannot approve their own proposals, grant themselves permissions, change their own limits, disable safeguards, rewrite audit history, access unrelated customer data, or execute purchases, payouts, trades, contracts, or other value-bearing actions.

## Implemented in this change

- Strict proposal validation and bounded evidence/test lists.
- Derived approval requirements based on affected areas, risk, and reversibility.
- Separation between proposal author and approver.
- Approval blocked until required tests pass.
- Canary eligibility requires a prior approval, low risk, reversibility, passing tests, monitoring, verified rollback, and owner pre-authorization.
- Sensitive areas are categorically excluded from automatic canary release.

## Not yet implemented

- Database-backed proposal and immutable audit-event storage.
- Feedback collection and consent controls.
- Admin proposal review UI and notifications.
- Isolated sandbox/code execution and artifact storage.
- Automated CI orchestration, staging deployment, canary metrics, and rollback execution.
- Dedicated Tier 2 identity/MFA and production release integration.

Until those pieces are built and independently tested, this is a tested governance library, not an autonomous self-modifying production agent. No model provider or paid API is called by this module.
