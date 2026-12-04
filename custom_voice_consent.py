"""Consent and lifecycle policy for custom Concierge voices.

This module does not record audio, clone voices, synthesize speech, or store audio.
Those tasks require a vetted provider adapter, encrypted storage, and explicit
consent from the person whose voice is represented.
"""
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
import re

VOICE_TYPES = {"standard", "self_recorded", "consenting_person"}
VOICE_STATES = {"pending_consent", "active", "revoked", "expired"}
MAX_CONSENT_DAYS = 365
MAX_RECORDING_SECONDS = 180
MAX_SAMPLE_COUNT = 20


class VoiceConsentError(ValueError):
    pass


def _required(value, field, maximum=160):
    value = str(value or "").strip()
    if not value or len(value) > maximum:
        raise VoiceConsentError(f"{field} is required and must be at most {maximum} characters.")
    return value


@dataclass(frozen=True)
class CustomVoiceConsent:
    voice_id: str
    owner_member_id: str
    speaker_member_id: str
    voice_type: str
    speaker_name: str
    consent_record_id: str
    consented_at: datetime
    expires_at: datetime
    purpose: str
    provider_voice_ref: str = ""
    state: str = "active"
    consent_verified: bool = False
    recording_owner_present: bool = False
    disclosure_required: bool = True

    @classmethod
    def build(cls, payload, now=None):
        if not isinstance(payload, dict):
            raise VoiceConsentError("Consent record must be an object.")
        now = now or datetime.now(timezone.utc)
        if now.tzinfo is None:
            raise VoiceConsentError("now must be timezone-aware.")
        voice_type = payload.get("voice_type")
        if voice_type not in {"self_recorded", "consenting_person"}:
            raise VoiceConsentError("Only self-recorded or explicitly consenting-person voices are supported.")
        owner_id = _required(payload.get("owner_member_id"), "owner_member_id")
        speaker_id = _required(payload.get("speaker_member_id"), "speaker_member_id")
        if voice_type == "self_recorded" and owner_id != speaker_id:
            raise VoiceConsentError("A self-recorded voice must belong to the member.")
        if voice_type == "consenting_person" and not payload.get("recording_owner_present"):
            raise VoiceConsentError("The person whose voice is recreated must be present for consent and recording.")
        if payload.get("consent_verified") is not True:
            raise VoiceConsentError("The speaker's explicit consent must be verified before voice creation.")
        consented_at = payload.get("consented_at", now)
        expires_at = payload.get("expires_at", now + timedelta(days=MAX_CONSENT_DAYS))
        if not isinstance(consented_at, datetime) or not isinstance(expires_at, datetime):
            raise VoiceConsentError("Consent timestamps must be datetimes.")
        if consented_at.tzinfo is None or expires_at.tzinfo is None:
            raise VoiceConsentError("Consent timestamps must be timezone-aware.")
        if consented_at > now or expires_at <= now or expires_at > consented_at + timedelta(days=MAX_CONSENT_DAYS):
            raise VoiceConsentError("Consent must be current and expire within one year.")
        purpose = _required(payload.get("purpose", "Concierge speech for the member"), "purpose", 240)
        return cls(
            voice_id=_required(payload.get("voice_id"), "voice_id"),
            owner_member_id=owner_id,
            speaker_member_id=speaker_id,
            voice_type=voice_type,
            speaker_name=_required(payload.get("speaker_name"), "speaker_name", 80),
            consent_record_id=_required(payload.get("consent_record_id"), "consent_record_id"),
            consented_at=consented_at,
            expires_at=expires_at,
            purpose=purpose,
            provider_voice_ref=_required(payload.get("provider_voice_ref"), "provider_voice_ref"),
            consent_verified=True,
            recording_owner_present=bool(payload.get("recording_owner_present")),
        )


def validate_recording_manifest(manifest):
    """Validate metadata only; raw audio must be uploaded directly to encrypted storage."""
    if not isinstance(manifest, dict):
        raise VoiceConsentError("Recording manifest must be an object.")
    count = manifest.get("sample_count")
    duration = manifest.get("total_duration_seconds")
    if isinstance(count, bool) or not isinstance(count, int) or not 1 <= count <= MAX_SAMPLE_COUNT:
        raise VoiceConsentError("Record between 1 and 20 voice samples.")
    if isinstance(duration, bool) or not isinstance(duration, (int, float)) or not 1 <= duration <= MAX_RECORDING_SECONDS:
        raise VoiceConsentError("Total recording duration must be 1 to 180 seconds.")
    if manifest.get("encrypted_at_rest") is not True:
        raise VoiceConsentError("Voice recordings must be encrypted at rest.")
    if manifest.get("raw_audio_in_application_logs") is not False:
        raise VoiceConsentError("Raw voice audio must never enter application logs.")
    if manifest.get("publicly_accessible") is not False:
        raise VoiceConsentError("Voice recordings must not be publicly accessible.")
    return {"sample_count": count, "total_duration_seconds": float(duration), "encrypted_at_rest": True}


def may_synthesize(consent, now=None):
    now = now or datetime.now(timezone.utc)
    return bool(
        isinstance(consent, CustomVoiceConsent)
        and consent.state == "active"
        and consent.consent_verified
        and consent.disclosure_required
        and consent.expires_at > now
        and consent.provider_voice_ref
    )


def revoke_voice(consent, requesting_member_id):
    if not isinstance(consent, CustomVoiceConsent):
        raise VoiceConsentError("A valid voice consent record is required.")
    if requesting_member_id not in {consent.owner_member_id, consent.speaker_member_id}:
        raise VoiceConsentError("Only the member who uses the voice or the speaker may revoke it.")
    return {
        "voice_id": consent.voice_id,
        "state": "revoked",
        "disable_provider_voice": True,
        "delete_recordings_and_template": True,
        "audit_event": "custom_voice_revoked",
    }


def synthesis_disclosure(voice_label):
    label = _required(voice_label, "voice_label", 80)
    return {
        "label": label,
        "notice": f"AI-generated speech using the consented voice profile: {label}.",
        "is_live_person": False,
        "is_actual_message_from_speaker": False,
    }
