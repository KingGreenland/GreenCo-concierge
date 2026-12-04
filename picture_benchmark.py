"""Repeatable, rights-aware picture benchmark records for matched cinematic shots.

A benchmark comparison is only valid when shot intent and review conditions match.
This module deliberately separates objective measurements from human judgments.
"""
from __future__ import annotations

from dataclasses import asdict, dataclass
import html
from datetime import datetime, timezone
import json
from pathlib import Path
from urllib.parse import quote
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


def write_comparison_html(record: dict[str, Any], output_path: str | Path,
                          reference_video: str | Path, candidate_video: str | Path) -> str:
    """Write a local side-by-side playback and metric report for a benchmark record."""
    reference = Path(reference_video).resolve()
    candidate = Path(candidate_video).resolve()
    output = Path(output_path).resolve()
    if not reference.is_file() or not candidate.is_file():
        raise FileNotFoundError("both comparison videos must exist")
    if record.get("schema_version") != "greenco.picture-benchmark.v1":
        raise ValueError("unsupported benchmark record")
    metrics = record.get("objective_measurements", {}).get("comparison", {}).get("candidate_minus_reference")
    if not isinstance(metrics, dict) or not metrics:
        raise ValueError("benchmark record has no metric comparison")
    output.parent.mkdir(parents=True, exist_ok=True)

    def video_source(path: Path) -> str:
        return quote(Path(__import__("os").path.relpath(path, output.parent)).as_posix(), safe="/._-")

    rows = []
    ref_values = record["objective_measurements"]["reference"].get("metrics", {})
    cand_values = record["objective_measurements"]["candidate"].get("metrics", {})
    for key in sorted(metrics):
        rows.append(
            "<tr><th>" + html.escape(str(key)) + "</th><td>" +
            html.escape(str(ref_values.get(key, "—"))) + "</td><td>" +
            html.escape(str(cand_values.get(key, "—"))) + "</td><td>" +
            html.escape(str(metrics[key])) + "</td></tr>"
        )
    rubric = record.get("review_rubric", {})
    scores = rubric.get("reviewer_scores", {})
    score_rows = "".join(
        "<tr><th>" + html.escape(str(key)) + "</th><td>" + html.escape(str(value)) + "/5</td></tr>"
        for key, value in sorted(scores.items())
    ) or "<tr><td colspan='2'>No human review scores recorded</td></tr>"
    status = record.get("acceptance", {}).get("status", "unknown")
    benchmark = record.get("benchmark", {})
    document = """<!doctype html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>GreenCo Picture Comparison</title>
<style>
body{font:16px system-ui,sans-serif;max-width:1200px;margin:2rem auto;padding:0 1rem;color:#202124}
h1,h2{line-height:1.2}.videos{display:grid;grid-template-columns:repeat(auto-fit,minmax(300px,1fr));gap:1rem}
video{width:100%;background:#111}section{margin:1.5rem 0}table{border-collapse:collapse;width:100%;font-variant-numeric:tabular-nums}
th,td{padding:.55rem;border-bottom:1px solid #ddd;text-align:left}th{background:#f4f4f4}
.note{padding:.8rem;background:#f6f6f6;border-radius:8px}
</style></head><body>
<h1>GreenCo Picture Comparison</h1>
<p>Benchmark: BENCHMARK · Shot: SHOT · Scene: SCENE · Iteration: ITERATION</p>
<p class="note">Acceptance status: STATUS. Metric similarity is not proof of realism. Review matched full-resolution playback and record human scores.</p>
<section><h2>Matched-shot playback</h2><div class="videos">
<div><h3>Reference</h3><video controls preload="metadata" src="REFERENCE"></video></div>
<div><h3>GreenCo candidate</h3><video controls preload="metadata" src="CANDIDATE"></video></div>
</div></section>
<section><h2>Objective measurements</h2><table><thead><tr><th>Metric</th><th>Reference</th><th>Candidate</th><th>Candidate − reference</th></tr></thead><tbody>METRIC_ROWS</tbody></table></section>
<section><h2>Human review</h2><table><tbody>SCORE_ROWS</tbody></table><p>Scale: 1 unacceptable · 2 weak · 3 usable with issues · 4 good · 5 excellent</p></section>
</body></html>"""
    replacements = {
        "BENCHMARK": html.escape(str(benchmark.get("benchmark_id", "unknown"))),
        "SHOT": html.escape(str(benchmark.get("shot_id", "unknown"))),
        "SCENE": html.escape(str(benchmark.get("scene_type", "unknown"))),
        "ITERATION": html.escape(str(benchmark.get("iteration", "unknown"))),
        "STATUS": html.escape(str(status)),
        "REFERENCE": html.escape(video_source(reference), quote=True),
        "CANDIDATE": html.escape(video_source(candidate), quote=True),
        "METRIC_ROWS": "".join(rows),
        "SCORE_ROWS": score_rows,
    }
    for token, value in replacements.items():
        document = document.replace(token, value)
    output.write_text(document, encoding="utf-8")
    return str(output)
