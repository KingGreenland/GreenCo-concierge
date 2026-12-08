"""Read-only bridge from the site's nine-role workforce contract to the clone's AI registry.

The clone keeps greenco_ai_registry and coordinator_work_orders as its sole
runtime registry and queue. This module adds a logical role view without
creating duplicate workers, queues, or claiming unverified processes are live.
"""
from __future__ import annotations

from ai_workforce import ROLE_CATALOG, build_work_contract

# Existing clone component IDs from the active Clone Concierge registry.
# An empty list means the clone has no dedicated component for that logical role.
ROLE_BINDINGS = {
    "clone_concierge": ("greenco-concierge-evolution-test",),
    "clone_control": ("greenco-clone-control",),
    "research_information": ("greenco-librarian",),
    "requirements_planning": ("greenco-program-creation-ai",),
    "software_architecture": ("greenco-reasoning-core",),
    "programming_product_creation": ("greenco-creator-agent",),
    "qa_security_compliance": ("greenco-fix-coding-ai",),
    "integration_deployment": ("greenco-integration-deployment-ai",),
    "delivery_customer_support": ("greenco-conversation-ai",),
}


def build_workforce_inventory(registry_rows: list[dict]) -> dict:
    """Build a truthful role-to-component view from existing registry rows."""
    if not isinstance(registry_rows, list):
        raise TypeError("registry_rows must be a list")
    by_id = {
        row.get("ai_id"): row
        for row in registry_rows
        if isinstance(row, dict) and isinstance(row.get("ai_id"), str)
    }
    roles = []
    for role in ROLE_CATALOG:
        bindings = []
        for ai_id in ROLE_BINDINGS.get(role["role_id"], ()):
            row = by_id.get(ai_id)
            fresh = bool(row and row.get("signal_fresh") is True)
            availability = row.get("availability", "unknown") if row else "unregistered"
            bindings.append({
                "ai_id": ai_id,
                "registered": row is not None,
                "availability": availability,
                "signal_fresh": fresh,
                "runtime_verified": bool(
                    fresh and availability in {"available", "busy"}
                    and row.get("last_seen_at") is not None
                ),
            })
        roles.append({
            "role_id": role["role_id"],
            "title": role["title"],
            "floor_id": role["floor_id"],
            "specialty": role["specialty"],
            "work_contract": build_work_contract(role["role_id"]),
            "component_bindings": bindings,
            "dedicated_component_missing": not bool(bindings),
        })
    return {
        "role_count": len(roles),
        "roles": roles,
        "runtime_registry": "greenco_ai_registry",
        "task_queue": "coordinator_work_orders",
        "duplicate_registry_created": False,
        "runtime_instances_verified": any(
            item["runtime_verified"]
            for role in roles for item in role["component_bindings"]
        ),
    }


def load_workforce_inventory() -> dict:
    """Read the existing AI registry; do not create or activate workers."""
    import greenco_ai_registry
    rows = greenco_ai_registry.discover_ais(stale_after_seconds=120, limit=500)
    return build_workforce_inventory(rows)
