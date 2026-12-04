"""Compare the original renderer with the optimized higher-detail renderer."""
from __future__ import annotations

import argparse
import json
import shutil
import subprocess
import tempfile
import time
import sys
from pathlib import Path

# GitHub Actions executes this file from scripts/, so add repository root for module imports.
ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))
from statistics import mean

from PIL import Image, ImageChops, ImageFilter, ImageStat

from wildlife_video import render_moose_stream_video
from wildlife_video_v2 import render_wildlife_video_v2


def sample_metrics(video: Path, work: Path) -> dict:
    ffmpeg = shutil.which("ffmpeg")
    if not ffmpeg:
        raise RuntimeError("FFmpeg is required for frame inspection")
    work.mkdir(parents=True, exist_ok=True)
    pattern = work / "frame-%04d.png"
    subprocess.run(
        [ffmpeg, "-hide_banner", "-loglevel", "error", "-i", str(video),
         "-vf", "fps=4,scale=320:-1", str(pattern)],
        check=True, capture_output=True,
    )
    frames = sorted(work.glob("frame-*.png"))
    if len(frames) < 2:
        raise RuntimeError("Frame sampler returned fewer than two frames")
    luminance, edge_density, changes = [], [], []
    previous = None
    for path in frames:
        with Image.open(path) as source:
            frame = source.convert("L")
            luminance.append(ImageStat.Stat(frame).mean[0])
            edges = frame.filter(ImageFilter.FIND_EDGES)
            edge_pixels = sum(1 for value in edges.getdata() if value > 40)
            edge_density.append(edge_pixels / (frame.width * frame.height))
            if previous is not None:
                changes.append(ImageStat.Stat(ImageChops.difference(previous, frame)).mean[0])
            previous = frame.copy()
    return {
        "sampled_frames": len(frames),
        "mean_luminance": round(mean(luminance), 3),
        "mean_edge_density": round(mean(edge_density), 5),
        "mean_adjacent_frame_difference": round(mean(changes), 3),
        "temporal_change_min": round(min(changes), 3),
        "temporal_change_max": round(max(changes), 3),
    }


def run_one(name: str, renderer, duration: float, root: Path) -> dict:
    clip = root / f"{name}.mp4"
    started = time.perf_counter()
    result = renderer(clip, duration_seconds=duration, profile="preview")
    render_seconds = time.perf_counter() - started
    metrics = sample_metrics(clip, root / f"{name}-frames")
    return {
        "renderer": name,
        "version": result["version"],
        "render_seconds": round(render_seconds, 3),
        "clip_seconds": result["duration_seconds"],
        "realtime_factor": round(result["duration_seconds"] / render_seconds, 3),
        "file_size_bytes": clip.stat().st_size,
        "technical_visual_metrics": metrics,
        "render_type": result["render_type"],
        "photorealistic": result["photorealistic"],
    }


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--iterations", type=int, default=12)
    parser.add_argument("--duration", type=float, default=8.0)
    parser.add_argument("--output", default="artifacts/video-feedback")
    args = parser.parse_args()
    if args.iterations < 2 or not 4 <= args.duration <= 12:
        parser.error("iterations must be >=2 and duration must be between 4 and 12 seconds")
    output = Path(args.output)
    output.mkdir(parents=True, exist_ok=True)
    history = []
    for index in range(1, args.iterations + 1):
        with tempfile.TemporaryDirectory(prefix="greenco-render-compare-") as tmp:
            root = Path(tmp)
            baseline = run_one("baseline", render_moose_stream_video, args.duration, root)
            upgraded = run_one("v2", render_wildlife_video_v2, args.duration, root)
            record = {
                "iteration": index,
                "baseline": baseline,
                "upgraded": upgraded,
                "speedup_vs_baseline": round(
                    upgraded["realtime_factor"] / baseline["realtime_factor"], 3
                ) if baseline["realtime_factor"] else None,
                "visual_proxy_deltas_v2_minus_baseline": {
                    key: round(
                        upgraded["technical_visual_metrics"][key] -
                        baseline["technical_visual_metrics"][key], 5
                    )
                    for key in ("mean_luminance", "mean_edge_density",
                                "mean_adjacent_frame_difference")
                },
                "comparison_note": (
                    "Metrics describe measurable image/throughput differences only; "
                    "they do not establish realism or semantic correctness."
                ),
            }
            if history:
                prior = history[-1]["upgraded"]["technical_visual_metrics"]
                current = upgraded["technical_visual_metrics"]
                record["v2_change_from_previous_iteration"] = {
                    key: round(current[key] - prior[key], 5)
                    for key in ("mean_luminance", "mean_edge_density",
                                "mean_adjacent_frame_difference")
                }
            history.append(record)
            (output / f"iteration-{index:03d}.json").write_text(
                json.dumps(record, indent=2, sort_keys=True) + "\n", encoding="utf-8"
            )
    base_rates = [x["baseline"]["realtime_factor"] for x in history]
    v2_rates = [x["upgraded"]["realtime_factor"] for x in history]
    summary = {
        "iterations": len(history),
        "clip_duration_seconds": args.duration,
        "baseline_mean_realtime_factor": round(mean(base_rates), 3),
        "v2_mean_realtime_factor": round(mean(v2_rates), 3),
        "v2_mean_speedup": round(mean(v2_rates) / mean(base_rates), 3),
        "v2_realtime_target_met_every_iteration": min(v2_rates) >= 1.0,
        "reports": [f"iteration-{i:03d}.json" for i in range(1, len(history)+1)],
        "limitations": [
            "V2 is a more detailed procedural 2.5D illustration, not photorealistic synthesis.",
            "Metrics are technical proxies, not a substitute for reference-image similarity or human review.",
            "No learned model weights are trained and source code is not self-modified by this benchmark.",
            "Real-time streaming additionally requires sustained encode speed, bounded frame latency, and buffer tests.",
        ],
    }
    (output / "summary.json").write_text(
        json.dumps(summary, indent=2, sort_keys=True) + "\n", encoding="utf-8"
    )
    print(json.dumps(summary, indent=2))
    return 0 if summary["v2_realtime_target_met_every_iteration"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
