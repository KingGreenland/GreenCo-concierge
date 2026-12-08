"""Clone-only allowlisted command gateway for the GreenCo development Concierge.

This module is bound to one Render service identity. It has no Master target or
fallback. Work orders are queued in blocked_approval state and cannot be approved,
executed, deployed, or used to spend money by this interface.
"""
from __future__ import annotations

import hmac
import os
import re
import uuid

CLONE_SERVICE_ID = "srv-dc9j8jou01pc73a9sa10"
CLONE_SERVICE_NAME = "greenco-concierge-evolution-test"
INTERFACE_VERSION = "clone-command-interface/1.0"
ALLOWED_DOMAINS = frozenset({"research", "software", "knowledge", "engineering", "video"})
MAX_BODY_BYTES = 12000
CLONE_LOG_SYSTEM_IDS = frozenset({
    "greenco-concierge-evolution-test",
    "greenco-program-evolution-ai",
    "greenco-fix-coding-ai",
    "greenco-program-creation-ai",
    "greenco-librarian",
    "greenco-conversation-ai",
    "greenco-reasoning-core",
    "greenco-conversation-blend",
    "greenco-coordination-ai",
    "greenco-master-control",
    "greenco-creator-agent",
    "greenco-video-evolution-ai",
    "greenco-integration-deployment-ai",
    "greenco-system-maintenance",
    "greenco-knowledge-research-worker",
})


class InterfaceError(ValueError):
    pass


class InterfaceUnauthorized(PermissionError):
    pass


def runtime_identity(environ=None):
    env = environ if environ is not None else os.environ
    service_id = (env.get("RENDER_SERVICE_ID") or "").strip()
    service_name = (env.get("RENDER_SERVICE_NAME") or "").strip()
    is_clone = service_id == CLONE_SERVICE_ID
    if is_clone and not service_name:
        service_name = CLONE_SERVICE_NAME
    return {
        "service_id": service_id or None,
        "service_name": service_name or None,
        "is_clone": is_clone,
        "interface_version": INTERFACE_VERSION,
        "master_target_configured": False,
        "fallback_target_configured": False,
    }


def authorize(headers, environ=None):
    env = environ if environ is not None else os.environ
    identity = runtime_identity(env)
    if not identity["is_clone"]:
        raise InterfaceUnauthorized("Clone interface is unavailable outside the designated Clone service.")
    expected = env.get("GREENCO_CLONE_INTERFACE_TOKEN", "")
    supplied = headers.get("Authorization", "")
    if len(expected) < 32 or not supplied.startswith("Bearer "):
        raise InterfaceUnauthorized("Clone interface authentication is not configured or was not supplied.")
    if not hmac.compare_digest(supplied[7:], expected):
        raise InterfaceUnauthorized("Clone interface credential was rejected.")
    return identity


def _bounded_text(value, field, maximum):
    if not isinstance(value, str):
        raise InterfaceError(field + " must be text.")
    value = " ".join(value.split())
    if not value or len(value) > maximum:
        raise InterfaceError(field + " must contain 1 to " + str(maximum) + " characters.")
    return value


def execute(command, payload=None):
    """Execute one allowlisted, Clone-scoped command."""
    payload = payload if isinstance(payload, dict) else {}
    if command == "get_status":
        import database
        connected = False
        try:
            with database.connection() as conn:
                conn.execute("SELECT 1")
                connected = True
        except Exception:
            connected = False
        return {
            "status": "responding",
            "identity": runtime_identity(),
            "database_connected": connected,
            "matrix_access": "through_clone_runtime_database_configuration",
            "command_scope": "clone_only",
        }
    if command == "get_roster":
        import greenco_ai_registry
        greenco_ai_registry.ensure_schema()
        agents = greenco_ai_registry.discover_ais(stale_after_seconds=300, limit=200)
        return {
            "agents": [
                agent for agent in agents
                if isinstance(agent, dict) and agent.get("ai_id") in CLONE_LOG_SYSTEM_IDS
            ],
            "master_concierge_excluded": True,
            "semantics": "Registry presence and self-reports are not proof of independent execution.",
        }
    if command == "get_agent_report":
        agent_id = _bounded_text(payload.get("agent_id"), "agent_id", 180)
        if agent_id not in CLONE_LOG_SYSTEM_IDS:
            raise InterfaceError("Agent is outside the Clone-only roster allowlist.")
        import greenco_ai_registry
        report = greenco_ai_registry.get_ai(agent_id)
        if report is None:
            raise InterfaceError("Agent was not found in the Clone-visible registry.")
        return {"agent": report, "execution_verified": False}
    if command == "get_operating_logs":
        agent_id = _bounded_text(payload.get("agent_id"), "agent_id", 180)
        limit = payload.get("limit", 50)
        if isinstance(limit, bool) or not isinstance(limit, int) or not 1 <= limit <= 200:
            raise InterfaceError("limit must be an integer from 1 to 200.")
        if agent_id not in CLONE_LOG_SYSTEM_IDS:
            raise InterfaceError("Operating log is outside the Clone-only allowlist.")
        import greenco_operational_log
        return {
            "system_id": agent_id,
            "events": greenco_operational_log.read_events(agent_id, limit=limit),
            "chain_verification": greenco_operational_log.verify_chain(agent_id, limit=limit),
            "log_scope": "hash_chained_clone_operational_events",
            "master_concierge_excluded": True,
        }
    if command == "get_runtime":
        import coordinator_work_orders
        store = coordinator_work_orders.PostgresWorkOrderStore()
        return {
            "worker": coordinator_work_orders.capability_report(),
            "runtime": store.runtime_status(stale_after_seconds=120),
            "recent_events": store.runtime_events(limit=30),
        }
    if command == "submit_work_order":
        domain = _bounded_text(payload.get("domain"), "domain", 40)
        if domain not in ALLOWED_DOMAINS:
            raise InterfaceError("Unsupported work-order domain.")
        objective = _bounded_text(payload.get("objective"), "objective", 500)
        priority = payload.get("priority", 50)
        if isinstance(priority, bool) or not isinstance(priority, int) or not 0 <= priority <= 100:
            raise InterfaceError("priority must be an integer from 0 to 100.")
        details = payload.get("payload", {})
        if not isinstance(details, dict) or len(str(details)) > 8000:
            raise InterfaceError("payload must be a bounded JSON object.")
        request_id = payload.get("request_id") or str(uuid.uuid4())
        try:
            request_id = str(uuid.UUID(str(request_id)))
        except (ValueError, TypeError, AttributeError) as exc:
            raise InterfaceError("request_id must be a UUID.") from exc
        import coordinator_work_orders
        result = coordinator_work_orders.enqueue_work_order(
            source="clone_command_interface",
            domain=domain,
            objective=objective,
            priority=priority,
            payload=details,
            idempotency_key="clone-interface:" + request_id,
            requires_approval=True,
        )
        return {
            "accepted": True,
            "work_order": result,
            "approval_required": True,
            "execution_authorized": False,
            "deployment_authorized": False,
        }
    raise InterfaceError("Unsupported command.")


def command_allowlist():
    return ["get_status", "get_roster", "get_agent_report", "get_operating_logs", "get_runtime", "submit_work_order"]
