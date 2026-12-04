"""Run one bounded stage of GreenCo's 24-hour randomized video-render stress trial.

This exercises the existing procedural moose renderer with randomized clip lengths.
It does NOT train a generative model or claim perceptual/photorealistic improvement.
"""
from __future__ import annotations

import argparse
import json
import random
import shutil
import tempfile
import time
from datetime import datetime, timezone
from pathlib import Path

from wildlife_video import render_moose_stream_video

STAGE_SECONDS = 17_280  # 4h48m; five sequential stages make 24h of runner time.


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--stage", type=int, choices=range(1, 6), required=True)
    parser.add_argument("--duration-seconds", type=int, default=STAGE_SECONDS)
    parser.add_argument("--seed", type=int, default=0)
    parser.add_argument("--output", default="artifacts/video-training")
    args = parser.parse_args()
    if args.duration_seconds < 1:
        parser.error("duration must be positive")

    rng = random.Random(args.seed + args.stage * 1_000_003)
    out = Path(args.output)
    out.mkdir(parents=True, exist_ok=True)
    report_path = out / f"stage-{args.stage}.jsonl"
    started = time.monotonic()
    deadline = started + args.duration_seconds
    attempts = successes = failures = 0
    durations: list[float] = []
    errors: list[str] = []

    with report_path.open("x", encoding="utf-8") as log:
        while time.monotonic() < deadline:
            clip_seconds = rng.uniform(4.0, 12.0)
            attempts += 1
            clip_started = time.monotonic()
            try:
                with tempfile.TemporaryDirectory(prefix="greenco-video-trial-") as temp:
                    clip = Path(temp) / f"trial-{attempts:06d}.mp4"
                    result = render_moose_stream_video(
                        clip, duration_seconds=clip_seconds, profile="preview"
                    )
                    size_bytes = clip.stat().st_size
                    if size_bytes < 1_000 or result.get("status") != "rendered":
                        raise RuntimeError("Rendered file failed basic integrity checks")
                    elapsed = round(time.monotonic() - clip_started, 3)
                    successes += 1
                    durations.append(elapsed)
                    record = {
                        "stage": args.stage, "trial": attempts,
                        "timestamp_utc": datetime.now(timezone.utc).isoformat(),
                        "seed": args.seed, "random_clip_seconds": round(clip_seconds, 3),
                        "render_seconds": elapsed, "file_size_bytes": size_bytes,
                        "resolution": result["resolution"], "fps": result["fps"],
                        "codec": result["codec"], "integrity": "pass",
                        "render_type": result["render_type"],
                        "photorealistic": result["photorealistic"],
                    }
            except Exception as exc:  # retain failures as evidence and continue safely
                failures += 1
                message = f"{type(exc).__name__}: {exc}"
                errors.append(message[:500])
                record = {
                    "stage": args.stage, "trial": attempts,
                    "timestamp_utc": datetime.now(timezone.utc).isoformat(),
                    "random_clip_seconds": round(clip_seconds, 3),
                    "integrity": "fail", "error": message[:500],
                }
            log.write(json.dumps(record, sort_keys=True) + "\n")
            log.flush()

    elapsed_total = round(time.monotonic() - started, 2)
    summary = {
        "stage": args.stage, "target_seconds": args.duration_seconds,
        "elapsed_seconds": elapsed_total, "attempts": attempts,
        "successful_renders": successes, "failed_renders": failures,
        "mean_render_seconds": round(sum(durations) / len(durations), 3) if durations else None,
        "seed": args.seed, "status": "completed" if elapsed_total >= args.duration_seconds else "incomplete",
        "limitations": [
            "Only the existing stylized 2D moose-and-stream renderer is exercised.",
            "Randomized clip duration is stress variation, not learned model weights.",
            "No objective visual-quality or realism score is claimed.",
            "No source code is modified, merged, deployed, or published by this trial.",
            "No external footage, paid APIs, or customer data are used.",
        ],
        "sample_errors": errors[:10],
    }
    (out / f"stage-{args.stage}-summary.json").write_text(
        json.dumps(summary, indent=2, sort_keys=True) + "\n", encoding="utf-8"
    )
    print(json.dumps(summary, indent=2))
    return 0 if successes > 0 and failures == 0 and summary["status"] == "completed" else 1


if __name__ == "__main__":
    raise SystemExit(main())
