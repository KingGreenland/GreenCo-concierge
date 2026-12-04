"""Member-scoped emergency profile validation and dispatcher detail assembly.

The authenticated member subject must come from trusted server-side authentication,
never from a client-supplied member_id. This module does not call emergency services.
"""
from __future__ import annotations

import re
from datetime import datetime, timezone

VERSION = "greenco.member-emergency-profile.v1"
FIELDS = {
    "full_name": 120, "street_address": 240, "unit": 80, "building": 120,
    "floor": 40, "entrance": 120, "access_instructions": 500,
    "callback_number": 40, "emergency_contact_name": 120,
    "emergency_contact_number": 40,
}


def validate_member_subject(subject):
    if not isinstance(subject, str) or not subject.strip() or len(subject) > 240:
        raise ValueError("A verified member identity is required.")
    subject = subject.strip()
    if any(ord(ch) < 32 or ord(ch) == 127 for ch in subject):
        raise ValueError("Member identity contains unsupported control characters.")
    return subject


def validate_emergency_profile(profile, *, member_subject, consented):
    validate_member_subject(member_subject)
    if consented is not True:
        raise PermissionError("The member must explicitly authorize emergency profile use.")
    if not isinstance(profile, dict) or set(profile) - set(FIELDS):
        raise ValueError("Unsupported emergency profile fields.")
    clean = {}
    for key, limit in FIELDS.items():
        value = profile.get(key, "")
        if value is None:
            value = ""
        if not isinstance(value, str) or len(value.strip()) > limit:
            raise ValueError("Invalid " + key + ".")
        if any(ord(ch) < 32 or ord(ch) == 127 for ch in value):
            raise ValueError("Invalid " + key + ": control characters are not allowed.")
        clean[key] = re.sub(r"\s+", " ", value).strip()
    for key in ("callback_number", "emergency_contact_number"):
        if clean[key] and not re.fullmatch(r"[+0-9() .-]{7,40}", clean[key]):
            raise ValueError("Invalid " + key + ".")
    return clean


def build_dispatcher_details(profile, *, member_subject, consented, device_location=None):
    """Compose details without confusing saved address with fresh device coordinates."""
    clean = validate_emergency_profile(profile, member_subject=member_subject, consented=consented)
    location = None
    if device_location is not None:
        if not isinstance(device_location, dict):
            raise ValueError("Device location must be an object.")
        lat, lon = device_location.get("latitude"), device_location.get("longitude")
        accuracy, captured = device_location.get("accuracy_m"), device_location.get("captured_at")
        if (isinstance(lat, bool) or not isinstance(lat, (int, float)) or not -90 <= lat <= 90
            or isinstance(lon, bool) or not isinstance(lon, (int, float)) or not -180 <= lon <= 180
            or isinstance(accuracy, bool) or not isinstance(accuracy, (int, float)) or not 0 <= accuracy <= 10000
            or not isinstance(captured, str) or not captured.strip() or len(captured) > 64):
            raise ValueError("Device location is invalid.")
        try:
            captured_time = datetime.fromisoformat(captured.replace("Z", "+00:00"))
        except ValueError:
            raise ValueError("Device location timestamp must be ISO 8601.") from None
        if captured_time.tzinfo is None:
            raise ValueError("Device location timestamp must include a timezone.")
        location = {
            "latitude": lat, "longitude": lon, "accuracy_m": accuracy,
            "captured_at": captured_time.isoformat(), "timestamp_source": "client_device",
            "timestamp_verified": False, "verified_street_address": False,
        }
    address_parts = [clean[k] for k in ("street_address", "unit", "building", "floor", "entrance", "access_instructions") if clean[k]]
    return {
        "version": VERSION,
        "member_subject": validate_member_subject(member_subject),
        "person_name": clean["full_name"] or "name not provided",
        "saved_profile_address": ", ".join(address_parts) or "saved address not provided",
        "saved_address_is_device_location": False,
        "callback_number": clean["callback_number"] or "caller callback number not provided",
        "emergency_contact": {
            "name": clean["emergency_contact_name"],
            "number": clean["emergency_contact_number"],
        },
        "fresh_device_location": location,
        "location_warning": "Saved profile address and fresh device coordinates are separate. Confirm the exact current address with the dispatcher.",
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "call_placed": False,
        "dispatch_confirmed": False,
    }
