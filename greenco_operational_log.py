"""Append-only, per-system GreenCo operating records.

Each system/agent gets an independent stream in PostgreSQL, while the central
index can enumerate streams. PostgreSQL is the durable source of truth; this
module never claims local-memory or ephemeral-disk records are durable.
Secrets are redacted before persistence. Records are hash-chained per system
and database triggers reject UPDATE/DELETE.
"""
from __future__ import annotations

import hashlib
import json
import re
import threading
import uuid
from datetime import datetime, timezone
from typing import Any

import database

VERSION = "greenco-operational-log/1.0.0"
_SYSTEM_ID = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._:-]{0,119}$")
_EVENT_TYPE = re.compile(r"^[a-z][a-z0-9_.:-]{0,79}$")
_SECRET_KEY_PARTS = (
    "password", "passwd", "secret", "token", "authorization", "cookie",
    "credential", "api_key", "apikey", "private_key", "database_url",
    "connection_string", "dsn", "access_key", "refresh_key",
)
_MAX_METADATA_BYTES = 16_384
_SCHEMA_READY = set()
_SCHEMA_LOCK = threading.Lock()


class OperationalLogError(ValueError):
    """Raised for invalid log identity or query arguments."""


def _safe_value(value: Any, depth: int = 0):
    if depth > 5:
        return "[depth-limited]"
    if value is None or isinstance(value, (bool, int, float)):
        return value
    if isinstance(value, str):
        return value[:1000]
    if isinstance(value, dict):
        out = {}
        for key, item in list(value.items())[:80]:
            name = str(key)[:100]
            lowered = name.lower()
            if any(part in lowered for part in _SECRET_KEY_PARTS):
                out[name] = "[REDACTED]"
            else:
                out[name] = _safe_value(item, depth + 1)
        return out
    if isinstance(value, (list, tuple, set)):
        return [_safe_value(item, depth + 1) for item in list(value)[:80]]
    return str(type(value).__name__)


def sanitize_metadata(metadata: dict | None) -> dict:
    if metadata is None:
        return {}
    if not isinstance(metadata, dict):
        raise OperationalLogError("metadata must be a mapping")
    safe = _safe_value(metadata)
    encoded = json.dumps(safe, sort_keys=True, separators=(",", ":"), ensure_ascii=True)
    if len(encoded.encode("utf-8")) > _MAX_METADATA_BYTES:
        raise OperationalLogError("metadata exceeds the operational log size limit")
    return safe


def _validate_system_id(system_id: str) -> str:
    if not isinstance(system_id, str) or not _SYSTEM_ID.fullmatch(system_id.strip()):
        raise OperationalLogError("a valid system_id is required")
    return system_id.strip()


def ensure_schema() -> None:
    """Create the shared append-only event store and central stream index."""
    database_url = database.database_url()
    if not database_url:
        raise RuntimeError("DATABASE_URL is not configured")
    if database_url in _SCHEMA_READY:
        return
    with _SCHEMA_LOCK:
        if database_url in _SCHEMA_READY:
            return
        with database.connection() as conn:
            conn.execute("""
                CREATE TABLE IF NOT EXISTS greenco_operational_events (
                    event_id UUID PRIMARY KEY,
                    system_id VARCHAR(120) NOT NULL,
                    occurred_at TIMESTAMPTZ NOT NULL,
                    event_type VARCHAR(80) NOT NULL,
                    severity VARCHAR(12) NOT NULL CHECK (severity IN ('info','warning','error','critical')),
                    actor_id VARCHAR(120),
                    correlation_id VARCHAR(120),
                    metadata JSONB NOT NULL DEFAULT '{}'::jsonb,
                    previous_hash CHAR(64),
                    event_hash CHAR(64) NOT NULL UNIQUE,
                    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
                )
            """)
            conn.execute("""
                CREATE INDEX IF NOT EXISTS greenco_operational_events_system_time_idx
                ON greenco_operational_events(system_id, occurred_at DESC, event_id)
            """)
            conn.execute("""
                CREATE INDEX IF NOT EXISTS greenco_operational_events_type_time_idx
                ON greenco_operational_events(event_type, occurred_at DESC)
            """)
            conn.execute("""
                CREATE OR REPLACE FUNCTION greenco_reject_operational_event_mutation()
                RETURNS trigger AS $$
                BEGIN
                    RAISE EXCEPTION 'GreenCo operational events are append-only';
                END;
                $$ LANGUAGE plpgsql
            """)
            conn.execute("""
                DROP TRIGGER IF EXISTS greenco_operational_events_immutable
                ON greenco_operational_events
            """)
            conn.execute("""
                CREATE TRIGGER greenco_operational_events_immutable
                BEFORE UPDATE OR DELETE ON greenco_operational_events
                FOR EACH ROW EXECUTE FUNCTION greenco_reject_operational_event_mutation()
            """)
        _SCHEMA_READY.add(database_url)

def _canonical_event(event_id, system_id, occurred_at, event_type, severity,
                     actor_id, correlation_id, metadata, previous_hash):
    return json.dumps({
        "event_id": event_id,
        "system_id": system_id,
        "occurred_at": occurred_at,
        "event_type": event_type,
        "severity": severity,
        "actor_id": actor_id,
        "correlation_id": correlation_id,
        "metadata": metadata,
        "previous_hash": previous_hash,
    }, sort_keys=True, separators=(",", ":"), ensure_ascii=True)


def record_event(system_id: str, event_type: str, *, severity: str = "info",
                 actor_id: str | None = None, correlation_id: str | None = None,
                 metadata: dict | None = None) -> dict:
    """Append one redacted, hash-chained event to this system's durable stream."""
    system_id = _validate_system_id(system_id)
    if not isinstance(event_type, str) or not _EVENT_TYPE.fullmatch(event_type):
        raise OperationalLogError("a valid event_type is required")
    if severity not in {"info", "warning", "error", "critical"}:
        raise OperationalLogError("unsupported severity")
    safe_metadata = sanitize_metadata(metadata)
    event_id = str(uuid.uuid4())
    occurred_at = datetime.now(timezone.utc).isoformat()
    actor_id = str(actor_id)[:120] if actor_id else None
    correlation_id = str(correlation_id)[:120] if correlation_id else None
    try:
        ensure_schema()
        with database.connection() as conn:
            # Serialize only writers for this system, preserving a verifiable hash chain.
            conn.execute("SELECT pg_advisory_xact_lock(hashtext(%s))", (system_id,))
            previous = conn.execute(
                "SELECT event_hash FROM greenco_operational_events "
                "WHERE system_id=%s ORDER BY occurred_at DESC, event_id DESC LIMIT 1",
                (system_id,),
            ).fetchone()
            previous_hash = previous["event_hash"].strip() if previous else None
            canonical = _canonical_event(
                event_id, system_id, occurred_at, event_type, severity,
                actor_id, correlation_id, safe_metadata, previous_hash,
            )
            event_hash = hashlib.sha256(canonical.encode("utf-8")).hexdigest()
            conn.execute("""
                INSERT INTO greenco_operational_events
                (event_id,system_id,occurred_at,event_type,severity,actor_id,
                 correlation_id,metadata,previous_hash,event_hash)
                VALUES (%s::uuid,%s,%s,%s,%s,%s,%s,%s::jsonb,%s,%s)
            """, (
                event_id, system_id, occurred_at, event_type, severity, actor_id,
                correlation_id, json.dumps(safe_metadata, sort_keys=True),
                previous_hash, event_hash,
            ))
        return {
            "recorded": True, "durable": True, "system_id": system_id,
            "event_id": event_id, "event_hash": event_hash,
        }
    except Exception as exc:
        # A failed write is reported explicitly; never imply that it was recorded.
        return {
            "recorded": False, "durable": False, "system_id": system_id,
            "error_code": type(exc).__name__,
        }


def record_startup(system_id: str, *, version: str | None = None,
                   instance_id: str | None = None) -> dict:
    return record_event(system_id, "system.started", metadata={
        "version": version, "instance_id": instance_id,
    })


def record_shutdown(system_id: str, *, reason: str = "process_exit") -> dict:
    return record_event(system_id, "system.stopped", metadata={"reason": reason[:160]})


def record_error(system_id: str, operation: str, exc: Exception, *,
                 severity: str = "error", metadata: dict | None = None) -> dict:
    safe = dict(metadata or {})
    safe.update({"operation": str(operation)[:120], "error_type": type(exc).__name__})
    return record_event(system_id, "system.error", severity=severity, metadata=safe)


def read_events(system_id: str, *, limit: int = 100, before_event_id: str | None = None) -> list[dict]:
    """Read one system's stream; access control belongs to the calling admin API."""
    system_id = _validate_system_id(system_id)
    if isinstance(limit, bool) or not isinstance(limit, int) or not 1 <= limit <= 500:
        raise OperationalLogError("limit must be between 1 and 500")
    ensure_schema()
    with database.connection() as conn:
        if before_event_id:
            rows = conn.execute("""
                SELECT event_id::text AS event_id,system_id,occurred_at,event_type,
                       severity,actor_id,correlation_id,metadata,previous_hash,event_hash
                FROM greenco_operational_events
                WHERE system_id=%s AND occurred_at < (
                    SELECT occurred_at FROM greenco_operational_events WHERE event_id=%s::uuid
                )
                ORDER BY occurred_at DESC,event_id DESC LIMIT %s
            """, (system_id, before_event_id, limit)).fetchall()
        else:
            rows = conn.execute("""
                SELECT event_id::text AS event_id,system_id,occurred_at,event_type,
                       severity,actor_id,correlation_id,metadata,previous_hash,event_hash
                FROM greenco_operational_events WHERE system_id=%s
                ORDER BY occurred_at DESC,event_id DESC LIMIT %s
            """, (system_id, limit)).fetchall()
    return [dict(row) for row in rows]


def list_systems(*, limit: int = 500) -> list[dict]:
    """Central index of each system's independent operating-log stream."""
    if isinstance(limit, bool) or not isinstance(limit, int) or not 1 <= limit <= 1000:
        raise OperationalLogError("limit must be between 1 and 1000")
    ensure_schema()
    with database.connection() as conn:
        rows = conn.execute("""
            SELECT system_id,COUNT(*)::bigint AS event_count,
                   MAX(occurred_at) AS last_event_at,
                   (ARRAY_AGG(event_type ORDER BY occurred_at DESC,event_id DESC))[1] AS last_event_type
            FROM greenco_operational_events
            GROUP BY system_id ORDER BY system_id LIMIT %s
        """, (limit,)).fetchall()
    return [dict(row) for row in rows]


def verify_chain(system_id: str, *, limit: int = 5000) -> dict:
    """Verify a bounded tail of one system's hash chain."""
    rows = read_events(system_id, limit=min(max(int(limit), 1), 500))
    rows.reverse()
    previous_hash = None
    checked = 0
    for row in rows:
        occurred_at = row["occurred_at"]
        if hasattr(occurred_at, "isoformat"):
            occurred_at = occurred_at.isoformat()
        canonical = _canonical_event(
            str(row["event_id"]), row["system_id"], occurred_at,
            row["event_type"], row["severity"], row["actor_id"],
            row["correlation_id"], row["metadata"], previous_hash,
        )
        expected = hashlib.sha256(canonical.encode("utf-8")).hexdigest()
        stored_previous = row["previous_hash"].strip() if row["previous_hash"] else None
        if checked and stored_previous != previous_hash:
            return {"verified": False, "checked": checked, "reason": "chain_link_mismatch"}
        if expected != row["event_hash"].strip():
            return {"verified": False, "checked": checked, "reason": "event_hash_mismatch"}
        previous_hash = row["event_hash"].strip()
        checked += 1
    return {"verified": True, "checked": checked, "system_id": system_id}

def _canonical_event(event_id, system_id, occurred_at, event_type, severity,
                     actor_id, correlation_id, metadata, previous_hash):
    return json.dumps({
        "event_id": event_id,
        "system_id": system_id,
        "occurred_at": occurred_at,
        "event_type": event_type,
        "severity": severity,
        "actor_id": actor_id,
        "correlation_id": correlation_id,
        "metadata": metadata,
        "previous_hash": previous_hash,
    }, sort_keys=True, separators=(",", ":"), ensure_ascii=True)


def record_event(system_id: str, event_type: str, *, severity: str = "info",
                 actor_id: str | None = None, correlation_id: str | None = None,
                 metadata: dict | None = None) -> dict:
    """Append one redacted, hash-chained event to this system's durable stream."""
    system_id = _validate_system_id(system_id)
    if not isinstance(event_type, str) or not _EVENT_TYPE.fullmatch(event_type):
        raise OperationalLogError("a valid event_type is required")
    if severity not in {"info", "warning", "error", "critical"}:
        raise OperationalLogError("unsupported severity")
    safe_metadata = sanitize_metadata(metadata)
    event_id = str(uuid.uuid4())
    occurred_at = datetime.now(timezone.utc).isoformat()
    actor_id = str(actor_id)[:120] if actor_id else None
    correlation_id = str(correlation_id)[:120] if correlation_id else None
    try:
        ensure_schema()
        with database.connection() as conn:
            # Serialize only writers for this system, preserving a verifiable hash chain.
            conn.execute("SELECT pg_advisory_xact_lock(hashtext(%s))", (system_id,))
            previous = conn.execute(
                "SELECT event_hash FROM greenco_operational_events "
                "WHERE system_id=%s ORDER BY occurred_at DESC, event_id DESC LIMIT 1",
                (system_id,),
            ).fetchone()
            previous_hash = previous["event_hash"].strip() if previous else None
            canonical = _canonical_event(
                event_id, system_id, occurred_at, event_type, severity,
                actor_id, correlation_id, safe_metadata, previous_hash,
            )
            event_hash = hashlib.sha256(canonical.encode("utf-8")).hexdigest()
            conn.execute("""
                INSERT INTO greenco_operational_events
                (event_id,system_id,occurred_at,event_type,severity,actor_id,
                 correlation_id,metadata,previous_hash,event_hash)
                VALUES (%s::uuid,%s,%s,%s,%s,%s,%s,%s::jsonb,%s,%s)
            """, (
                event_id, system_id, occurred_at, event_type, severity, actor_id,
                correlation_id, json.dumps(safe_metadata, sort_keys=True),
                previous_hash, event_hash,
            ))
        return {
            "recorded": True, "durable": True, "system_id": system_id,
            "event_id": event_id, "event_hash": event_hash,
        }
    except Exception as exc:
        # A failed write is reported explicitly; never imply that it was recorded.
        return {
            "recorded": False, "durable": False, "system_id": system_id,
            "error_code": type(exc).__name__,
        }


def record_startup(system_id: str, *, version: str | None = None,
                   instance_id: str | None = None) -> dict:
    return record_event(system_id, "system.started", metadata={
        "version": version, "instance_id": instance_id,
    })


def record_shutdown(system_id: str, *, reason: str = "process_exit") -> dict:
    return record_event(system_id, "system.stopped", metadata={"reason": reason[:160]})


def record_error(system_id: str, operation: str, exc: Exception, *,
                 severity: str = "error", metadata: dict | None = None) -> dict:
    safe = dict(metadata or {})
    safe.update({"operation": str(operation)[:120], "error_type": type(exc).__name__})
    return record_event(system_id, "system.error", severity=severity, metadata=safe)


def read_events(system_id: str, *, limit: int = 100, before_event_id: str | None = None) -> list[dict]:
    """Read one system's stream; access control belongs to the calling admin API."""
    system_id = _validate_system_id(system_id)
    if isinstance(limit, bool) or not isinstance(limit, int) or not 1 <= limit <= 500:
        raise OperationalLogError("limit must be between 1 and 500")
    ensure_schema()
    with database.connection() as conn:
        if before_event_id:
            rows = conn.execute("""
                SELECT event_id::text AS event_id,system_id,occurred_at,event_type,
                       severity,actor_id,correlation_id,metadata,previous_hash,event_hash
                FROM greenco_operational_events
                WHERE system_id=%s AND occurred_at < (
                    SELECT occurred_at FROM greenco_operational_events WHERE event_id=%s::uuid
                )
                ORDER BY occurred_at DESC,event_id DESC LIMIT %s
            """, (system_id, before_event_id, limit)).fetchall()
        else:
            rows = conn.execute("""
                SELECT event_id::text AS event_id,system_id,occurred_at,event_type,
                       severity,actor_id,correlation_id,metadata,previous_hash,event_hash
                FROM greenco_operational_events WHERE system_id=%s
                ORDER BY occurred_at DESC,event_id DESC LIMIT %s
            """, (system_id, limit)).fetchall()
    return [dict(row) for row in rows]


def list_systems(*, limit: int = 500) -> list[dict]:
    """Central index of each system's independent operating-log stream."""
    if isinstance(limit, bool) or not isinstance(limit, int) or not 1 <= limit <= 1000:
        raise OperationalLogError("limit must be between 1 and 1000")
    ensure_schema()
    with database.connection() as conn:
        rows = conn.execute("""
            SELECT system_id,COUNT(*)::bigint AS event_count,
                   MAX(occurred_at) AS last_event_at,
                   (ARRAY_AGG(event_type ORDER BY occurred_at DESC,event_id DESC))[1] AS last_event_type
            FROM greenco_operational_events
            GROUP BY system_id ORDER BY system_id LIMIT %s
        """, (limit,)).fetchall()
    return [dict(row) for row in rows]


def verify_chain(system_id: str, *, limit: int = 5000) -> dict:
    """Verify a bounded tail of one system's hash chain."""
    rows = read_events(system_id, limit=min(max(int(limit), 1), 500))
    rows.reverse()
    previous_hash = None
    checked = 0
    for row in rows:
        occurred_at = row["occurred_at"]
        if hasattr(occurred_at, "isoformat"):
            occurred_at = occurred_at.isoformat()
        canonical = _canonical_event(
            str(row["event_id"]), row["system_id"], occurred_at,
            row["event_type"], row["severity"], row["actor_id"],
            row["correlation_id"], row["metadata"], previous_hash,
        )
        expected = hashlib.sha256(canonical.encode("utf-8")).hexdigest()
        if row["previous_hash"].strip() if row["previous_hash"] else None != previous_hash:
            return {"verified": False, "checked": checked, "reason": "chain_link_mismatch"}
        if expected != row["event_hash"].strip():
            return {"verified": False, "checked": checked, "reason": "event_hash_mismatch"}
        previous_hash = row["event_hash"].strip()
        checked += 1
    return {"verified": True, "checked": checked, "system_id": system_id}
