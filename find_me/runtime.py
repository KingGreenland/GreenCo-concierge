"""Opt-in runtime registration for the in-process GreenCo AI identities.

Registration is disabled unless an owner explicitly configures the dedicated
Find Me directory and approved runtime metadata. This module never sends
worker-to-worker messages or treats registration as a heartbeat.
"""
from __future__ import annotations

import os

from find_me import directory
from find_me.profiles import PROFILES, register_known_agent


def register_runtime_agents(environ=None) -> dict:
    env = os.environ if environ is None else environ
    if str(env.get("GREENCO_FIND_ME_REGISTRATION_ENABLED", "")).strip().lower() != "true":
        return {"status": "disabled", "registered": 0, "reason": "Owner opt-in is disabled."}
    config = directory.configuration_status()
    if not config.get("configured"):
        return {"status": "not_configured", "registered": 0,
                "reason": config.get("reason", "Dedicated Find Me database is not configured.")}
    service_id = str(env.get("RENDER_SERVICE_ID", "")).strip()
    tenant_scope = str(env.get("GREENCO_FIND_ME_TENANT_SCOPE", "")).strip()
    channel_id = str(env.get("GREENCO_FIND_ME_APPROVED_CHANNEL_ID", "")).strip()
    if not service_id or not tenant_scope or not channel_id:
        return {"status": "not_configured", "registered": 0,
                "reason": "Runtime service identity, tenant scope, or approved channel ID is missing."}
    registered = []
    for ai_id in PROFILES:
        register_known_agent(
            ai_id=ai_id,
            service_id=service_id,
            tenant_scope=tenant_scope,
            approved_channel_id=channel_id,
        )
        registered.append(ai_id)
    return {
        "status": "registered",
        "registered": len(registered),
        "ai_ids": registered,
        "presence": "registration_only_no_heartbeat_or_contact_proven",
    }
