"""Guarded automatic start policy for the development coordinator worker.

Automatic startup is opt-in, limited to the isolated development Render service,
and requires Program Evolution plus a configured database. Queue-level approval,
dependency, capability, lease and retry rules remain enforced by CoordinatorWorker.
"""
from __future__ import annotations

DEVELOPMENT_SERVICE_ID = "srv-dc9j8jou01pc73a9sa10"


def _enabled(env, name: str) -> bool:
    return str(env.get(name, "")).strip().lower() == "true"


def evaluate_auto_start(env=None, *, database_available: bool = False) -> dict:
    """Return a transparent decision; this function never starts a worker itself."""
    env = env or {}
    reasons = []
    worker_flag = (
        "GREENCO_CLONE_COORDINATOR_WORKER_ENABLED"
        if str(env.get("RENDER_SERVICE_ID", "")).strip() == DEVELOPMENT_SERVICE_ID
        else "GREENCO_COORDINATOR_AUTO_START_ENABLED"
    )
    if not _enabled(env, worker_flag):
        reasons.append("service-scoped worker opt-in flag is off")
    if not _enabled(env, "GREENCO_PROGRAM_EVOLUTION_ENABLED"):
        reasons.append("Program Evolution AI is not enabled")
    if str(env.get("RENDER_SERVICE_ID", "")).strip() != DEVELOPMENT_SERVICE_ID:
        reasons.append("service is not the isolated development service")
    if not database_available:
        reasons.append("work-order database is unavailable")
    return {
        "enabled": not reasons,
        "service_id": str(env.get("RENDER_SERVICE_ID", "")).strip() or None,\n        "worker_flag": worker_flag,
        "reasons": reasons,
        "scope": "eligible queued work orders only",
        "approval_gates_preserved": True,
        "duplicate_prevention_preserved": True,
        "production_changes_authorized": False,
        "spending_authorized": False,
        "permission_changes_authorized": False,
        "external_actions_authorized": False,
    }
