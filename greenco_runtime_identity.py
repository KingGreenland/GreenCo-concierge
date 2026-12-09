"""Provider-independent, explicit runtime identity for GreenCo deployments."""
from __future__ import annotations
import os

CLONE_CONCIERGE_ID = "greenco-concierge-evolution-test"
RENDER_CLONE_SERVICE_ID = "srv-dc9j8jou01pc73a9sa10"
RENDER_MASTER_SERVICE_ID = "srv-dc83l9tg1s2s738k9cfg"


def is_master_runtime() -> bool:
    """True only for the known suspended Master service identity."""
    return os.environ.get("RENDER_SERVICE_ID", "").strip() == MASTER_RENDER_SERVICE_ID


def is_clone_runtime() -> bool:
    """Recognize the known Clone or an explicitly identified migrated Clone.

    A Master service ID always wins over Clone flags to prevent accidental
    cross-targeting. New hosts must set both explicit Clone identity variables.
    """
    service_id = os.environ.get("RENDER_SERVICE_ID", "").strip()
    if service_id == RENDER_MASTER_SERVICE_ID:
        return False
    if service_id == RENDER_CLONE_SERVICE_ID:
        return True
    return (
        os.environ.get("GREENCO_CLONE_INTERNAL_MODE", "").strip().lower() == "true"
        and os.environ.get("GREENCO_CLONE_ID", "").strip() == CLONE_CONCIERGE_ID
    )


def service_scope() -> str:
    service_id = os.environ.get("RENDER_SERVICE_ID", "").strip()
    if is_clone_runtime():
        return "clone"
    if service_id == RENDER_MASTER_SERVICE_ID:
        return "master"
    return "local"


def logical_service_id() -> str:
    service_id = os.environ.get("RENDER_SERVICE_ID", "").strip()
    if is_clone_runtime():
        return (
            service_id
            or os.environ.get("GREENCO_CLONE_SERVICE_ID", "").strip()
            or os.environ.get("GREENCO_CLONE_ID", "").strip()
            or CLONE_CONCIERGE_ID
        )
    return service_id or "local"
