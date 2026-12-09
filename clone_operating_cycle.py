"""Safe, versioned seed of the Clone's approved automatic operating-cycle work.

Only a fixed, non-destructive local-library indexing order is seeded. The module
never imports prose tasks as executable work and never grants protected authority.
"""
from __future__ import annotations

SEED_VERSION = "clone-operating-cycle:v1"
CLONE_SCOPE = "clone"
CLONE_SERVICE_ID = "srv-dc9j8jou01pc73a9sa10"
SEED_IDEMPOTENCY_KEY = SEED_VERSION + ":librarian-local-library-index"

SAFE_SEED = {
    "source": "clone_operating_cycle",
    "domain": "knowledge",
    "objective": "Index the approved local Clone knowledge library into Matrix; report indexing errors and preserve source provenance.",
    "priority": 85,
    "idempotency_key": SEED_IDEMPOTENCY_KEY,
    "required_capabilities": ["knowledge_matrix_index", "knowledge_retrieval", "research_task_intake"],
    "payload": {
        "operation": "index_local_library",
        "requested_by": "greenco-concierge-evolution-test",
        "seed_version": SEED_VERSION,
        "scope": "clone",
    },
    "requires_approval": False,
}


def seed_approved_operating_cycle(*, enqueue=None, service_scope=None) -> dict:
    """Enqueue one reviewed safe operation; idempotency is enforced by PostgreSQL."""
    if service_scope is None:
        import coordinator_work_orders
        service_scope = coordinator_work_orders.current_service_scope()
    if service_scope != CLONE_SCOPE:
        return {"status": "blocked", "reason": "not_clone_scope", "seeded": False}
    if enqueue is None:
        import coordinator_work_orders
        enqueue = coordinator_work_orders.enqueue_work_order
    try:
        order = enqueue(**SAFE_SEED)
    except Exception as exc:
        return {
            "status": "failed",
            "reason": "queue_unavailable",
            "error_code": type(exc).__name__,
            "seeded": False,
        }
    return {
        "status": "accepted",
        "seed_version": SEED_VERSION,
        "work_order": order,
        "seeded": True,
        "idempotency_key": SEED_IDEMPOTENCY_KEY,
        "protected_actions_included": False,
    }


def verify_clone_queue_readiness(*, service_id: str, database_ping, scope_inventory) -> dict:
    """Fail closed unless DB responds and the service identity is the exact Clone."""
    if service_id != CLONE_SERVICE_ID:
        return {"ready": False, "reason": "not_clone_service"}
    try:
        if not database_ping():
            return {"ready": False, "reason": "database_unavailable"}
        inventory = scope_inventory()
        if not isinstance(inventory, dict) or inventory.get("read_only") is not True:
            return {"ready": False, "reason": "scope_audit_unavailable"}
        # Legacy and Master rows may exist historically, but this worker must never
        # claim them. The queue's service_scope claim filter enforces clone-only reads.
        return {
            "ready": True,
            "reason": "clone_database_and_scope_audit_passed",
            "service_scope": "clone",
            "queue_inventory": inventory,
            "master_claims_allowed": False,
            "legacy_claims_allowed": False,
        }
    except Exception as exc:
        return {"ready": False, "reason": "readiness_check_failed",
                "error_code": type(exc).__name__}
