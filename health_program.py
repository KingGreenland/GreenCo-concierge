"""Unified, stateless GreenCo Health Center assessment coordinator.

Combines existing non-diagnostic intake, emergency-warning, trend, and
skin/sleep context modules. Emergency warning signs take precedence.
No persistence, diagnosis, sensor access, background monitoring, or dispatch.
"""
from __future__ import annotations

from typing import Any

import critical_event_detection
import health_context
import health_evaluation
import health_monitor
import health_safety

VERSION = "greenco.health-center.v1"
ALLOWED_KEYS = {
    "critical_event", "symptoms", "evaluation", "observations",
    "skin_observations", "sleep_events",
}


def run_health_program(payload: Any) -> dict:
    """Run supplied health modules in a safety-first, stateless sequence."""
    if not isinstance(payload, dict):
        raise ValueError("Provide a Health Center request object.")
    unknown = set(payload) - ALLOWED_KEYS
    if unknown:
        raise ValueError("Unsupported Health Center sections: " + ", ".join(sorted(unknown)))
    if not payload:
        raise ValueError("Provide at least one health section to assess.")

    result = {
        "version": VERSION,
        "status": "completed_non_diagnostic_assessment",
        "diagnosis": None,
        "clinical_clearance": None,
        "emergency": None,
        "sections": {},
        "privacy": {
            "persisted": False,
            "sensor_accessed": False,
            "background_monitoring": False,
            "location_collected": False,
            "health_data_used_for_advertising": False,
        },
        "limitations": [
            "This program organizes supplied information; it does not diagnose or rule out disease.",
            "Missing or unavailable information remains unknown, not normal.",
            "A negative screen is not medical clearance.",
            "No phone or wearable data is accessed automatically.",
            "No information is saved by this coordinator.",
        ],
    }

    # First: structured critical-event warning signs. Never delay this for
    # routine intake, trend analysis, skin/sleep context, or product review.
    critical = payload.get("critical_event")
    if critical is not None:
        critical_result = critical_event_detection.screen_critical_event(critical)
        result["emergency"] = critical_result
        result["sections"]["critical_event"] = critical_result
        if critical_result["screening_result"] == "call_911_now":
            result["status"] = "emergency_warning_signs_detected"
            result["instruction"] = (
                "Call 911 now. Do not continue routine assessment or wait for this app. "
                "Follow the emergency dispatcher’s instructions."
            )
            result["sections_skipped"] = [
                key for key in ("symptoms", "evaluation", "observations",
                                "skin_observations", "sleep_events")
                if key in payload
            ]
            return result

    # Free-text safety check is also performed before routine processing.
    symptoms = payload.get("symptoms")
    if symptoms is not None:
        if not isinstance(symptoms, str) or not symptoms.strip():
            raise ValueError("Symptoms must be a non-empty text description.")
        symptom_result = health_safety.assess_reported_symptoms(symptoms)
        result["sections"]["symptoms"] = symptom_result
        if symptom_result["urgency"] == "emergency_now":
            result["status"] = "emergency_warning_signs_detected"
            result["instruction"] = symptom_result["guidance"]
            result["sections_skipped"] = [
                key for key in ("evaluation", "observations",
                                "skin_observations", "sleep_events")
                if key in payload
            ]
            return result

    evaluation = payload.get("evaluation")
    if evaluation is not None:
        result["sections"]["evaluation"] = health_evaluation.evaluate_health_intake(evaluation)

    observations = payload.get("observations")
    if observations is not None:
        result["sections"]["trends"] = health_monitor.analyze_health_observations(observations)

    skin = payload.get("skin_observations")
    sleep = payload.get("sleep_events")
    if skin is not None or sleep is not None:
        result["sections"]["context"] = health_context.analyze_context_observations(
            skin_observations=skin, sleep_events=sleep
        )

    return result
