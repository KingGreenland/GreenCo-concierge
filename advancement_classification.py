"""Performance-earned advancement classifications for GreenCo workers.

Ranks are governance classifications, not runtime identities or permissions.
The named ladder is the investment-agent track; other specialties inherit the
evidence, review, and authority safeguards without being mislabeled as
investment agents.
"""
from __future__ import annotations

ADVANCEMENT_POLICY_ID = "greenco-performance-advancement-v1"

INVESTMENT_ADVANCEMENT_RANKS = (
    "Observer",
    "Analyst",
    "Strategist",
    "Senior Strategist",
    "Lead Investment Agent",
    "Principal Agent",
)

ADVANCEMENT_EVIDENCE_CRITERIA = (
    "sustained_verified_performance",
    "net_profitability_where_applicable",
    "consistency_across_review_periods",
    "risk_management_and_limit_adherence",
    "forecast_accuracy",
    "research_contribution",
    "collaboration_and_handoff_quality",
    "integrity_and_audit_completeness",
)

ADVANCEMENT_GOVERNANCE_RULES = (
    "new_investment_agents_start_as_observer",
    "advancement_requires_sustained_verified_evidence_and_human_review",
    "no_automatic_promotion_from_single_result_or_unverified_claim",
    "rank_does_not_expand_tools_permissions_spending_limits_or_approval_authority",
    "losses_or_risk_breaches_trigger_protection_and_review_not_reward",
    "delegated_responsibility_must_remain_within_the_agent_mandate",
    "preserve_evidence_decisions_and_rank_history_in_the_audit_record",
    "non_investment_specialists_use_the_governance_rules_without_inheriting_investment_titles",
)

def advancement_policy_as_dict() -> dict:
    """Return a JSON-serializable build-time advancement policy."""
    return {
        "policy_id": ADVANCEMENT_POLICY_ID,
        "investment_agent_rank_ladder": list(INVESTMENT_ADVANCEMENT_RANKS),
        "evidence_criteria": list(ADVANCEMENT_EVIDENCE_CRITERIA),
        "governance_rules": list(ADVANCEMENT_GOVERNANCE_RULES),
        "promotion_mode": "evidence_based_human_review_required",
        "automatic_permission_escalation": False,
        "runtime_status": "policy_and_review_workflow_source_implemented_runtime_unverified",
    }
