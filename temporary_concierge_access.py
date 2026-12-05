"""Temporary, owner-token access gate for the development concierge."""
import hmac
import os

def enabled() -> bool:
    token = os.environ.get("TEMP_CONCIERGE_CHAT_TOKEN", "").strip()
    return os.environ.get("TEMP_CONCIERGE_CHAT_ENABLED", "").strip().lower() == "true" and len(token) >= 32

def authorized(supplied: str) -> bool:
    configured = os.environ.get("TEMP_CONCIERGE_CHAT_TOKEN", "").strip()
    if not enabled() or not isinstance(supplied, str) or not supplied:
        return False
    return hmac.compare_digest(supplied.encode('utf-8'), configured.encode('utf-8'))
