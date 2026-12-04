"""Conservative, non-diagnostic health guidance primitives for GreenCo.

This is a safety scaffold, not a medical device, clinician, continuous monitor,
or validated triage service. Native HealthKit/Health Connect adapters are separate.
"""
from __future__ import annotations

import re
from typing import Any

HEALTH_RESULT_VERSION = "greenco.health-guidance.v1"
MAX_SYMPTOM_TEXT = 3000

# High-level red-flag phrases from MedlinePlus, CDC, and AHA emergency guidance.
# This list is intentionally conservative and incomplete; absence of a match
# must never be interpreted as evidence that a person is safe.
EMERGENCY_PHRASES = (
    "severe chest pain", "chest pressure", "chest pain",
    "severe shortness of breath", "can't breathe", "cannot breathe",
    "difficulty breathing", "stopped breathing", "not breathing",
    "face drooping", "one side of the face", "one side is weak", "one-sided weakness",
    "weakness on one side", "sudden weakness", "sudden numbness",
    "slurred speech", "speech is slurred", "trouble speaking", "cannot speak",
    "sudden confusion", "sudden vision loss", "sudden loss of vision",
    "sudden severe headache", "unconscious", "unresponsive",
    "fainting", "seizure", "severe bleeding", "choking",
    "severe allergic reaction", "throat swelling", "swelling of the tongue",
)

SOURCES = [
    {
        "name": "MedlinePlus — When to use the emergency room (adult)",
        "url": "https://medlineplus.gov/ency/patientinstructions/000593.htm",
        "kind": "government_health_reference",
    },
    {
        "name": "CDC — Signs and Symptoms of Stroke",
        "url": "https://www.cdc.gov/stroke/signs-symptoms/",
        "kind": "government_health_reference",
    },
    {
        "name": "American Heart Association — Heart Attack, Stroke and Cardiac Arrest Symptoms",
        "url": "https://www.heart.org/en/about-us/heart-attack-and-stroke-symptoms",
        "kind": "professional_health_organization",
    },
    {
        "name": "FDA — Clinical Decision Support Software",
        "url": "https://www.fda.gov/medical-devices/digital-health-center-excellence/step-6-software-function-intended-provide-clinical-decision-support",
        "kind": "regulatory_guidance",
    },
]


def _clean_text(value: Any, limit: int = MAX_SYMPTOM_TEXT) -> str:
    if not isinstance(value, str):
        return ""
    return re.sub(r"\s+", " ", value).strip()[:limit]


def detect_emergency_red_flags(symptoms: str) -> list[str]:
    """Return matching red-flag categories; never claims to rule emergencies out."""
    text = _clean_text(symptoms).casefold()
    if not text:
        return []
    # Do not let simple negation trigger an emergency result for that phrase.
    matches = []
    for phrase in EMERGENCY_PHRASES:
        pattern = r"(?<![a-z])" + re.escape(phrase) + r"(?![a-z])"
        for match in re.finditer(pattern, text):
            prefix = text[max(0, match.start() - 24):match.start()]
            if re.search(r"\b(no|not|never|without|denies|denied)\s+(?:any\s+)?$", prefix):
                continue
            matches.append(phrase)
            break
    return sorted(set(matches))


def prepare_emergency_response(red_flags: list[str], location: Any = None) -> dict:
    """Prepare immediate human/device emergency action; does not place a call or dispatch."""
    if not red_flags:
        return {"required": False, "call_number": None, "call_status": "not_required_by_this_check"}
    location_status = "unavailable"
    location_summary = None
    if isinstance(location, dict):
        lat, lon = location.get("latitude"), location.get("longitude")
        accuracy, captured_at = location.get("accuracy_m"), location.get("captured_at")
        if (isinstance(lat, (int, float)) and not isinstance(lat, bool) and -90 <= lat <= 90
            and isinstance(lon, (int, float)) and not isinstance(lon, bool) and -180 <= lon <= 180
            and isinstance(accuracy, (int, float)) and not isinstance(accuracy, bool)
            and 0 <= accuracy <= 10000 and isinstance(captured_at, str) and captured_at.strip()):
            location_status = "device_location_supplied_unverified"
            location_summary = {"latitude": lat, "longitude": lon, "accuracy_m": accuracy,
                                "captured_at": captured_at[:64],
                                "warning": "Confirm the exact street address, building, floor, and access details with the dispatcher."}
    return {
        "required": True,
        "priority": "immediate_life_threatening_emergency",
        "call_number": "911",
        "call_instruction": "Call 911 now. Put the phone on speaker if possible and follow the dispatcher instructions. Do not wait for this app.",
        "call_status": "not_placed_by_server",
        "dispatch_status": "not_contacted",
        "location_status": location_status,
        "location": location_summary,
        "location_instruction": "Tell the dispatcher the exact location, including street address, apartment/room, floor, entrance, and callback number. Do not assume coordinates were transmitted.",
        "matched_warning_signs": sorted(set(red_flags)),
        "handoff_url": "/emergency-call",
        "handoff_mode": "user_initiated_device_dialer",
        "automated_calling_enabled": False,
        "automated_dispatch_enabled": False,
        "reason": "This server cannot place a 911 call, verify device location, or confirm dispatch. A native device emergency-call workflow and authorized emergency-services integration are not yet implemented or certified."
    }


def assess_reported_symptoms(symptoms: str, *, age_years: int | None = None, emergency_location: Any = None) -> dict:
    """Conservative safety routing for self-reported symptoms, not diagnosis."""
    cleaned = _clean_text(symptoms)
    if not cleaned:
        raise ValueError("Describe the symptoms or concern before requesting guidance.")
    if age_years is not None and (
        isinstance(age_years, bool) or not isinstance(age_years, int)
        or age_years < 0 or age_years > 120
    ):
        raise ValueError("Age must be a whole number from 0 to 120.")

    red_flags = detect_emergency_red_flags(cleaned)
    if red_flags:
        urgency = "emergency_now"
        guidance = (
            "Call 911 (or your local emergency number) now. Do not wait for this "
            "app to assess the symptoms, and do not drive yourself if emergency "
            "care may be needed. Follow the emergency dispatcher's instructions."
        )
    else:
        urgency = "not_determined"
        guidance = (
            "This system cannot determine whether the symptoms are safe or identify "
            "their cause. If symptoms are severe, sudden, worsening, unusual, or "
            "you are worried, contact a qualified healthcare professional or urgent "
            "care service promptly. For a life-threatening concern, call 911."
        )

    return {
        "version": HEALTH_RESULT_VERSION,
        "status": "safety_guidance_only",
        "diagnosis": None,
        "urgency": urgency,
        "matched_red_flags": red_flags,
        "emergency_action": prepare_emergency_response(red_flags, emergency_location),
        "guidance": guidance,
        "limitations": [
            "A missing red-flag match does not rule out an emergency.",
            "This text check is not a validated symptom checker or medical diagnosis.",
            "Do not start, stop, or change medication based on this response.",
            "Sensor readings may be delayed, incomplete, inaccurate, or unavailable.",
        ],
        "sources": SOURCES,
        "human_clinician_review_required_for_clinical_protocols": True,
    }


def health_monitoring_consent(*, explicit_opt_in: bool, background_opt_in: bool) -> dict:
    """Represent consent state; this function does not access phone health data."""
    return {
        "monitoring_enabled": explicit_opt_in is True,
        "background_monitoring_enabled": (
            explicit_opt_in is True and background_opt_in is True
        ),
        "native_health_api_connected": False,
        "sensor_data_accessed": False,
        "continuous_monitoring_claimed": False,
    }


def create_health_education_video_brief(urgency: str, topic: str) -> dict:
    """Prepare a general education-video brief; never an advertisement or diagnosis."""
    if urgency not in {"emergency_now", "not_determined", "routine_education"}:
        raise ValueError("Unsupported health guidance urgency.")
    safe_topic = _clean_text(topic, 300)
    if not safe_topic:
        raise ValueError("Provide a health education topic.")
    if urgency == "emergency_now":
        return {
            "created": False,
            "reason": "Emergency guidance must not be delayed by media creation.",
            "instruction": "Show emergency instructions immediately; call emergency services.",
        }
    return {
        "created": True,
        "media_type": "general_health_education",
        "commercial_ad": False,
        "topic": safe_topic,
        "script_requirements": [
            "Use current, cited public-health and peer-reviewed sources.",
            "Explain uncertainty and when to seek professional care.",
            "Do not diagnose the viewer or prescribe individualized treatment.",
            "Have qualified clinical reviewers approve the script before publication.",
        ],
        "personal_health_data_used_for_ad_targeting": False,
        "publish_without_clinical_review": False,
    }
