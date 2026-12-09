"""Cross-training and collaboration policy for the isolated GreenCo Clone.

This module plans assignments only. It does not execute work, override leases,
or grant permissions. The durable work-order queue remains authoritative.
"""
from __future__ import annotations

AGENT_SKILLS = {
    "greenco-concierge-evolution-test": {"primary": {"intake", "work_decomposition", "coordination", "acceptance_verification"}, "support": {"requirements_analysis", "documentation", "testing_support", "handoff"}},
    "greenco-program-evolution-ai": {"primary": {"evolution_analysis", "regression_analysis", "reliability"}, "support": {"requirements_analysis", "testing_support", "documentation", "workflow_improvement"}},
    "greenco-fix-coding-ai": {"primary": {"code_diagnostics", "secure_coding", "repair_proposals"}, "support": {"software_design", "testing_support", "documentation", "data_quality"}},
    "greenco-program-creation-ai": {"primary": {"program_design", "program_scaffolding", "api_design"}, "support": {"software_design", "requirements_analysis", "testing_support", "documentation"}},
    "greenco-librarian": {"primary": {"knowledge_curation", "matrix_indexing", "provenance"}, "support": {"research_synthesis", "data_quality", "documentation", "language_support"}},
    "greenco-conversation-ai": {"primary": {"conversation_design", "language_support", "user_intent"}, "support": {"requirements_analysis", "documentation", "translation_support", "testing_support"}},
    "greenco-reasoning-core": {"primary": {"reasoning", "risk_analysis", "dependency_analysis"}, "support": {"requirements_analysis", "research_synthesis", "testing_support", "conflict_analysis"}},
    "greenco-conversation-blend": {"primary": {"context_synthesis", "knowledge_retrieval", "information_blending"}, "support": {"research_synthesis", "language_support", "documentation", "data_quality"}},
    "greenco-clone-control": {"primary": {"scope_governance", "permission_review", "policy_enforcement"}, "support": {"risk_analysis", "coordination", "audit_review", "requirements_analysis"}},
    "greenco-creator-agent": {"primary": {"product_design", "engineering_design", "workflow_design"}, "support": {"requirements_analysis", "research_synthesis", "testing_support", "documentation"}},
    "greenco-video-evolution-ai": {"primary": {"video_production", "media_quality", "storyboarding"}, "support": {"creative_review", "documentation", "language_support", "workflow_design"}},
    "greenco-integration-deployment-ai": {"primary": {"integration_design", "release_validation", "deployment_diagnostics"}, "support": {"api_design", "software_design", "testing_support", "security_review"}},
}
SHARED_FOUNDATION_SKILLS = frozenset({"requirements_analysis", "research_synthesis", "documentation", "testing_support", "data_quality", "handoff"})
VALID_STATES = frozenset({"idle", "ready", "busy", "offline", "degraded"})


class CrossTrainingError(ValueError):
    pass


def capability_profile(ai_id: str) -> dict:
    if ai_id not in AGENT_SKILLS:
        raise CrossTrainingError("AI is not registered in the active Clone roster.")
    item = AGENT_SKILLS[ai_id]
    return {
        "ai_id": ai_id,
        "primary_capabilities": sorted(item["primary"]),
        "support_capabilities": sorted(item["support"] | SHARED_FOUNDATION_SKILLS),
        "all_capabilities": sorted(item["primary"] | item["support"] | SHARED_FOUNDATION_SKILLS),
    }


def plan_collaboration(*, required_capabilities: list[str], agent_states: list[dict],
                       active_assignments: list[dict] | None = None, max_helpers: int = 2) -> dict:
    """Choose one lead and useful idle helpers; never preempt active work."""
    if not isinstance(required_capabilities, list) or not required_capabilities:
        raise CrossTrainingError("At least one required capability is needed.")
    if any(not isinstance(x, str) or not x.strip() for x in required_capabilities):
        raise CrossTrainingError("Required capabilities must be non-empty strings.")
    if isinstance(max_helpers, bool) or not isinstance(max_helpers, int) or not 0 <= max_helpers <= 8:
        raise CrossTrainingError("max_helpers must be an integer from 0 to 8.")

    required = set(required_capabilities)
    active_ids = {
        row.get("ai_id") for row in (active_assignments or [])
        if isinstance(row, dict) and row.get("ai_id")
        and row.get("status", "processing") in {"processing", "claimed", "active"}
    }
    seen, candidates, rejected = set(), [], []
    for row in agent_states:
        if not isinstance(row, dict):
            continue
        ai_id = row.get("ai_id")
        if ai_id in seen:
            rejected.append({"ai_id": ai_id, "reason": "duplicate_agent_entry"})
            continue
        seen.add(ai_id)
        if ai_id not in AGENT_SKILLS:
            rejected.append({"ai_id": ai_id, "reason": "not_in_active_clone_roster"})
            continue
        state = row.get("state", "offline")
        if state not in VALID_STATES:
            rejected.append({"ai_id": ai_id, "reason": "invalid_state"})
            continue
        if state not in {"idle", "ready"}:
            rejected.append({"ai_id": ai_id, "reason": "agent_not_available"})
            continue
        if row.get("active_work_order_id") or ai_id in active_ids:
            rejected.append({"ai_id": ai_id, "reason": "active_assignment_protected"})
            continue
        profile = capability_profile(ai_id)
        primary = set(profile["primary_capabilities"])
        skills = set(profile["all_capabilities"])
        matched = required & skills
        if not matched:
            rejected.append({"ai_id": ai_id, "reason": "no_required_capability_match"})
            continue
        candidates.append({
            "ai_id": ai_id, "state": state,
            "primary_match_count": len(required & primary),
            "matched_capabilities": matched,
        })

    candidates.sort(key=lambda x: (-x["primary_match_count"], -len(x["matched_capabilities"]),
                                   0 if x["state"] == "idle" else 1, x["ai_id"]))
    if not candidates:
        return {
            "status": "unassigned",
            "reason": "no_available_registered_agent_matches_required_capabilities",
            "required_capabilities": sorted(required), "lead_ai_id": None,
            "helper_ai_ids": [], "uncovered_capabilities": sorted(required),
            "rejected_agents": rejected, "execution_performed": False,
        }

    lead = candidates.pop(0)
    covered = set(lead["matched_capabilities"])
    helpers = []
    while candidates and len(helpers) < max_helpers and covered != required:
        best = max(candidates, key=lambda x: (
            len((required - covered) & x["matched_capabilities"]),
            x["primary_match_count"], x["ai_id"]))
        new_coverage = (required - covered) & best["matched_capabilities"]
        candidates.remove(best)
        if not new_coverage:
            continue
        helpers.append({"ai_id": best["ai_id"], "role": "cross_trained_helper",
                        "contributes": sorted(new_coverage)})
        covered.update(new_coverage)

    return {
        "status": "planned" if covered == required else "partial_coverage",
        "required_capabilities": sorted(required),
        "lead_ai_id": lead["ai_id"],
        "lead_role": "accountable_specialist" if lead["primary_match_count"] else "cross_trained_fallback_lead",
        "lead_contributes": sorted(lead["matched_capabilities"]),
        "helper_ai_ids": [x["ai_id"] for x in helpers], "helpers": helpers,
        "uncovered_capabilities": sorted(required - covered),
        "rejected_agents": rejected, "execution_performed": False,
        "authority_granted": False, "queue_enforcement_required": True,
    }
