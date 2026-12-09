"""Clone-owned Concierge control plane.

This module replaces the Master Control dependency in the evolution-test clone.
It provides local reasoning and advisory coordination only. It does not grant
permissions, execute code, spend money, deploy, or call the Master Concierge.
"""
from __future__ import annotations

import os
import json
import hashlib
import re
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
    assignment = {
        "status": "pending_runtime_verification" if worker_configured else "not_requested",
        "queued": False, "execution_performed": False,
    }
    understanding = response.get("understanding", {}) if isinstance(response, dict) else {}
    explicit_build = (
        isinstance(understanding, dict)
        and understanding.get("intent") == "program"
        and bool(re.search(r"\b(build|create|write|develop|implement|make)\b", message, re.I))
        and bool(re.search(r"\b(program|app|application|website|tool|script|software|game)\b", message, re.I))
        and not bool(re.search(r"\b(how do i|how can i|teach me|explain|what is|what does)\b", message, re.I))
    )
    if explicit_build:
        try:
            request_title = re.sub(r"\s+", " ", message).strip()[:100]
            assignment = submit_coordinated_work_order({
                "domain": "program_creation",
                "objective": message.strip()[:1800],
                "required_capabilities": ["program_design", "program_scaffolding", "api_design"],
                "priority": 65,
                "idempotency_key": "clone-chat-program-request:v1:" + hashlib.sha256(
                    message.strip().lower().encode("utf-8")
                ).hexdigest(),
                "payload": {
                    "operation": "create_program_plan",
                    "request": {"title": request_title, "description": message.strip()[:1800]},
                },
            })
        except Exception as exc:
            assignment = {
                "status": "unavailable",
                "reason": "coordinator_assignment_failed",
                "error_code": type(exc).__name__,
                "queued": False,
                "execution_performed": False,
            }
    return {
        "status": "advisory_plan_only" if reasoning_status == "reasoned" else "degraded",
        "version": VERSION,
        "final_response_owner": OWNER_AI_ID,
        "coordinator_available": reasoning_status == "reasoned",
        "reasoning_status": reasoning_status,
        "reasoning_plan": reasoning,
        "worker_activation_configured": worker_configured,
        "assignment_dispatch_enabled": worker_configured and assignment.get("worker_runtime_verified") is True,
        "work_order_queued_for_owner_review": assignment.get("status") == "queued_for_owner_review" and assignment.get("queued") is True,
        "dispatch_status": assignment.get("status", "not_requested"),
        "coordinator_assignment": assignment,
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



def submit_coordinated_work_order(payload: dict, *, max_helpers: int = 2) -> dict:
    """Plan against the live Clone roster and queue a dependency-gated work package.

    Bounded helper reference/reasoning tasks are non-protected internal work. The
    accountable lead order remains owner-approval-gated and cannot run until helper
    evidence is complete. No source write, spending or protected action is granted.
    """
    if not isinstance(payload, dict):
        raise ValueError("A structured coordinated work order is required.")
    import coordinator_work_orders
    if coordinator_work_orders.current_service_scope() != "clone":
        return {"status": "blocked", "reason": "not_clone_scope", "queued": False}
    domain = payload.get("domain")
    objective = payload.get("objective")
    required = payload.get("required_capabilities")
    if not isinstance(domain, str) or not domain.strip():
        raise ValueError("domain is required.")
    if not isinstance(objective, str) or not objective.strip() or len(objective.strip()) > 500:
        raise ValueError("objective must be non-empty text of at most 500 characters.")
    if not isinstance(required, list) or not required or len(required) > 24:
        raise ValueError("required_capabilities must contain 1 to 24 capabilities.")
    if any(not isinstance(x, str) or not x.strip() or len(x) > 80 for x in required):
        raise ValueError("Every required capability must be non-empty text of at most 80 characters.")
    if len(set(required)) != len(required):
        raise ValueError("required_capabilities cannot contain duplicates.")
    if isinstance(max_helpers, bool) or not isinstance(max_helpers, int) or not 0 <= max_helpers <= 8:
        raise ValueError("max_helpers must be an integer from 0 to 8.")
    priority = payload.get("priority", 60)
    if isinstance(priority, bool) or not isinstance(priority, int) or not 0 <= priority <= 100:
        raise ValueError("priority must be an integer from 0 to 100.")

    import greenco_ai_registry
    import greenco_agent_cross_training
    roster = greenco_ai_registry.discover_ais(stale_after_seconds=300, limit=200)
    agent_states, active_assignments, identity_map = [], [], {}
    for item in roster:
        raw_id = item.get("ai_id")
        if not isinstance(raw_id, str):
            continue
        base_id = raw_id[:-6] if raw_id.endswith("-clone") else raw_id
        if base_id not in greenco_agent_cross_training.AGENT_SKILLS:
            continue
        identity_map[base_id] = raw_id
        availability = item.get("availability")
        operational = (item.get("current_status") or {}).get("operational_state")
        if item.get("signal_fresh") is not True or availability == "offline":
            state = "offline"
        elif availability == "busy" or operational == "busy":
            state = "busy"
        elif availability == "degraded" or operational == "degraded":
            state = "degraded"
        elif availability == "available" and operational == "idle":
            state = "idle"
        elif availability == "available" and operational in {"active", "unknown", None}:
            state = "ready"
        else:
            state = "degraded"
        agent_states.append({
            "ai_id": base_id,
            "state": state,
            "active_work_order_id": item.get("active_work_order_id"),
        })
        # Stale/offline identities cannot safely participate in assignment and
        # must not trigger a database lookup just to reject the stale roster.
        if item.get("signal_fresh") is not True or availability == "offline":
            continue
        active_id = coordinator_work_orders.active_work_order_for_ai(raw_id)
        if active_id:
            active_assignments.append({
                "ai_id": base_id, "work_order_id": active_id, "status": "processing",
            })
    plan = greenco_agent_cross_training.plan_collaboration(
        required_capabilities=required,
        agent_states=agent_states,
        active_assignments=active_assignments,
        max_helpers=max_helpers,
    )
    if plan.get("status") != "planned" or not plan.get("lead_ai_id"):
        return {
            "status": "unassigned",
            "reason": "live_clone_roster_does_not_cover_required_capabilities",
            "plan": plan,
            "queued": False,
            "execution_performed": False,
        }

    capabilities = coordinator_work_orders.capability_report()
    available_domains = capabilities.get("configured_adapter_domains", [])
    if domain not in available_domains:
        raise ValueError("No verified Clone worker adapter is configured for that domain.")
    adapter_capabilities = capabilities.get("adapter_capabilities", {}).get(domain, [])
    if not adapter_capabilities:
        raise ValueError("The selected Clone worker adapter has no declared capabilities.")

    domain_lead_ids = {
        "software": "greenco-fix-coding-ai",
        "program_creation": "greenco-program-creation-ai",
        "creator": "greenco-creator-agent",
        "video": "greenco-video-evolution-ai",
        "knowledge": "greenco-filing-system-clone",
        "research": "greenco-reasoning-core",
        "engineering": "greenco-integration-deployment-ai",
        "operations": "greenco-clone-control",
    }
    expected_lead = domain_lead_ids.get(domain)
    if expected_lead is None or plan.get("lead_ai_id") != expected_lead:
        return {
            "status": "unassigned",
            "reason": "selected_domain_adapter_does_not_match_accountable_specialist",
            "expected_lead_ai_id": expected_lead,
            "plan": plan,
            "queued": False,
            "execution_performed": False,
        }
    lead_id = identity_map[plan["lead_ai_id"]]
    helper_ids = [identity_map[x] for x in plan.get("helper_ai_ids", [])]
    safe_payload = payload.get("payload", {})
    if not isinstance(safe_payload, dict):
        raise ValueError("payload must be a JSON object.")
    queued_payload = dict(safe_payload)
    # Only dispatch work understood by the selected domain's registered adapter.
    operation = queued_payload.get("operation")
    supported_operations = {
        "software": {"diagnose_and_propose_repair", "supervised_training_assignment"},
        "program_creation": {"create_program_plan"},
        "creator": {"create_creator_plan", "generate_openscad"},
        "video": {"create_video_plan"},
        "knowledge": {"index_local_library", "completion_draw", "research_candidate", "orchestrate_request"},
        "research": {"analyze_request", "assess_discrepancies"},
        "engineering": {"validate_component_contracts", "prepare_reproducible_release"},
        "operations": {
            "evolution_cycle_advisory_handoff", "evolution_startup_advisory_handoff",
            "clone_owner_review_required", "clone_discrepancy_assessment",
        },
    }
    if domain not in supported_operations or operation not in supported_operations[domain]:
        raise ValueError("The selected domain requires a registered, allow-listed operation.")
    if domain == "research" and operation == "assess_discrepancies" and not isinstance(queued_payload.get("items"), list):
        raise ValueError("Research discrepancy assignments require a bounded items evidence list.")
    if domain == "software" and operation == "supervised_training_assignment" and (
        os.environ.get("GREENCO_COORDINATOR_TRAINING_ENABLED", "").strip().lower() != "true"
    ):
        raise ValueError("Supervised training is not enabled for the Clone worker.")
    # The queue's existing per-AI concurrency gate protects the assigned lead;
    # the registered domain adapter remains responsible for performing the task.
    queued_payload["ai_id"] = lead_id
    queued_payload["assignment"] = {
        "planner": "greenco-clone-control",
        "lead_ai_id": lead_id,
        "helper_ai_ids": helper_ids,
        "required_specialist_capabilities": sorted(required),
        "roster_snapshot": [
            {"ai_id": identity_map.get(row["ai_id"]), "state": row["state"]}
            for row in agent_states
        ],
        "assignment_policy": "non_preemptive; helper evidence must complete before lead adapter claims",
        "execution_performed": False,
        "authority_granted": False,
    }
    idempotency_key = payload.get("idempotency_key")
    if idempotency_key is not None and (
        not isinstance(idempotency_key, str) or not idempotency_key.strip()
        or len(idempotency_key) > 120
    ):
        raise ValueError("idempotency_key must be non-empty text of at most 120 characters.")
    if idempotency_key is None:
        material = json.dumps(
            {"domain": domain, "objective": objective.strip(),
             "required_capabilities": sorted(required), "assignment": queued_payload["assignment"]},
            ensure_ascii=False, sort_keys=True, separators=(",", ":"),
        )
        idempotency_key = "clone-coordinated-work:v1:" + hashlib.sha256(material.encode("utf-8")).hexdigest()

    helper_work_orders, helper_order_ids, queued_helper_ai_ids, helper_dispatch_errors = [], [], [], []
    support_capabilities = capabilities.get("adapter_capabilities", {}).get("support", [])
    for helper in plan.get("helpers", []):
        helper_id = identity_map.get(helper.get("ai_id"))
        if not helper_id or not support_capabilities:
            helper_dispatch_errors.append({"ai_id": helper_id, "reason": "support_adapter_unavailable"})
            continue
        try:
            helper_order = coordinator_work_orders.enqueue_work_order(
                source="clone_concierge_helper",
                domain="support",
                objective="Support review: " + objective.strip()[:480],
                priority=max(0, priority - 1),
                payload={
                    "operation": "cross_trained_support_review",
                    "ai_id": helper_id,
                    "lead_objective": objective.strip(),
                    "contributes": helper.get("contributes", []),
                    "parent_idempotency_key": idempotency_key,
                },
                idempotency_key=idempotency_key + ":helper:" + helper_id,
                required_capabilities=support_capabilities,
                requires_approval=False,
            )
            helper_work_id = helper_order.get("work_order_id") if isinstance(helper_order, dict) else None
            if not isinstance(helper_work_id, str) or not helper_work_id:
                raise ValueError("helper_work_order_id_missing")
            helper_status = helper_order.get("status")
            if helper_status not in {"queued", "processing", "retry_wait", "completed"}:
                raise ValueError("helper_work_order_not_eligible:" + str(helper_status))
            helper_order_ids.append(helper_work_id)
            queued_helper_ai_ids.append(helper_id)
            helper_work_orders.append(helper_order)
        except Exception as exc:
            helper_dispatch_errors.append({
                "ai_id": helper_id,
                "reason": "helper_queue_failed",
                "error_code": type(exc).__name__,
            })

    if helper_ids and helper_dispatch_errors:
        return {
            "status": "blocked",
            "reason": "helper_support_queue_incomplete",
            "assignment_plan": plan,
            "helper_work_orders": helper_work_orders,
            "helper_work_order_ids": helper_order_ids,
            "helper_dispatch_errors": helper_dispatch_errors,
            "queued": False,
            "execution_performed": False,
            "lead_work_order_created": False,
            "service_scope": "clone",
        }
    queued_payload["assignment"]["helper_work_order_ids"] = helper_order_ids
    queued_payload["assignment"]["queued_helper_ai_ids"] = queued_helper_ai_ids
    queued_payload["assignment"]["helper_dispatch_errors"] = helper_dispatch_errors
    order = coordinator_work_orders.enqueue_work_order(
        source="clone_concierge",
        domain=domain,
        objective=objective.strip(),
        priority=priority,
        payload=queued_payload,
        idempotency_key=idempotency_key,
        dependencies=helper_order_ids,
        required_capabilities=adapter_capabilities,
        requires_approval=True,
    )
    result = {
        "status": "queued_for_owner_review",
        "work_order": order,
        "assignment_plan": plan,
        "assigned_lead_ai_id": lead_id,
        "assigned_helper_ai_ids": helper_ids,
        "helper_work_orders": helper_work_orders,
        "helper_work_order_ids": helper_order_ids,
        "helper_dispatch_status": (
            "not_required" if not helper_ids else
            "queued" if not helper_dispatch_errors and len(helper_order_ids) == len(helper_ids) else
            "partial"
        ),
        "helper_dispatch_errors": helper_dispatch_errors,
        "queued": True,
        "work_order_id": order.get("work_order_id"),
        "durably_queued": True,
        "requires_approval": True,
        "execution_performed": False,
        "authority_granted": False,
        "service_scope": "clone",
    }
    try:
        import greenco_operational_log
        greenco_operational_log.record_event(
            AI_ID, "concierge.coordinated_work_order_queued",
            metadata={
                "work_order_id": order.get("work_order_id"),
                "lead_ai_id": lead_id,
                "helper_count": len(helper_ids),
                "helper_work_order_ids": helper_order_ids,
                "helper_dispatch_status": result["helper_dispatch_status"],
                "approval_required": True,
            },
        )
        result["audit_log_status"] = "recorded"
    except Exception:
        result["audit_log_status"] = "unavailable"
    return result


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
    if not isinstance(objective, str) or not objective.strip() or len(objective.strip()) > 500:
        raise ValueError("objective must be non-empty text of at most 500 characters.")
    job_payload = payload.get("payload", {})
    if not isinstance(job_payload, dict):
        raise ValueError("payload must be a JSON object.")
    priority = payload.get("priority", 60)
    if isinstance(priority, bool) or not isinstance(priority, int) or not 0 <= priority <= 100:
        raise ValueError("priority must be an integer from 0 to 100.")

    import coordinator_work_orders
    if domain == "support":
        raise ValueError("The support adapter is internal-only and cannot be directly submitted.")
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
    "/api/admin/coordination/work-order-status",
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
        store = coordinator_work_orders.PostgresWorkOrderStore()
        order = store.get_work_order(work_order_id)
        if order is None:
            return {"status": "not_found", "reason": "not_in_clone_queue"}
        dependency_statuses = []
        dependencies = order.get("dependencies") if isinstance(order.get("dependencies"), list) else []
        for dependency_id in dependencies[:8]:
            dependency = store.get_work_order(dependency_id)
            if dependency:
                dependency_statuses.append({
                    "work_order_id": dependency.get("work_order_id"),
                    "status": dependency.get("status"),
                    "evidence_ref": dependency.get("evidence_ref"),
                    "last_error_code": dependency.get("last_error_code"),
                })
        order["dependency_statuses"] = dependency_statuses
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
