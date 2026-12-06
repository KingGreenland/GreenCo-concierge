from founder_governance_facts import founder_governance_facts


def test_founder_is_final_internal_approval_authority():
    facts = founder_governance_facts()
    assert facts["founder_role"] == "GreenCo Founder"
    assert "final internal approval authority" in facts["authority_model"]
    assert "production_release" in facts["non_delegable_decisions"]
    assert "emergency_suspension" in facts["non_delegable_decisions"]


def test_emergency_phrases_are_not_authentication():
    facts = founder_governance_facts()
    assert facts["phrase_is_authentication"] is False
    assert facts["runtime_enforcement_status"] == "implemented_in_development_source_not_deployed_or_live_tested"
    assert "postgres_backed_coordinator_claims" in facts["runtime_enforcement_scope"]
    assert facts["global_emergency_stop_operational"] is False
    assert facts["retirement_action"] == "non_destructive_request_only"


def test_autonomous_privilege_escalation_and_external_actions_are_prohibited():
    facts = founder_governance_facts()
    assert facts["autonomous_authority"] is False
    assert facts["self_promotion_or_privilege_escalation"] is False
    assert facts["source_self_modification_without_review"] is False
    assert facts["external_actions_without_explicit_authorization"] is False
