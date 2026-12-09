"""Authenticated, validated intake shared by the Master Concierge and admin API.

This is a narrow bridge into the durable coordinator queue. It never executes a
payload; registered worker adapters remain the only execution path.
"""
from __future__ import annotations

import coordinator_work_orders


class WorkOrderIntakeError(ValueError):
    """A work-order submission failed intake policy validation."""


_ALLOWED_SOURCES = {"master_concierge", "specialist_module", "administrator"}


def submit_master_work_order(request: dict) -> dict:
    """Validate and enqueue a structured request with retry-safe idempotency.

    Approval defaults to required. Callers must explicitly set False only for
    work that is already within their delegated, non-consequential authority.
    """
    if not isinstance(request, dict):
        raise WorkOrderIntakeError("A work-order object is required.")
    allowed = {
        "source", "domain", "objective", "priority", "payload",
        "idempotency_key", "dependencies", "required_capabilities",
        "requires_approval",
    }
    unknown = set(request) - allowed
    if unknown:
        raise WorkOrderIntakeError("Unsupported work-order fields: " + ", ".join(sorted(unknown)))
    # The Librarian has a dedicated bounded auto-execution path: subject
    # decomposition, research-task registration and approved local indexing.
    # It cannot fetch arbitrary URLs or ingest unapproved external material.
    if request.get("domain") == "knowledge":
        payload = request.get("payload", {})
        if not isinstance(payload, dict) or payload.get("operation") != "orchestrate_request":
            raise WorkOrderIntakeError("Knowledge work orders must use the Librarian orchestrate_request operation.")
        allowed_payload = {"operation", "subjects", "requested_by", "jurisdiction_code"}
        if set(payload) - allowed_payload:
            raise WorkOrderIntakeError("Unsupported Librarian payload fields.")
        import librarian_orchestrator
        try:
            return librarian_orchestrator.submit_request(
                objective=request.get("objective"),
                subjects=payload.get("subjects"),
                requested_by=payload.get("requested_by", "master_concierge"),
                jurisdiction_code=payload.get("jurisdiction_code"),
                priority=request.get("priority", 60),
                source=request.get("source", "master_concierge"),
                idempotency_key=request.get("idempotency_key"),
                requires_approval=request.get("requires_approval", False),
            )
        except librarian_orchestrator.LibrarianRequestError as exc:
            raise WorkOrderIntakeError(str(exc)) from None
    source = request.get("source", "master_concierge")
    if not isinstance(source, str) or source not in _ALLOWED_SOURCES:
        raise WorkOrderIntakeError("Unsupported work-order source.")
    domain = request.get("domain")
    if not isinstance(domain, str) or domain not in coordinator_work_orders.ALLOWED_DOMAINS:
        raise WorkOrderIntakeError("Unsupported work-order domain.")
    objective = request.get("objective")
    if not isinstance(objective, str) or not objective.strip() or len(objective.strip()) > 500:
        raise WorkOrderIntakeError("objective must contain 1 to 500 characters.")
    priority = request.get("priority", 50)
    if isinstance(priority, bool) or not isinstance(priority, int) or not 0 <= priority <= 100:
        raise WorkOrderIntakeError("priority must be an integer from 0 to 100.")
    payload = request.get("payload", {})
    if not isinstance(payload, dict):
        raise WorkOrderIntakeError("payload must be an object.")
    key = request.get("idempotency_key")
    if not isinstance(key, str) or not key.strip() or len(key.strip()) > 180:
        raise WorkOrderIntakeError("A stable idempotency_key of 1 to 180 characters is required.")
    dependencies = request.get("dependencies", [])
    if not isinstance(dependencies, list) or len(dependencies) > 100:
        raise WorkOrderIntakeError("dependencies must be a list of at most 100 work-order IDs.")
    capabilities = request.get("required_capabilities", [])
    if not isinstance(capabilities, list) or len(capabilities) > 40:
        raise WorkOrderIntakeError("required_capabilities must be a list of at most 40 entries.")
    requires_approval = request.get("requires_approval", True)
    if not isinstance(requires_approval, bool):
        raise WorkOrderIntakeError("requires_approval must be a boolean.")
    return coordinator_work_orders.enqueue_work_order(
        source=source,
        domain=domain,
        objective=objective.strip(),
        priority=priority,
        payload=payload,
        idempotency_key=key.strip(),
        dependencies=dependencies,
        required_capabilities=capabilities,
        requires_approval=requires_approval,
    )
