"""Safe, provider-neutral game project planning for GreenCo Concierge.

This module creates structured plans only. It does not generate executable game
code, download assets, run builds, publish games, or access external accounts.
"""
import re

MAX_BRIEF = 4000
PLATFORMS = {"web", "windows", "macos", "linux", "ios", "android", "console", "cross_platform"}
GENRES = {"action", "adventure", "puzzle", "strategy", "role_playing", "simulation", "racing", "sports", "educational", "casual", "sandbox", "other"}


class GameRequestError(ValueError):
    pass


def _clean(value, maximum):
    if not isinstance(value, str):
        return ""
    return re.sub(r"\s+", " ", value).strip()[:maximum]


def create_game_plan(payload):
    if not isinstance(payload, dict):
        raise GameRequestError("Provide a game project description.")
    concept = _clean(payload.get("concept"), MAX_BRIEF)
    if len(concept) < 12:
        raise GameRequestError("Describe the game idea in at least 12 characters.")
    genre = _clean(payload.get("genre") or "other", 40).lower().replace("-", "_").replace(" ", "_")
    if genre not in GENRES:
        raise GameRequestError("Choose a supported game genre.")
    platform = _clean(payload.get("platform") or "cross_platform", 40).lower().replace("-", "_").replace(" ", "_")
    if platform not in PLATFORMS:
        raise GameRequestError("Choose a supported target platform.")
    audience = _clean(payload.get("audience") or "general audience", 120)
    style = _clean(payload.get("visual_style") or "to be determined", 160)
    scope = _clean(payload.get("scope") or "prototype", 40).lower()
    if scope not in {"prototype", "vertical_slice", "full_game"}:
        raise GameRequestError("Scope must be prototype, vertical_slice, or full_game.")
    return {
        "kind": "game_creation_plan",
        "status": "planning_only",
        "concept": concept,
        "genre": genre,
        "target_platform": platform,
        "audience": audience,
        "visual_style": style,
        "scope": scope,
        "workflow": [
            "Convert the concept into a game design document, player goals, core loop and acceptance criteria.",
            "Define mechanics, controls, progression, levels, narrative, accessibility and save-state requirements.",
            "Select an engine and platform adapters based on performance, licensing, export and device constraints.",
            "Create a modular project structure, asset list, art direction, audio brief and localization plan.",
            "Generate source code and original assets in an isolated project workspace after runtime activation and approval.",
            "Run unit, gameplay, compatibility, accessibility, performance and security tests.",
            "Prepare platform-specific builds, store metadata, age-rating inputs and release documentation.",
            "Require human approval and applicable IP, licensing, privacy and platform-policy review before publishing."
        ],
        "deliverables": [
            "Game design document and technical architecture",
            "Mechanics and gameplay-system specifications",
            "Source project, build scripts and automated tests (future code-generation stage)",
            "Asset and audio production briefs",
            "Platform compatibility matrix",
            "Build, QA, accessibility and release checklist"
        ],
        "safety_gates": [
            "Use original or properly licensed assets and dependencies.",
            "Do not copy protected characters, worlds, code, music or trade dress.",
            "Apply age-appropriate design, privacy minimization and platform safety requirements.",
            "Sandbox generated code; scan dependencies and secrets; review network and monetization behavior.",
            "No purchase, paid asset acquisition, publication or deployment without explicit approval."
        ],
        "capabilities": {
            "plan_generation": True,
            "source_code_generation": False,
            "code_execution": False,
            "asset_generation": False,
            "build_and_publish": False
        }
    }
