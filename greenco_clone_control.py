"""Clone-owned Concierge control plane.

This module replaces the Master Control dependency in the evolution-test clone.
It provides local reasoning and advisory coordination only. It does not grant
permissions, execute code, spend money, deploy, or call the Master Concierge.
"""
from __future__ import annotations

import os
import json
import hashlib
from typing import Any

VERSION = "greenco-clone-control/0.2.0"
AI_ID = "greenco-clone-control"
OWNER_AI_ID = "greenco-concierge-evolution-test"


def self_report() -> dict:
    from greenco_ai_self_reporting import submit
    return submit(
        AI_ID,
        operational_state="active",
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
                "cross_training_planning",
                "non_preemptive_specialist_assignment",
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




def plan_specialist_collaboration(*, required_capabilities: list[str],
                                  agent_states: list[dict],
                                  active_assignments: list[dict] | None = None,
                                  max_helpers: int = 2) -> dict:
    """Expose cross-trained specialist planning through the Clone control plane.

    Availability must come from an authoritative Clone roster/heartbeat read.
    This function never guesses availability or dispatches the planned work.
    """
    import greenco_agent_cross_training
    plan = greenco_agent_cross_training.plan_collaboration(
        required_capabilities=required_capabilities,
        agent_states=agent_states,
        active_assignments=active_assignments,
        max_helpers=max_helpers,
    )
    plan["planner_owner"] = AI_ID
    plan["service_scope"] = "clone"
    plan["dispatch_status"] = "advisory_only_until_live_queue_verification"
    try:
        import greenco_operational_log
        greenco_operational_log.record_event(
            AI_ID,
            "cross_training.assignment_plan_created",
            metadata={
                "status": plan.get("status"),
                "lead_ai_id": plan.get("lead_ai_id"),
                "helper_count": len(plan.get("helper_ai_ids", [])),
                "uncovered_count": len(plan.get("uncovered_capabilities", [])),
            },
        )
    except Exception:
        # Logging failure must not turn an advisory plan into a false dispatch.
        plan["audit_log_status"] = "unavailable"
    else:
        plan["audit_log_status"] = "recorded"
    return plan



def coordinate_request(payload: dict, *, persist: bool = True) -> dict:
    """Create a clone-owned, advisory-only discrepancy assessment."""
    if not isinstance(payload, dict):
        raise ValueError("A structured coordination request is required.")
    items = payload.get("items")
    if not isinstance(items, list) or not 1 <= len(items) <= 50:
        raise ValueError("items must contain between 1 and 50 discrepancy records.")
    objective = payload.get("objective") or "Review the submitted discrepancy evidence."
    if not isinstance(objective, str) or not objective.strip() or len(objective.strip()) > 1000:
        raise ValueError("objective must be non-empty text of at most 1,000 characters.")
    priority = payload.get("priority", 70)
    if isinstance(priority, bool) or not isinstance(priority, int) or not 0 <= priority <= 100:
        raise ValueError("priority must be an integer from 0 to 100.")

    import concierge_evolution_coordinator
    assessment = concierge_evolution_coordinator.assess_discrepancies({"items": items})
    fingerprint = hashlib.sha256(
        json.dumps(items, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode("utf-8")
    ).hexdigest()
    package = {
        "kind": "greenco_clone_concierge_intelligence_package",
        "package_id": "clone-assessment-" + fingerprint[:20],
        "owner_identity": OWNER_AI_ID,
        "objective": objective.strip(),
        "scope": "clone_discrepancy_assessment",
        "advisory_assessment": assessment,
        "source_ids": ["CLONE-REQUEST"],
        "authority_granted": False,
        "execution_performed": False,
        "integrity_sha256": fingerprint,
    }
    if not persist:
        return {
            "status": "assessed",
            "package": package,
            "persisted": False,
            "owner_identity": OWNER_AI_ID,
            "authority_granted": False,
        }

    import coordinator_work_orders
    order = coordinator_work_orders.enqueue_work_order(
        source="administrator",
        domain="operations",
        objective="Clone Control discrepancy assessment: " + objective.strip()[:400],
        priority=priority,
        idempotency_key="clone-control-assessment:v1:" + fingerprint,
        required_capabilities=["clone_coordination", "owner_authority_boundaries"],
        payload={"operation": "clone_discrepancy_assessment", "items": items},
        requires_approval=False,
    )
    return {
        "status": order.get("status", "queued"),
        "package": package,
        "persisted": True,
        "work_order": order,
        "owner_identity": OWNER_AI_ID,
        "authority_granted": False,
        "execution_performed": False,
    }


def submit_work_order(payload: dict) -> dict:
    """Submit an allow-listed, clone-scoped work order; all owner submissions require approval."""
    if not isinstance(payload, dict):
        raise ValueError("A structured work-order object is required.")
    domain = payload.get("domain")
    objective = payload.get("objective")
    if not isinstance(domain, str) or not domain.strip():
        raise ValueError("domain is required.")
    if not isinstance(objective, str) or not objective.strip() or len(objective.strip()) > 1800:
        raise ValueError("objective must be non-empty text of at most 1,800 characters.")
    job_payload = payload.get("payload", {})
    if not isinstance(job_payload, dict):
        raise ValueError("payload must be a JSON object.")
    priority = payload.get("priority", 60)
    if isinstance(priority, bool) or not isinstance(priority, int) or not 0 <= priority <= 100:
        raise ValueError("priority must be an integer from 0 to 100.")

    import coordinator_work_orders
    capabilities = coordinator_work_orders.capability_report()
    available_domains = capabilities.get("configured_adapter_domains", [])
    if domain not in available_domains:
        raise ValueError("No verified clone worker adapter is configured for that domain.")
    required = capabilities.get("adapter_capabilities", {}).get(domain, [])
    if not required:
        raise ValueError("The selected clone worker adapter has no declared capabilities.")
    idempotency_key = payload.get("idempotency_key")
    if idempotency_key is not None and (
        not isinstance(idempotency_key, str) or not idempotency_key.strip() or len(idempotency_key) > 180
    ):
        raise ValueError("idempotency_key must be non-empty text of at most 180 characters.")
    if idempotency_key is None:
        material = json.dumps(
            {"domain": domain, "objective": objective.strip(), "payload": job_payload},
            ensure_ascii=False, sort_keys=True, separators=(",", ":"),
        )
        idempotency_key = "clone-owner-work-order:v1:" + hashlib.sha256(material.encode("utf-8")).hexdigest()
    order = coordinator_work_orders.enqueue_work_order(
        source="administrator",
        domain=domain,
        objective=objective.strip(),
        priority=priority,
        payload=job_payload,
        idempotency_key=idempotency_key,
        required_capabilities=required,
        requires_approval=True,
    )
    return {
        "work_order": order,
        "durably_queued": True,
        "service_scope": coordinator_work_orders.current_service_scope(),
        "requires_approval": True,
        "execution_performed": False,
        "owner_identity": OWNER_AI_ID,
    }



CLONE_COORDINATION_GET_PATHS = frozenset({
    "/api/admin/coordination/work-orders",
    "/api/admin/coordination/worker-notes",
    "/api/admin/coordination/workforce-roles",
    "/api/admin/coordination/packages",
    "/api/admin/coordination/network",
    "/api/admin/coordination/assignments",
    "/api/admin/coordination/performance",
    "/api/admin/coordination/governance",
})
CLONE_COORDINATION_POST_PATHS = frozenset({
    "/api/admin/coordination/worker-control",
    "/api/admin/coordination/work-orders/approve",
    "/api/admin/coordination/work-orders",
    "/api/admin/coordination/coordinate",
})



def work_order_status(work_order_id: str) -> dict:
    """Return Clone-scoped work-order status, worker notes and evidence to the Concierge."""
    if not isinstance(work_order_id, str) or len(work_order_id) > 80:
        return {"status": "invalid", "reason": "invalid_work_order_id"}
    try:
        import coordinator_work_orders
        if coordinator_work_orders.current_service_scope() != "clone":
            return {"status": "blocked", "reason": "not_clone_scope"}
        order = coordinator_work_orders.PostgresWorkOrderStore().get_work_order(work_order_id)
        if order is None:
            return {"status": "not_found", "reason": "not_in_clone_queue"}
        return {
            "status": "available",
            "owner_identity": OWNER_AI_ID,
            "work_order": order,
            "master_control_invoked": False,
            "authority_granted": False,
        }
    except Exception as exc:
        return {
            "status": "unavailable",
            "error_code": type(exc).__name__,
            "master_control_invoked": False,
            "authority_granted": False,
        }

def coordination_route_allowed(method: str, path: str) -> bool:
    """Allow only Clone-local coordination APIs; fail closed for Master/remote routes."""
    if not isinstance(method, str) or not isinstance(path, str):
        return False
    method = method.upper().strip()
    path = path.rstrip("/") or "/"
    if path.startswith("/api/coordination/remote/"):
        return False
    if not path.startswith("/api/admin/coordination/"):
        return True
    if method == "GET":
        return path in CLONE_COORDINATION_GET_PATHS
    if method == "POST":
        return path in CLONE_COORDINATION_POST_PATHS
    return False


try:
    self_report()
except Exception as _registration_error:
    print("GreenCo Clone Control registration deferred: " + type(_registration_error).__name__, flush=True)
