"""Local, rights-aware FFmpeg renderer for GreenCo video projects.

This first renderer assembles approved still-image assets into an MP4 with
subtle Ken Burns motion. It is a real export path, not generative video:
it does not synthesize actors, create new footage, or claim cinematic parity.
"""
from __future__ import annotations

import json
import re
import shutil
import subprocess
from pathlib import Path
from typing import Any

from cinematic_controls import validate_scene_style

RENDERER_VERSION = "greenco.ffmpeg-renderer.v1"
PROFILES = {
    "preview": {"width": 1280, "height": 720, "fps": 24, "crf": 23, "preset": "veryfast", "max_seconds": 60},
    "standard": {"width": 1920, "height": 1080, "fps": 24, "crf": 19, "preset": "medium", "max_seconds": 180},
    "cinema": {"width": 3840, "height": 2160, "fps": 24, "crf": 17, "preset": "slow", "max_seconds": 60},
}
MAX_SCENES = 24
MAX_SCENE_SECONDS = 60
MAX_TOTAL_SECONDS = 180
ALLOWED_IMAGE_SUFFIXES = {".png", ".jpg", ".jpeg", ".webp", ".bmp", ".tif", ".tiff", ".ppm"}
ALLOWED_AUDIO_SUFFIXES = {".wav", ".mp3", ".m4a", ".aac", ".ogg", ".flac"}


class RenderError(ValueError):
    """A safe, user-correctable render request error."""


class RendererUnavailable(RuntimeError):
    """The host does not have the required local media binaries."""


def _asset_path(asset_root: str | Path, relative_path: Any, suffixes: set[str]) -> Path:
    if not isinstance(relative_path, str) or not relative_path.strip():
        raise RenderError("Each media asset must have a relative file path.")
    root = Path(asset_root).resolve()
    candidate = (root / relative_path).resolve()
    if not candidate.is_relative_to(root):
        raise RenderError("Media assets must remain inside the approved project asset folder.")
    if not candidate.is_file():
        raise RenderError("A referenced media asset was not found.")
    if candidate.suffix.lower() not in suffixes:
        raise RenderError("The media asset type is not supported.")
    return candidate


def inspect_video(path: str | Path, *, ffprobe_path: str | None = None) -> dict:
    """Read actual encoded stream properties using ffprobe."""
    executable = ffprobe_path or shutil.which("ffprobe")
    if not executable:
        raise RendererUnavailable("ffprobe is not installed on this host.")
    target = Path(path).resolve(strict=True)
    result = subprocess.run(
        [executable, "-v", "error", "-show_streams", "-show_format", "-of", "json", str(target)],
        capture_output=True, text=True, timeout=30, check=False,
    )
    if result.returncode != 0:
        raise RenderError("The exported video could not be inspected.")
    try:
        payload = json.loads(result.stdout)
    except json.JSONDecodeError as exc:
        raise RenderError("The video inspection response was invalid.") from exc
    streams = payload.get("streams", [])
    video = next((s for s in streams if s.get("codec_type") == "video"), None)
    if not video:
        raise RenderError("The exported file contains no video stream.")
    audio = next((s for s in streams if s.get("codec_type") == "audio"), None)
    return {
        "container": payload.get("format", {}).get("format_name"),
        "duration_seconds": float(payload.get("format", {}).get("duration", 0)),
        "file_size_bytes": int(payload.get("format", {}).get("size", 0)),
        "video_codec": video.get("codec_name"),
        "width": int(video.get("width", 0)),
        "height": int(video.get("height", 0)),
        "pixel_format": video.get("pix_fmt"),
        "frame_rate": video.get("avg_frame_rate") or video.get("r_frame_rate"),
        "video_bitrate": int(video.get("bit_rate") or 0),
        "audio_codec": audio.get("codec_name") if audio else None,
        "audio_present": audio is not None,
    }


def evaluate_quality(metadata: dict, profile: str, expected_duration: float) -> dict:
    """Score technical delivery compliance; this is not a perceptual film-quality score."""
    if profile not in PROFILES:
        raise RenderError("Choose a supported render quality profile.")
    target = PROFILES[profile]
    try:
        numerator, denominator = str(metadata["frame_rate"]).split("/", 1)
        fps = float(numerator) / float(denominator)
    except (KeyError, ValueError, ZeroDivisionError):
        fps = 0.0
    checks = {
        "resolution": metadata.get("width") == target["width"] and metadata.get("height") == target["height"],
        "frame_rate": abs(fps - target["fps"]) < 0.1,
        "h264_video": metadata.get("video_codec") == "h264",
        "web_compatible_pixel_format": metadata.get("pixel_format") == "yuv420p",
        "duration": abs(float(metadata.get("duration_seconds", 0)) - expected_duration) <= max(0.25, expected_duration * 0.02),
        "nonempty_file": int(metadata.get("file_size_bytes", 0)) > 1000,
    }
    passed = sum(checks.values())
    return {
        "version": "greenco.video-quality-report.v1",
        "profile": profile,
        "technical_score_percent": round(100 * passed / len(checks)),
        "checks": checks,
        "passed": all(checks.values()),
        "limitation": "Technical file compliance only; visual realism, acting, motion quality, continuity, color grading, and sound quality require separate perceptual review.",
    }


def render_video(
    scenes: list[dict],
    *,
    asset_root: str | Path,
    output_dir: str | Path,
    output_name: str = "greenco-render.mp4",
    profile: str = "preview",
    soundtrack_path: str | None = None,
    timeout_seconds: int = 900,
    ffmpeg_path: str | None = None,
    ffprobe_path: str | None = None,
) -> dict:
    """Render approved scene images to an MP4; no network access or shell execution."""
    if profile not in PROFILES:
        raise RenderError("Choose preview, standard, or cinema quality.")
    if not isinstance(scenes, list) or not 1 <= len(scenes) <= MAX_SCENES:
        raise RenderError(f"A render must contain between 1 and {MAX_SCENES} scenes.")
    if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._-]{0,79}\.mp4", output_name):
        raise RenderError("The output filename is invalid.")
    spec = PROFILES[profile]
    total_duration = 0.0
    assets = []
    cinematic_styles = []
    for scene in scenes:
        if not isinstance(scene, dict):
            raise RenderError("Each scene must be an object.")
        if scene.get("usage_rights_confirmed") is not True:
            raise RenderError("Confirm usage rights for every scene image before rendering.")
        try:
            duration = float(scene.get("duration_seconds", 0))
        except (TypeError, ValueError):
            raise RenderError("Scene duration must be a number.")
        if not 0.5 <= duration <= MAX_SCENE_SECONDS:
            raise RenderError("Each scene must be between 0.5 and 60 seconds.")
        total_duration += duration
        cinematic_styles.append(validate_scene_style(scene.get("cinematic_style")))
        assets.append(_asset_path(asset_root, scene.get("image_path"), ALLOWED_IMAGE_SUFFIXES))
    if total_duration > min(MAX_TOTAL_SECONDS, spec["max_seconds"]):
        raise RenderError(f"The {profile} profile is limited to {min(MAX_TOTAL_SECONDS, spec['max_seconds'])} seconds per render.")
    if timeout_seconds < 1 or timeout_seconds > 1800:
        raise RenderError("Render timeout must be between 1 and 1800 seconds.")

    ffmpeg = ffmpeg_path or shutil.which("ffmpeg")
    ffprobe = ffprobe_path or shutil.which("ffprobe")
    if not ffmpeg or not ffprobe:
        raise RendererUnavailable("FFmpeg and ffprobe must be installed on this host before video export can run.")

    audio_asset = None
    if soundtrack_path is not None:
        audio_asset = _asset_path(asset_root, soundtrack_path, ALLOWED_AUDIO_SUFFIXES)
    destination_root = Path(output_dir).resolve()
    destination_root.mkdir(parents=True, exist_ok=True)
    destination = destination_root / output_name
    if destination.exists():
        raise RenderError("The output filename already exists; choose a new versioned filename.")

    width, height, fps = spec["width"], spec["height"], spec["fps"]
    command = [ffmpeg, "-hide_banner", "-loglevel", "error", "-y"]
    for asset, scene in zip(assets, scenes):
        command.extend(["-loop", "1", "-framerate", str(fps), "-t", str(float(scene["duration_seconds"])), "-i", str(asset)])
    if audio_asset:
        command.extend(["-stream_loop", "-1", "-i", str(audio_asset)])

    filters = []
    labels = []
    for index, (scene, style) in enumerate(zip(scenes, cinematic_styles)):
        label = f"scene{index}"
        duration_frames = max(1, int(float(scene["duration_seconds"]) * fps))
        pace_scale = {"slow": 0.45, "natural": 1.0, "fast": 1.5, "extreme": 2.0}[style["action_pace"]]
        camera = style["camera_move"]
        zoom = "1"
        x_expr = "(iw-iw/zoom)/2"
        y_expr = "(ih-ih/zoom)/2"
        if camera == "slow_push_in":
            zoom = f"min(1+0.06*on/{duration_frames},1.06)"
        elif camera == "slow_pull_out":
            zoom = f"max(1.06-0.06*on/{duration_frames},1.0)"
        elif camera in {"pan_left", "pan_right", "tracking"}:
            zoom = "1.04"
            direction = "1" if camera == "pan_left" else "0"
            if camera == "tracking":
                direction = "1"
            x_expr = f"(iw-iw/zoom)*({direction}+({1.0 if camera == 'pan_left' else 0.0}-{direction})*on/{duration_frames})"
        elif camera in {"crane_up", "crane_down"}:
            zoom = "1.04"
            direction = "1" if camera == "crane_up" else "0"
            y_expr = f"(ih-ih/zoom)*({direction}+({1.0 if camera == 'crane_up' else 0.0}-{direction})*on/{duration_frames})"
        elif camera == "handheld_subtle":
            zoom = "1.025"
            x_expr = f"(iw-iw/zoom)/2+2*sin(on*0.18*{pace_scale})"
            y_expr = f"(ih-ih/zoom)/2+2*cos(on*0.14*{pace_scale})"
        elif camera == "orbit":
            zoom = "1.035"
            x_expr = f"(iw-iw/zoom)/2+4*sin(on*0.035*{pace_scale})"
            y_expr = "(ih-ih/zoom)/2"
        filters.append(
            f"[{index}:v]scale={width}:{height}:force_original_aspect_ratio=increase,"
            f"crop={width}:{height},zoompan=z='{zoom}':x='{x_expr}':y='{y_expr}':"
            f"d=1:s={width}x{height}:fps={fps},setsar=1,format=yuv420p[{label}]"
        )
        labels.append(f"[{label}]")
    filters.append(f"{''.join(labels)}concat=n={len(assets)}:v=1:a=0[vout]")
    if audio_asset:
        audio_index = len(assets)
        filters.append(
            f"[{audio_index}:a]atrim=duration={total_duration},asetpts=PTS-STARTPTS,"
            f"afade=t=out:st={max(0.0, total_duration - 1.0)}:d={min(1.0, total_duration)}[aout]"
        )

    command.extend(["-filter_complex", ";".join(filters), "-map", "[vout]"])
    if audio_asset:
        command.extend(["-map", "[aout]", "-c:a", "aac", "-b:a", "192k"])
    else:
        command.append("-an")
    command.extend([
        "-c:v", "libx264", "-preset", spec["preset"], "-crf", str(spec["crf"]),
        "-pix_fmt", "yuv420p", "-movflags", "+faststart", "-t", str(total_duration),
        str(destination),
    ])
    try:
        result = subprocess.run(
            command, capture_output=True, text=True, timeout=timeout_seconds, check=False,
        )
    except subprocess.TimeoutExpired as exc:
        destination.unlink(missing_ok=True)
        raise RenderError("Rendering exceeded its time limit; the incomplete output was removed.") from exc
    if result.returncode != 0 or not destination.is_file() or destination.stat().st_size < 1000:
        destination.unlink(missing_ok=True)
        raise RenderError("FFmpeg could not complete this render. Check source assets and host codec support.")

    metadata = inspect_video(destination, ffprobe_path=ffprobe)
    quality = evaluate_quality(metadata, profile, total_duration)
    return {
        "version": RENDERER_VERSION,
        "status": "rendered" if quality["passed"] else "rendered_quality_check_failed",
        "output_file": str(destination),
        "profile": profile,
        "scene_count": len(scenes),
        "cinematic_scene_styles": cinematic_styles,
        "camera_motion_note": "Camera moves on still images are digital reframing effects, not captured camera movement or real subject motion.",
        "expected_duration_seconds": total_duration,
        "metadata": metadata,
        "quality_report": quality,
        "audio_included": bool(audio_asset),
        "generative_video": False,
        "published": False,
    }
