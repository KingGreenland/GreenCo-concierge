"""Closed-loop video render observation and benchmark loop.

Each iteration renders a controlled clip, samples frames, computes reproducible
technical/temporal indicators, compares against the prior iteration, and records
throughput. It does not pretend these proxies are semantic or human visual review.
"""
from __future__ import annotations

import argparse
import json
import shutil
import subprocess
import tempfile
import time
from pathlib import Path
from statistics import mean

from PIL import Image, ImageChops, ImageStat

from wildlife_video import render_moose_stream_video

FPS = 24
DURATION = 8.0


def sample_metrics(video: Path, work: Path) -> dict:
    ffmpeg = shutil.which("ffmpeg")
    if not ffmpeg:
        raise RuntimeError("FFmpeg is required for frame inspection")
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
            stat = ImageStat.Stat(frame)
            luminance.append(round(stat.mean[0], 3))
            edges = frame.filter(ImageFilter.FIND_EDGES)
            edge_pixels = sum(1 for value in edges.getdata() if value > 40)
            edge_density.append(edge_pixels / (frame.width * frame.height))
            if previous is not None:
                diff = ImageChops.difference(previous, frame)
                changes.append(ImageStat.Stat(diff).mean[0])
            previous = frame.copy()

    return {
        "sampled_frames": len(frames),
        "unique_sampled_frames": len({p.read_bytes() for p in frames}),
        "mean_luminance": round(mean(luminance), 3),
        "mean_edge_density": round(mean(edge_density), 5),
        "mean_adjacent_frame_difference": round(mean(changes), 3),
        "temporal_change_min": round(min(changes), 3),
        "temporal_change_max": round(max(changes), 3),
    }


# Import lazily available Pillow filter after module import to keep the error local.
from PIL import ImageFilter


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--iterations", type=int, default=12)
    parser.add_argument("--duration", type=float, default=DURATION)
    parser.add_argument("--output", default="artifacts/video-feedback")
    args = parser.parse_args()
    if args.iterations < 2 or not 4 <= args.duration <= 12:
        parser.error("iterations must be >=2 and duration must be between 4 and 12 seconds")

    output = Path(args.output)
    output.mkdir(parents=True, exist_ok=True)
    history = []
    for index in range(1, args.iterations + 1):
        with tempfile.TemporaryDirectory(prefix="greenco-feedback-") as tmp:
            temp = Path(tmp)
            clip = temp / f"iteration-{index:03d}.mp4"
            started = time.perf_counter()
            render = render_moose_stream_video(
                clip, duration_seconds=args.duration, profile="preview"
            )
            render_seconds = time.perf_counter() - started
            metrics = sample_metrics(clip, temp / "frames") if False else None
            frames_dir = temp / "frames"
            frames_dir.mkdir()
            metrics = sample_metrics(clip, frames_dir)
            fps_realtime = render["duration_seconds"] / render_seconds
            record = {
                "iteration": index,
                "render_seconds": round(render_seconds, 3),
                "clip_seconds": render["duration_seconds"],
                "realtime_factor": round(fps_realtime, 3),
                "file_size_bytes": clip.stat().st_size,
                "technical_visual_metrics": metrics,
                "render_type": render["render_type"],
                "photorealistic": render["photorealistic"],
            }
            if history:
                prior = history[-1]["technical_visual_metrics"]
                record["change_from_previous"] = {
                    key: round(metrics[key] - prior[key], 5)
                    for key in ("mean_luminance", "mean_edge_density",
                                "mean_adjacent_frame_difference")
                }
                record["comparison_status"] = "measured; no semantic quality claim"
            else:
                record["comparison_status"] = "baseline"
            history.append(record)
            (output / f"iteration-{index:03d}.json").write_text(
                json.dumps(record, indent=2, sort_keys=True) + "\n", encoding="utf-8"
            )

    rates = [item["realtime_factor"] for item in history]
    summary = {
        "iterations": len(history),
        "clip_duration_seconds": args.duration,
        "mean_realtime_factor": round(mean(rates), 3),
        "best_realtime_factor": round(max(rates), 3),
        "realtime_target_met": min(rates) >= 1.0,
        "iteration_records": [f"iteration-{i:03d}.json" for i in range(1, len(history)+1)],
        "limitations": [
            "This is a repeated render/measure/compare loop, not a learned generative model.",
            "Image metrics are technical proxies; they do not judge whether the moose looks anatomically correct or the scene matches a human reference.",
            "The current renderer remains a fixed procedural 2D scene; this loop does not rewrite source code or train model weights.",
            "No claim of real-time streaming is made unless every measured render sustains at least 1.0x playback speed; live streaming also needs latency and buffering tests.",
        ],
    }
    (output / "summary.json").write_text(
        json.dumps(summary, indent=2, sort_keys=True) + "\n", encoding="utf-8"
    )
    print(json.dumps(summary, indent=2))
    return 0 if summary["realtime_target_met"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
