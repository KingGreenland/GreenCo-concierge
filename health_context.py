"""Multimodal context patterning for GreenCo Health Monitor.

Stores nothing and makes no diagnoses. Inputs are user-authorized, structured
observations supplied by future native/photo/sleep integrations.
"""
from __future__ import annotations
from datetime import datetime, timezone
from collections import defaultdict
from typing import Any

VERSION = "greenco.health-context.v1"
SKIN_FEATURES = {
    "color_change": {"paler", "darker", "blue_gray", "yellow", "red", "purple", "unchanged", "not_sure"},
    "surface": {"rash", "dryness", "scaling", "blister", "ulcer", "bruising", "swelling", "lesion", "none", "other", "not_sure"},
    "sensation": {"itching", "pain", "tenderness", "burning", "numbness", "none", "not_sure"},
    "temperature_feel": {"warm", "hot", "cool", "cold", "unchanged", "not_assessed"},
    "location": {"face", "lips", "hands", "feet", "torso", "arms", "legs", "multiple", "other"},
}
SLEEP_EVENT_TYPES = {"sleep_start", "wake"}
MAX_ENTRIES = 300


def _dt(value):
    if not isinstance(value, str):
        raise ValueError("Timestamp must be ISO-8601.")
    try:
        result = datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError as exc:
        raise ValueError("Timestamp must be ISO-8601.") from exc
    if result.tzinfo is None:
        raise ValueError("Timestamp must include timezone.")
    return result.astimezone(timezone.utc)


def analyze_context_observations(skin_observations: Any = None, sleep_events: Any = None) -> dict:
    """Summarize temporal co-occurrence; no causal or diagnostic inference."""
    skin_observations = [] if skin_observations is None else skin_observations
    sleep_events = [] if sleep_events is None else sleep_events
    if not isinstance(skin_observations, list) or not isinstance(sleep_events, list):
        raise ValueError("Skin observations and sleep events must be lists.")
    if len(skin_observations) + len(sleep_events) > MAX_ENTRIES:
        raise ValueError(f"Provide no more than {MAX_ENTRIES} total entries.")

    skin = []
    for item in skin_observations:
        if not isinstance(item, dict):
            raise ValueError("Each skin observation must be an object.")
        features = item.get("features")
        if not isinstance(features, dict) or not features:
            raise ValueError("Skin observation needs structured features.")
        clean_features = {}
        for key, value in features.items():
            if key not in SKIN_FEATURES or value not in SKIN_FEATURES[key]:
                raise ValueError("Unsupported skin observation feature or value.")
            clean_features[key] = value
        source = item.get("source")
        if source not in {"self_report", "caregiver_report", "clinician_note", "image_review_pending"}:
            raise ValueError("Skin observation source must be identified.")
        skin.append({
            "observed_at": _dt(item.get("observed_at")),
            "features": clean_features,
            "source": source,
            "change_from_personal_baseline": item.get("change_from_personal_baseline") is True,
        })

    events = []
    for item in sleep_events:
        if not isinstance(item, dict) or item.get("event") not in SLEEP_EVENT_TYPES:
            raise ValueError("Sleep event must be sleep_start or wake.")
        events.append({"event": item["event"], "at": _dt(item.get("at"))})
    events.sort(key=lambda x: x["at"])

    sessions = []
    pending = None
    for event in events:
        if event["event"] == "sleep_start":
            pending = event["at"]
        elif pending is not None and event["at"] > pending:
            minutes = (event["at"] - pending).total_seconds() / 60
            if minutes <= 24 * 60:
                sessions.append({"sleep_start": pending.isoformat(), "wake": event["at"].isoformat(), "duration_minutes": round(minutes)})
            pending = None

    counts = defaultdict(int)
    for item in skin:
        for feature, value in item["features"].items():
            counts[f"{feature}:{value}"] += 1

    return {
        "version": VERSION,
        "status": "observational_pattern_summary_only",
        "diagnosis": None,
        "causal_relationships_established": False,
        "skin_observations": {
            "count": len(skin),
            "feature_counts": dict(sorted(counts.items())),
            "personal_baseline_changes_reported": sum(x["change_from_personal_baseline"] for x in skin),
            "records": [{
                "observed_at": x["observed_at"].isoformat(),
                "features": x["features"],
                "source": x["source"],
                "change_from_personal_baseline": x["change_from_personal_baseline"],
            } for x in skin],
        },
        "sleep": {
            "completed_sessions": sessions,
            "completed_session_count": len(sessions),
            "unpaired_events": len(events) - 2 * len(sessions),
        },
        "patterning_note": (
            "These observations can be compared over time and aligned by timestamp "
            "with other authorized health measurements. Co-occurrence is not causation. "
            "Skin appearance varies with lighting, camera processing, and natural skin tone."
        ),
        "limitations": [
            "This function does not inspect images or access sensors.",
            "No race, ethnicity, identity, or disease is inferred from skin appearance.",
            "No clinical thresholds, diagnosis, or emergency clearance are produced.",
            "Image-based analysis requires standardized capture, quality rejection, "
            "diverse validation, and clinician oversight before clinical use.",
            "Sleep timing does not establish sleep quality or a sleep disorder.",
            "No observations are stored or shared by this function.",
        ],
    }
