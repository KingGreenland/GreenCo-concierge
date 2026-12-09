"""Natural-language activation commands for GreenCo Piggyback connectivity.

The concierge command endpoint receives either typed text or speech-to-text
transcripts. This parser only creates a client action request; it never claims
to control a radio or start a live transport without a native adapter.
"""
from __future__ import annotations

import re

MAX_COMMAND_CHARS = 1200
DEFAULT_DURATION_SECONDS = 300
MIN_DURATION_SECONDS = 15
MAX_DURATION_SECONDS = 1800


def interpret_piggyback_command(message: str) -> dict | None:
    if not isinstance(message, str) or not message.strip() or len(message) > MAX_COMMAND_CHARS:
        return None
    text = message.casefold().strip()
    if not re.search(r"\bpiggy\s*back\b", text):
        return None

    stop = bool(re.search(r"\b(stop|deactivate|turn off|cancel|disable)\b", text))
    activate = bool(re.search(r"\b(activate|start|enable|turn on|use|begin)\b", text))
    if stop:
        return {
            "status": "command_received",
            "mode": "piggyback",
            "operation": "stop",
            "message": "Piggyback stop request prepared. This server cannot end a device session; an authorized native client must confirm and perform the stop.",
            "actions": [{"type": "stop_piggyback"}],
            "requires_native_client": True,
        }
    if not activate:
        return {
            "status": "clarification",
            "mode": "piggyback",
            "message": "Say or type “Activate Piggyback” to start, or “Stop Piggyback” to end it.",
            "actions": [],
            "requires_native_client": True,
        }

    duration = DEFAULT_DURATION_SECONDS
    match = re.search(r"\bfor\s+(\d{1,4})\s*(seconds?|secs?|minutes?|mins?)\b", text)
    if match:
        amount = int(match.group(1))
        unit = match.group(2)
        duration = amount * (60 if unit.startswith(("minute", "min")) else 1)
    duration = max(MIN_DURATION_SECONDS, min(MAX_DURATION_SECONDS, duration))
    return {
        "status": "command_received",
        "mode": "piggyback",
        "operation": "start",
        "duration_seconds": duration,
        "message": "Piggyback activation requested for " + str(duration // 60 if duration >= 60 else duration)
            + (" minutes." if duration >= 60 else " seconds.")
            + " The device client must confirm available authorized links before the session becomes active.",
        "actions": [{"type": "start_piggyback", "duration_seconds": duration}],
        "requires_native_client": True,
        "radio_power_increase": False,
    }
