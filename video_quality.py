"""Low-cost visual diagnostics for GreenCo MP4 exports.

Metrics are sampled-frame indicators, not an AI aesthetic judgement or a
claim of equivalence to a studio film. Reference comparison is meaningful
only when clips are similar in content, framing, and shot selection.
"""
from __future__ import annotations

import math
import shutil
import subprocess
from pathlib import Path

from video_renderer import RendererUnavailable, inspect_video

SAMPLE_WIDTH = 160
SAMPLE_HEIGHT = 90
BYTES_PER_FRAME = SAMPLE_WIDTH * SAMPLE_HEIGHT * 3


def _sample_frames(path: str | Path, *, ffmpeg_path: str | None = None, timeout_seconds: int = 120) -> list[bytes]:
    executable = ffmpeg_path or shutil.which("ffmpeg")
    if not executable:
        raise RendererUnavailable("FFmpeg is not installed on this host.")
    target = Path(path).resolve(strict=True)
    result = subprocess.run(
        [
            executable, "-hide_banner", "-loglevel", "error", "-i", str(target),
            "-an", "-sn", "-vf",
            f"fps=1,scale={SAMPLE_WIDTH}:{SAMPLE_HEIGHT}:force_original_aspect_ratio=decrease,"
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
    clipped = 0
    for index in range(0, len(frame), 3):
        value = (77 * frame[index] + 150 * frame[index + 1] + 29 * frame[index + 2]) >> 8
        luma.append(value)
        if value <= 5 or value >= 250:
            clipped += 1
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
        "clipped_pixel_fraction": clipped / count,
        "luma": luma,
    }


def measure_visual_quality(path: str | Path, *, ffmpeg_path: str | None = None) -> dict:
    """Measure brightness, contrast, edge detail, clipping and frozen samples."""
    frames = _sample_frames(path, ffmpeg_path=ffmpeg_path)
    if not frames:
        raise ValueError("No frames could be sampled from the video.")
    measured = [_frame_metrics(frame) for frame in frames]
    freeze_samples = 0
    motion_differences = []
    for previous, current in zip(measured, measured[1:]):
        difference = sum(abs(a - b) for a, b in zip(previous["luma"], current["luma"])) / len(current["luma"])
        motion_differences.append(difference)
        if difference < 0.75:
            freeze_samples += 1
    def average(key: str) -> float:
        return sum(item[key] for item in measured) / len(measured)
    return {
        "sample_count": len(measured),
        "sampling_rate": "1 frame per second",
        "mean_luma": round(average("mean_luma"), 2),
        "contrast_stddev": round(average("contrast_stddev"), 2),
        "edge_detail": round(average("edge_detail"), 2),
        "clipped_pixel_fraction": round(average("clipped_pixel_fraction"), 5),
        "freeze_sample_count": freeze_samples,
        "mean_inter_sample_change": round(sum(motion_differences) / len(motion_differences), 2) if motion_differences else None,
        "scope": "Coarse sampled-frame diagnostics; not a perceptual or cinematic-quality score.",
    }


def compare_visual_quality(reference_path: str | Path, candidate_path: str | Path, *,
                           ffmpeg_path: str | None = None) -> dict:
    """Compare global visual metrics; does not compare scene meaning or acting."""
    reference = measure_visual_quality(reference_path, ffmpeg_path=ffmpeg_path)
    candidate = measure_visual_quality(candidate_path, ffmpeg_path=ffmpeg_path)
    keys = ("mean_luma", "contrast_stddev", "edge_detail", "clipped_pixel_fraction")
    deltas = {key: round(candidate[key] - reference[key], 3) for key in keys}
    tolerances = {
        "mean_luma": 18.0,
        "contrast_stddev": 12.0,
        "edge_detail": 10.0,
        "clipped_pixel_fraction": 0.05,
    }
    closeness = {
        key: max(0.0, 100.0 * (1.0 - abs(deltas[key]) / tolerance))
        for key, tolerance in tolerances.items()
    }
    return {
        "version": "greenco.visual-comparison.v1",
        "reference": reference,
        "candidate": candidate,
        "metric_deltas_candidate_minus_reference": deltas,
        "metric_alignment_percent": round(sum(closeness.values()) / len(closeness), 1),
        "metric_alignment": closeness,
        "warning": "This is only coarse brightness/contrast/detail/clipping alignment. It does not prove equivalent footage, realism, motion, continuity, cinematography, or artistic quality. Compare matched shots and obtain human review.",
    }
