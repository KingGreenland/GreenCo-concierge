import clone_governance_coordinator as coordinator


def test_all_roles_route_only_to_clone_allowlist():
    for domain in ("general", "research", "planning", "conversation", "writing",
                   "software", "creation", "evolution", "creative", "video", "integration"):
        result = coordinator.route_request(domain)
        assert result["assigned_to_ai_id"] in coordinator.CLONE_AGENT_IDS
        assert result["dispatch_status"] == "not_dispatched"
        assert result["runtime_verified"] is False


def test_protected_actions_require_owner_approval():
    for domain in ("security", "payments", "billing", "identity", "permissions", "deployment"):
        assert coordinator.route_request(domain)["approval_required"] is True


def test_runtime_verification_requires_observed_allowlisted_presence():
    agent_id = "greenco-fix-coding-ai"
    assert coordinator.route_request("software")["runtime_verified"] is False
    assert coordinator.route_request("software", available_agent_ids={agent_id})["runtime_verified"] is True


def test_reasoning_summary_excludes_prompt_and_private_reasoning():
    result = coordinator.summarize_reasoning({
        "goal": "Build a writing system",
        "conclusion": "Use a shared language service",
        "evidence_count": 3,
        "assumptions": ["catalog is draft"],
        "unknowns": ["native review"],
        "next_step": "Add tests",
        "chain_of_thought": "must not be copied",
        "prompt": "private user prompt",
    })
    assert result["goal"] == "Build a writing system"
    assert result["private_chain_of_thought_stored"] is False
    assert result["full_user_prompt_stored"] is False
    assert "chain_of_thought" not in result
    assert "prompt" not in result


def test_reasoning_persistence_is_disabled_until_clone_database_is_verified(monkeypatch):
    monkeypatch.delenv("GREENCO_CLONE_REASONING_LOG_ENABLED", raising=False)
    monkeypatch.setenv("RENDER_SERVICE_ID", "")
    monkeypatch.setenv("GREENCO_CLONE_INTERNAL_MODE", "true")
    monkeypatch.setenv("GREENCO_CLONE_ID", coordinator.CLONE_SERVICE_ID)
    result = coordinator.persist_reasoning_summary(
        {"goal": "Test", "prompt": "private"}, 
        ai_id="greenco-reasoning-core",
        service_id=coordinator.greenco_runtime_identity.logical_service_id(),
    )
    assert result == {"recorded": False, "reason": "feature_gate_disabled"}


def test_reasoning_persistence_rejects_master_and_unknown_id(monkeypatch):
    monkeypatch.setenv("GREENCO_CLONE_REASONING_LOG_ENABLED", "true")
    monkeypatch.setenv("RENDER_SERVICE_ID", "")
    monkeypatch.setenv("GREENCO_CLONE_INTERNAL_MODE", "true")
    monkeypatch.setenv("GREENCO_CLONE_ID", coordinator.CLONE_SERVICE_ID)
    result = coordinator.persist_reasoning_summary(
        {"goal": "Test"},
        ai_id="greenco-master-control",
        service_id=coordinator.greenco_runtime_identity.logical_service_id(),
    )
    assert result == {"recorded": False, "reason": "outside_clone_allowlist"}


def test_member_support_routes_to_clone_conversation_agent():
    result = coordinator.route_request("member_support")
    assert result["assigned_to_ai_id"] == "greenco-conversation-ai"
    assert result["dispatch_status"] == "not_dispatched"


def test_legacy_master_coordination_api_is_blocked_in_clone(monkeypatch):
    import concierge_coordination_ai as legacy
    monkeypatch.setenv("RENDER_SERVICE_ID", "")
    monkeypatch.setenv("GREENCO_CLONE_INTERNAL_MODE", "true")
    monkeypatch.setenv("GREENCO_CLONE_ID", coordinator.CLONE_SERVICE_ID)
    try:
        legacy.list_packages()
    except legacy.CoordinationError as exc:
        assert "disabled in the Clone" in str(exc)
    else:
        raise AssertionError("Legacy Master coordination must not run inside Clone")
