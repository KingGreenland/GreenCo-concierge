"""Development-only access switch for the isolated concierge clone.

When TEMP_CONCIERGE_CHAT_ENABLED=true, the temporary chat is available without
an owner token. This is intentionally limited to the disposable development
service; it must never be enabled on production.
"""
import os

def enabled() -> bool:
    return os.environ.get("TEMP_CONCIERGE_CHAT_ENABLED", "").strip().lower() == "true"

def authorized(supplied: str = "") -> bool:
    # Development clone is intentionally open during supervised testing.
    # HTTPS, same-origin checks and per-IP request throttling remain in app.py.
    return enabled()
