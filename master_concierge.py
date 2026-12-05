"""Request-scoped Master Concierge orchestration.

This is the first live application integration of the Master/Coordinator
contract. It stages the current request and the existing Concierge result,
then returns a bounded evidence package to the Master. It does not call an
LLM, browse the web, persist jobs, or execute external actions. Those
capabilities require separately configured providers and durable workers.
"""
from __future__ import annotations

from copy import deepcopy
import hashlib
import json
import time

MAX_REQUEST_CHARS = 1200
MAX_FINDING_CHARS = 2000

COORDINATORS = {
    "intake": {"domains": {"general", "research", "engineering", "operations"}, "limit": 1},
    "research": {"domains": {"research", "general", "engineering", "operations"}, "limit": 1},
    "safety": {"domains": {"general", "research", "engineering", "operations"}, "limit": 1},
    "synthesis": {"domains": {"general", "research", "engineering", "operations"}, "limit": 1},
}


class MasterOrchestrationError(ValueError):
    """Invalid request or coordinator package."""


def _domain(message: str) -> str:
    text = message.casefold()
    if any(word in text for word in ("code", "program", "app", "software", "website", "build")):
        return "engineering"
    if any(word in text for word in ("factory", "manufactur", "plant", "workflow", "operation")):
        return "operations"
    if any(word in text for word in ("research", "study", "investigate", "compare", "evidence")):
        return "research"
    return "general"


def _stage(coordinator: str, task_id: str, domain: str, payload: dict) -> dict:
    contract = COORDINATORS[coordinator]
    if domain not in contract["domains"]:
        raise MasterOrchestrationError("Coordinator is not authorized for this domain.")
    if contract["limit"] < 1:
        raise MasterOrchestrationError("Coordinator workload limit has been reached.")
    return {
        "coordinator": coordinator,
        "task_id": task_id,
        "domain": domain,
        "status": "staged",
        "workload_limit": contract["limit"],
        "findings": deepcopy(payload),
    }


def orchestrate(message: str, concierge_result: dict) -> dict:
    """Stage a real API request through bounded coordinators under Master control."""
    if not isinstance(message, str) or not message.strip() or len(message) > MAX_REQUEST_CHARS:
        raise MasterOrchestrationError("Request must contain 1 to 1,200 characters.")
    if not isinstance(concierge_result, dict):
        raise MasterOrchestrationError("Concierge result must be a structured object.")

    clean_message = message.strip()
    domain = _domain(clean_message)
    canonical = json.dumps(
        {"message": clean_message, "result": concierge_result},
        sort_keys=True, separators=(",", ":"), ensure_ascii=False,
    )
    task_id = hashlib.sha256(canonical.encode("utf-8")).hexdigest()[:24]
    intake = _stage("intake", task_id, domain, {
        "request": clean_message,
        "received_at": int(time.time()),
        "source": "concierge_command_api_context",
    })
    research = _stage("research", task_id, domain, {
        "scope": "existing_application_result_only",
        "external_research_performed": False,
        "evidence": str(concierge_result.get("message", ""))[:MAX_FINDING_CHARS],
        "actions": deepcopy(concierge_result.get("actions", [])),
    })
    safety = _stage("safety", task_id, domain, {
        "external_actions_authorized": False,
        "payment_or_purchase_authorized": False,
        "deployment_authorized": False,
        "permission_note": "Destination routes retain their own server-side access checks.",
    })
    synthesis = _stage("synthesis", task_id, domain, {
        "status": concierge_result.get("status", "unknown"),
        "staged_coordinator_count": 3,
        "evidence_sources": ["existing_concierge_result"],
        "limitations": [
            "No model-provider reasoning was invoked.",
            "No external web research was performed.",
            "No durable task queue or cross-request workload accounting is active.",
        ],
    })
    return {
        "version": "greenco.master-coordinator.v1",
        "master": "master-concierge",
        "authority": "master_only",
        "execution_mode": "request_scoped_staging",
        "task_id": task_id,
        "domain": domain,
        "status": "staged_for_master_review",
        "coordinators": [intake, research, safety, synthesis],
        "master_package": {
            "request": clean_message,
            "concierge_result": deepcopy(concierge_result),
            "coordinator_findings": {
                "intake": intake["findings"],
                "research": research["findings"],
                "safety": safety["findings"],
                "synthesis": synthesis["findings"],
            },
            "master_decision": "return_existing_concierge_result",
        },
        "capabilities": {
            "live_model_reasoning": False,
            "external_research": False,
            "durable_queue": False,
            "cross_request_workload_tracking": False,
            "external_actions": False,
        },
    }
