"""Frame-level picture-quality diagnostics for GreenCo video exports.

This is a measurement/screening layer, not an image enhancer or a perceptual
quality model. It deliberately avoids applying global sharpening, saturation,
or exposure corrections that could damage scene intent.
"""
from __future__ import annotations

import math
import shutil
from pathlib import Path

from video_quality import _sample_frames, SAMPLE_HEIGHT, SAMPLE_WIDTH


def _percentile(values: list[int], fraction: float) -> float:
    ordered = sorted(values)
    if not ordered:
        return 0.0
    position = (len(ordered) - 1) * fraction
    lower = int(position)
    upper = min(lower + 1, len(ordered) - 1)
    weight = position - lower
    return ordered[lower] * (1.0 - weight) + ordered[upper] * weight


def _measure_frame(frame: bytes) -> dict:
    pixels = SAMPLE_WIDTH * SAMPLE_HEIGHT
    red, green, blue, luma, saturation = [], [], [], [], []
    for offset in range(0, len(frame), 3):
        r, g, b = frame[offset:offset + 3]
        red.append(r)
        green.append(g)
        blue.append(b)
        luma.append((77 * r + 150 * g + 29 * b) >> 8)
        saturation.append(max(r, g, b) - min(r, g, b))

    horizontal = []
    vertical = []
    detail_residual = []
    for y in range(SAMPLE_HEIGHT):
        for x in range(SAMPLE_WIDTH):
            index = y * SAMPLE_WIDTH + x
            if x:
                horizontal.append(abs(luma[index] - luma[index - 1]))
            if y:
                vertical.append(abs(luma[index] - luma[index - SAMPLE_WIDTH]))
            if 0 < x < SAMPLE_WIDTH - 1 and 0 < y < SAMPLE_HEIGHT - 1:
                neighbor_mean = (
                    luma[index - 1] + luma[index + 1]
                    + luma[index - SAMPLE_WIDTH] + luma[index + SAMPLE_WIDTH]
                ) / 4
                detail_residual.append(abs(luma[index] - neighbor_mean))

    mean_luma = sum(luma) / pixels
    mean_rgb = [sum(channel) / pixels for channel in (red, green, blue)]
    p01, p10, p50, p90, p99 = (
        _percentile(luma, p) for p in (0.01, 0.10, 0.50, 0.90, 0.99)
    )
    return {
        "mean_luma": mean_luma,
        "luma_p01": p01,
        "luma_p10": p10,
        "luma_p50": p50,
        "luma_p90": p90,
        "luma_p99": p99,
        "dynamic_range_p01_p99": p99 - p01,
        "highlight_clip_fraction": sum(v >= 250 for v in luma) / pixels,
        "shadow_clip_fraction": sum(v <= 5 for v in luma) / pixels,
        "mean_red": mean_rgb[0],
        "mean_green": mean_rgb[1],
        "mean_blue": mean_rgb[2],
        "mean_saturation": sum(saturation) / pixels,
        "edge_contrast": (sum(horizontal) + sum(vertical)) / (len(horizontal) + len(vertical)),
        "edge_contrast_p90": _percentile(horizontal + vertical, 0.90),
        "edge_contrast_p99": _percentile(horizontal + vertical, 0.99),
        "fine_detail_residual": sum(detail_residual) / len(detail_residual),
    }


def analyze_picture_quality(
    path: str | Path, *, ffmpeg_path: str | None = None, scene_type: str = "general"
) -> dict:
    """Analyze exposure, tonal detail, color balance, texture and temporal stability."""
    if scene_type not in {
        "general", "sunlight", "bright_sunlight", "fast_action", "slow_detail",
        "dusk", "night", "rain", "ocean", "underwater", "mixed"
    }:
        raise ValueError("unsupported scene_type")
    frames = _sample_frames(path, ffmpeg_path=ffmpeg_path)
    if not frames:
        raise ValueError("No frames could be sampled from the video.")
    measured = [_measure_frame(frame) for frame in frames]
    keys = tuple(measured[0])
    averages = {key: sum(frame[key] for frame in measured) / len(measured) for key in keys}
    luma_changes = [
        abs(current["mean_luma"] - previous["mean_luma"])
        for previous, current in zip(measured, measured[1:])
    ]
    color_changes = [
        math.sqrt(sum((current[channel] - previous[channel]) ** 2 for channel in
                      ("mean_red", "mean_green", "mean_blue")) / 3)
        for previous, current in zip(measured, measured[1:])
    ]
    # Scene-aware flags are intentionally advisory; artistic exceptions are normal.
    warnings = []
    if averages["highlight_clip_fraction"] > 0.025:
        warnings.append("Review clipped highlights and lost texture in bright surfaces.")
    if averages["shadow_clip_fraction"] > (0.24 if scene_type == "night" else 0.12):
        warnings.append("Review crushed blacks; retain intentional darkness while protecting visible shadow detail.")
    if scene_type in {"sunlight", "bright_sunlight"} and averages["luma_p99"] > 248:
        warnings.append("Check bright skies, skin highlights, and reflective surfaces for clipping.")
    if scene_type == "night" and averages["mean_luma"] > 95:
        warnings.append("Night scene may be lifted too far; compare against the intended exposure.")
    if scene_type == "dusk" and averages["mean_saturation"] > 105:
        warnings.append("Check dusk color saturation; preserve warm light without tinting the entire frame.")
    if averages["fine_detail_residual"] < 1.5:
        warnings.append("Very low fine-detail signal; verify source resolution and focus before sharpening.")
    if averages["fine_detail_residual"] > 38:
        warnings.append("High-frequency detail is unusually strong; inspect for noise, grain, or sharpening halos.")
    if luma_changes and sum(luma_changes) / len(luma_changes) > 18:
        warnings.append("Large frame-to-frame exposure changes; verify intentional lighting transitions versus flicker.")
    if color_changes and sum(color_changes) / len(color_changes) > 22:
        warnings.append("Large frame-to-frame color changes; inspect for white-balance or grading flicker.")

    return {
        "version": "greenco.picture-quality.v1",
        "scene_type": scene_type,
        "sample_count": len(frames),
        "analysis_resolution": f"{SAMPLE_WIDTH}x{SAMPLE_HEIGHT}",
        "metrics": {key: round(value, 3) for key, value in averages.items()},
        "temporal": {
            "mean_absolute_luma_change": round(sum(luma_changes) / len(luma_changes), 3) if luma_changes else 0.0,
            "mean_rgb_change": round(sum(color_changes) / len(color_changes), 3) if color_changes else 0.0,
        },
        "warnings": warnings,
        "scope": (
            "Low-resolution objective screening only. It cannot establish perceived sharpness, "
            "natural skin, lens quality, depth of field, realism, water physics, or artistic quality. "
            "Review the full-resolution export and matched reference shots."
        ),
    }


def compare_picture_quality(
    reference_path: str | Path, candidate_path: str | Path, *, scene_type: str = "general",
    ffmpeg_path: str | None = None,
) -> dict:
    """Compare matched reference/candidate picture metrics without claiming equivalence."""
    reference = analyze_picture_quality(reference_path, ffmpeg_path=ffmpeg_path, scene_type=scene_type)
    candidate = analyze_picture_quality(candidate_path, ffmpeg_path=ffmpeg_path, scene_type=scene_type)
    deltas = {
        key: round(candidate["metrics"][key] - reference["metrics"][key], 3)
        for key in reference["metrics"]
    }
    return {
        "version": "greenco.picture-comparison.v1",
        "scene_type": scene_type,
        "reference": reference,
        "candidate": candidate,
        "candidate_minus_reference": deltas,
        "warning": (
            "Compare only matched shots with similar framing and lighting. Metric similarity "
            "does not prove visual realism or equal picture quality; use full-resolution human review."
        ),
    }


def evaluate_scene_quality(
    path: str | Path, *, motion_naturalness_approved: bool,
    scene_type: str = "general", ffmpeg_path: str | None = None,
) -> dict:
    """Run picture QA only after a reviewer confirms that scene motion looks natural."""
    if motion_naturalness_approved is not True:
        raise ValueError(
            "Picture-quality acceptance is gated until scene motion/action has passed human review."
        )
    report = analyze_picture_quality(path, ffmpeg_path=ffmpeg_path, scene_type=scene_type)
    return {
        "version": "greenco.staged-visual-acceptance.v1",
        "stage": "picture_quality_after_motion_review",
        "motion_naturalness": {"status": "human_approved"},
        "picture_quality": report,
        "picture_quality_status": "review_required" if report["warnings"] else "screening_clear",
        "final_acceptance": "human_review_required",
        "note": "A clear metric screen is not final approval; inspect full-resolution playback and matched references.",
    }


def analyze_still_picture(
    path: str | Path, *, ffmpeg_path: str | None = None, scene_type: str = "general"
) -> dict:
    """Measure a still image directly, using the same RGB sample metrics as video QA."""
    if scene_type not in {
        "general", "sunlight", "bright_sunlight", "fast_action", "slow_detail",
        "dusk", "night", "rain", "ocean", "underwater", "mixed"
    }:
        raise ValueError("unsupported scene_type")
    executable = ffmpeg_path or shutil.which("ffmpeg")
    if not executable:
        raise RuntimeError("FFmpeg is required for still-image quality analysis.")
    target = Path(path).resolve(strict=True)
    command = [
        executable, "-v", "error", "-i", str(target), "-frames:v", "1",
        "-vf", f"scale={SAMPLE_WIDTH}:{SAMPLE_HEIGHT}:flags=lanczos",
        "-f", "rawvideo", "-pix_fmt", "rgb24", "pipe:1",
    ]
    import subprocess
    result = subprocess.run(command, capture_output=True, timeout=30, check=False)
    expected = SAMPLE_WIDTH * SAMPLE_HEIGHT * 3
    if result.returncode != 0 or len(result.stdout) != expected:
        raise ValueError("The still image could not be decoded at the expected sample size.")
    metrics = _measure_frame(result.stdout)
    warnings = []
    if metrics["highlight_clip_fraction"] > 0.025:
        warnings.append("Review clipped highlights and lost texture in bright surfaces.")
    if metrics["shadow_clip_fraction"] > (0.24 if scene_type == "night" else 0.12):
        warnings.append("Review crushed blacks and retain intentional shadow detail.")
    if metrics["fine_detail_residual"] < 1.5:
        warnings.append("Very low fine-detail signal; verify source resolution and focus before sharpening.")
    if metrics["fine_detail_residual"] > 38:
        warnings.append("High-frequency detail is unusually strong; inspect for noise or sharpening halos.")
    return {
        "version": "greenco.still-picture-quality.v1",
        "scene_type": scene_type,
        "analysis_resolution": f"{SAMPLE_WIDTH}x{SAMPLE_HEIGHT}",
        "metrics": {key: round(value, 3) for key, value in metrics.items()},
        "warnings": warnings,
        "scope": (
            "Low-resolution objective screening only. It cannot establish photographic realism, "
            "authentic texture, depth of field, lens quality, or artistic merit. Review the original image."
        ),
    }
