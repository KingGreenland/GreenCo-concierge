"""Scene-aware sampled-frame quality diagnostics for GreenCo MP4 exports."""
from __future__ import annotations

import math
import shutil
import subprocess
from pathlib import Path

from video_renderer import RendererUnavailable
from cinematic_controls import cinematic_shot_report

SAMPLE_WIDTH = 320
SAMPLE_HEIGHT = 180
BYTES_PER_FRAME = SAMPLE_WIDTH * SAMPLE_HEIGHT * 3
SAMPLE_FPS = 8


def _sample_frames(path: str | Path, *, ffmpeg_path: str | None = None, timeout_seconds: int = 120) -> list[bytes]:
    executable = ffmpeg_path or shutil.which("ffmpeg")
    if not executable:
        raise RendererUnavailable("FFmpeg is not installed on this host.")
    target = Path(path).resolve(strict=True)
    result = subprocess.run(
        [
            executable, "-hide_banner", "-loglevel", "error", "-i", str(target),
            "-an", "-sn", "-vf",
            f"fps={SAMPLE_FPS},scale={SAMPLE_WIDTH}:{SAMPLE_HEIGHT}:force_original_aspect_ratio=decrease,"
            f"pad={SAMPLE_WIDTH}:{SAMPLE_HEIGHT}:(ow-iw)/2:(oh-ih)/2,format=rgb24",
            "-f", "rawvideo", "-pix_fmt", "rgb24", "pipe:1",
        ],
        capture_output=True, timeout=timeout_seconds, check=False,
    )
    if result.returncode != 0:
        raise ValueError("Could not sample frames from the video.")
    raw = result.stdout
    usable = len(raw) - (len(raw) % BYTES_PER_FRAME)
    return [raw[i:i + BYTES_PER_FRAME] for i in range(0, usable, BYTES_PER_FRAME)]


def _frame_metrics(frame: bytes) -> dict:
    luma = []
    saturation = []
    clipped_highlights = 0
    clipped_shadows = 0
    for index in range(0, len(frame), 3):
        rgb = frame[index:index + 3]
        value = (77 * rgb[0] + 150 * rgb[1] + 29 * rgb[2]) >> 8
        luma.append(value)
        saturation.append(max(rgb) - min(rgb))
        if value >= 245:
            clipped_highlights += 1
        if value <= 8:
            clipped_shadows += 1
    count = len(luma)
    mean = sum(luma) / count
    variance = sum((value - mean) ** 2 for value in luma) / count
    horizontal = sum(abs(luma[y * SAMPLE_WIDTH + x] - luma[y * SAMPLE_WIDTH + x - 1])
                     for y in range(SAMPLE_HEIGHT) for x in range(1, SAMPLE_WIDTH))
    vertical = sum(abs(luma[y * SAMPLE_WIDTH + x] - luma[(y - 1) * SAMPLE_WIDTH + x])
                   for y in range(1, SAMPLE_HEIGHT) for x in range(SAMPLE_WIDTH))
    edge_count = SAMPLE_HEIGHT * (SAMPLE_WIDTH - 1) + (SAMPLE_HEIGHT - 1) * SAMPLE_WIDTH
    return {
        "mean_luma": mean,
        "contrast_stddev": math.sqrt(variance),
        "edge_detail": (horizontal + vertical) / edge_count,
        "clipped_highlight_fraction": clipped_highlights / count,
        "clipped_shadow_fraction": clipped_shadows / count,
        "mean_saturation": sum(saturation) / count,
        "luma": luma,
    }


def measure_visual_quality(
    path: str | Path, *, ffmpeg_path: str | None = None, scene_style: dict | None = None
) -> dict:
    """Measure exposure, detail, color and motion cadence; optionally apply per-shot checks."""
    frames = _sample_frames(path, ffmpeg_path=ffmpeg_path)
    if not frames:
        raise ValueError("No frames could be sampled from the video.")
    measured = [_frame_metrics(frame) for frame in frames]
    motion_differences = []
    freeze_samples = 0
    for previous, current in zip(measured, measured[1:]):
        difference = sum(abs(a - b) for a, b in zip(previous["luma"], current["luma"])) / len(current["luma"])
        motion_differences.append(difference)
        if difference < 0.75:
            freeze_samples += 1
    mean_change = sum(motion_differences) / len(motion_differences) if motion_differences else 0.0
    cadence_irregularity = (
        math.sqrt(sum((value - mean_change) ** 2 for value in motion_differences) / len(motion_differences)) / mean_change
        if mean_change else 0.0
    )

    def average(key: str) -> float:
        return sum(item[key] for item in measured) / len(measured)

    duplicate_ratio = freeze_samples / len(motion_differences) if motion_differences else 0.0
    metrics = {
        "mean_luma": average("mean_luma"),
        "clipped_highlight_fraction": average("clipped_highlight_fraction"),
        "clipped_shadow_fraction": average("clipped_shadow_fraction"),
        "duplicate_frame_ratio": duplicate_ratio,
        "cadence_irregularity": cadence_irregularity,
    }
    return {
        "sample_count": len(measured),
        "sampling_rate": f"{SAMPLE_FPS} frames per second",
        "mean_luma": round(average("mean_luma"), 2),
        "contrast_stddev": round(average("contrast_stddev"), 2),
        "edge_detail": round(average("edge_detail"), 2),
        "clipped_highlight_fraction": round(average("clipped_highlight_fraction"), 5),
        "clipped_shadow_fraction": round(average("clipped_shadow_fraction"), 5),
        "mean_saturation": round(average("mean_saturation"), 2),
        "freeze_sample_count": freeze_samples,
        "duplicate_frame_ratio": round(duplicate_ratio, 4),
        "mean_inter_sample_change": round(mean_change, 2) if motion_differences else None,
        "cadence_irregularity": round(cadence_irregularity, 4),
        "cinematic_report": cinematic_shot_report(metrics, scene_style) if scene_style is not None else None,
        "scope": "320x180 sampled-frame diagnostics; not a perceptual or cinematic-quality score.",
    }


def compare_visual_quality(reference_path: str | Path, candidate_path: str | Path, *,
                           ffmpeg_path: str | None = None) -> dict:
    """Compare global visual metrics; does not compare scene meaning, water physics or acting."""
    reference = measure_visual_quality(reference_path, ffmpeg_path=ffmpeg_path)
    candidate = measure_visual_quality(candidate_path, ffmpeg_path=ffmpeg_path)
    keys = ("mean_luma", "contrast_stddev", "edge_detail", "clipped_highlight_fraction",
            "clipped_shadow_fraction", "mean_saturation")
    deltas = {key: round(candidate[key] - reference[key], 3) for key in keys}
    tolerances = {
        "mean_luma": 18.0,
        "contrast_stddev": 12.0,
        "edge_detail": 10.0,
        "clipped_highlight_fraction": 0.05,
        "clipped_shadow_fraction": 0.05,
        "mean_saturation": 18.0,
    }
    closeness = {
        key: max(0.0, 100.0 * (1.0 - abs(deltas[key]) / tolerance))
        for key, tolerance in tolerances.items()
    }
    return {
        "version": "greenco.visual-comparison.v2",
        "reference": reference,
        "candidate": candidate,
        "metric_deltas_candidate_minus_reference": deltas,
        "metric_alignment_percent": round(sum(closeness.values()) / len(closeness), 1),
        "metric_alignment": closeness,
        "warning": "Coarse brightness/contrast/detail/color alignment only. It does not prove equivalent footage, realism, water physics, motion, continuity, cinematography, or artistic quality. Compare matched shots and obtain human review.",
    }
