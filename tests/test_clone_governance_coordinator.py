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
