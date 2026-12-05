"""Privacy-conscious trend analysis primitives for GreenCo Health Monitor.

No diagnosis, clinical thresholds, sensor access, storage, or background execution.
Accepts user-authorized observations supplied by a future native adapter.
"""
from __future__ import annotations

from datetime import datetime, timezone
from math import isfinite
from statistics import median
from typing import Any

VERSION = "greenco.health-monitor.v1"
MAX_OBSERVATIONS = 500
MAX_AGE_HOURS = 24 * 14

# Units are deliberately strict to prevent comparing unlike measurements.
SUPPORTED_METRICS = {
    "heart_rate": {"bpm"},
    "resting_heart_rate": {"bpm"},
    "respiratory_rate": {"breaths_per_minute"},
    "oxygen_saturation": {"percent"},
    "body_temperature": {"celsius", "fahrenheit"},
    "steps": {"count"},
    "sleep_duration": {"minutes"},
    "blood_glucose": {"mg_dl", "mmol_l"},
    "blood_pressure_systolic": {"mmhg"},
    "blood_pressure_diastolic": {"mmhg"},
}


def _timestamp(value: Any) -> datetime:
    if not isinstance(value, str):
        raise ValueError("Each observation needs an ISO-8601 timestamp.")
    try:
        parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError as exc:
        raise ValueError("Observation timestamp must be ISO-8601.") from exc
    if parsed.tzinfo is None:
        raise ValueError("Observation timestamp must include a timezone.")
    return parsed.astimezone(timezone.utc)


def validate_observations(observations: Any) -> list[dict]:
    if not isinstance(observations, list) or not observations:
        raise ValueError("Provide a non-empty list of health observations.")
    if len(observations) > MAX_OBSERVATIONS:
        raise ValueError(f"Provide no more than {MAX_OBSERVATIONS} observations.")
    cleaned = []
    for item in observations:
        if not isinstance(item, dict):
            raise ValueError("Each observation must be an object.")
        metric = item.get("metric")
        unit = item.get("unit")
        value = item.get("value")
        if metric not in SUPPORTED_METRICS or unit not in SUPPORTED_METRICS[metric]:
            raise ValueError("Unsupported metric or unit; do not compare unlike units.")
        if isinstance(value, bool) or not isinstance(value, (int, float)) or not isfinite(value):
            raise ValueError("Observation value must be a finite number.")
        if value < 0 or value > 1_000_000:
            raise ValueError("Observation value is outside accepted input bounds.")
        source = item.get("source")
        if not isinstance(source, str) or not source.strip() or len(source) > 100:
            raise ValueError("Each observation needs a short source label.")
        measured_at = _timestamp(item.get("measured_at"))
        cleaned.append({
            "metric": metric, "unit": unit, "value": float(value),
            "source": source.strip(), "measured_at": measured_at,
        })
    return cleaned


def analyze_health_observations(observations: Any, *, now: datetime | None = None) -> dict:
    """Summarize trends and data quality; statistical variation is not a clinical alert."""
    rows = validate_observations(observations)
    current = now or datetime.now(timezone.utc)
    if current.tzinfo is None:
        raise ValueError("Current time must include a timezone.")
    current = current.astimezone(timezone.utc)
    groups: dict[tuple[str, str], list[dict]] = {}
    for row in rows:
        key = (row["metric"], row["unit"])
        groups.setdefault(key, []).append(row)

    summaries = []
    for (metric, unit), group in sorted(groups.items()):
        group.sort(key=lambda x: x["measured_at"])
        values = [x["value"] for x in group]
        latest = group[-1]
        age_hours = max(0.0, (current - latest["measured_at"]).total_seconds() / 3600)
        baseline = values[:-1]
        baseline_median = median(baseline) if len(baseline) >= 3 else None
        deviation = None
        if baseline_median is not None:
            deviation = latest["value"] - baseline_median
        summaries.append({
            "metric": metric,
            "unit": unit,
            "sample_count": len(values),
            "latest_value": latest["value"],
            "latest_measured_at": latest["measured_at"].isoformat(),
            "latest_source": latest["source"],
            "latest_age_hours": round(age_hours, 2),
            "stale": age_hours > 24,
            "personal_baseline_median": baseline_median,
            "difference_from_personal_baseline": deviation,
            "trend_interpretation": (
                "insufficient_personal_history" if baseline_median is None
                else "variation_from_personal_baseline_only"
            ),
        })

    return {
        "version": VERSION,
        "status": "wellness_trend_summary_only",
        "diagnosis": None,
        "clinical_alerts": [],
        "metrics": summaries,
        "data_quality": {
            "observations_received": len(rows),
            "units_validated": True,
            "source_and_timestamp_required": True,
            "stale_data_flagged_after_hours": 24,
        },
        "guidance": (
            "This summary describes measurements and personal variation only. "
            "It does not establish whether a value is healthy, detect or rule out "
            "an emergency, or replace a clinician. Follow device instructions and "
            "contact a healthcare professional about concerning, persistent, sudden, "
            "or worsening changes. For a life-threatening concern, call 911."
        ),
        "limitations": [
            "No universal clinical thresholds are applied.",
            "A personal baseline is not a medical reference range.",
            "Wearable and phone measurements may be inaccurate, incomplete, or delayed.",
            "No observation does not mean the person is safe or being monitored.",
            "No data is stored or shared by this analysis function.",
        ],
    }
