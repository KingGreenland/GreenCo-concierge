"""Clone-owned GreenCo Filing System facade.

The public identity is intentionally separate from the legacy Librarian module
names retained internally for compatibility. Clone routes use this facade so
Master/remote runtimes fail closed and cannot control Clone filing operations.
"""
from __future__ import annotations

import os
from typing import Any

CLONE_SERVICE_ID = "srv-dc9j8jou01pc73a9sa10"
SYSTEM_ID = "greenco-filing-system-clone"
SYSTEM_NAME = "GreenCo Clone Filing System"
VERSION = "greenco-filing-system/1.0.0"


class FilingSystemAccessError(PermissionError):
    """Raised when a non-Clone runtime attempts to control Clone filing."""


class FilingSystemRequestError(ValueError):
    """Raised for invalid filing-system requests."""


# Compatibility name for existing HTTP error handling during the transition.
LibrarianRequestError = FilingSystemRequestError


def self_report() -> dict:
    require_clone_owner()
    from greenco_ai_self_reporting import submit
    return submit(
        SYSTEM_ID,
        operational_state="active",
        evolution_state="evolving",
        implementation_state="partially_functional",
        current_location="greenco_filing_system.py",
        current_activity="Managing the Clone-owned filing, catalog, document retrieval, and research intake boundary.",
        evidence="Clone-only Filing System facade with Master-runtime denial and compatibility adapters.",
        registration={
            "ai_id": SYSTEM_ID,
            "name": SYSTEM_NAME,
            "role": "Clone Concierge filing, cataloging, document retrieval, and records ownership",
            "working_as": "Owns filing operations for the Clone Concierge; indexes approved local materials and routes bounded research intake without Master fallback.",
            "domain": "knowledge",
            "version": VERSION,
            "module_ref": "greenco_filing_system.py",
            "capabilities": ["filing_request_intake", "filing_catalog_index", "filing_search_retrieval", "filing_coverage_checks"],
        },
    )


def require_clone_owner() -> None:
    service_id = os.environ.get("RENDER_SERVICE_ID", "").strip()
    if service_id and service_id != CLONE_SERVICE_ID:
        raise FilingSystemAccessError(
            "The GreenCo Clone Filing System is owned by the Clone Concierge; "
            "Master and non-Clone runtimes are denied."
        )


def matrix_status() -> dict[str, Any]:
    require_clone_owner()
    import greenco_knowledge_matrix as matrix
    result = matrix.matrix_status()
    return {**result, "system_id": SYSTEM_ID, "system_name": SYSTEM_NAME,
            "owner": "clone_concierge", "master_connected": False}


def list_research_tasks(*, status: str | None = None, limit: int = 50) -> list[dict]:
    require_clone_owner()
    import greenco_knowledge_matrix as matrix
    return matrix.list_research_tasks(status=status, limit=limit)


def index_local_library() -> dict[str, Any]:
    require_clone_owner()
    import greenco_knowledge_matrix as matrix
    return matrix.index_local_library()


def submit_request(**kwargs) -> dict:
    require_clone_owner()
    import librarian_orchestrator as legacy
    try:
        return legacy.submit_request(**kwargs)
    except legacy.LibrarianRequestError as exc:
        raise FilingSystemRequestError(str(exc)) from exc


def build_worker_adapter():
    import librarian_orchestrator as legacy
    delegate = legacy.build_worker_adapter()
    def clone_owned_adapter(job):
        require_clone_owner()
        return delegate(job)
    return clone_owned_adapter
