"""GreenCo's provider-neutral, feedback-governed video production planner.

This module creates production briefs and bounded revision proposals. It does not
render media, call a paid provider, train a model, or publish content.
"""
from __future__ import annotations

import re
from typing import Any

PROJECT_VERSION = "greenco.video-project.v1"
FEEDBACK_VERSION = "greenco.video-feedback.v1"
ALLOWED_FORMATS = {"film", "commercial", "social_video", "documentary", "animation", "explainer"}
ALLOWED_ASPECT_RATIOS = {"16:9", "9:16", "1:1", "4:5"}
ALLOWED_RESOLUTIONS = {"720p", "1080p", "4k"}
FEEDBACK_DIMENSIONS = {"story", "pacing", "visual_style", "audio", "continuity", "accessibility"}
MAX_DURATION_SECONDS = 7200



CAST_SOURCE_TYPES = {"personal_upload", "stock_library", "downloaded_import", "generated_character"}
MAX_CAST_MEMBERS = 40
MAX_CAST_NAME = 80
MAX_CAST_ROLE = 120


def build_cast_member(payload: dict, *, index: int = 0) -> dict:
    """Validate a movie cast entry; never treats an uploaded image as consent."""
    if not isinstance(payload, dict):
        raise ValueError("Each cast member must be an object.")
    source = payload.get("image_source", "generated_character")
    if source not in CAST_SOURCE_TYPES:
        raise ValueError("Choose a personal upload, GreenCo stock image, downloaded image, or generated character.")
    name = _bounded_text(payload.get("display_name"), MAX_CAST_NAME)
    role = _bounded_text(payload.get("role"), MAX_CAST_ROLE)
    if not name:
        raise ValueError("Every cast member needs a display name.")
    if not role:
        raise ValueError("Every cast member needs an assigned movie role.")
    is_real_person = payload.get("is_real_person", False)
    if not isinstance(is_real_person, bool):
        raise ValueError("is_real_person must be true or false.")
    rights_confirmed = payload.get("image_rights_confirmed") is True
    if not rights_confirmed:
        raise ValueError("Confirm you own or have permission to use each cast image.")
    likeness_consent = payload.get("likeness_consent") is True
    voice_consent = payload.get("voice_consent") is True
    if is_real_person and not likeness_consent:
        raise ValueError("Explicit permission from the person is required to use their likeness.")
    if payload.get("use_voice", False) is True and is_real_person and not voice_consent:
        raise ValueError("Explicit permission from the speaker is required to use their voice.")
    design = payload.get("character_design", {})
    if not isinstance(design, dict):
        raise ValueError("Character design must be an object.")
    design_fields = {
        "age_range": 30, "stature": 40, "presentation": 40, "body_build": 60,
        "hair": 80, "hair_color": 50, "complexion": 60, "eye_color": 40,
        "facial_details": 100, "personality": 100, "movement_style": 100,
        "voice_style": 80, "wardrobe": 100, "accessories": 100,
        "visual_style": 80,
    }
    character_design = {}
    for field, limit in design_fields.items():
        value = design.get(field, "")
        if value and not isinstance(value, str):
            raise ValueError("Character design fields must be text.")
        character_design[field] = _bounded_text(value, limit)
    asset_id = payload.get("asset_id", "")
    if asset_id and (not isinstance(asset_id, str) or len(asset_id) > 128 or any(ord(ch) < 32 for ch in asset_id)):
        raise ValueError("Cast image asset reference is invalid.")
    return {
        "cast_id": _bounded_text(payload.get("cast_id"), 80) or f"cast-{index + 1}",
        "display_name": name,
        "role": role,
        "image_source": source,
        "asset_id": asset_id,
        "character_design": character_design,
        "is_real_person": is_real_person,
        "image_rights_confirmed": True,
        "likeness_consent": likeness_consent if is_real_person else False,
        "use_voice": payload.get("use_voice", False) is True,
        "voice_consent": voice_consent if is_real_person else False,
        "status": "cast_profile_validated",
    }


def build_casting_manifest(cast_payload) -> dict:
    """Create a bounded cast manifest from explicit, per-person permissions."""
    if cast_payload is None:
        cast_payload = []
    if not isinstance(cast_payload, list) or len(cast_payload) > MAX_CAST_MEMBERS:
        raise ValueError(f"Cast must contain no more than {MAX_CAST_MEMBERS} members.")
    cast = [build_cast_member(item, index=index) for index, item in enumerate(cast_payload)]
    ids = [member["cast_id"] for member in cast]
    if len(ids) != len(set(ids)):
        raise ValueError("Each cast member must have a unique cast ID.")
    return {
        "version": "greenco.video-cast.v1",
        "cast": cast,
        "cast_count": len(cast),
        "likeness_generation_enabled": False,
        "voice_cloning_enabled": False,
        "media_upload_enabled": False,
        "rendering_enabled": False,
        "requires_provider_and_private_asset_storage": bool(cast),
    }

def is_video_request(message: Any) -> bool:
    if not isinstance(message, str):
        return False
    text = message.casefold()
    cues = (
        "make a video", "create a video", "make a movie", "create a movie",
        "make a film", "create a film", "short film", "feature film", "film trailer", "commercial", "advertisement",
        "promo video", "promotional video", "animation", "documentary",
        "music video", "video ad", "film trailer", "storyboard",
    )
    return any(cue in text for cue in cues)


def _bounded_text(value: Any, limit: int, default: str = "") -> str:
    return value.strip()[:limit] if isinstance(value, str) else default


def _duration(value: Any, default: int) -> int:
    if isinstance(value, bool):
        return default
    try:
        number = int(value)
    except (TypeError, ValueError):
        return default
    return max(5, min(number, MAX_DURATION_SECONDS))


def create_video_project(message: str, preferences: dict | None = None) -> dict:
    """Convert a description into a versioned production plan, not rendered media."""
    if not isinstance(message, str) or not message.strip():
        raise ValueError("Describe the video or media project first.")
    preferences = preferences if isinstance(preferences, dict) else {}
    text = message.strip()
    lower = text.casefold()

    if any(word in lower for word in ("commercial", "advertisement", "ad for", "promo")):
        project_format = "commercial"
        default_duration = 30
    elif any(word in lower for word in ("documentary", "interview film")):
        project_format = "documentary"
        default_duration = 300
    elif any(word in lower for word in ("animation", "animated")):
        project_format = "animation"
        default_duration = 60
    elif any(word in lower for word in ("movie", "feature film", "short film", "film")):
        project_format = "film"
        default_duration = 600
    elif any(word in lower for word in ("reel", "shorts", "tiktok", "social video")):
        project_format = "social_video"
        default_duration = 30
    else:
        project_format = "explainer"
        default_duration = 90

    aspect = preferences.get("aspect_ratio", "16:9")
    if aspect not in ALLOWED_ASPECT_RATIOS:
        aspect = "16:9"
    resolution = preferences.get("resolution", "1080p")
    if resolution not in ALLOWED_RESOLUTIONS:
        resolution = "1080p"

    requested_duration = preferences.get("duration_seconds", default_duration)
    duration = _duration(requested_duration, default_duration)
    title = _bounded_text(preferences.get("working_title"), 120, "Untitled GreenCo production")
    style = _bounded_text(preferences.get("visual_style"), 240, "To be determined from the creative brief")
    casting = build_casting_manifest(preferences.get("cast", []))

    scene_count = max(3, min(12, (duration + 19) // 20))
    scenes = [
        {
            "scene": index + 1,
            "purpose": purpose,
            "estimated_seconds": duration // scene_count + (1 if index < duration % scene_count else 0),
            "status": "planned",
        }
        for index, purpose in enumerate(
            ["opening_hook", "context_and_setup", "main_story_or_product_value",
             "supporting_detail", "resolution_and_call_to_action"] +
            ["continuity_or_supporting_sequence"] * max(0, scene_count - 5)
        )
    ][:scene_count]

    return {
        "version": PROJECT_VERSION,
        "status": "production_plan_only",
        "project": {
            "title": title,
            "format": project_format,
            "creative_brief": text[:4000],
            "duration_seconds": duration,
            "aspect_ratio": aspect,
            "resolution": resolution,
            "visual_style": style,
        },
        "production": {
            "stages": ["script", "casting_and_likeness_review", "storyboard", "asset_creation", "voice_and_audio",
                       "edit_and_composite", "quality_review", "export"],
            "scenes": scenes,
            "casting": casting,
            "provider_adapter_required": True,
            "rendering_enabled": False,
            "rendering_engine": {
                "version": "greenco.ffmpeg-renderer.v1",
                "code_present": True,
                "connected_to_concierge": False,
                "export_enabled": False,
                "requires_ffmpeg_and_ffprobe": True,
                "current_output": "rights-cleared still-image sequence MP4",
                "generative_video": False,
            },
            "external_provider_called": False,
            "publishing_enabled": False,
        },
        "rights_and_safety": {
            "require_rights_for_uploaded_or_generated_assets": True,
            "require_per_person_likeness_consent": True,
            "require_per_person_voice_consent": True,
            "allow_personal_stock_downloaded_or_generated_images": True,
            "require_consent_for_real_person_likeness_or_voice": True,
            "block_deceptive_impersonation": True,
            "require_human_review_before_publication": True,
        },
        "evolution": {
            "feedback_schema": FEEDBACK_VERSION,
            "learn_from_project_feedback_only_with_opt_in": True,
            "raw_media_or_private_conversations_used_for_shared_training": False,
            "automatic_model_or_code_changes": False,
        },
    }


def build_video_feedback(
    *,
    dimension: str,
    rating: int,
    explicit_opt_in: bool,
    project_revision: int = 1,
    note: str = "",
) -> dict:
    """Create a minimized project-local signal from explicit user feedback."""
    if dimension not in FEEDBACK_DIMENSIONS:
        raise ValueError("Unsupported video feedback dimension.")
    if isinstance(rating, bool) or not isinstance(rating, int) or not 1 <= rating <= 5:
        raise ValueError("Feedback rating must be an integer from 1 to 5.")
    if not isinstance(project_revision, int) or isinstance(project_revision, bool) or project_revision < 1:
        raise ValueError("Project revision must be a positive integer.")
    return {
        "version": FEEDBACK_VERSION,
        "dimension": dimension,
        "rating": rating,
        "project_revision": project_revision,
        "note": _bounded_text(note, 240),
        "consented_for_project_adaptation": explicit_opt_in is True,
        "eligible_for_shared_improvement": False,
    }


def propose_video_adaptation(feedback: dict) -> dict:
    """Suggest a next-project revision; never mutates a project or trains a model."""
    if not isinstance(feedback, dict) or feedback.get("version") != FEEDBACK_VERSION:
        raise ValueError("Use a valid GreenCo video feedback record.")
    if feedback.get("consented_for_project_adaptation") is not True:
        return {"eligible": False, "reason": "project_adaptation_consent_required"}
    dimension = feedback.get("dimension")
    rating = feedback.get("rating")
    if dimension not in FEEDBACK_DIMENSIONS or isinstance(rating, bool) or not isinstance(rating, int) or not 1 <= rating <= 5:
        raise ValueError("Video feedback record is invalid.")
    if rating >= 4:
        action = "preserve_successful_characteristics"
    elif rating <= 2:
        action = "revise_dimension_in_next_project_iteration"
    else:
        action = "offer_small_optional_adjustment"
    return {
        "eligible": True,
        "scope": "this_project_only",
        "dimension": dimension,
        "action": action,
        "human_review_required": True,
        "project_mutated": False,
        "shared_training_written": False,
        "model_or_code_changed": False,
    }


def self_report():
    """Register this specialist with truthful capability and execution boundaries."""
    from greenco_ai_self_reporting import submit
    return submit(
        "greenco-video-evolution-ai",
        operational_state="idle",
        evolution_state="evolving",
        implementation_state="partially_functional",
        current_location="video_evolution.py / loaded Concierge runtime",
        current_activity="Loaded; awaiting an approved video assignment.",
        evolution_notes="Builds video production briefs and bounded revision proposals from approved feedback; it does not render media, call paid providers, train models or publish content.",
        evidence="Module self-report during application startup",
        registration={
            "ai_id": "greenco-video-evolution-ai",
            "name": "GreenCo Video Evolution AI",
            "role": "Video production planning and feedback-governed revision proposals",
            "working_as": "Builds video production briefs and bounded revision proposals from approved feedback; it does not render media, call paid providers, train models or publish content.",
            "domain": "video",
            "version": "greenco-video-evolution-ai/0.1.0",
            "module_ref": "video_evolution.py",
            "capabilities": ["video_request_detection","production_brief_planning","feedback_revision_proposals"],
        },
    )


try:
    self_report()
except Exception as _registration_error:
    print("GreenCo AI initial registration failed for greenco-video-evolution-ai: %s" % type(_registration_error).__name__)
