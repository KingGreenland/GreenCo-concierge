"""Clone-owned coordination policy and capability adoption layer.

This module replaces Master-bound authority assumptions with a Clone-scoped
coordination contract. It is deliberately side-effect free: it does not access
databases, dispatch work, activate workers, spend funds, or deploy code.
"""
from __future__ import annotations

from typing import Any

import greenco_runtime_identity

CLONE_SERVICE_ID = greenco_runtime_identity.CLONE_CONCIERGE_ID
CLONE_AGENT_IDS = frozenset({
    "greenco-concierge-evolution-test",
    "greenco-conversation-ai",
    "greenco-reasoning-core",
    "greenco-conversation-blend",
    "greenco-program-evolution-ai",
    "greenco-fix-coding-ai",
    "greenco-program-creation-ai",
    "greenco-librarian",
    "greenco-creator-agent",
    "greenco-video-evolution-ai",
    "greenco-integration-deployment-ai",
})

# Logical roles are capabilities, not claims that separate processes exist.
ROLE_CAPABILITIES = {
    "research": ("greenco-librarian", ("source_research", "evidence_synthesis")),
    "planning": ("greenco-reasoning-core", ("request_decomposition", "constraint_extraction")),
    "conversation": ("greenco-conversation-ai", ("intent_classification", "session_context")),
    "writing": ("greenco-conversation-blend", ("writing", "language_accessibility", "localization")),
    "software": ("greenco-fix-coding-ai", ("code_diagnostics", "code_repair_proposal")),
    "creation": ("greenco-program-creation-ai", ("program_planning", "supervised_source_generation")),
    "evolution": ("greenco-program-evolution-ai", ("observability", "improvement_proposals")),
    "creative": ("greenco-creator-agent", ("creative_workflows", "asset_planning")),
    "video": ("greenco-video-evolution-ai", ("video_analysis", "render_validation")),
    "integration": ("greenco-integration-deployment-ai", ("integration_review", "deployment_readiness")),
    "coordination": ("greenco-concierge-evolution-test", ("task_intake", "governed_routing", "clone_coordination", "owner_reporting")),
}

PROTECTED_DOMAINS = frozenset({
    "security", "legal", "payments", "billing", "identity", "permissions",
    "purchases", "deployment", "production_data", "credential_management",
})


def route_request(domain: str, *, available_agent_ids: set[str] | None = None) -> dict[str, Any]:
    """Return a Clone-only advisory route; never dispatch or infer worker liveness."""
    key = domain.strip().lower() if isinstance(domain, str) else "general"
    role_key = {
        "general": "coordination", "operations": "coordination",
        "research": "research", "knowledge": "research",
        "planning": "planning", "conversation": "conversation", "member_support": "conversation",
        "writing": "writing", "language": "writing",
        "software": "software", "programming": "software",
        "creation": "creation", "program_creation": "creation",
        "evolution": "evolution", "creative": "creative",
        "video": "video", "integration": "integration",
    }.get(key, "coordination")
    agent_id, capabilities = ROLE_CAPABILITIES[role_key]
    if agent_id not in CLONE_AGENT_IDS:
        raise RuntimeError("Coordinator selected an identity outside the Clone allowlist.")
    known = available_agent_ids if isinstance(available_agent_ids, set) else set()
    return {
        "owner": "greenco-concierge-evolution-test",
        "assigned_to_ai_id": agent_id,
        "required_capabilities": list(capabilities),
        "runtime_verified": agent_id in known,
        "dispatch_status": "not_dispatched",
        "approval_required": key in PROTECTED_DOMAINS,
        "authority": "Clone-owned; human owner retains protected-action approval",
    }


def summarize_reasoning(result: dict[str, Any]) -> dict[str, Any]:
    """Create a bounded human-readable memory record, excluding prompts/hidden reasoning."""
    if not isinstance(result, dict):
        raise TypeError("reasoning result must be a mapping")
    def clean(value: Any, limit: int = 240) -> str:
        if value is None:
            return ""
        if isinstance(value, (list, tuple)):
            value = "; ".join(str(item) for item in value[:8])
        elif not isinstance(value, str):
            value = str(value)
        return " ".join(value.split())[:limit]

    summary = {
        "goal": clean(result.get("goal")),
        "conclusion": clean(result.get("conclusion")),
        "evidence_count": max(0, min(int(result.get("evidence_count", 0) or 0), 10000)),
        "assumptions": clean(result.get("assumptions")),
        "unknowns": clean(result.get("unknowns")),
        "confidence_note": "Rule-based planning summary; not a validated probability.",
        "unresolved_items": clean(result.get("unresolved_items")),
        "next_step": clean(result.get("next_step")),
        "private_chain_of_thought_stored": False,
        "full_user_prompt_stored": False,
    }
    return {key: value for key, value in summary.items() if value != "" or key.endswith("_stored")}


def self_report():
    """Register the Clone's coordinator role under its existing Clone identity."""
    from greenco_ai_self_reporting import submit
    return submit(
        "greenco-concierge-evolution-test",
        operational_state="idle",
        evolution_state="evolving",
        implementation_state="partially_functional",
        current_location="clone_governance_coordinator.py",
        current_activity="Clone-owned governance and capability routing loaded; awaiting work.",
        evolution_notes="Routes advisory tasks only to the Clone allowlist; does not dispatch, spend, deploy, or change permissions.",
        evidence="Clone coordinator module self-report",
        registration={
            "ai_id": "greenco-concierge-evolution-test",
            "name": "GreenCo Clone Concierge and Coordinator",
            "role": "Clone-owned intake, governance, and specialist routing",
            "working_as": "Coordinates the Clone agent family under human approval boundaries.",
            "domain": "operations",
            "version": "clone-governance-coordinator/1.0.0",
            "module_ref": "clone_governance_coordinator.py",
            "capabilities": ["task_intake", "governed_routing", "owner_reporting"],
        },
    )


def persist_reasoning_summary(summary: dict[str, Any], *, ai_id: str, service_id: str) -> dict[str, Any]:
    """Persist only a sanitized summary when Clone runtime and explicit feature gate match.

    The feature gate remains off by default until the Clone database target is
    independently verified. No prompt text or hidden reasoning is accepted.
    """
    import os
    if (not greenco_runtime_identity.is_clone_runtime()
            or service_id != greenco_runtime_identity.logical_service_id()):
        return {"recorded": False, "reason": "not_clone_service"}
    if ai_id not in CLONE_AGENT_IDS:
        return {"recorded": False, "reason": "outside_clone_allowlist"}
    if os.environ.get("GREENCO_CLONE_REASONING_LOG_ENABLED", "").strip().lower() != "true":
        return {"recorded": False, "reason": "feature_gate_disabled"}
    safe_summary = summarize_reasoning(summary)
    from greenco_operational_log import record_event
    result = record_event(
        ai_id,
        "agent.reasoning_summary",
        metadata={"summary": safe_summary, "summary_version": "1.0"},
    )
    return {"recorded": bool(result.get("recorded")), "durable": bool(result.get("durable"))}
