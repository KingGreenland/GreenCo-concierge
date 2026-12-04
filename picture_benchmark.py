"""Repeatable, rights-aware picture benchmark records for matched cinematic shots.

A benchmark comparison is only valid when shot intent and review conditions match.
This module deliberately separates objective measurements from human judgments.
"""
from __future__ import annotations

from dataclasses import asdict, dataclass
from datetime import datetime, timezone
import json
from pathlib import Path
from typing import Any

from cinematic_learning import stable_asset_fingerprint, SCORE_FIELDS

SCENE_TYPES = {
    "fast_action", "slow_detail", "bright_sunlight", "dusk", "night",
    "rain", "ocean", "underwater", "mixed",
}
REVIEW_FIELDS = (
    "natural_appearance", "texture_authenticity", "focus_quality",
    "depth_separation", "highlight_handling", "shadow_handling",
    "color_naturalness", "temporal_consistency", "water_naturalness",
    "overall_picture_acceptability",
)


@dataclass(frozen=True)
class ShotBenchmark:
    benchmark_id: str
    shot_id: str
    scene_type: str
    reference_path: str
    candidate_path: str
    reference_rights_confirmed: bool
    candidate_rights_confirmed: bool
    lighting_match: bool
    framing_match: bool
    action_match: bool
    reviewer_id: str = ""
    review_scores: dict[str, int] | None = None
    notes: str = ""
    renderer_version: str = "unknown"
    iteration: int = 1
    previous_candidate_sha256: str = ""

    def validate(self) -> None:
        for name in ("benchmark_id", "shot_id"):
            value = getattr(self, name)
            if not isinstance(value, str) or not value.strip() or len(value) > 120:
                raise ValueError(f"{name} must be a non-empty string up to 120 characters")
        if self.scene_type not in SCENE_TYPES:
            raise ValueError("unsupported scene_type")
        for name in ("reference_path", "candidate_path"):
            value = getattr(self, name)
            if not isinstance(value, str) or not value.strip():
                raise ValueError(f"{name} is required")
        if self.reference_path == self.candidate_path:
            raise ValueError("reference and candidate must be distinct files")
        if not isinstance(self.renderer_version, str) or not self.renderer_version.strip() or len(self.renderer_version) > 120:
            raise ValueError("renderer_version must be a non-empty string up to 120 characters")
        if isinstance(self.iteration, bool) or not isinstance(self.iteration, int) or self.iteration < 1:
            raise ValueError("iteration must be a positive integer")
        if self.previous_candidate_sha256 and (len(self.previous_candidate_sha256) != 64 or any(ch not in "0123456789abcdef" for ch in self.previous_candidate_sha256.lower())):
            raise ValueError("previous_candidate_sha256 must be a 64-character SHA-256 hex digest")
        if not all((self.reference_rights_confirmed, self.candidate_rights_confirmed)):
            raise ValueError("both comparison assets require documented usage rights")
        if not all((self.lighting_match, self.framing_match, self.action_match)):
            raise ValueError("reference and candidate must be matched for lighting, framing, and action")
        if self.review_scores is not None:
            unknown = set(self.review_scores) - set(REVIEW_FIELDS)
            if unknown:
                raise ValueError(f"unknown review fields: {sorted(unknown)}")
            for field, score in self.review_scores.items():
                if isinstance(score, bool) or not isinstance(score, int) or not 1 <= score <= 5:
                    raise ValueError(f"{field} must be an integer score from 1 to 5")


def build_benchmark_record(benchmark: ShotBenchmark, reference_metrics: dict[str, Any],
                           candidate_metrics: dict[str, Any]) -> dict[str, Any]:
    """Build a traceable side-by-side record; never reduce it to one quality score."""
    benchmark.validate()
    reference_path = Path(benchmark.reference_path)
    candidate_path = Path(benchmark.candidate_path)
    if not reference_path.is_file() or not candidate_path.is_file():
        raise FileNotFoundError("reference and candidate files must both exist")
    reference_values = reference_metrics.get("metrics", reference_metrics)
    candidate_values = candidate_metrics.get("metrics", candidate_metrics)
    metric_comparison = compare_metric_deltas(reference_values, candidate_values)
    return {
        "schema_version": "greenco.picture-benchmark.v1",
        "benchmark": asdict(benchmark),
        "assets": {
            "reference_sha256": stable_asset_fingerprint(reference_path),
            "candidate_sha256": stable_asset_fingerprint(candidate_path),
        },
        "objective_measurements": {
            "reference": reference_metrics,
            "candidate": candidate_metrics,
            "comparison": metric_comparison,
        },
        "progress_tracking": {
            "renderer_version": benchmark.renderer_version,
            "iteration": benchmark.iteration,
            "previous_candidate_sha256": benchmark.previous_candidate_sha256 or None,
        },
        "review_rubric": {
            "fields": list(REVIEW_FIELDS),
            "scale": "1=unacceptable, 2=weak, 3=usable with issues, 4=good, 5=excellent",
            "reviewer_scores": benchmark.review_scores or {},
        },
        "acceptance": {
            "status": "awaiting_human_review" if benchmark.review_scores is None else "review_recorded_not_certified",
            "automatic_pass": False,
            "reason": "Objective metrics and human review must be considered together; no universal score certifies realism.",
        },
        "created_at": datetime.now(timezone.utc).isoformat(),
    }


def append_benchmark_record(path: str | Path, record: dict[str, Any]) -> None:
    target = Path(path)
    target.parent.mkdir(parents=True, exist_ok=True)
    with target.open("a", encoding="utf-8") as stream:
        stream.write(json.dumps(record, sort_keys=True, ensure_ascii=False) + "\n")


def compare_metric_deltas(reference: dict[str, Any], candidate: dict[str, Any]) -> dict[str, Any]:
    """Return raw per-metric deltas; differing schemas are rejected."""
    if set(reference) != set(candidate):
        raise ValueError("reference and candidate metric sets must match")
    deltas = {}
    for key in sorted(reference):
        left, right = reference[key], candidate[key]
        if isinstance(left, bool) or isinstance(right, bool) or not isinstance(left, (int, float)) or not isinstance(right, (int, float)):
            raise ValueError(f"metric {key} must be numeric")
        deltas[key] = round(float(right) - float(left), 4)
    return {
        "reference_metrics": dict(reference),
        "candidate_metrics": dict(candidate),
        "candidate_minus_reference": deltas,
        "single_quality_score": None,
        "interpretation": "Review each metric in scene context; closeness is not the same as realism.",
    }


def benchmark_video_pair(benchmark: ShotBenchmark, *, ffmpeg_path: str | None = None) -> dict[str, Any]:
    """Analyze both clips with identical settings, then build a matched-shot record."""
    from picture_quality import analyze_picture_quality

    benchmark.validate()
    reference = analyze_picture_quality(
        benchmark.reference_path, ffmpeg_path=ffmpeg_path, scene_type=benchmark.scene_type
    )
    candidate = analyze_picture_quality(
        benchmark.candidate_path, ffmpeg_path=ffmpeg_path, scene_type=benchmark.scene_type
    )
    return build_benchmark_record(benchmark, reference, candidate)
