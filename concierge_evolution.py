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
    "connectivity": {"boost_duration_seconds", "multi_link_enabled", "relay_discovery_enabled", "relay_upload_opt_in", "relay_upload_limit_mbps", "allow_metered"},
    "personalization": {
        "enabled", "conversation_enabled", "tone_enabled", "detail_level_enabled",
        "humor_enabled", "format_enabled", "interests_enabled", "goals_enabled",
        "work_style_enabled", "planning_style_enabled", "initiative_enabled",
        "feedback_style_enabled", "accessibility_enabled", "plain_language_enabled",
        "captions_enabled", "reduced_motion_enabled", "evolution_suggestions_enabled",
        "connectivity_suggestions_enabled",
    },
    "features": {
        "project_workspace_enabled", "business_operations_enabled", "file_uploads_enabled",
        "ai_assistance_enabled", "research_enabled", "code_testing_enabled",
        "emergency_profile_enabled",
    },
    "feature_licenses": {
        "project_workspace_accepted", "business_operations_accepted",
        "file_uploads_accepted", "emergency_profile_accepted",
    },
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
CONNECTIVITY_NUMERIC_RANGES = {"boost_duration_seconds": (15, 1800), "relay_upload_limit_mbps": (0.1, 100.0)}


def _text(value, field):
    if not isinstance(value, str):
        raise ValueError(field + " must be text.")
    value = re.sub(r"\s+", " ", value).strip()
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
            elif field in CONNECTIVITY_NUMERIC_RANGES:
                if isinstance(item, bool) or not isinstance(item, (int, float)):
                    raise ValueError(field + " must be numeric.")
                low, high = CONNECTIVITY_NUMERIC_RANGES[field]
                if not low <= item <= high:
                    raise ValueError(field + " is outside its permitted range.")
                clean[section][field] = item
            elif field in {
                "plain_language", "captions", "reduced_motion",
                "enabled", "conversation_enabled", "tone_enabled", "detail_level_enabled",
                "humor_enabled", "format_enabled", "interests_enabled", "goals_enabled",
                "work_style_enabled", "planning_style_enabled", "initiative_enabled",
                "feedback_style_enabled", "accessibility_enabled", "plain_language_enabled",
                "captions_enabled", "reduced_motion_enabled", "evolution_suggestions_enabled", "connectivity_suggestions_enabled",
                "multi_link_enabled", "relay_discovery_enabled", "relay_upload_opt_in", "allow_metered",
                "project_workspace_enabled", "business_operations_enabled", "file_uploads_enabled",
                "ai_assistance_enabled", "research_enabled", "code_testing_enabled",
                "emergency_profile_enabled",
                "project_workspace_accepted", "business_operations_accepted",
                "file_uploads_accepted", "emergency_profile_accepted",
            }:
                if not isinstance(item, bool):
                    raise ValueError(field + " must be true or false.")
                clean[section][field] = item
    return clean


PERSONALIZATION_DEFAULTS = {
    "enabled": True,
    "conversation_enabled": True,
    "tone_enabled": True,
    "detail_level_enabled": True,
    "humor_enabled": True,
    "format_enabled": True,
    "interests_enabled": True,
    "goals_enabled": True,
    "work_style_enabled": True,
    "planning_style_enabled": True,
    "initiative_enabled": True,
    "feedback_style_enabled": True,
    "accessibility_enabled": True,
    "plain_language_enabled": True,
    "captions_enabled": True,
    "reduced_motion_enabled": True,
    "evolution_suggestions_enabled": False,
    "connectivity_suggestions_enabled": False,
}


def personalization_settings(preferences):
    clean = validate_preferences(preferences or {})
    settings = dict(PERSONALIZATION_DEFAULTS)
    settings.update(clean.get("personalization", {}))
    return settings


FEATURE_DEFAULTS = {
    # Existing member workspaces remain available unless the member opts out.
    "project_workspace_enabled": True,
    "business_operations_enabled": True,
    "file_uploads_enabled": True,
    # External/model-backed features are explicit opt-ins and still require
    # their separate provider, sandbox, or data-processing consent gates.
    "ai_assistance_enabled": False,
    "research_enabled": False,
    "code_testing_enabled": False,
    "emergency_profile_enabled": False,
}


FEATURE_CATALOG = {
    "project_workspace_enabled": {
        "name": "Personal Project Workspace",
        "license": "GreenCo Member Beta License v1",
        "license_version": "1",
        "price": "No standalone feature price is published; access follows the current member account plan",
        "billing": "Private member project briefs and milestones; fair-use limits may apply.",
        "activation_available": True,
        "acceptance_key": "project_workspace_accepted",
    },
    "business_operations_enabled": {
        "name": "Business Operations Workspace",
        "license": "GreenCo Business Workspace Beta License v1",
        "license_version": "1",
        "price": "No separate development fee for internal programs within agreed subscription limits",
        "billing": "Internal program planning only; commercialization and qualifying product sales require a separate product agreement.",
        "activation_available": True,
        "acceptance_key": "business_operations_accepted",
    },
    "file_uploads_enabled": {
        "name": "Project File and Artifact Uploads",
        "license": "GreenCo Project File Handling Beta License v1",
        "license_version": "1",
        "price": "No per-upload charge is configured; commercial storage pricing is not published",
        "billing": "File-size, quarantine and storage limits apply; existing files remain available when uploads are turned off.",
        "activation_available": True,
        "acceptance_key": "file_uploads_accepted",
    },
    "ai_assistance_enabled": {
        "name": "AI Project Assistance",
        "license": "GreenCo AI Service License — not yet issued",
        "license_version": None,
        "price": "Not published; usage-based pricing has not been configured",
        "billing": "Model-provider charges and GreenCo service pricing must be disclosed before activation.",
        "activation_available": False,
        "acceptance_key": None,
        "blocked_reason": "Pricing, provider-data consent, spend limits and payment billing are not configured.",
    },
    "research_enabled": {
        "name": "Research Connectors",
        "license": "GreenCo Research Connector License — not yet issued",
        "license_version": None,
        "price": "Not published; provider and usage charges have not been configured",
        "billing": "Provider availability and any pass-through costs must be disclosed before activation.",
        "activation_available": False,
        "acceptance_key": None,
        "blocked_reason": "Provider pricing, customer terms and billing controls are not configured.",
    },
    "code_testing_enabled": {
        "name": "Isolated Code Testing",
        "license": "GreenCo Code Execution License — not yet issued",
        "license_version": None,
        "price": "Not published; compute pricing has not been configured",
        "billing": "Sandbox compute and execution limits must be disclosed before activation.",
        "activation_available": False,
        "acceptance_key": None,
        "blocked_reason": "Runner availability, compute pricing and billing controls are not configured.",
    },
    "emergency_profile_enabled": {
        "name": "Emergency Profile Access",
        "license": "GreenCo Optional Emergency Profile License v1",
        "license_version": "1",
        "price": "No separate price is published or configured",
        "billing": "Optional encrypted member storage only; no monitoring, emergency dispatch or automatic calling.",
        "activation_available": True,
        "acceptance_key": "emergency_profile_accepted",
    },
}


def feature_catalog():
    """Return the server-owned license and price catalog for member settings."""
    return {key: dict(value) for key, value in FEATURE_CATALOG.items()}


def feature_activation_errors(current_preferences, requested_preferences):
    """Require license acceptance and commercial readiness for new activations."""
    requested = validate_preferences(requested_preferences or {})
    if "features" not in requested:
        return []
    current = feature_settings(current_preferences or {})
    current_licenses = dict((current_preferences or {}).get("feature_licenses") or {})
    requested_licenses = requested.get("feature_licenses", {})
    licenses = dict(current_licenses)
    licenses.update(requested_licenses)
    errors = []
    for feature, enabled in requested["features"].items():
        catalog = FEATURE_CATALOG[feature]
        acceptance_key = catalog.get("acceptance_key")
        if enabled and current.get(feature) is True and acceptance_key:
            if current_licenses.get(acceptance_key) is True and requested_licenses.get(acceptance_key, True) is False:
                errors.append("Turn off " + catalog["name"] + " before withdrawing its accepted feature license.")
                continue
        if not enabled or current.get(feature) is True:
            continue
        if catalog["activation_available"] is not True:
            errors.append(catalog["name"] + " cannot be activated: " + catalog["blocked_reason"])
            continue
        if not acceptance_key or licenses.get(acceptance_key) is not True:
            errors.append("Accept the " + catalog["license"] + " before activating " + catalog["name"] + ".")
    return errors


def feature_settings(preferences):
    """Return validated, member-owned feature preferences with safe defaults."""
    clean = validate_preferences(preferences or {})
    settings = dict(FEATURE_DEFAULTS)
    settings.update(clean.get("features", {}))
    return settings


def feature_enabled(preferences, feature):
    if feature not in FEATURE_DEFAULTS:
        raise ValueError("Unsupported member feature setting.")
    if FEATURE_CATALOG[feature]["activation_available"] is not True:
        return False
    return feature_settings(preferences).get(feature) is True


def effective_preferences(preferences):
    """Return only member-enabled preferences for a future/live Concierge adapter."""
    clean = validate_preferences(preferences or {})
    settings = personalization_settings(clean)
    if not settings["enabled"]:
        return {}
    effective = {}
    category_switches = {
        "conversation": "conversation_enabled",
        "interests": "interests_enabled",
        "goals": "goals_enabled",
        "work_style": "work_style_enabled",
        "accessibility": "accessibility_enabled",
    }
    field_switches = {
        "conversation": {
            "tone": "tone_enabled", "detail_level": "detail_level_enabled",
            "humor": "humor_enabled", "format": "format_enabled",
        },
        "work_style": {
            "planning_style": "planning_style_enabled", "initiative": "initiative_enabled",
            "feedback_style": "feedback_style_enabled",
        },
        "accessibility": {
            "plain_language": "plain_language_enabled", "captions": "captions_enabled",
            "reduced_motion": "reduced_motion_enabled",
        },
    }
    for section, fields in clean.items():
        if section == "personalization" or not settings.get(category_switches.get(section, ""), False):
            continue
        allowed = {}
        for field, value in fields.items():
            switch = field_switches.get(section, {}).get(field)
            if switch is None or settings.get(switch, False):
                allowed[field] = value
        if allowed:
            effective[section] = allowed
    return effective


def create_evolution_proposal(current_preferences, observed_feedback, *, member_confirmed):
    """Turn explicit member feedback into a reviewable proposal, never auto-apply it."""
    if member_confirmed is not True:
        raise PermissionError("Member confirmation is required before using feedback.")
    current = validate_preferences(current_preferences or {})
    proposed = validate_preferences(observed_feedback)
    if "personalization" in proposed:
        raise ValueError("Personalization and consent switches must be changed directly in Settings.")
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
