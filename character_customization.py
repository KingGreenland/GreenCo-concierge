"""Member-scoped animated Concierge character customization.

Policy/domain layer only: image bytes, rendering, animation runtime, and pack
downloads are handled by separate authenticated adapters. Never execute code
from character packs. User images must be raster-decoded and re-encoded by the
upload service before being served.
"""
from dataclasses import dataclass, asdict
from urllib.parse import urlparse
import re

MAX_IMAGE_BYTES = 8 * 1024 * 1024
ALLOWED_IMAGE_TYPES = {"image/png", "image/jpeg", "image/webp", "image/avif"}
ALLOWED_FORMS = {
    "human", "robot", "animal", "fantasy", "abstract", "custom"
}
ALLOWED_PRESENTATIONS = {"feminine", "masculine", "androgynous", "unspecified"}
ALLOWED_ANIMATION_STYLES = {"subtle", "expressive", "minimal", "still"}
ALLOWED_APPEARANCE_TIMING = {"manual", "occasional", "conversation_only", "hidden"}
ALLOWED_REACTIONS = {"greeting", "listening", "thinking", "speaking", "success", "concern"}
MAX_LABEL = 80
PACK_ID = re.compile(r"^[a-z0-9][a-z0-9._-]{1,79}$")


class CharacterProfileError(ValueError):
    pass


def _boolean(value, field, default):
    if value is None:
        return default
    if not isinstance(value, bool):
        raise CharacterProfileError(f"{field} must be true or false.")
    return value


def _text(value, field, maximum=MAX_LABEL):
    if not isinstance(value, str):
        raise CharacterProfileError(f"{field} must be text.")
    value = value.strip()
    if len(value) > maximum or any(ord(c) < 32 for c in value):
        raise CharacterProfileError(f"{field} is invalid or too long.")
    return value


@dataclass(frozen=True)
class CharacterProfile:
    display_name: str = "Concierge"
    form: str = "human"
    presentation: str = "androgynous"
    base_pack_id: str = "greenco.starter-companion"
    appearance_pack_id: str = ""
    portrait_asset_id: str = ""
    visual_reference_asset_id: str = ""
    animation_style: str = "subtle"
    appearance_timing: str = "occasional"
    popups_enabled: bool = True
    reduced_motion: bool = False
    reactions: tuple = ("greeting", "listening", "thinking", "speaking", "success")
    user_prompted_only: bool = False

    @classmethod
    def build(cls, payload):
        if not isinstance(payload, dict):
            raise CharacterProfileError("Character settings must be an object.")
        form = payload.get("form", "human")
        presentation = payload.get("presentation", "androgynous")
        animation = payload.get("animation_style", "subtle")
        timing = payload.get("appearance_timing", "occasional")
        if form not in ALLOWED_FORMS or presentation not in ALLOWED_PRESENTATIONS:
            raise CharacterProfileError("Unsupported character form or presentation.")
        if animation not in ALLOWED_ANIMATION_STYLES or timing not in ALLOWED_APPEARANCE_TIMING:
            raise CharacterProfileError("Unsupported animation or appearance setting.")
        reactions = payload.get("reactions", ["greeting", "listening", "thinking", "speaking", "success"])
        if not isinstance(reactions, (list, tuple)) or len(reactions) > len(ALLOWED_REACTIONS):
            raise CharacterProfileError("Invalid reaction selection.")
        if any(item not in ALLOWED_REACTIONS for item in reactions):
            raise CharacterProfileError("Unsupported character reaction.")
        base_pack = _text(payload.get("base_pack_id", "greenco.starter-companion"), "base_pack_id")
        appearance_pack = _text(payload.get("appearance_pack_id", ""), "appearance_pack_id")
        for pack_id in (base_pack, appearance_pack):
            if pack_id and not PACK_ID.fullmatch(pack_id):
                raise CharacterProfileError("Invalid character pack identifier.")
        return cls(
            display_name=_text(payload.get("display_name", "Concierge"), "display_name"),
            form=form,
            presentation=presentation,
            base_pack_id=base_pack,
            appearance_pack_id=appearance_pack,
            portrait_asset_id=_text(payload.get("portrait_asset_id", ""), "portrait_asset_id", 128),
            visual_reference_asset_id=_text(payload.get("visual_reference_asset_id", ""), "visual_reference_asset_id", 128),
            animation_style=animation,
            appearance_timing=timing,
            popups_enabled=_boolean(payload.get("popups_enabled"), "popups_enabled", True),
            reduced_motion=_boolean(payload.get("reduced_motion"), "reduced_motion", False),
            reactions=tuple(dict.fromkeys(reactions)),
            user_prompted_only=_boolean(payload.get("user_prompted_only"), "user_prompted_only", False),
        )


def profile_for_storage(profile):
    if not isinstance(profile, CharacterProfile):
        raise CharacterProfileError("A validated character profile is required.")
    result = asdict(profile)
    result["reactions"] = list(result["reactions"])
    return result


def validate_image_upload_manifest(manifest):
    """Validate metadata before a private image upload is accepted.

    The upload adapter must independently inspect/decode the actual bytes,
    reject polyglots, strip metadata, re-encode the image and malware-scan it.
    """
    if not isinstance(manifest, dict):
        raise CharacterProfileError("Image upload manifest is required.")
    media_type = manifest.get("media_type")
    size = manifest.get("size_bytes")
    if media_type not in ALLOWED_IMAGE_TYPES:
        raise CharacterProfileError("Use a PNG, JPEG, WebP or AVIF image.")
    if isinstance(size, bool) or not isinstance(size, int) or not 1 <= size <= MAX_IMAGE_BYTES:
        raise CharacterProfileError("Image must be no larger than 8 MB.")
    if manifest.get("private_storage") is not True:
        raise CharacterProfileError("Character images must be stored privately.")
    if manifest.get("decoded_and_reencoded") is not True:
        raise CharacterProfileError("Image must be safely decoded and re-encoded before use.")
    if manifest.get("malware_scan_passed") is not True:
        raise CharacterProfileError("Image security scan must pass before use.")
    if manifest.get("member_id") in (None, "") or manifest.get("asset_id") in (None, ""):
        raise CharacterProfileError("Image asset must be associated with its signed-in member.")
    return {
        "member_id": str(manifest["member_id"]),
        "asset_id": str(manifest["asset_id"]),
        "media_type": media_type,
        "size_bytes": size,
        "private_storage": True,
    }


def validate_external_image_source(url, *, imported_by_server=False, source_license_confirmed=False):
    """Accept HTTPS source references only after an explicit safe import step.

    This is not a downloader. The importing service must defend against SSRF:
    resolve and validate every redirect/IP, block private/link-local ranges,
    cap bytes/time, and never fetch from the browser using ambient credentials.
    """
    if not isinstance(url, str) or len(url) > 2048:
        raise CharacterProfileError("Image source URL is invalid.")
    parsed = urlparse(url)
    if parsed.scheme != "https" or not parsed.hostname or parsed.username or parsed.password:
        raise CharacterProfileError("Only public HTTPS image sources are supported.")
    if not imported_by_server:
        raise CharacterProfileError("Import the image through the secure image importer first.")
    if not source_license_confirmed:
        raise CharacterProfileError("Confirm that you have permission to use this image.")
    return {"source_host": parsed.hostname.lower(), "source_scheme": "https"}


def validate_character_pack_manifest(manifest, *, signature_verified=False, publisher_trusted=False):
    """Character packs are declarative assets, never executable plugins."""
    if not isinstance(manifest, dict):
        raise CharacterProfileError("Character pack manifest is required.")
    pack_id = _text(manifest.get("pack_id", ""), "pack_id")
    if not PACK_ID.fullmatch(pack_id):
        raise CharacterProfileError("Invalid character pack identifier.")
    version = _text(manifest.get("version", ""), "version", 32)
    assets = manifest.get("assets", [])
    if not isinstance(assets, list) or not 1 <= len(assets) <= 100:
        raise CharacterProfileError("A character pack must list between 1 and 100 assets.")
    if not signature_verified or not publisher_trusted:
        raise CharacterProfileError("Character pack publisher signature and trust must be verified.")
    if manifest.get("contains_executable_code") is not False:
        raise CharacterProfileError("Executable code is not allowed in character packs.")
    if manifest.get("permissions", []) not in ([], None):
        raise CharacterProfileError("Character packs cannot request device or account permissions.")
    for asset in assets:
        if not isinstance(asset, dict) or asset.get("media_type") not in ALLOWED_IMAGE_TYPES | {"application/json"}:
            raise CharacterProfileError("Character pack contains an unsupported asset.")
        path = asset.get("path")
        if not isinstance(path, str) or not path.strip() or len(path) > 240:
            raise CharacterProfileError("Character pack contains an invalid asset path.")
        normalized_path = path.replace("\\\\", "/")
        if normalized_path.startswith("/") or ":" in normalized_path or any(part in {"", ".", ".."} for part in normalized_path.split("/")):
            raise CharacterProfileError("Character pack contains an unsafe asset path.")
    return {"pack_id": pack_id, "version": version, "asset_count": len(assets), "executable": False}


def appearance_behavior(profile, event, *, member_active=True):
    """Return a UI behavior instruction; it never schedules unsolicited work."""
    if not isinstance(profile, CharacterProfile):
        raise CharacterProfileError("A validated character profile is required.")
    if event not in ALLOWED_REACTIONS:
        raise CharacterProfileError("Unsupported animation event.")
    if not member_active or not profile.popups_enabled or profile.appearance_timing == "hidden":
        return {"visible": False, "animation": "none"}
    if profile.user_prompted_only and event == "greeting":
        return {"visible": False, "animation": "none"}
    if profile.appearance_timing == "manual" and event != "greeting":
        return {"visible": False, "animation": "none"}
    if profile.appearance_timing == "conversation_only" and event == "greeting":
        return {"visible": False, "animation": "none"}
    if profile.reduced_motion or profile.animation_style in {"minimal", "still"}:
        animation = "fade" if profile.animation_style == "minimal" and not profile.reduced_motion else "none"
    else:
        animation = {
            "greeting": "wave",
            "listening": "attentive",
            "thinking": "thinking",
            "speaking": "talk",
            "success": "celebrate",
            "concern": "concerned",
        }[event]
    return {"visible": True, "animation": animation, "event": event}
