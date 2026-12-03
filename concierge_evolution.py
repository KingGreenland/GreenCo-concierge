"""Per-member Concierge adaptation policy and versioned preference proposals.

This module never infers sensitive traits or silently changes permissions.
Callers must supply the authenticated member subject from server-side auth;
never accept a member identifier from an untrusted request body.
"""
from __future__ import annotations

import copy
import re
from datetime import datetime, timezone

VERSION = "greenco.personal-concierge-evolution.v1"
ALLOWED_FIELDS = {
    "conversation": {"tone", "detail_level", "humor", "format"},
    "interests": {"topics"},
    "goals": {"active_goals"},
    "work_style": {"planning_style", "initiative", "feedback_style"},
    "accessibility": {"plain_language", "captions", "reduced_motion"},
}
ENUMS = {
    "tone": {"warm", "direct", "professional", "casual", "encouraging"},
    "detail_level": {"brief", "balanced", "detailed"},
    "humor": {"none", "light", "frequent"},
    "format": {"prose", "bullets", "step_by_step"},
    "planning_style": {"structured", "flexible", "calendar_first"},
    "initiative": {"ask_first", "suggest_then_confirm", "proactive_reversible"},
    "feedback_style": {"gentle", "direct", "analytical"},
}
MAX_ITEMS = 30
MAX_TEXT = 160


def _text(value, field):
    if not isinstance(value, str):
        raise ValueError(field + " must be text.")
    value = re.sub(r"\\s+", " ", value).strip()
    if not value or len(value) > MAX_TEXT:
        raise ValueError(field + " must contain 1 to 160 characters.")
    return value


def validate_preferences(value):
    if not isinstance(value, dict) or set(value) - set(ALLOWED_FIELDS):
        raise ValueError("Unsupported Concierge preference section.")
    clean = {}
    for section, fields in value.items():
        if not isinstance(fields, dict) or set(fields) - ALLOWED_FIELDS[section]:
            raise ValueError("Unsupported preference field in " + section + ".")
        clean[section] = {}
        for field, item in fields.items():
            if field in ENUMS:
                if item not in ENUMS[field]:
                    raise ValueError("Unsupported value for " + field + ".")
                clean[section][field] = item
            elif field in {"topics", "active_goals"}:
                if not isinstance(item, list) or len(item) > MAX_ITEMS:
                    raise ValueError(field + " must be a list of at most 30 items.")
                clean[section][field] = list(dict.fromkeys(_text(x, field) for x in item))
            elif field in {"plain_language", "captions", "reduced_motion"}:
                if not isinstance(item, bool):
                    raise ValueError(field + " must be true or false.")
                clean[section][field] = item
    return clean


def create_evolution_proposal(current_preferences, observed_feedback, *, member_confirmed):
    """Turn explicit member feedback into a reviewable proposal, never auto-apply it."""
    if member_confirmed is not True:
        raise PermissionError("Member confirmation is required before using feedback.")
    current = validate_preferences(current_preferences or {})
    proposed = validate_preferences(observed_feedback)
    merged = copy.deepcopy(current)
    for section, fields in proposed.items():
        merged.setdefault(section, {}).update(fields)
    return {
        "version": VERSION,
        "status": "awaiting_member_approval",
        "changes": proposed,
        "proposed_preferences": merged,
        "applies_automatically": False,
        "changes_security_or_permissions": False,
        "shared_training": False,
        "created_at": datetime.now(timezone.utc).isoformat(),
    }


def approve_evolution(current_preferences, proposal, *, member_approved, current_version):
    if member_approved is not True:
        raise PermissionError("Member approval is required.")
    if not isinstance(proposal, dict) or proposal.get("version") != VERSION:
        raise ValueError("Unsupported evolution proposal.")
    if proposal.get("status") != "awaiting_member_approval":
        raise ValueError("Proposal is not awaiting approval.")
    approved = validate_preferences(proposal.get("proposed_preferences"))
    return {
        "version": VERSION,
        "profile_version": int(current_version) + 1,
        "preferences": approved,
        "previous_preferences": validate_preferences(current_preferences or {}),
        "rollback_available": True,
        "security_or_permission_changes": False,
    }


def rollback_evolution(previous_preferences, *, member_approved):
    if member_approved is not True:
        raise PermissionError("Member approval is required to roll back.")
    return validate_preferences(previous_preferences)
