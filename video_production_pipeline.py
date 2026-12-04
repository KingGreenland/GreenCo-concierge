"""Deterministic, provider-neutral video production package builder.

Produces editable pre-production assets only. It never renders media, calls a
provider, executes user code, or publishes content.
"""
from __future__ import annotations

import re

MAX_SCENES = 12
MAX_BRIEF = 4000


def build_production_package(project_plan: dict) -> dict:
    if not isinstance(project_plan, dict) or project_plan.get("version") != "greenco.video-project.v1":
        raise ValueError("A valid GreenCo video project plan is required.")
    project = project_plan.get("project")
    production = project_plan.get("production")
    if not isinstance(project, dict) or not isinstance(production, dict):
        raise ValueError("Video project plan is incomplete.")

    brief = project.get("creative_brief")
    if not isinstance(brief, str) or not brief.strip():
        raise ValueError("Video brief is missing.")
    brief = brief.strip()[:MAX_BRIEF]
    duration = project.get("duration_seconds")
    if isinstance(duration, bool) or not isinstance(duration, int) or not 5 <= duration <= 7200:
        raise ValueError("Video duration is outside supported limits.")
    scenes = production.get("scenes")
    if not isinstance(scenes, list) or not 3 <= len(scenes) <= MAX_SCENES:
        raise ValueError("Video scene list is invalid.")

    # Keep user brief intact as source material; derive safe, concise scene beats.
    sentences = [part.strip() for part in re.split(r"(?<=[.!?])\\s+", brief) if part.strip()]
    beats = sentences or [brief]
    seconds = [int(scene.get("estimated_seconds", 0)) for scene in scenes]
    if any(value < 1 for value in seconds) or sum(seconds) != duration:
        raise ValueError("Scene timing does not reconcile with total runtime.")

    shot_list = []
    storyboard = []
    script_sections = []
    for index, scene in enumerate(scenes):
        beat = beats[min(index, len(beats) - 1)]
        scene_number = index + 1
        shot = {
            "shot_id": f"S{scene_number:02d}-A",
            "scene": scene_number,
            "time_start_seconds": sum(seconds[:index]),
            "duration_seconds": seconds[index],
            "framing": "wide establishing shot" if index == 0 else (
                "medium story shot" if index < len(scenes) - 1 else "closing hero shot"
            ),
            "camera_motion": "slow, stable movement",
            "visual_direction": beat[:500],
            "continuity_notes": "Maintain consistent subject appearance, wardrobe, lighting direction, and screen geography",
            "asset_status": "prompt_ready_not_generated",
        }
        shot_list.append(shot)
        storyboard.append({
            "scene": scene_number,
            "purpose": scene.get("purpose", "supporting_sequence"),
            "duration_seconds": seconds[index],
            "frame_description": beat[:500],
            "composition": shot["framing"],
            "transition_out": "clean cut" if index < len(scenes) - 1 else "fade or end card",
        })
        script_sections.append({
            "scene": scene_number,
            "duration_seconds": seconds[index],
            "visual": beat[:500],
            "narration": "Draft narration to be written and approved for this scene",
            "on_screen_text": "Add concise, readable text only when it improves comprehension",
        })

    return {
        "version": "greenco.video-production-package.v2",
        "status": "preproduction_package_ready",
        "project": {
            "title": project.get("title", "Untitled GreenCo production"),
            "format": project.get("format", "explainer"),
            "duration_seconds": duration,
            "aspect_ratio": project.get("aspect_ratio", "16:9"),
            "resolution": project.get("resolution", "1080p"),
            "visual_style": project.get("visual_style", ""),
            "creative_brief": brief,
        },
        "script": {"status": "structured_draft", "sections": script_sections},
        "storyboard": {"status": "shot_directions_ready", "scenes": storyboard},
        "shot_list": shot_list,
        "audio_plan": {
            "voiceover": "record or generate only with speaker authorization",
            "music": "use original, licensed, or public-domain music only",
            "sound_design": "synchronize effects to visible actions; avoid clipping",
            "mix_target": "consistent dialogue intelligibility and platform-appropriate loudness",
        },
        "edit_and_export": {
            "timeline_seconds": duration,
            "aspect_ratio": project.get("aspect_ratio", "16:9"),
            "resolution": project.get("resolution", "1080p"),
            "frame_rate": "24 fps for cinematic projects; select platform rate before export",
            "captions": "required for spoken content",
            "quality_checks": [
                "scene continuity", "audio synchronization", "caption accuracy",
                "rights and consent", "resolution and aspect ratio", "final playback"
            ],
        },
        "readiness": {
            "script_structure": "ready_for_editorial_pass",
            "storyboard": "ready",
            "shot_list": "ready",
            "render_engine": "not_connected",
            "rendering_enabled": False,
            "playable_video_created": False,
            "publishing_enabled": False,
            "next_required_component": "sandboxed video renderer and licensed asset pipeline",
        },
        "rights_and_safety": project_plan.get("rights_and_safety", {}),
    }
