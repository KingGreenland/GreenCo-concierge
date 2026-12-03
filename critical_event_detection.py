"""Structured emergency-warning recognition for GreenCo Health Monitor.

This is a conservative, non-diagnostic safety router based on public AHA warning
signs. It is NOT a validated medical device, sensor classifier, or autonomous
emergency dispatch service. A positive warning-sign screen means call 911 now;
a negative screen never rules out an emergency.
"""
from __future__ import annotations

from datetime import datetime

VERSION = "greenco.critical-event-screen.v1"
CLINICAL_VALIDATION_STATUS = "not_clinically_validated"
AUTONOMOUS_DISPATCH_ENABLED = False

SOURCES = [
    {
        "name": "American Heart Association — Heart Attack, Stroke and Cardiac Arrest Symptoms",
        "url": "https://www.heart.org/en/about-us/heart-attack-and-stroke-symptoms",
        "reviewed": "2026-12-03",
    },
    {
        "name": "American Heart Association — Adult Basic Life Support",
        "url": "https://cpr.heart.org/en/resuscitation-science/cpr-and-ecc-guidelines/adult-basic-life-support",
        "reviewed": "2026-12-03",
    },
]

# Input is structured observations reported by the person or a witness.
# Do not derive these booleans from unvalidated wearable data or an LLM.
FIELDS = {
    "chest_discomfort", "upper_body_discomfort", "shortness_of_breath",
    "cold_sweat", "nausea", "lightheadedness",
    "sudden_balance_loss", "sudden_vision_change", "face_drooping",
    "one_sided_arm_weakness", "speech_difficulty", "sudden_confusion",
    "unresponsive", "absent_or_abnormal_breathing",
}
SOURCES_ALLOWED = {"self_report", "witness_report", "clinician_report", "device_observation"}


def screen_critical_event(observations: dict) -> dict:
    """Recognize AHA warning signs; never diagnose or clear a person as safe."""
    if not isinstance(observations, dict):
        raise ValueError("Observations must be an object.")
    unknown = set(observations) - FIELDS - {"source", "observed_at", "onset_sudden"}
    if unknown:
        raise ValueError("Unsupported observation fields: " + ", ".join(sorted(unknown)))
    source = observations.get("source")
    if source not in SOURCES_ALLOWED:
        raise ValueError("Provide a recognized observation source.")
    observed_at = observations.get("observed_at")
    if not isinstance(observed_at, str) or not observed_at.strip() or len(observed_at) > 64:
        raise ValueError("Provide the observation timestamp.")
    try:
        parsed_timestamp = datetime.fromisoformat(observed_at.replace("Z", "+00:00"))
    except ValueError as exc:
        raise ValueError("Observation timestamp must be ISO-8601.") from exc
    if parsed_timestamp.tzinfo is None:
        raise ValueError("Observation timestamp must include a timezone.")
    onset_sudden = observations.get("onset_sudden")
    if onset_sudden is not None and not isinstance(onset_sudden, bool):
        raise ValueError("onset_sudden must be true, false, or omitted as unknown.")
    values = {}
    for field in FIELDS:
        # Missing is unknown, never silently converted to "symptom absent".
        value = observations.get(field)
        if value is not None and not isinstance(value, bool):
            raise ValueError(field + " must be true, false, or omitted as unknown.")
        values[field] = value

    reasons = []
    categories = []

    # AHA cardiac-arrest recognition: unresponsive plus absent/abnormal breathing.
    if values["unresponsive"] and values["absent_or_abnormal_breathing"]:
        categories.append("possible_cardiac_arrest")
        reasons.append("person_unresponsive_and_not_breathing_normally")

    # AHA BE-FAST stroke warning signs. A single sudden sign warrants 911.
    stroke_fields = (
        "sudden_balance_loss", "sudden_vision_change", "face_drooping",
        "one_sided_arm_weakness", "speech_difficulty", "sudden_confusion",
    )
    # If a stroke warning sign is reported but onset is unknown, do not
    # suppress the emergency route. Only an explicitly non-sudden report is
    # excluded from this particular sudden-onset rule; it is never medical clearance.
    if onset_sudden is not False and any(values[name] for name in stroke_fields):
        categories.append("possible_stroke")
        reasons.extend(name for name in stroke_fields if values[name])

    # AHA heart-attack warning signs. Do not require a particular combination.
    heart_fields = (
        "chest_discomfort", "upper_body_discomfort", "shortness_of_breath",
        "cold_sweat", "nausea", "lightheadedness",
    )
    if any(values[name] for name in heart_fields):
        categories.append("possible_heart_attack")
        reasons.extend(name for name in heart_fields if values[name])

    emergency = bool(categories)
    return {
        "version": VERSION,
        "status": "emergency_warning_signs_detected" if emergency else "no_warning_sign_matched",
        "screening_result": "call_911_now" if emergency else "not_determined",
        "possible_event_categories": sorted(set(categories)),
        "matched_observations": sorted(set(reasons)),
        "diagnosis": None,
        "safe_to_wait": False if emergency else None,
        "instruction": (
            "Call 911 now. Do not wait for this app, additional measurements, "
            "or a definitive diagnosis. Follow the dispatcher’s instructions."
            if emergency else
            "No listed warning sign was matched. This does not rule out an emergency. "
            "If symptoms are sudden, severe, worsening, unusual, or concerning, call 911 "
            "or seek urgent medical help."
        ),
        "call_status": "not_placed_by_server" if emergency else "not_initiated",
        "dispatch_status": "not_contacted",
        "autonomous_dispatch_enabled": False,
        "clinical_validation_status": CLINICAL_VALIDATION_STATUS,
        "autonomous_activation_blockers": [
            "licensed clinical protocol approval",
            "prospective and independent validation across intended populations",
            "medical-device regulatory assessment and required authorization",
            "validated compatible sensor integrations and data-quality controls",
            "authorized emergency monitoring/PSAP integration and operational agreements",
            "native-device reliability, location, privacy, security, and failure-mode testing",
        ],
        "source": source,
        "observed_at": observed_at,
        "unknown_observations": sorted(name for name, value in values.items() if value is None) + (["onset_sudden"] if onset_sudden is None else []),
        "input_completeness": "partial_or_unknown" if onset_sudden is None or any(value is None for value in values.values()) else "all_fields_reported",
        "sources": SOURCES,
        "limitations": [
            "This rule-based screen recognizes selected warning signs; it does not diagnose.",
            "A negative result is not medical clearance and must not be used to reassure.",
            "Consumer wearables alone cannot establish a heart attack or stroke as fact.",
            "No single heart-rate, oxygen, movement, or sleep reading is used as an emergency diagnosis.",
            "This endpoint does not call 911, contact a dispatcher, transmit location, or verify dispatch.",
        ],
    }
