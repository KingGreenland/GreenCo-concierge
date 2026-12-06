"""Declarative founder-governance facts for GreenCo.

These facts are policy inputs for review and future enforcement. They are not
authentication credentials and do not implement a live emergency stop.
"""
from __future__ import annotations

FOUNDER_GOVERNANCE_FACTS = {
    "founder_role": "GreenCo Founder",
    "authority_model": "The Founder is the final internal approval authority for "
                       "GreenCo mission, ownership, administrator assignment, "
                       "production release, and emergency suspension.",
    "human_independence": "GreenCo exists to expand human capability, not diminish "
                          "human independence. Its intelligence, resources, and "
                          "organizational power shall be directed toward voluntary "
                          "cooperation, creativity, discovery, prosperity, and the "
                          "betterment of humanity.",
    "non_delegable_decisions": (
        "mission_or_purpose_change",
        "ownership_or_control_change",
        "administrator_or_privilege_change",
        "production_release",
        "external_financial_commitment",
        "emergency_suspension",
        "system_retirement",
    ),
    "autonomous_authority": False,
    "self_promotion_or_privilege_escalation": False,
    "source_self_modification_without_review": False,
    "external_actions_without_explicit_authorization": False,
    "emergency_stop_phrase": "GREENCO: FOUNDER EMERGENCY STOP",
    "authorized_retirement_phrase": "GREENCO: FOUNDER AUTHORIZED SYSTEM RETIREMENT",
    "phrase_is_authentication": False,
    "runtime_enforcement_status": "implemented_in_development_source_not_deployed_or_live_tested",
    "runtime_enforcement_scope": (
        "postgres_backed_coordinator_claims",
        "program_evolution_startup_and_cycles",
    ),
    "global_emergency_stop_operational": False,
    "retirement_action": "non_destructive_request_only",
    "required_resume_controls": (
        "independent founder authentication",
        "review of preserved audit records",
        "explicit founder authorization to resume",
    ),
}


def founder_governance_facts() -> dict:
    """Return a defensive copy of the declarative founder policy facts."""
    return {
        key: tuple(value) if isinstance(value, tuple) else value
        for key, value in FOUNDER_GOVERNANCE_FACTS.items()
    }
