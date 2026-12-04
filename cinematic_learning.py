"""Rights-aware cinematic evaluation and improvement records for GreenCo.

This module does not scrape, download, or train on internet media. It stores
source metadata, human/automated evaluations, and conservative recommendations.
A reference is training-eligible only after explicit rights and consent checks.
"""
from __future__ import annotations

from dataclasses import asdict, dataclass
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import re
from typing import Any, Iterable

SCHEMA_VERSION = "1.0"
LICENSE_STATES = {
    "public_domain", "cc0", "cc_by", "cc_by_sa", "commercial_license",
    "research_only", "unknown", "prohibited",
}
SCORE_FIELDS = (
    "motion_blur_naturalness", "subject_clarity", "depth_separation",
    "fine_detail", "highlight_retention", "shadow_detail", "color_fidelity",
    "temporal_coherence", "camera_continuity", "water_realism",
)
SCENE_TYPES = {
    "fast_action", "slow_detail", "bright_sunlight", "dusk", "night",
    "rain", "ocean", "underwater", "mixed",
}


def _now() -> str:
    return datetime.now(timezone.utc).isoformat()


def _bounded_text(value: str, field: str, maximum: int = 500) -> str:
    if not isinstance(value, str) or not value.strip() or len(value) > maximum:
        raise ValueError(f"{field} must be a non-empty string of at most {maximum} characters")
    return value.strip()


@dataclass(frozen=True)
class ReferenceSource:
    source_id: str
    title: str
    url: str
    source_type: str
    license_state: str = "unknown"
    rights_verified: bool = False
    commercial_use_allowed: bool = False
    model_training_allowed: bool = False
    attribution_required: bool = True
    notes: str = ""

    def validate(self) -> None:
        _bounded_text(self.source_id, "source_id", 120)
        _bounded_text(self.title, "title", 300)
        _bounded_text(self.url, "url", 2000)
        if not self.url.startswith(("https://", "http://")):
            raise ValueError("reference URL must use HTTP(S)")
        if self.license_state not in LICENSE_STATES:
            raise ValueError("unsupported license_state")
        if self.model_training_allowed and not (
            self.rights_verified and self.license_state in
            {"public_domain", "cc0", "cc_by", "cc_by_sa", "commercial_license"}
        ):
            raise ValueError("model training requires verified rights and a compatible license")
        if self.commercial_use_allowed and not self.rights_verified:
            raise ValueError("commercial use requires verified rights")


@dataclass(frozen=True)
class CinematicEvaluation:
    evaluation_id: str
    scene_type: str
    reference_id: str
    render_id: str
    scores: dict[str, float]
    reviewer_type: str = "human"
    notes: str = ""
    created_at: str = ""

    def validate(self) -> None:
        _bounded_text(self.evaluation_id, "evaluation_id", 120)
        _bounded_text(self.reference_id, "reference_id", 120)
        _bounded_text(self.render_id, "render_id", 120)
        if self.scene_type not in SCENE_TYPES:
            raise ValueError("unsupported scene_type")
        if self.reviewer_type not in {"human", "automated", "expert"}:
            raise ValueError("reviewer_type must be human, expert, or automated")
        if not isinstance(self.scores, dict) or not self.scores:
            raise ValueError("scores must be a non-empty object")
        unknown = set(self.scores) - set(SCORE_FIELDS)
        if unknown:
            raise ValueError(f"unknown score fields: {sorted(unknown)}")
        for key, score in self.scores.items():
            if isinstance(score, bool) or not isinstance(score, (int, float)) or not 1 <= score <= 5:
                raise ValueError(f"{key} must be a numeric score from 1 to 5")


def training_eligibility(source: ReferenceSource) -> tuple[bool, str]:
    source.validate()
    if not source.rights_verified:
        return False, "Rights have not been verified."
    if not source.model_training_allowed:
        return False, "The source does not explicitly permit model training."
    if source.license_state in {"research_only", "unknown", "prohibited"}:
        return False, "The source license does not permit commercial model training."
    return True, "Verified source permits model training, subject to its attribution and license terms."


def improvement_recommendations(scene_type: str, scores: dict[str, float]) -> list[str]:
    """Return bounded, explainable next-step suggestions; never changes model weights."""
    if scene_type not in SCENE_TYPES:
        raise ValueError("unsupported scene_type")
    recommendations: list[str] = []
    if scene_type == "fast_action":
        if scores.get("motion_blur_naturalness", 5) < 4:
            recommendations.append("Tune shutter/motion-blur response against measured subject velocity; protect the subject silhouette.")
        if scores.get("subject_clarity", 5) < 4:
            recommendations.append("Improve subject tracking and reduce blur on the tracked subject relative to the background.")
        if scores.get("temporal_coherence", 5) < 4:
            recommendations.append("Evaluate optical-flow consistency and reduce frame-to-frame warping or flicker.")
    if scene_type == "slow_detail" and scores.get("fine_detail", 5) < 4:
        recommendations.append("Increase texture preservation and test focus/sharpening without creating edge halos.")
    if scene_type in {"bright_sunlight", "dusk", "night"}:
        if scores.get("highlight_retention", 5) < 4:
            recommendations.append("Improve highlight roll-off and retain bright-surface texture.")
        if scores.get("shadow_detail", 5) < 4:
            recommendations.append("Adjust the tone curve to preserve shadow detail without lifting blacks unnaturally.")
        if scores.get("color_fidelity", 5) < 4:
            recommendations.append("Calibrate scene-specific white balance and hue retention; validate dusk orange separately.")
    if scene_type in {"rain", "ocean", "underwater"} and scores.get("water_realism", 5) < 4:
        recommendations.append("Use motion-aware water evaluation and human review; do not simulate water with a generic blur filter.")
    if scores.get("depth_separation", 5) < 4:
        recommendations.append("Improve depth estimation, subject/background separation, and physically plausible focus falloff.")
    if scores.get("camera_continuity", 5) < 4:
        recommendations.append("Compare camera trajectories and stabilize transitions while preserving intentional handheld motion.")
    if not recommendations:
        recommendations.append("No threshold-based issue detected; retain this render as a regression baseline and seek human review.")
    return recommendations


def append_jsonl(path: str | Path, record: dict[str, Any]) -> None:
    """Append a validated record to a caller-selected local dataset file."""
    target = Path(path)
    target.parent.mkdir(parents=True, exist_ok=True)
    payload = json.dumps(record, sort_keys=True, ensure_ascii=False)
    with target.open("a", encoding="utf-8") as stream:
        stream.write(payload + "\n")


def record_reference(path: str | Path, source: ReferenceSource) -> dict[str, Any]:
    source.validate()
    record = {"schema_version": SCHEMA_VERSION, "record_type": "reference", **asdict(source), "recorded_at": _now()}
    append_jsonl(path, record)
    return record


def record_evaluation(path: str | Path, evaluation: CinematicEvaluation) -> dict[str, Any]:
    evaluation.validate()
    record = {"schema_version": SCHEMA_VERSION, "record_type": "evaluation", **asdict(evaluation)}
    record["created_at"] = evaluation.created_at or _now()
    append_jsonl(path, record)
    return record


def dataset_summary(records: Iterable[dict[str, Any]]) -> dict[str, Any]:
    counts: dict[str, int] = {}
    scores: dict[str, list[float]] = {field: [] for field in SCORE_FIELDS}
    for record in records:
        kind = record.get("record_type", "unknown")
        counts[kind] = counts.get(kind, 0) + 1
        if kind == "evaluation":
            for field, value in record.get("scores", {}).items():
                if field in scores and isinstance(value, (int, float)) and not isinstance(value, bool):
                    scores[field].append(float(value))
    averages = {key: round(sum(values) / len(values), 3) for key, values in scores.items() if values}
    return {"schema_version": SCHEMA_VERSION, "record_counts": counts, "average_scores": averages}


def stable_asset_fingerprint(file_path: str | Path) -> str:
    """Hash a local reference/render asset for integrity; does not upload or copy it."""
    path = Path(file_path)
    if not path.is_file():
        raise FileNotFoundError(str(path))
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()
