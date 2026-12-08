"""Creator-owned file access policy for remote GreenCo concierges.

This module is a deterministic authorization layer. Callers must supply identity
claims produced by the trusted authentication layer; request-body identity fields
are never sufficient. It does not perform authentication, persistence, or file I/O.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Any

VERSION = "greenco-file-access/0.1.0"
ACTIONS = {"read", "write", "share", "delete", "export"}
SENSITIVITY_LEVELS = {"public", "internal", "confidential", "restricted", "secret"}
HIGH_SENSITIVITY = {"confidential", "restricted", "secret"}


@dataclass(frozen=True)
class AccessDecision:
    allowed: bool
    reason: str
    requires_step_up: bool = False
    requires_owner_approval: bool = False
    audit: dict[str, Any] | None = None

    def as_dict(self) -> dict[str, Any]:
        return {
            "allowed": self.allowed,
            "reason": self.reason,
            "requires_step_up": self.requires_step_up,
            "requires_owner_approval": self.requires_owner_approval,
            "audit": self.audit or {},
        }


def _clean_id(value: Any) -> str | None:
    if not isinstance(value, str):
        return None
    value = value.strip()
    if not value or len(value) > 160 or any(ord(ch) < 32 for ch in value):
        return None
    return value


def _deny(reason: str, actor_id: str | None, file_id: str | None,
          action: str, concierge_id: str | None) -> AccessDecision:
    return AccessDecision(False, reason, audit={
        "event": "file_access_denied",
        "actor_id": actor_id,
        "file_id": file_id,
        "action": action,
        "concierge_id": concierge_id,
    })


def authorize_file_access(file_record: dict, principal: dict, action: str,
                          verification: dict | None = None) -> AccessDecision:
    """Authorize a request using verified principal claims and file-owned ACL data.

    Required principal fields: authenticated=True, subject_id, account_id,
    concierge_id, identity_provider. These fields must come from server-verified
    authentication context, never directly from user-supplied request JSON.

    File records must carry file_id, owner_id, creator_id, owner_account_id,
    origin_concierge_id, classification, and permissions. ACL entries are
    explicit subject IDs; no wildcard or implicit cross-account access exists.

    Sensitive files require recent step-up verification. A non-owner requesting
    write/share/delete/export additionally requires an owner approval assertion.
    """
    if action not in ACTIONS:
        return _deny("unsupported_action", None, None, str(action), None)
    if not isinstance(file_record, dict) or not isinstance(principal, dict):
        return _deny("invalid_access_context", None, None, action, None)

    actor_id = _clean_id(principal.get("subject_id"))
    account_id = _clean_id(principal.get("account_id"))
    concierge_id = _clean_id(principal.get("concierge_id"))
    file_id = _clean_id(file_record.get("file_id"))
    owner_id = _clean_id(file_record.get("owner_id"))
    creator_id = _clean_id(file_record.get("creator_id"))
    owner_account_id = _clean_id(file_record.get("owner_account_id"))
    origin_concierge_id = _clean_id(file_record.get("origin_concierge_id"))
    identity_provider = _clean_id(principal.get("identity_provider"))

    if principal.get("authenticated") is not True or not all(
        (actor_id, account_id, concierge_id, identity_provider)
    ):
        return _deny("verified_identity_required", actor_id, file_id, action, concierge_id)
    if not all((file_id, owner_id, creator_id, owner_account_id, origin_concierge_id)):
        return _deny("file_ownership_metadata_incomplete", actor_id, file_id, action, concierge_id)
    if account_id != owner_account_id:
        return _deny("account_boundary_mismatch", actor_id, file_id, action, concierge_id)

    classification = file_record.get("classification", "confidential")
    if classification not in SENSITIVITY_LEVELS:
        return _deny("unknown_classification_fails_closed", actor_id, file_id, action, concierge_id)

    is_owner = actor_id == owner_id
    is_creator = actor_id == creator_id
    permissions = file_record.get("permissions", {})
    if not isinstance(permissions, dict):
        return _deny("invalid_file_permissions", actor_id, file_id, action, concierge_id)

    # The originating concierge is recorded for provenance, not treated as an owner.
    # A different remote concierge is allowed only when the authenticated subject
    # has an explicit ACL entry or is the file owner/creator.
    allowed_subjects = permissions.get(action, [])
    if not isinstance(allowed_subjects, list):
        return _deny("invalid_file_permissions", actor_id, file_id, action, concierge_id)
    explicit_grant = actor_id in [_clean_id(item) for item in allowed_subjects]
    if not (is_owner or is_creator or explicit_grant):
        return _deny("no_owner_or_creator_grant", actor_id, file_id, action, concierge_id)

    if classification in HIGH_SENSITIVITY:
        verified = (
            isinstance(verification, dict)
            and verification.get("step_up_verified") is True
            and verification.get("subject_id") == actor_id
            and verification.get("account_id") == account_id
            and verification.get("identity_provider") == identity_provider
            and verification.get("recent") is True
        )
        if not verified:
            return AccessDecision(False, "step_up_verification_required",
                                  requires_step_up=True, audit={
                "event": "sensitive_file_access_held",
                "actor_id": actor_id,
                "file_id": file_id,
                "action": action,
                "concierge_id": concierge_id,
                "classification": classification,
            })

    privileged_change = action in {"write", "share", "delete", "export"}
    if privileged_change and not is_owner:
        approved = (
            isinstance(verification, dict)
            and verification.get("owner_approval") is True
            and verification.get("owner_id") == owner_id
            and verification.get("file_id") == file_id
            and verification.get("action") == action
        )
        if not approved:
            return AccessDecision(False, "owner_approval_required",
                                  requires_owner_approval=True, audit={
                "event": "file_access_held_for_owner_approval",
                "actor_id": actor_id,
                "file_id": file_id,
                "action": action,
                "concierge_id": concierge_id,
            })

    return AccessDecision(True, "owner_creator_or_acl_authorized", audit={
        "event": "file_access_granted",
        "actor_id": actor_id,
        "file_id": file_id,
        "action": action,
        "concierge_id": concierge_id,
        "owner_id": owner_id,
        "creator_id": creator_id,
        "origin_concierge_id": origin_concierge_id,
        "classification": classification,
        "identity_provider": identity_provider,
    })
