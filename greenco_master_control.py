"""Best-effort master Concierge control and coordination layer.

The master owns the user-facing response. Coordination is advisory and isolated:
errors never prevent the baseline Concierge from answering. This module does not
claim to execute work, activate child agents, spend funds, or change permissions.
"""
from __future__ import annotations

VERSION = "greenco-master-control/0.1.0"

from greenco_ai_self_reporting import track_activity

def self_report():
    """Report this component's own declared implementation and runtime state."""
    from greenco_ai_self_reporting import submit
    return submit(
        "greenco-master-control",
        operational_state="idle",
        evolution_state="evolving",
        implementation_state="partially_functional",
        current_location="greenco_master_control.py",
        current_activity="Loaded in the parent Concierge process; waiting for an invocation. This is not an independent worker.",
        evolution_notes="Creates advisory coordination packets and preserves master authority; specialist execution remains disabled.",
        evidence="Module import and self-report hook in feature branch feature/concierge-evolution-coordinator",
        registration={
            "ai_id": "greenco-master-control", "name": "GreenCo Master Control",
            "role": "Master Concierge coordination packet and authority-boundary layer", "working_as": "Builds advisory coordination packets for the Master Concierge while preserving its final response authority and preventing unauthorized execution.",
            "domain": "operations", "version": "greenco-master-control/0.1.0",
            "module_ref": "greenco_master_control.py", "capabilities": ["master_coordination","authority_boundaries","degraded_fallback"],
        },
    )
MAX_HISTORY = 10


@track_activity(
    "greenco-master-control",
    registration={
        "ai_id": "greenco-master-control", "name": "GreenCo Master Control",
        "role": "Master Concierge coordination packet and authority-boundary layer", "working_as": "Builds advisory coordination packets for the Master Concierge while preserving its final response authority and preventing unauthorized execution.",
        "domain": "operations", "version": "greenco-master-control/0.1.0",
        "module_ref": "greenco_master_control.py", "capabilities": ["master_coordination","authority_boundaries","degraded_fallback"],
    },
    working_as="Builds advisory coordination packets for the Master Concierge while preserving its final response authority and preventing unauthorized execution.",
    location="greenco_master_control.py",
)
def coordinate_chat(message, history=None):
    """Build an advisory coordination packet for the current master request."""
    history = history if isinstance(history, list) else []
    bounded = []
    for item in history[-MAX_HISTORY:]:
        if (isinstance(item, dict) and item.get("role") in {"user", "assistant"}
                and isinstance(item.get("content"), str)):
            bounded.append({
                "role": item["role"],
                "content": item["content"].strip()[:2000],
            })
    import concierge_coordination_ai
    package = concierge_coordination_ai.build_chat_package(
        message[:1200], bounded
    )
    access = package.get("conversation_ai_access", {})
    return {
        "status": package.get("status", "advisory_package_ready"),
        "version": VERSION,
        "package_id": package.get("package_id"),
        "integrity_sha256": package.get("integrity_sha256"),
        "evidence_summary": package.get("executive_brief", {}),
        "conversation_ai_access": {
            "enabled": bool(access.get("enabled")),
            "shared_context_turns": access.get("shared_context_turns", 0),
            "final_answer_authority": "master_concierge",
        },
        "master_controls": {
            "final_response_owner": "master_concierge",
            "coordinator_is_advisory": True,
            "specialist_execution": False,
            "external_actions": False,
            "spending": False,
            "permission_changes": False,
            "child_activation": False,
        },
        "next_stage": "master_review_and_explicit_work_order_if_needed",
    }


# Self-register immediately when this AI component is created/loaded.
try:
    self_report()
except Exception as _registration_error:
    print("GreenCo AI initial registration failed for greenco-master-control: %s" % type(_registration_error).__name__)
