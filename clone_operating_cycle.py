"""Safe, versioned seed of the Clone's approved automatic operating-cycle work.

Only a fixed, non-destructive local-library indexing order is seeded. The module
never imports prose tasks as executable work and never grants protected authority.
"""
from __future__ import annotations

from pathlib import Path

SEED_VERSION = "clone-operating-cycle:v6"
OPERATING_INSTRUCTIONS_VERSION = "clone-standing-instructions:v5"
REGISTER_TASK_ID = "CLONE-TASK-020"
CLONE_SCOPE = "clone"
CLONE_SERVICE_ID = "srv-dc9j8jou01pc73a9sa10"
SEED_IDEMPOTENCY_KEY = SEED_VERSION + ":" + OPERATING_INSTRUCTIONS_VERSION + ":" + REGISTER_TASK_ID + ":librarian-local-library-index"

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
        "operating_instructions_version": OPERATING_INSTRUCTIONS_VERSION,
        "register_task_id": REGISTER_TASK_ID,
        "scope": "clone",
    },
    "requires_approval": False,
}


def verify_source_manifest(*, root: Path | None = None) -> dict:
    """Confirm the versioned standing instructions and approved register task exist."""
    base = root or Path(__file__).resolve().parent
    instructions_path = base / "CLONE_STANDING_OPERATING_INSTRUCTIONS.md"
    register_path = base / "CLONE_TASK_EXECUTION_REGISTER.md"
    instructions = instructions_path.read_text(encoding="utf-8")
    register = register_path.read_text(encoding="utf-8")
    if OPERATING_INSTRUCTIONS_VERSION not in instructions:
        raise RuntimeError("standing_instructions_version_mismatch")
    if REGISTER_TASK_ID not in register:
        raise RuntimeError("approved_register_task_missing")
    if "index_local_library" not in instructions:
        raise RuntimeError("approved_seed_operation_missing_from_instructions")
    return {
        "verified": True,
        "instructions_version": OPERATING_INSTRUCTIONS_VERSION,
        "register_task_id": REGISTER_TASK_ID,
        "instructions_path": instructions_path.name,
        "register_path": register_path.name,
    }


def seed_approved_operating_cycle(*, enqueue=None, service_scope=None, matrix_check=None) -> dict:
    """Enqueue one reviewed safe operation; idempotency is enforced by PostgreSQL."""
    if service_scope is None:
        import coordinator_work_orders
        service_scope = coordinator_work_orders.current_service_scope()
    if service_scope != CLONE_SCOPE:
        return {"status": "blocked", "reason": "not_clone_scope", "seeded": False}
    import os
    if os.environ.get("RENDER_SERVICE_ID", "").strip() != CLONE_SERVICE_ID:
        return {
            "status": "blocked",
            "reason": "isolated_clone_only",
            "seeded": False,
            "protected_actions_included": False,
        }
    if (os.environ.get("GREENCO_CLONE_MATRIX_ENABLED", "").strip().lower() != "true"
            or os.environ.get("GREENCO_CLONE_MATRIX_ISOLATED", "").strip().lower() != "true"):
        return {
            "status": "blocked",
            "reason": "matrix_access_not_verified",
            "seeded": False,
            "protected_actions_included": False,
        }
    try:
        if matrix_check is None:
            import greenco_knowledge_matrix
            matrix_check = greenco_knowledge_matrix.matrix_connection_check
        matrix_state = matrix_check()
        if not isinstance(matrix_state, dict) or matrix_state.get("ready") is not True:
            return {
                "status": "blocked",
                "reason": "matrix_schema_unavailable",
                "seeded": False,
                "matrix_check": matrix_state if isinstance(matrix_state, dict) else {},
            }
        if matrix_state.get("read_only") is not True:
            return {"status": "blocked", "reason": "matrix_check_not_read_only", "seeded": False}
        manifest = verify_source_manifest()
    except Exception as exc:
        return {
            "status": "blocked",
            "reason": "standing_instructions_or_register_not_verified",
            "error_code": type(exc).__name__,
            "seeded": False,
        }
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
        "operating_instructions_version": OPERATING_INSTRUCTIONS_VERSION,
        "register_task_id": REGISTER_TASK_ID,
        "source_manifest": manifest,
        "matrix_check": matrix_state,
        "work_order": order,
        "seeded": True,
        "idempotency_key": SEED_IDEMPOTENCY_KEY,
        "protected_actions_included": False,
    }


def verify_clone_queue_readiness(*, service_id: str, database_ping, scope_inventory,
                                matrix_enabled: bool = False, matrix_check=None) -> dict:
    """Fail closed unless DB responds and the service identity is the exact Clone."""
    if service_id != CLONE_SERVICE_ID:
        return {"ready": False, "reason": "not_clone_service"}
    if matrix_enabled is not True:
        return {"ready": False, "reason": "clone_matrix_gate_disabled"}
    try:
        if not database_ping():
            return {"ready": False, "reason": "database_unavailable"}
        if matrix_check is None:
            import greenco_knowledge_matrix
            matrix_check = greenco_knowledge_matrix.matrix_connection_check
        matrix_state = matrix_check()
        if (not isinstance(matrix_state, dict) or matrix_state.get("ready") is not True
                or matrix_state.get("read_only") is not True):
            return {
                "ready": False,
                "reason": "matrix_schema_unavailable",
                "matrix_check": matrix_state if isinstance(matrix_state, dict) else {},
            }
        inventory = scope_inventory()
        if not isinstance(inventory, dict) or inventory.get("read_only") is not True:
            return {"ready": False, "reason": "scope_audit_unavailable"}
        entries = inventory.get("entries")
        if not isinstance(entries, list):
            return {"ready": False, "reason": "scope_inventory_malformed"}
        allowed_scopes = {"clone", "master", "legacy_unscoped"}
        if any(not isinstance(row, dict) or row.get("service_scope") not in allowed_scopes
               for row in entries):
            return {"ready": False, "reason": "unexpected_queue_scope"}
        # Historical Master and legacy rows may exist, but the worker's SQL claim
        # partition is fixed to clone and never falls back to an unscoped query.
        return {
            "ready": True,
            "reason": "clone_database_and_scope_audit_passed",
            "service_scope": "clone",
            "queue_inventory": inventory,
            "matrix_check": matrix_state,
            "master_claims_allowed": False,
            "legacy_claims_allowed": False,
        }
    except Exception as exc:
        return {"ready": False, "reason": "readiness_check_failed",
                "error_code": type(exc).__name__}
