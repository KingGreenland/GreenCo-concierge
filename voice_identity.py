"""Owner voice recognition and spoken guest-consent policy.

This module is the policy layer, not a biometric engine. A trusted voice provider
must perform speaker matching and presentation-attack/liveness checks. Store only
an encrypted, provider-managed template reference here; never persist raw enrollment
audio or plain voice embeddings in application logs.

Voice similarity alone is never sufficient to authorize sensitive actions.
"""
from __future__ import annotations

from dataclasses import dataclass
from enum import Enum
from typing import FrozenSet, Optional


DEFAULT_MATCH_THRESHOLD = 0.92


class Decision(str, Enum):
    OWNER_ROUTINE = "owner_routine"
    OWNER_STEP_UP = "owner_step_up"
    ASK_OWNER = "ask_owner"
    DENY = "deny"


@dataclass(frozen=True)
class OwnerVoiceProfile:
    member_id: str
    encrypted_template_ref: str
    trusted_device_ids: FrozenSet[str]
    enrolled_at: str
    match_threshold: float = DEFAULT_MATCH_THRESHOLD
    enrollment_confirmed: bool = True


@dataclass(frozen=True)
class VoiceObservation:
    similarity: float
    liveness_passed: bool
    session_device_id: Optional[str] = None
    challenge_passed: bool = False


@dataclass(frozen=True)
class GuestConsent:
    owner_member_id: str
    guest_session_id: str
    allowed_actions: FrozenSet[str]
    purpose: str
    expires_at_epoch: int
    owner_voice_challenge_passed: bool
    trusted_device_confirmed: bool


SENSITIVE_ACTIONS = frozenset({
    "send", "delete", "purchase", "payment", "transfer", "publish",
    "change_permissions", "connect_account", "execute_external",
})


def evaluate_speaker(
    profile: OwnerVoiceProfile,
    observation: VoiceObservation,
    action: str,
) -> Decision:
    """Classify a speaker and apply risk-based step-up authorization."""
    if not profile.enrollment_confirmed or not profile.encrypted_template_ref:
        return Decision.DENY
    if not 0.0 <= observation.similarity <= 1.0:
        return Decision.DENY
    if not observation.liveness_passed:
        return Decision.ASK_OWNER
    if observation.similarity < profile.match_threshold:
        return Decision.ASK_OWNER

    # Routine, reversible actions may proceed after live speaker recognition.
    # High-impact actions additionally require a trusted-device challenge.
    if action in SENSITIVE_ACTIONS:
        device_ok = observation.session_device_id in profile.trusted_device_ids
        if not (device_ok and observation.challenge_passed):
            return Decision.OWNER_STEP_UP
    return Decision.OWNER_ROUTINE


def approve_guest_access(
    *,
    profile: OwnerVoiceProfile,
    observation: VoiceObservation,
    guest_session_id: str,
    purpose: str,
    allowed_actions: FrozenSet[str],
    now_epoch: int,
    expires_at_epoch: int,
    owner_spoke_challenge: bool,
    trusted_device_confirmed: bool,
) -> Optional[GuestConsent]:
    """Issue a narrow, short-lived guest consent only after fresh owner approval.

    The verbal approval must be a fresh, unpredictable challenge spoken by the
    enrolled owner. A separate trusted-device confirmation binds approval to the
    owner's account and prevents a recording/replayed voice from granting access.
    """
    if not guest_session_id or not purpose.strip() or not allowed_actions:
        return None
    if not owner_spoke_challenge or not trusted_device_confirmed:
        return None
    if not 0 < expires_at_epoch - now_epoch <= 15 * 60:
        return None
    observation_ok = (
        profile.enrollment_confirmed
        and bool(profile.encrypted_template_ref)
        and observation.liveness_passed
        and observation.challenge_passed
        and observation.similarity >= profile.match_threshold
        and observation.session_device_id in profile.trusted_device_ids
    )
    if not observation_ok:
        return None
    return GuestConsent(
        owner_member_id=profile.member_id,
        guest_session_id=guest_session_id,
        allowed_actions=allowed_actions,
        purpose=purpose.strip(),
        expires_at_epoch=expires_at_epoch,
        owner_voice_challenge_passed=True,
        trusted_device_confirmed=True,
    )


def guest_action_allowed(
    consent: GuestConsent,
    *,
    owner_member_id: str,
    guest_session_id: str,
    action: str,
    now_epoch: int,
) -> bool:
    """Check exact owner, guest session, action scope and expiry on every use."""
    return (
        consent.owner_member_id == owner_member_id
        and consent.guest_session_id == guest_session_id
        and action in consent.allowed_actions
        and now_epoch < consent.expires_at_epoch
    )
