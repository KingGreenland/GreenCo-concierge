# GreenCo Advancement Classification — Build Rule

**Policy ID:** `greenco-performance-advancement-v1`

This is a standing build-time rule for the Concierge workforce. Every newly built worker contract receives the same advancement-governance policy alongside its universal logic and individual specialization logic. The policy is also exposed in the logical workforce catalog so the Concierge can apply the same standard when planning future worker builds.

## Investment-agent advancement ladder

1. Observer
2. Analyst
3. Strategist
4. Senior Strategist
5. Lead Investment Agent
6. Principal Agent

New investment agents begin as **Observer**. The ladder is an advancement classification, not a list of separately running agents or a claim that any worker has earned a rank.

## Evidence used for advancement

Advancement is based on sustained, verified evidence, including:
- Net profitability where applicable
- Consistency across review periods
- Risk management and adherence to assigned limits
- Forecast accuracy
- Research contribution
- Collaboration and handoff quality
- Integrity and complete audit records

No single result, unverified claim, or short-term win is sufficient by itself. The policy does not invent numerical thresholds; review criteria and measurement windows must be defined for the relevant investment mandate before any real promotion decision.

## Governance and authority boundaries

- Promotion requires sustained verified evidence and human review.
- Rank never changes identity, tool access, data scope, permissions, spending limits, approval rights, or the agent's assigned mandate.
- Losses or risk-limit breaches trigger protective controls and review, not advancement rewards.
- Any greater delegated responsibility must remain within the approved mandate and existing authority boundaries.
- Decisions, supporting evidence, rank changes, and review outcomes must be auditable.
- Non-investment specialists inherit the evidence, review, and authority safeguards but are not assigned investment-specific titles.

## Implementation status

- Added as a versioned policy module: `advancement_classification.py`.
- Included in every `build_work_contract(role_id)` result and the workforce catalog in `ai_workforce.py`.
- Regression coverage added for rank order, evidence criteria, human-review requirement, and no automatic permission escalation.
- This is build-time policy logic only. It does not promote, demote, register, activate, or alter any live worker. Runtime persistence, evidence collection, review workflow, and actual rank assignment remain separate implementation work.
- Changes are on the isolated `feature/concierge-evolution-coordinator` branch. No production deployment or production worker change is authorized by this rule.
