"""Scene-aware cinematic intent and quality criteria for GreenCo.

This module records per-shot lighting, environment, water, pace and camera intent.
It does not fabricate missing motion or turn still images into real water/action footage.
"""
from __future__ import annotations

from copy import deepcopy

CINEMATIC_CONTROLS_VERSION = "greenco.cinematic-controls.v1"

LIGHTING = {
    "sunlight": {"target_luma": [95, 205], "max_highlight_clip": 0.025, "max_shadow_clip": 0.10},
    "night": {"target_luma": [8, 78], "max_highlight_clip": 0.02, "max_shadow_clip": 0.24},
    "dusk_orange": {"target_luma": [35, 150], "max_highlight_clip": 0.025, "max_shadow_clip": 0.18},
    "overcast": {"target_luma": [45, 170], "max_highlight_clip": 0.025, "max_shadow_clip": 0.15},
    "studio": {"target_luma": [55, 190], "max_highlight_clip": 0.02, "max_shadow_clip": 0.12},
}
ENVIRONMENTS = {"interior", "exterior", "rain", "ocean", "underwater", "city", "forest", "desert", "snow", "space"}
ACTION_PACES = {"slow", "natural", "fast", "extreme"}
CAMERA_MOVES = {
    "locked", "slow_push_in", "slow_pull_out", "pan_left", "pan_right",
    "tracking", "handheld_subtle", "crane_up", "crane_down", "orbit",
}
WATER_MOTION = {"none", "calm_surface", "rain_ripples", "rolling_surf", "breaking_wave", "breaching_surf", "underwater_current"}


class CinematicProfileError(ValueError):
    pass


def validate_scene_style(style: dict | None) -> dict:
    """Validate a shot's cinematic intent and return normalized defaults."""
    if style is None:
        style = {}
    if not isinstance(style, dict):
        raise CinematicProfileError("cinematic_style must be an object.")
    normalized = {
        "lighting": style.get("lighting", "studio"),
        "environment": style.get("environment", "interior"),
        "action_pace": style.get("action_pace", "natural"),
        "camera_move": style.get("camera_move", "locked"),
        "water_motion": style.get("water_motion", "none"),
        "preserve_natural_color": style.get("preserve_natural_color", True),
        "preserve_shadow_detail": style.get("preserve_shadow_detail", True),
        "preserve_highlight_detail": style.get("preserve_highlight_detail", True),
    }
    if normalized["lighting"] not in LIGHTING:
        raise CinematicProfileError("Unsupported lighting profile.")
    if normalized["environment"] not in ENVIRONMENTS:
        raise CinematicProfileError("Unsupported scene environment.")
    if normalized["action_pace"] not in ACTION_PACES:
        raise CinematicProfileError("Unsupported action pace.")
    if normalized["camera_move"] not in CAMERA_MOVES:
        raise CinematicProfileError("Unsupported camera movement.")
    if normalized["water_motion"] not in WATER_MOTION:
        raise CinematicProfileError("Unsupported water movement profile.")
    for key in ("preserve_natural_color", "preserve_shadow_detail", "preserve_highlight_detail"):
        if not isinstance(normalized[key], bool):
            raise CinematicProfileError(f"{key} must be true or false.")
    if normalized["water_motion"] != "none" and normalized["environment"] not in {"rain", "ocean", "underwater"}:
        raise CinematicProfileError("Water movement profiles require a rain, ocean, or underwater environment.")
    return normalized


def lighting_quality_checks(metrics: dict, lighting: str) -> dict:
    """Return shot-specific exposure warnings; never auto-brighten night or crush blacks."""
    if lighting not in LIGHTING:
        raise CinematicProfileError("Unsupported lighting profile.")
    target = LIGHTING[lighting]
    mean_luma = float(metrics.get("mean_luma", 0))
    highlight_clip = float(metrics.get("clipped_highlight_fraction", 0))
    shadow_clip = float(metrics.get("clipped_shadow_fraction", 0))
    low, high = target["target_luma"]
    checks = {
        "exposure_in_scene_range": low <= mean_luma <= high,
        "highlight_detail_preserved": highlight_clip <= target["max_highlight_clip"],
        "shadow_detail_preserved": shadow_clip <= target["max_shadow_clip"],
    }
    return {
        "lighting": lighting,
        "checks": checks,
        "passed": all(checks.values()),
        "warnings": [name for name, passed in checks.items() if not passed],
        "note": "Scene-specific screening only. Review the actual shot; do not force every scene toward the same brightness.",
    }


def motion_quality_checks(metrics: dict, action_pace: str, camera_move: str, water_motion: str = "none") -> dict:
    """Flag obvious temporal problems while leaving artistic review to a human."""
    if action_pace not in ACTION_PACES or camera_move not in CAMERA_MOVES or water_motion not in WATER_MOTION:
        raise CinematicProfileError("Unsupported motion settings.")
    duplicate_ratio = float(metrics.get("duplicate_frame_ratio", 0))
    cadence_irregularity = float(metrics.get("cadence_irregularity", 0))
    motion_blur_score = float(metrics.get("motion_blur_score", 0))
    checks = {
        "no_excessive_duplicate_frames": duplicate_ratio <= (0.03 if action_pace in {"fast", "extreme"} else 0.08),
        "stable_frame_cadence": cadence_irregularity <= 0.10,
    }
    if water_motion != "none":
        checks["water_motion_review_required"] = metrics.get("water_motion_human_reviewed") is True
    if action_pace == "extreme" and camera_move == "handheld_subtle":
        note = "Fast action with handheld camera: review stabilization and subject framing."
    elif action_pace in {"fast", "extreme"}:
        note = "Check subject tracking, motion blur, and frame cadence at full speed."
    else:
        note = "Check movement continuity and avoid artificial speed changes."
    return {
        "action_pace": action_pace,
        "camera_move": camera_move,
        "water_motion": water_motion,
        "checks": checks,
        "passed": all(checks.values()),
        "motion_blur_score_reported": motion_blur_score,
        "note": note,
        "limitation": "Frame cadence metrics cannot determine whether waves, rain, splashes, acting, or camera motion look physically natural. Water shots require full-resolution playback and human review.",
    }


def cinematic_shot_report(metrics: dict, style: dict | None) -> dict:
    normalized = validate_scene_style(style)
    lighting = lighting_quality_checks(metrics, normalized["lighting"])
    motion = motion_quality_checks(
        metrics, normalized["action_pace"], normalized["camera_move"], normalized["water_motion"]
    )
    return {
        "version": CINEMATIC_CONTROLS_VERSION,
        "style": normalized,
        "lighting_report": lighting,
        "motion_report": motion,
        "overall_screening_passed": lighting["passed"] and motion["passed"],
    }


def default_cinematic_style() -> dict:
    return deepcopy({
        "lighting": "studio",
        "environment": "interior",
        "action_pace": "natural",
        "camera_move": "locked",
        "water_motion": "none",
        "preserve_natural_color": True,
        "preserve_shadow_detail": True,
        "preserve_highlight_detail": True,
    })
