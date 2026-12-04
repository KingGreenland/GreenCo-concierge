"""Consent-first conversational style and social-feed topic primitives.

This module is provider-neutral policy/domain logic. It does not synthesize speech,
connect social accounts, fetch posts, or persist profile data. Those operations
must be supplied by authenticated adapters with member-scoped consent.
"""
from dataclasses import dataclass, asdict
from datetime import datetime, timezone
import re

ALLOWED_TONES = {"warm", "calm", "upbeat", "direct", "professional", "playful"}
ALLOWED_FORMALITY = {"casual", "balanced", "formal"}
ALLOWED_PACE = {"slow", "natural", "brisk"}
ALLOWED_FEED_MODES = {"off", "highlights", "conversation_starters"}
MAX_INTERESTS = 30
MAX_PATTERN_EXAMPLES = 20
MAX_TEXT = 500


class ConversationProfileError(ValueError):
    pass


def _clean_text(value, field, maximum=80):
    value = str(value or "").strip()
    if len(value) > maximum:
        raise ConversationProfileError(f"{field} is too long.")
    if any(ord(char) < 32 and char not in "\t\n" for char in value):
        raise ConversationProfileError(f"{field} contains unsupported control characters.")
    return value


@dataclass(frozen=True)
class ConversationProfile:
    voice_provider: str = ""
    voice_id: str = ""
    voice_label: str = ""
    locale: str = "en-US"
    dialect: str = ""
    speech_rate: float = 1.0
    tone: str = "warm"
    formality: str = "balanced"
    pace: str = "natural"
    preferred_phrases: tuple = ()
    avoid_phrases: tuple = ()
    interests: tuple = ()
    learning_enabled: bool = True
    social_feed_enabled: bool = False
    social_feed_mode: str = "off"

    @classmethod
    def build(cls, payload):
        if not isinstance(payload, dict):
            raise ConversationProfileError("Conversation preferences must be an object.")
        rate = payload.get("speech_rate", 1.0)
        if isinstance(rate, bool) or not isinstance(rate, (int, float)) or not 0.7 <= rate <= 1.3:
            raise ConversationProfileError("Speech rate must be between 0.7 and 1.3.")
        tone = payload.get("tone", "warm")
        formality = payload.get("formality", "balanced")
        pace = payload.get("pace", "natural")
        feed_mode = payload.get("social_feed_mode", "off")
        if tone not in ALLOWED_TONES or formality not in ALLOWED_FORMALITY or pace not in ALLOWED_PACE:
            raise ConversationProfileError("Unsupported conversational style.")
        if feed_mode not in ALLOWED_FEED_MODES:
            raise ConversationProfileError("Unsupported social-feed mode.")
        feed_enabled = bool(payload.get("social_feed_enabled", False))
        if not feed_enabled and feed_mode != "off":
            raise ConversationProfileError("A social-feed mode requires explicit feed opt-in.")
        def phrases(key):
            values = payload.get(key, [])
            if not isinstance(values, (list, tuple)) or len(values) > MAX_PATTERN_EXAMPLES:
                raise ConversationProfileError(f"{key} must contain at most {MAX_PATTERN_EXAMPLES} examples.")
            return tuple(_clean_text(v, key, 100) for v in values if str(v).strip())
        interests = payload.get("interests", [])
        if not isinstance(interests, (list, tuple)) or len(interests) > MAX_INTERESTS:
            raise ConversationProfileError(f"interests must contain at most {MAX_INTERESTS} topics.")
        clean_interests = tuple(dict.fromkeys(_clean_text(v, "interest", 80) for v in interests if str(v).strip()))
        return cls(
            voice_provider=_clean_text(payload.get("voice_provider"), "voice_provider", 80),
            voice_id=_clean_text(payload.get("voice_id"), "voice_id", 120),
            voice_label=_clean_text(payload.get("voice_label"), "voice_label", 80),
            locale=_clean_text(payload.get("locale", "en-US"), "locale", 24),
            dialect=_clean_text(payload.get("dialect"), "dialect", 80),
            speech_rate=float(rate), tone=tone, formality=formality, pace=pace,
            preferred_phrases=phrases("preferred_phrases"),
            avoid_phrases=phrases("avoid_phrases"),
            interests=clean_interests,
            learning_enabled=bool(payload.get("learning_enabled", True)),
            social_feed_enabled=feed_enabled,
            social_feed_mode=feed_mode,
        )


def profile_for_storage(profile):
    """Return a JSON-safe representation; contains preferences, never biometric data."""
    if not isinstance(profile, ConversationProfile):
        raise ConversationProfileError("A validated conversation profile is required.")
    result = asdict(profile)
    for key in ("preferred_phrases", "avoid_phrases", "interests"):
        result[key] = list(result[key])
    return result


def conversation_style_context(profile):
    """Small, explicit style context for a response or speech adapter."""
    if not isinstance(profile, ConversationProfile):
        raise ConversationProfileError("A validated conversation profile is required.")
    return {
        "voice": {
            "provider": profile.voice_provider,
            "voice_id": profile.voice_id,
            "label": profile.voice_label,
            "locale": profile.locale,
            "dialect": profile.dialect,
            "speech_rate": profile.speech_rate,
        },
        "delivery": {
            "tone": profile.tone,
            "formality": profile.formality,
            "pace": profile.pace,
            "preferred_phrases": list(profile.preferred_phrases),
            "avoid_phrases": list(profile.avoid_phrases),
        },
        "learning_enabled": profile.learning_enabled,
        "interests": list(profile.interests),
    }


def build_social_conversation_starters(profile, posts, now=None, limit=3):
    """Build attributed, non-sensitive prompts from already-authorized friend posts.

    The caller must enforce account connection, friend relationship, post visibility,
    and member consent before passing posts here. Private messages are never accepted.
    """
    if not isinstance(profile, ConversationProfile):
        raise ConversationProfileError("A validated conversation profile is required.")
    if not profile.social_feed_enabled or profile.social_feed_mode == "off":
        return []
    if not isinstance(posts, (list, tuple)):
        raise ConversationProfileError("Authorized social posts must be a list.")
    now = now or datetime.now(timezone.utc)
    if now.tzinfo is None:
        raise ConversationProfileError("now must be timezone-aware.")
    prompts = []
    interests = {item.casefold() for item in profile.interests}
    for post in posts:
        if not isinstance(post, dict):
            continue
        # Defense in depth: upstream must already have authorized the post.
        if post.get("authorized") is not True or post.get("is_friend") is not True:
            continue
        if post.get("visibility") not in {"public", "friends"} or post.get("is_private_message"):
            continue
        body = _clean_text(post.get("body"), "post body", MAX_TEXT)
        author = _clean_text(post.get("author_display_name"), "author", 80)
        post_id = _clean_text(post.get("post_id"), "post_id", 128)
        created_at = post.get("created_at")
        if not body or not author or not post_id or not isinstance(created_at, datetime):
            continue
        if created_at.tzinfo is None or (now - created_at).total_seconds() < 0 or (now - created_at).days > 14:
            continue
        matched = sorted(topic for topic in interests if re.search(r"(?<!\w)" + re.escape(topic) + r"(?!\w)", body, re.I))
        prompts.append({
            "source": "authorized_friend_post",
            "post_id": post_id,
            "author": author,
            "topic_matches": matched,
            "suggestion": f"{author} shared an update recently. Would you like to hear about it?",
        })
        if len(prompts) >= max(1, min(int(limit), 5)):
            break
    return prompts
