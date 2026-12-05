"""Mandatory lifecycle registration and self-reporting contract for GreenCo AI components.

Call submit() as soon as a component is created/loaded. It ensures the component
exists in the registry before writing its first self-report. Call it again when
operational state, location, or activity changes. Reports are claims by the
component and must not be treated as proof of independent execution.
"""
from __future__ import annotations


def submit(
    ai_id,
    *,
    operational_state="idle",
    evolution_state="new",
    implementation_state="partially_functional",
    current_location="unknown",
    current_activity="Created/loaded; awaiting assigned work",
    evolution_notes="",
    evidence="component self-report",
    registration=None,
):
    """Register first if needed, then persist the component's current status.

    New AI modules should supply registration metadata:
    {name, role, domain, version, module_ref, capabilities}.
    Existing components remain compatible and receive conservative fallback
    metadata if they call this helper before explicit registration.
    """
    import greenco_ai_registry

    metadata = dict(registration or {})
    metadata.setdefault("ai_id", ai_id)
    metadata.setdefault("name", ai_id.replace("-", " ").replace("_", " ").title())
    metadata.setdefault("role", "GreenCo AI component; role metadata pending")
    metadata.setdefault("working_as", metadata["role"])
    metadata.setdefault("domain", "general")
    metadata.setdefault("module_ref", current_location if current_location != "unknown" else "not yet declared")
    metadata.setdefault("capabilities", [])

    greenco_ai_registry.ensure_schema()
    if greenco_ai_registry.get_ai(ai_id) is None:
        greenco_ai_registry.register_ai(metadata)

    return greenco_ai_registry.report_self_status(ai_id, {
        "operational_state": operational_state,
        "evolution_state": evolution_state,
        "implementation_state": implementation_state,
        "current_location": current_location,
        "current_activity": current_activity,
        "working_as": metadata["working_as"],
        "evolution_notes": evolution_notes,
        "reported_by": ai_id,
        "evidence": evidence,
    })


def report_activity(
    ai_id,
    *,
    operational_state,
    current_location,
    current_activity,
    evolution_state="evolving",
    implementation_state="partially_functional",
    evolution_notes="",
    evidence="component activity update",
    registration=None,
):
    """Update the registry when a component starts, changes, or finishes work."""
    return submit(
        ai_id,
        operational_state=operational_state,
        evolution_state=evolution_state,
        implementation_state=implementation_state,
        current_location=current_location,
        current_activity=current_activity,
        evolution_notes=evolution_notes,
        evidence=evidence,
        registration=registration,
    )
