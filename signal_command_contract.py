"""Structured, non-executing command contract for future device adapters.

The contract normalizes a user request into a typed proposal. It never sends
commands. A future adapter must independently authenticate, authorize, check
device capabilities/state, enforce policy, obtain confirmation, and return a
device-sourced receipt before the concierge may report success.
"""
from __future__ import annotations

import re

DEVICE_OPERATIONS = {
    "tv_media": {"play_media", "pause_media", "stop_media", "volume"},
    "alarm_clock": {"create_alarm_or_timer", "cancel_alarm", "list_alarms"},
    "stove": {"read_status", "request_off"},
    "home_sensor": {"read_sensor", "subscribe_alert"},
    "security": {"subscribe_event_alert"},
    "other_device": {"read_status", "approved_control"},
}

BLOCKED_OPERATIONS = {
    ("stove", "remote_ignition"),
    ("security", "disarm"),
    ("security", "bypass"),
    ("security", "disable"),
}

def build_command_proposal(message: str, interpreted: dict) -> dict:
    if not isinstance(message, str) or len(message) > 1200:
        raise ValueError("Invalid device request.")
    intent = str(interpreted.get("intent") or "unknown")
    device = {
        "tv_media_playback": "tv_media",
        "alarm_or_timer": "alarm_clock",
        "stove_on": "stove",
        "stove_status_or_off": "stove",
        "security_disable": "security",
        "security_event_alert": "security",
        "home_sensor_monitoring": "home_sensor",
        "other_device_control": "other_device",
    }.get(intent, "other_device")
    operation = {
        "tv_media_playback": "play_media",
        "alarm_or_timer": "create_alarm_or_timer",
        "stove_on": "remote_ignition",
        "stove_status_or_off": "read_status",
        "security_disable": "disable",
        "security_event_alert": "subscribe_event_alert",
        "home_sensor_monitoring": "subscribe_alert",
        "other_device_control": "approved_control",
    }.get(intent, "read_status")

    target = re.search(r"\b(?:in|on|for) the ([a-z0-9][a-z0-9 -]{0,35})", message, re.I)
    time_hint = re.search(r"\b(?:at|for) (\d{1,2}(?::\d{2})?\s?(?:am|pm)?)\b", message, re.I)
    target_hint = target.group(1).strip() if target else None
    if target_hint:
        lowered_target = target_hint.lower()
        for suffix in (" tv", " television", " screen"):
            if lowered_target.endswith(suffix):
                target_hint = target_hint[:-len(suffix)].strip()
                break

    allowed = operation in DEVICE_OPERATIONS.get(device, set())
    blocked = (device, operation) in BLOCKED_OPERATIONS or interpreted.get("status") == "blocked"

    return {
        "schema_version": "greenco.device-command.v1",
        "device_type": device,
        "operation": operation,
        "target_hint": target_hint,
        "schedule_hint": time_hint.group(1).strip() if time_hint else None,
        "user_request": message,
        "authorization": "not_checked",
        "device_identity": "not_verified",
        "capability_check": "not_performed",
        "confirmation": "required" if interpreted.get("requires_confirmation") else "not_applicable",
        "policy": "blocked" if blocked else ("proposal_only" if allowed else "unsupported"),
        "execution": "not_enabled",
        "permitted_by_schema": allowed and not blocked,
        "result_receipt": None,
    }
