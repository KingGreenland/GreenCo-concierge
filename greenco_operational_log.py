"""Append-only, per-system GreenCo operating records.

Before Clone database isolation is verified, records use the Clone-local JSONL
progress ledger and never contact PostgreSQL. After explicit isolation, PostgreSQL
becomes the shared durable store. Secrets are redacted in both paths.
"""
from __future__ import annotations

import hashlib
import json
import os
import re
import threading
import uuid
from datetime import datetime, timezone
from typing import Any

import database
import greenco_runtime_identity

VERSION = "greenco-operational-log/1.0.0"
_SYSTEM_ID = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._:-]{0,119}$")
_EVENT_TYPE = re.compile(r"^[a-z][a-z0-9_.:-]{0,79}$")
_SECRET_KEY_PARTS = (
    "password", "passwd", "secret", "token", "authorization", "cookie",
    "credential", "api_key", "apikey", "private_key", "database_url",
    "connection_string", "dsn", "access_key", "refresh_key",
)
_MAX_METADATA_BYTES = 16384
_SECRET_PATTERNS = (
    re.compile(r"(?i)\bBearer\s+[^\s,;]+"),
    re.compile(r"(?i)(://)[^/@\s:]+:[^/@\s]+@"),
    re.compile(r"(?i)\b(sk-[A-Za-z0-9_-]{12,})\b"),
)
_SCHEMA_READY = set()
_SCHEMA_LOCK = threading.Lock()



def _use_local_clone_ledger() -> bool:
    return (
        greenco_runtime_identity.is_clone_runtime()
        and os.environ.get("GREENCO_CLONE_MATRIX_ISOLATED", "").strip().lower() != "true"
    )


def _local_event_row(event: dict, system_id: str) -> dict:
    return {
        "event_seq": None,
        "event_id": event.get("event_id"),
        "system_id": system_id,
        "occurred_at": event.get("occurred_at"),
        "event_type": event.get("event_type"),
        "severity": event.get("severity"),
        "actor_id": event.get("actor_id"),
        "correlation_id": event.get("correlation_id"),
        "metadata": event.get("metadata") or {},
        "previous_hash": event.get("previous_hash"),
        "event_hash": event.get("event_hash"),
        "storage_scope": event.get("storage_scope", "container_local"),
    }


class OperationalLogError(ValueError):
    """Raised for invalid log identity or query arguments."""


def _safe_value(value: Any, depth: int = 0):
    if depth > 5:
        return "[depth-limited]"
    if value is None or isinstance(value, (bool, int, float)):
        return value
    if isinstance(value, str):
        safe_text = value[:1000]
        safe_text = _SECRET_PATTERNS[0].sub("Bearer [REDACTED]", safe_text)
        safe_text = _SECRET_PATTERNS[1].sub(r"\1[REDACTED]@", safe_text)
        safe_text = _SECRET_PATTERNS[2].sub("[REDACTED]", safe_text)
        return safe_text
    if isinstance(value, dict):
        result = {}
        for key, item in list(value.items())[:80]:
            name = str(key)[:100]
            if any(part in name.lower() for part in _SECRET_KEY_PARTS):
                result[name] = "[REDACTED]"
            else:
                result[name] = _safe_value(item, depth + 1)
        return result
    if isinstance(value, set):
        value = sorted(value, key=lambda item: str(item))
    if isinstance(value, (list, tuple)):
        return [_safe_value(item, depth + 1) for item in list(value)[:80]]
    return type(value).__name__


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
    system_id = system_id.strip()
    if greenco_runtime_identity.is_clone_runtime():
        if system_id in {"greenco-master-control", "greenco-coordination-ai", "greenco-master-concierge"}:
            raise OperationalLogError("Master-bound identities are not part of the Clone operating-log roster")
        import greenco_agent_communication
        clone_log_ids = set(greenco_agent_communication.CLONE_AGENT_IDS) | {
            "greenco-program-evolution-ai",
            "greenco-clone-control",
            "greenco-system-maintenance",
            "greenco-knowledge-research-worker",
            "greenco-coordinator-worker",
        }
        base_id = system_id[:-6] if system_id.endswith("-clone") else system_id
        if base_id not in clone_log_ids:
            raise OperationalLogError("System identity is outside the Clone operating-log roster")
        if base_id != "greenco-concierge-evolution-test":
            system_id = base_id + "-clone"
        else:
            system_id = base_id
    return system_id


def ensure_schema() -> None:
    """Create the durable event store only after Clone database isolation is explicit."""
    if _use_local_clone_ledger():
        raise RuntimeError("Clone database isolation is not verified; local progress ledger is active.")
    url = database.database_url()
    if not url:
        raise RuntimeError("DATABASE_URL is not configured")
    if url in _SCHEMA_READY:
        return
    with _SCHEMA_LOCK:
        if url in _SCHEMA_READY:
            return
        with database.connection() as conn:
            conn.execute("SELECT pg_advisory_xact_lock(%s)", (741092816,))
            conn.execute("""
                CREATE TABLE IF NOT EXISTS greenco_operational_events (
                    event_seq BIGSERIAL UNIQUE,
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
            conn.execute("ALTER TABLE greenco_operational_events ADD COLUMN IF NOT EXISTS event_seq BIGSERIAL")
            conn.execute("""
                CREATE UNIQUE INDEX IF NOT EXISTS greenco_operational_events_seq_unique
                ON greenco_operational_events(event_seq)
            """)
            conn.execute("""
                CREATE INDEX IF NOT EXISTS greenco_operational_events_system_time_idx
                ON greenco_operational_events(system_id, occurred_at DESC, event_id)
            """)
            conn.execute("""
                CREATE INDEX IF NOT EXISTS greenco_operational_events_system_seq_idx
                ON greenco_operational_events(system_id, event_seq DESC)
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
            conn.execute("""
                DROP TRIGGER IF EXISTS greenco_operational_events_no_truncate
                ON greenco_operational_events
            """)
            conn.execute("""
                CREATE TRIGGER greenco_operational_events_no_truncate
                BEFORE TRUNCATE ON greenco_operational_events
                FOR EACH STATEMENT EXECUTE FUNCTION greenco_reject_operational_event_mutation()
            """)
        _SCHEMA_READY.add(url)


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
    if _use_local_clone_ledger():
        import greenco_internal_progress
        result = greenco_internal_progress.record_event(
            system_id, event_type, severity=severity, actor_id=actor_id,
            correlation_id=correlation_id, metadata=safe_metadata,
        )
        return {
            **result,
            "system_id": system_id,
            "storage": "clone_internal_progress_ledger",
        }
    event_id = str(uuid.uuid4())
    occurred_at = datetime.now(timezone.utc).isoformat()
    actor_id = str(actor_id)[:120] if actor_id else None
    correlation_id = str(correlation_id)[:120] if correlation_id else None
    try:
        ensure_schema()
        with database.connection() as conn:
            conn.execute("SELECT pg_advisory_xact_lock(hashtext(%s))", (system_id,))
            previous = conn.execute(
                "SELECT event_hash FROM greenco_operational_events "
                "WHERE system_id=%s ORDER BY event_seq DESC LIMIT 1",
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
    return record_event(system_id, "system.stopped", metadata={"reason": str(reason)[:160]})


def record_error(system_id: str, operation: str, exc: Exception, *,
                 severity: str = "error", metadata: dict | None = None) -> dict:
    safe = dict(metadata or {})
    safe.update({"operation": str(operation)[:120], "error_type": type(exc).__name__})
    return record_event(system_id, "system.error", severity=severity, metadata=safe)


def read_events(system_id: str, *, limit: int = 100,
                before_event_id: str | None = None) -> list[dict]:
    """Read one system's stream; access control belongs to the calling admin API."""
    system_id = _validate_system_id(system_id)
    if isinstance(limit, bool) or not isinstance(limit, int) or not 1 <= limit <= 500:
        raise OperationalLogError("limit must be between 1 and 500")
    if _use_local_clone_ledger():
        import greenco_internal_progress
        events = greenco_internal_progress.read_events(component_id=system_id, limit=1000)
        if before_event_id:
            positions = [i for i, event in enumerate(events) if event.get("event_id") == before_event_id]
            if positions:
                events = events[positions[0] + 1:]
        return [_local_event_row(event, system_id) for event in events[:limit]]
    ensure_schema()
    with database.connection() as conn:
        if before_event_id:
            rows = conn.execute("""
                SELECT event_seq,event_id::text AS event_id,system_id,occurred_at,event_type,
                       severity,actor_id,correlation_id,metadata,previous_hash,event_hash
                FROM greenco_operational_events
                WHERE system_id=%s AND event_seq < (
                    SELECT event_seq FROM greenco_operational_events
                    WHERE event_id=%s::uuid AND system_id=%s
                )
                ORDER BY event_seq DESC LIMIT %s
            """, (system_id, before_event_id, system_id, limit)).fetchall()
        else:
            rows = conn.execute("""
                SELECT event_seq,event_id::text AS event_id,system_id,occurred_at,event_type,
                       severity,actor_id,correlation_id,metadata,previous_hash,event_hash
                FROM greenco_operational_events WHERE system_id=%s
                ORDER BY event_seq DESC LIMIT %s
            """, (system_id, limit)).fetchall()
    return [dict(row) for row in rows]


def list_systems(*, limit: int = 500) -> list[dict]:
    """Central index of every system with an operating-log stream."""
    if isinstance(limit, bool) or not isinstance(limit, int) or not 1 <= limit <= 1000:
        raise OperationalLogError("limit must be between 1 and 1000")
    if _use_local_clone_ledger():
        import greenco_internal_progress
        events = greenco_internal_progress.read_events(limit=1000)
        grouped = {}
        for event in events:
            system_id = event.get("component_id")
            if not isinstance(system_id, str):
                continue
            if system_id != "greenco-concierge-evolution-test" and not system_id.endswith("-clone"):
                continue
            row = grouped.setdefault(system_id, {
                "system_id": system_id, "event_count": 0,
                "last_event_at": event.get("occurred_at"),
                "last_event_type": event.get("event_type"),
            })
            row["event_count"] += 1
        return sorted(grouped.values(), key=lambda row: row["system_id"])[:limit]
    ensure_schema()
    with database.connection() as conn:
        rows = conn.execute("""
            SELECT system_id,COUNT(*)::bigint AS event_count,
                   MAX(occurred_at) AS last_event_at,
                   (ARRAY_AGG(event_type ORDER BY event_seq DESC))[1] AS last_event_type
            FROM greenco_operational_events
            WHERE system_id LIKE '%-clone' OR system_id='greenco-concierge-evolution-test'
            GROUP BY system_id ORDER BY system_id LIMIT %s
        """, (limit,)).fetchall()
    return [dict(row) for row in rows]


def verify_chain(system_id: str, *, limit: int = 500) -> dict:
    """Verify the latest bounded section of one stream, including its internal links."""
    if isinstance(limit, bool) or not isinstance(limit, int) or not 1 <= limit <= 500:
        raise OperationalLogError("limit must be between 1 and 500")
    if _use_local_clone_ledger():
        import greenco_internal_progress
        result = greenco_internal_progress.verify_ledger(limit=1000)
        return {
            "verified": result.get("verified") is True,
            "checked": result.get("checked", 0),
            "reason": result.get("reason", "shared_clone_ledger_verified"),
            "system_id": _validate_system_id(system_id),
            "chain_scope": "shared_clone_progress_ledger",
        }
    rows = read_events(system_id, limit=limit)
    rows.reverse()
    previous_hash = None
    checked = 0
    for row in rows:
        occurred_at = row["occurred_at"]
        if hasattr(occurred_at, "isoformat"):
            occurred_at = occurred_at.isoformat()
        stored_previous = row["previous_hash"].strip() if row["previous_hash"] else None
        canonical = _canonical_event(
            str(row["event_id"]), row["system_id"], occurred_at,
            row["event_type"], row["severity"], row["actor_id"],
            row["correlation_id"], row["metadata"], stored_previous,
        )
        expected = hashlib.sha256(canonical.encode("utf-8")).hexdigest()
        if checked and stored_previous != previous_hash:
            return {"verified": False, "checked": checked, "reason": "chain_link_mismatch"}
        if expected != row["event_hash"].strip():
            return {"verified": False, "checked": checked, "reason": "event_hash_mismatch"}
        previous_hash = row["event_hash"].strip()
        checked += 1
    return {"verified": True, "checked": checked, "system_id": system_id}


class SystemOperationalLog:
    """Identity-scoped writer and reader for one component's independent stream."""

    def __init__(self, system_id: str):
        self.system_id = _validate_system_id(system_id)

    def record(self, event_type: str, *, severity: str = "info",
               actor_id: str | None = None, correlation_id: str | None = None,
               metadata: dict | None = None) -> dict:
        return record_event(
            self.system_id, event_type, severity=severity, actor_id=actor_id,
            correlation_id=correlation_id, metadata=metadata,
        )

    def read(self, *, limit: int = 100) -> list[dict]:
        return read_events(self.system_id, limit=limit)


def create_system_log(system_id: str) -> SystemOperationalLog:
    """Create a scoped interface; it cannot enumerate other systems' streams."""
    return SystemOperationalLog(system_id)
