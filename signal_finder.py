"""Natural-language signal finder and safe device-command interpreter.

This is an intent/conversion layer only. It does not discover devices, connect
to home networks, monitor sensors, send notifications, or actuate equipment.
All future adapters must enforce device ownership, capabilities, freshness,
authentication, user confirmation, and safety interlocks server-side.
"""
from __future__ import annotations

import re

MAX_COMMAND_CHARS = 1200

DEVICE_PATTERNS = [
    ("tv_media", re.compile(r"\b(tv|television|screen|video|movie|youtube|stream|play on)\b", re.I)),
    ("security", re.compile(r"\b(security system|security alarm|alarm system|motion sensor|door sensor|window sensor|intrusion|break.in|security alert)\b", re.I)),
    ("alarm_clock", re.compile(r"\b(alarm|wake me|wake-up|remind me|timer)\b", re.I)),
    ("stove", re.compile(r"\b(stove|oven|cooktop|burner|hob)\b", re.I)),
    ("home_health", re.compile(r"\b(home health|house health|air quality|temperature|humidity|leak|water leak|smoke|co2|carbon monoxide|sensor status)\b", re.I)),
    ("other_device", re.compile(r"\b(lights?|thermostat|garage door|door lock|sprinkler|vacuum|robot)\b", re.I)),
]
def _clean(text: str) -> str:
    if not isinstance(text, str) or not text.strip() or len(text) > MAX_COMMAND_CHARS:
        raise ValueError("Please describe the device request in 1,200 characters or fewer.")
    return text.strip()

def is_signal_request(message: str) -> bool:
    return isinstance(message, str) and any(pattern.search(message[:MAX_COMMAND_CHARS]) for _, pattern in DEVICE_PATTERNS)


def interpret_signal_request(message: str) -> dict:
    """Convert plain language into a bounded intent proposal, never an action."""
    text = _clean(message)
    lower = text.casefold()
    matched = [name for name, pattern in DEVICE_PATTERNS if pattern.search(text)]
    if not matched:
        return {
            "status": "clarification",
            "message": "What device or home system should I help with, and what would you like it to do?",
            "intent": None,
            "requires_confirmation": False,
            "actions": [],
        }

    device = matched[0]
    if device == "stove":
        if re.search(r"\b(turn on|switch on|start|ignite|preheat|heat up)\b", lower):
            return {
                "status": "blocked",
                "intent": "stove_on",
                "message": "For safety, GreenCo will not remotely turn on or ignite a stove or oven. I can help check its status or guide you to operate it in person.",
                "requires_confirmation": False,
                "actions": [],
            }
        return {
            "status": "manual_safety_check",
            "intent": "stove_status_or_off",
            "message": "I can prepare a status check or an off request for a supported, verified appliance integration. No stove control is connected yet; if you suspect a burner is on unsafely, check it directly and follow the appliance's emergency guidance.",
            "requires_confirmation": True,
            "actions": [],
        }

    if device == "security":
        if re.search(r"\b(disable|turn off|disarm|bypass|silence)\b", lower):
            return {
                "status": "blocked",
                "intent": "security_disable",
                "message": "I can't prepare an automatic security-disarm or bypass action through this signal finder. Use the security provider's authenticated control directly.",
                "requires_confirmation": False,
                "actions": [],
            }
        return {
            "status": "alert_monitoring_request",
            "intent": "security_event_alert",
            "message": "You want alerts if a security event activates. A verified security-provider connection and notification destination are required; this integration is not connected yet. This request will not change or disarm your system.",
            "requires_confirmation": True,
            "actions": [],
        }

    if device == "home_health":
        return {
            "status": "monitoring_request",
            "intent": "home_sensor_monitoring",
            "message": "I can help define home-condition monitoring such as air quality, temperature, humidity, leaks, smoke, and carbon-monoxide alerts. No sensors are connected, so this is not active monitoring and must not replace certified alarms or emergency services.",
            "requires_confirmation": True,
            "actions": [],
        }

    if device == "alarm_clock":
        return {
            "status": "alarm_request",
            "intent": "alarm_or_timer",
            "message": "I understand this as an alarm or timer request. A device-specific alarm integration is not connected yet. Tell me the time and recurrence you want, and I can prepare the schedule for a supported integration.",
            "requires_confirmation": True,
            "actions": [],
        }

    if device == "tv_media":
        return {
            "status": "media_request",
            "intent": "tv_media_playback",
            "message": "I understand you want media played on a TV. A supported TV or streaming-service connection is required; none is connected yet. You can specify the TV and content/service you mean.",
            "requires_confirmation": True,
            "actions": [],
        }

    return {
        "status": "device_request",
        "intent": "other_device_control",
        "message": "I can translate that request into a device-specific proposal once a supported integration and its safety rules are defined. No device command has been sent.",
        "requires_confirmation": True,
        "actions": [],
    }
