"""Shared self-report helper for GreenCo AI components.

Each component owns its self_report() wrapper and supplies its own declared state.
Reports are auditable claims by code, not proof of independent intelligence.
"""
from __future__ import annotations

def submit(ai_id, *, operational_state="idle", evolution_state="evolving",
           implementation_state="partially_functional", current_location="unknown",
           current_activity="Loaded and waiting for invocation",
           evolution_notes="", evidence="component self-report"):
    import greenco_ai_registry
    return greenco_ai_registry.report_self_status(ai_id, {
        "operational_state": operational_state,
        "evolution_state": evolution_state,
        "implementation_state": implementation_state,
        "current_location": current_location,
        "current_activity": current_activity,
        "evolution_notes": evolution_notes,
        "reported_by": ai_id,
        "evidence": evidence,
    })
