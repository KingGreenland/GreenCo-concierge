"""Guarded automatic start policy for the portable Clone coordinator worker.

Automatic startup is opt-in, requires the Clone database-isolation gate,
Program Evolution and a configured database. This module evaluates eligibility;
it never starts a worker itself.
"""
from __future__ import annotations

CLONE_RENDER_SERVICE_ID = "srv-dc9j8jou01pc73a9sa10"
MASTER_RENDER_SERVICE_ID = "srv-dc83l9tg1s2s738k9cfg"
DEVELOPMENT_SERVICE_ID = "greenco-concierge-evolution-test"


def _enabled(env, name: str) -> bool:
    return str(env.get(name, "")).strip().lower() == "true"


def _is_clone_runtime(env) -> bool:
    render_id = str(env.get("RENDER_SERVICE_ID", "")).strip()
    if render_id == MASTER_RENDER_SERVICE_ID:
        return False
    if render_id == CLONE_RENDER_SERVICE_ID:
        return True
    return (
        _enabled(env, "GREENCO_CLONE_INTERNAL_MODE")
        and str(env.get("GREENCO_CLONE_ID", "")).strip() == DEVELOPMENT_SERVICE_ID
    )


def evaluate_auto_start(env=None, *, database_available: bool = False) -> dict:
    """Return a transparent decision; this function never starts a worker itself."""
    env = env or {}
    reasons = []
    is_clone = _is_clone_runtime(env)
    worker_flag = (
        "GREENCO_CLONE_COORDINATOR_WORKER_ENABLED"
        if is_clone else "GREENCO_COORDINATOR_AUTO_START_ENABLED"
    )
    if not is_clone:
        reasons.append("service is not the portable Clone runtime")
    if is_clone and not _enabled(env, "GREENCO_CLONE_MATRIX_ISOLATED"):
        reasons.append("Clone database isolation is not verified")
    if is_clone and not str(env.get("GREENCO_CLONE_DATABASE_NAME", "")).strip():
        reasons.append("dedicated Clone database name is not configured")
    if not _enabled(env, worker_flag):
        reasons.append("service-scoped worker opt-in flag is off")
    if not _enabled(env, "GREENCO_PROGRAM_EVOLUTION_ENABLED"):
        reasons.append("Program Evolution AI is not enabled")
    if not database_available:
        reasons.append("work-order database is unavailable")
    return {
        "enabled": not reasons,
        "service_id": str(env.get("RENDER_SERVICE_ID", "")).strip()
                      or str(env.get("GREENCO_CLONE_ID", "")).strip() or None,
        "worker_flag": worker_flag,
        "reasons": reasons,
        "scope": "eligible queued work orders only",
        "approval_gates_preserved": True,
        "duplicate_prevention_preserved": True,
        "production_changes_authorized": False,
        "spending_authorized": False,
        "permission_changes_authorized": False,
        "external_actions_authorized": False,
    }
