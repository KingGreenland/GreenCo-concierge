"""Clone-owned Concierge control plane.

This module replaces the Master Control dependency in the evolution-test clone.
It provides local reasoning and advisory coordination only. It does not grant
permissions, execute code, spend money, deploy, or call the Master Concierge.
"""
from __future__ import annotations

import os
from typing import Any

VERSION = "greenco-clone-control/0.2.0"
AI_ID = "greenco-clone-control"
OWNER_AI_ID = "greenco-concierge-evolution-test"


def self_report() -> dict:
    from greenco_ai_self_reporting import submit
    return submit(
        AI_ID,
        operational_state="available",
        evolution_state="evolving",
        implementation_state="partially_functional",
        current_location="greenco_clone_control.py",
        current_activity="Providing clone-owned deterministic reasoning and advisory coordination.",
        evolution_notes="Clone control is isolated from Master Control; assignment dispatch remains gated until clone queue scope and worker are runtime-verified.",
        evidence="Clone-owned control plane module and explicit Master-disconnection checks.",
        registration={
            "ai_id": AI_ID,
            "name": "GreenCo Clone Control",
            "role": "Clone Concierge coordination, owner-boundary enforcement, and advisory planning",
            "working_as": "Coordinates local reasoning and advisory task planning for the Clone Concierge without invoking Master Control.",
            "domain": "operations",
            "version": VERSION,
            "module_ref": "greenco_clone_control.py",
            "capabilities": [
                "clone_coordination",
                "specialist_delegation",
                "owner_authority_boundaries",
                "advisory_triage",
                "clone_queue_scope_enforcement",
            ],
        },
    )


def coordinate_chat(message: str, conversation: Any = None, response: dict | None = None) -> dict:
    """Attach a bounded clone-owned reasoning plan to a local Concierge response."""
    if not isinstance(message, str) or not message.strip() or len(message) > 1200:
        return {
            "status": "invalid",
            "version": VERSION,
            "final_response_owner": OWNER_AI_ID,
            "master_control_invoked": False,
            "master_concierge_connected": False,
            "authority_granted": False,
            "actions": [],
        }

    try:
        blend_reasoning = (
            response.get("intelligence_blend", {}).get("companion_reasoning")
            if isinstance(response, dict) else None
        )
        if isinstance(blend_reasoning, dict) and blend_reasoning.get("goal"):
            reasoning = {"status": "reasoned", **blend_reasoning, "actions": [], "execution_performed": False}
        else:
            import greenco_reasoning_core
            reasoning = greenco_reasoning_core.analyze(message, conversation=conversation)
        reasoning_status = reasoning.get("status", "unavailable")
    except Exception as exc:
        reasoning = {
            "status": "unavailable",
            "error_code": type(exc).__name__,
            "actions": [],
            "execution_performed": False,
        }
        reasoning_status = "unavailable"

    worker_configured = (
        os.environ.get("GREENCO_CLONE_COORDINATOR_WORKER_ENABLED", "").strip().lower() == "true"
    )
    return {
        "status": "advisory_plan_only" if reasoning_status == "reasoned" else "degraded",
        "version": VERSION,
        "final_response_owner": OWNER_AI_ID,
        "coordinator_available": reasoning_status == "reasoned",
        "reasoning_status": reasoning_status,
        "reasoning_plan": reasoning,
        "worker_activation_configured": worker_configured,
        "assignment_dispatch_enabled": False,
        "dispatch_status": "pending_runtime_verification",
        "master_control_invoked": False,
        "master_concierge_connected": False,
        "authority_granted": False,
        "human_owner_retains_final_authority": True,
        "actions": [],
        "next_stage": "verify_clone_scoped_worker_before_assignment_dispatch",
    }


try:
    self_report()
except Exception as _registration_error:
    print("GreenCo Clone Control registration deferred: " + type(_registration_error).__name__, flush=True)
