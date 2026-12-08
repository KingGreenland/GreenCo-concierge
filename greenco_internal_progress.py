"""Clone-local, provider-independent progress ledger.

The ledger is an append-only JSONL file owned by the running program. It is
intended as a migration bridge when hosted provider dashboards are unavailable.
For persistence across host replacement/redeploy, set
GREENCO_INTERNAL_PROGRESS_LOG_PATH to a mounted data directory. The default
project-local path is useful for local runs but may be ephemeral on cloud hosts.
"""
from __future__ import annotations

import hashlib
import json
import os
import re
import threading
import uuid
from datetime import datetime, timezone
from pathlib import Path

VERSION = "greenco-internal-progress/1.0.0"
_LOCK = threading.RLock()
_SECRET_KEYS = (
    "password", "passwd", "secret", "token", "authorization", "cookie",
    "credential", "api_key", "apikey", "private_key", "database_url",
    "connection_string", "dsn", "access_key", "refresh_key",
)
_SECRET_PATTERNS = (
    re.compile(r"(?i)\bBearer\s+[^\s,;]+"),
    re.compile(r"(?i)(://)[^/@\s:]+:[^/@\s]+@"),
    re.compile(r"(?i)\b(sk-[A-Za-z0-9_-]{12,})\b"),
)
_MAX_EVENT_BYTES = 24_000
_MAX_FIELD_TEXT = 1200
_MAX_READ = 1000


class InternalProgressError(ValueError):
    """Invalid internal progress event or query."""


def ledger_path() -> Path:
    configured = os.environ.get("GREENCO_INTERNAL_PROGRESS_LOG_PATH", "").strip()
    if configured:
        return Path(configured).expanduser()
    return Path(__file__).resolve().parent / "data" / "operations" / "internal_progress.jsonl"


def _safe(value, depth=0):
    if depth > 5:
        return "[depth-limited]"
    if value is None or isinstance(value, (bool, int, float)):
        return value
    if isinstance(value, str):
        value = value[:_MAX_FIELD_TEXT]
        for pattern, replacement in zip(
            _SECRET_PATTERNS,
            ("Bearer [REDACTED]", r"\1[REDACTED]@", "[REDACTED]"),
        ):
            value = pattern.sub(replacement, value)
        return value
    if isinstance(value, dict):
        result = {}
        for key, item in list(value.items())[:100]:
            name = str(key)[:100]
            result[name] = "[REDACTED]" if any(part in name.lower() for part in _SECRET_KEYS) else _safe(item, depth + 1)
        return result
    if isinstance(value, (list, tuple, set)):
        return [_safe(item, depth + 1) for item in list(value)[:100]]
    return type(value).__name__


def _event_hash(event):
    body = {key: value for key, value in event.items() if key != "event_hash"}
    canonical = json.dumps(body, sort_keys=True, separators=(",", ":"), ensure_ascii=True)
    return hashlib.sha256(canonical.encode("utf-8")).hexdigest()


def record_event(component_id: str, event_type: str, *, severity="info",
                 actor_id=None, correlation_id=None, metadata=None) -> dict:
    """Append and fsync one redacted, hash-linked event to the local ledger."""
    if not isinstance(component_id, str) or not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._:-]{0,119}", component_id.strip()):
        raise InternalProgressError("valid component_id required")
    if not isinstance(event_type, str) or not re.fullmatch(r"[a-z][a-z0-9_.:-]{0,79}", event_type):
        raise InternalProgressError("valid event_type required")
    if severity not in {"info", "warning", "error", "critical"}:
        raise InternalProgressError("unsupported severity")
    if metadata is not None and not isinstance(metadata, dict):
        raise InternalProgressError("metadata must be a mapping")
    event = {
        "event_id": str(uuid.uuid4()),
        "occurred_at": datetime.now(timezone.utc).isoformat(),
        "component_id": component_id.strip(),
        "event_type": event_type,
        "severity": severity,
        "actor_id": str(actor_id)[:120] if actor_id else None,
        "correlation_id": str(correlation_id)[:120] if correlation_id else None,
        "service_id": os.environ.get("RENDER_SERVICE_ID") or "local",
        "metadata": _safe(metadata or {}),
    }
    event["event_hash"] = _event_hash(event)
    line = json.dumps(event, sort_keys=True, separators=(",", ":"), ensure_ascii=True) + "\n"
    if len(line.encode("utf-8")) > _MAX_EVENT_BYTES:
        raise InternalProgressError("event exceeds the local ledger size limit")
    path = ledger_path()
    try:
        with _LOCK:
            path.parent.mkdir(parents=True, exist_ok=True)
            with path.open("a", encoding="utf-8") as handle:
                handle.write(line)
                handle.flush()
                os.fsync(handle.fileno())
        return {"recorded": True, "durable": True, "path": str(path), "event_id": event["event_id"], "event_hash": event["event_hash"]}
    except OSError as exc:
        return {"recorded": False, "durable": False, "error_code": type(exc).__name__}


def read_events(*, component_id=None, limit=100) -> list[dict]:
    """Read recent events in reverse chronological append order."""
    if isinstance(limit, bool) or not isinstance(limit, int) or not 1 <= limit <= _MAX_READ:
        raise InternalProgressError("limit must be between 1 and 1000")
    if component_id is not None and not isinstance(component_id, str):
        raise InternalProgressError("component_id must be text")
    path = ledger_path()
    if not path.exists():
        return []
    with _LOCK:
        lines = path.read_text(encoding="utf-8").splitlines()
    events = []
    for line in reversed(lines):
        try:
            event = json.loads(line)
        except (ValueError, TypeError):
            continue
        if component_id is None or event.get("component_id") == component_id:
            events.append(event)
            if len(events) >= limit:
                break
    return events


def verify_ledger(*, limit=1000) -> dict:
    """Verify event hashes and previous-hash links for the retained file."""
    if isinstance(limit, bool) or not isinstance(limit, int) or not 1 <= limit <= _MAX_READ:
        raise InternalProgressError("limit must be between 1 and 1000")
    path = ledger_path()
    if not path.exists():
        return {"verified": True, "checked": 0, "reason": "ledger_not_created"}
    with _LOCK:
        lines = path.read_text(encoding="utf-8").splitlines()[-limit:]
    previous = None
    checked = 0
    for line in lines:
        try:
            event = json.loads(line)
        except (ValueError, TypeError):
            return {"verified": False, "checked": checked, "reason": "invalid_json"}
        expected = _event_hash(event)
        if event.get("event_hash") != expected:
            return {"verified": False, "checked": checked, "reason": "event_hash_mismatch"}
        if event.get("previous_hash") != previous:
            return {"verified": False, "checked": checked, "reason": "chain_link_mismatch"}
        previous = event["event_hash"]
        checked += 1
    return {"verified": True, "checked": checked}


def export_jsonl(*, limit=1000) -> str:
    """Return a portable JSONL snapshot for owner-controlled migration."""
    if isinstance(limit, bool) or not isinstance(limit, int) or not 1 <= limit <= _MAX_READ:
        raise InternalProgressError("limit must be between 1 and 1000")
    path = ledger_path()
    if not path.exists():
        return ""
    with _LOCK:
        lines = path.read_text(encoding="utf-8").splitlines()[-limit:]
    return "\n".join(lines) + ("\n" if lines else "")
