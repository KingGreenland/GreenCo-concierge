"""Append-only, per-system GreenCo operating records.

PostgreSQL is the durable source of truth. Every AI/module writes to its own
system_id stream; list_systems() is the central index. Secrets are redacted,
records are hash-chained per system, and database triggers reject UPDATE/DELETE.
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
_MAX_METADATA_BYTES = 16384
_SECRET_PATTERNS = (
    re.compile(r"(?i)\bBearer\s+[^\s,;]+"),
    re.compile(r"(?i)(://)[^/@\s:]+:[^/@\s]+@"),
    re.compile(r"(?i)\b(sk-[A-Za-z0-9_-]{12,})\b"),
)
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
    # Bound the caller-supplied payload before truncation/redaction as well as
    # the sanitized value. Otherwise an oversized input can be silently accepted
    # after _safe_value truncates it, hiding a producer-side payload defect.
    try:
        raw_encoded = json.dumps(
            metadata, sort_keys=True, separators=(",", ":"),
            ensure_ascii=True, default=lambda value: type(value).__name__,
        )
    except (TypeError, ValueError, RecursionError):
        raise OperationalLogError("metadata must be a bounded JSON-compatible mapping") from None
    if len(raw_encoded.encode("utf-8")) > _MAX_METADATA_BYTES:
        raise OperationalLogError("metadata exceeds the operational log size limit")
    safe = _safe_value(metadata)
    encoded = json.dumps(safe, sort_keys=True, separators=(",", ":"), ensure_ascii=True)
    if len(encoded.encode("utf-8")) > _MAX_METADATA_BYTES:
        raise OperationalLogError("metadata exceeds the operational log size limit")
    return safe


def _validate_system_id(system_id: str) -> str:
    if not isinstance(system_id, str) or not _SYSTEM_ID.fullmatch(system_id.strip()):
        raise OperationalLogError("a valid system_id is required")
    return system_id.strip()


def _assert_clone_system_id(value: object) -> str:
    system_id = _validate_system_id(value)
    try:
        from greenco_agent_communication import CLONE_AGENT_IDS
    except Exception:
        raise OperationalLogError("Clone operating-log allowlist is unavailable") from None
    if system_id not in CLONE_AGENT_IDS:
        raise OperationalLogError("Operating-log access is restricted to the eleven Clone-owned agents.")
    return system_id


def require_log_reader() -> dict:
    """Verify a dedicated read-only Clone log reader with no role escalation."""
    if not database.clone_log_reader_database_url():
        raise OperationalLogError("GREENCO_CLONE_LOG_READER_DATABASE_URL is not configured")
    with database.clone_log_reader_connection() as conn:
        row = conn.execute(
            """SELECT current_user AS role_name,
                      COALESCE((SELECT rolsuper FROM pg_roles WHERE rolname=current_user), TRUE) AS is_superuser,
                      COALESCE((SELECT rolcreatedb FROM pg_roles WHERE rolname=current_user), TRUE) AS can_create_database,
                      COALESCE((SELECT rolcreaterole FROM pg_roles WHERE rolname=current_user), TRUE) AS can_create_roles,
                      EXISTS (SELECT 1 FROM pg_auth_members
                              WHERE member=(SELECT oid FROM pg_roles WHERE rolname=current_user)
                                AND set_option) AS can_assume_other_roles,
                      EXISTS (SELECT 1 FROM pg_namespace n
                              WHERE n.nspname NOT LIKE 'pg_%'
                                AND n.nspname <> 'information_schema'
                                AND has_schema_privilege(current_user,n.oid,'CREATE')) AS can_create_schema,
                      EXISTS (SELECT 1 FROM pg_class t JOIN pg_namespace n ON n.oid=t.relnamespace
                              WHERE n.nspname NOT LIKE 'pg_%'
                                AND n.nspname <> 'information_schema'
                                AND (n.nspname <> 'public' OR t.relname <> 'greenco_operational_events')
                                AND t.relkind IN ('r','p','v','m','f')
                                AND has_table_privilege(current_user,t.oid,'SELECT')) AS can_read_outside_log,
                      EXISTS (SELECT 1 FROM pg_class t JOIN pg_namespace n ON n.oid=t.relnamespace
                              WHERE n.nspname NOT LIKE 'pg_%'
                                AND n.nspname <> 'information_schema'
                                AND t.relkind IN ('r','p','v','m','f')
                                AND (has_table_privilege(current_user,t.oid,'INSERT')
                                  OR has_table_privilege(current_user,t.oid,'UPDATE')
                                  OR has_table_privilege(current_user,t.oid,'DELETE')
                                  OR has_table_privilege(current_user,t.oid,'TRUNCATE')
                                  OR has_table_privilege(current_user,t.oid,'REFERENCES')
                                  OR has_table_privilege(current_user,t.oid,'TRIGGER'))) AS can_write_any_table,
                      EXISTS (SELECT 1 FROM pg_class s JOIN pg_namespace n ON n.oid=s.relnamespace
                              WHERE n.nspname NOT LIKE 'pg_%'
                                AND n.nspname <> 'information_schema'
                                AND s.relkind='S'
                                AND (has_sequence_privilege(current_user,s.oid,'USAGE')
                                  OR has_sequence_privilege(current_user,s.oid,'UPDATE'))) AS can_use_sequences"""
        ).fetchone()
    expected = os.environ.get("GREENCO_CLONE_LOG_READER_ROLE", "greenco_clone_log_reader").strip()
    if not row or row.get("role_name") != expected:
        raise OperationalLogError("Active database role does not match the dedicated Clone log reader.")
    if any(row.get(key) is True for key in (
        "is_superuser", "can_create_database", "can_create_roles",
        "can_assume_other_roles", "can_create_schema", "can_read_outside_log",
        "can_write_any_table", "can_use_sequences",
    )):
        raise OperationalLogError("Clone log reader role exceeds its read-only grant boundary.")
    return {"verified": True, "role_name": expected, "read_only": True}


def require_log_writer() -> dict:
    """Verify an append-only Clone log writer with INSERT and SELECT on one table."""
    if os.environ.get("RENDER_SERVICE_ID", "").strip() != "srv-dc9j8jou01pc73a9sa10":
        raise OperationalLogError("Operational log writes are restricted to the isolated Clone service.")
    if os.environ.get("GREENCO_CLONE_OPERATIONAL_LOG_WRITES_ENABLED", "").strip().lower() != "true":
        raise OperationalLogError("Clone operational-log writes are disabled pending owner approval.")
    if not database.clone_log_writer_database_url():
        raise OperationalLogError("GREENCO_CLONE_LOG_WRITER_DATABASE_URL is not configured")
    with database.clone_log_writer_connection() as conn:
        row = conn.execute(
            """SELECT current_user AS role_name,
                      COALESCE((SELECT rolsuper FROM pg_roles WHERE rolname=current_user), TRUE) AS is_superuser,
                      COALESCE((SELECT rolcreatedb FROM pg_roles WHERE rolname=current_user), TRUE) AS can_create_database,
                      COALESCE((SELECT rolcreaterole FROM pg_roles WHERE rolname=current_user), TRUE) AS can_create_roles,
                      EXISTS (SELECT 1 FROM pg_auth_members
                              WHERE member=(SELECT oid FROM pg_roles WHERE rolname=current_user)
                                AND set_option) AS can_assume_other_roles,
                      EXISTS (SELECT 1 FROM pg_namespace n
                              WHERE n.nspname NOT LIKE 'pg_%'
                                AND n.nspname <> 'information_schema'
                                AND has_schema_privilege(current_user,n.oid,'CREATE')) AS can_create_schema,
                      has_table_privilege(current_user,'public.greenco_operational_events','SELECT') AS can_read_events,
                      has_table_privilege(current_user,'public.greenco_operational_events','INSERT') AS can_insert_events,
                      (has_table_privilege(current_user,'public.greenco_operational_events','UPDATE')
                       OR has_table_privilege(current_user,'public.greenco_operational_events','DELETE')
                       OR has_table_privilege(current_user,'public.greenco_operational_events','TRUNCATE')
                       OR has_table_privilege(current_user,'public.greenco_operational_events','REFERENCES')
                       OR has_table_privilege(current_user,'public.greenco_operational_events','TRIGGER')) AS can_mutate_events,
                      EXISTS (SELECT 1 FROM pg_class t JOIN pg_namespace n ON n.oid=t.relnamespace
                              WHERE n.nspname NOT LIKE 'pg_%'
                                AND n.nspname <> 'information_schema'
                                AND (n.nspname <> 'public' OR t.relname <> 'greenco_operational_events')
                                AND t.relkind IN ('r','p','v','m','f')
                                AND (has_table_privilege(current_user,t.oid,'SELECT')
                                  OR has_table_privilege(current_user,t.oid,'INSERT')
                                  OR has_table_privilege(current_user,t.oid,'UPDATE')
                                  OR has_table_privilege(current_user,t.oid,'DELETE')
                                  OR has_table_privilege(current_user,t.oid,'TRUNCATE')
                                  OR has_table_privilege(current_user,t.oid,'REFERENCES')
                                  OR has_table_privilege(current_user,t.oid,'TRIGGER'))) AS can_access_other_tables,
                      EXISTS (SELECT 1 FROM pg_class s JOIN pg_namespace n ON n.oid=s.relnamespace
                              WHERE n.nspname NOT LIKE 'pg_%'
                                AND n.nspname <> 'information_schema'
                                AND s.relkind='S'
                                AND (n.nspname <> 'public' OR s.relname <> 'greenco_operational_events_event_seq_seq'
                                  OR has_sequence_privilege(current_user,s.oid,'UPDATE'))
                                AND (has_sequence_privilege(current_user,s.oid,'USAGE')
                                  OR has_sequence_privilege(current_user,s.oid,'UPDATE'))) AS unsafe_sequence_grants"""
        ).fetchone()
    expected = os.environ.get("GREENCO_CLONE_LOG_WRITER_ROLE", "greenco_clone_log_writer").strip()
    if not row or row.get("role_name") != expected:
        raise OperationalLogError("Active database role does not match the dedicated Clone log writer.")
    if any(row.get(key) is True for key in (
        "is_superuser", "can_create_database", "can_create_roles",
        "can_assume_other_roles", "can_create_schema", "can_mutate_events",
        "can_access_other_tables", "unsafe_sequence_grants",
    )) or row.get("can_read_events") is not True or row.get("can_insert_events") is not True:
        raise OperationalLogError("Clone log writer role exceeds its append-only one-table grant boundary.")
    return {"verified": True, "role_name": expected, "append_only": True}


def ensure_schema() -> None:
    """Verify a pre-provisioned append-only log table; never create runtime DDL."""
    require_log_reader()
    url = database.clone_log_reader_database_url()
    if url in _SCHEMA_READY:
        return
    with database.clone_log_reader_connection() as conn:
        row = conn.execute(
            "SELECT to_regclass('public.greenco_operational_events') AS events"
        ).fetchone()
    if not row or not row.get("events"):
        raise OperationalLogError(
            "Clone operational-log schema is not initialized; runtime DDL is disabled."
        )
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
    event_id = str(uuid.uuid4())
    occurred_at = datetime.now(timezone.utc).isoformat()
    actor_id = str(actor_id)[:120] if actor_id else None
    correlation_id = str(correlation_id)[:120] if correlation_id else None
    try:
        require_log_writer()
        ensure_schema()
        with database.clone_log_writer_connection() as conn:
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
    system_id = _assert_clone_system_id(system_id)
    if isinstance(limit, bool) or not isinstance(limit, int) or not 1 <= limit <= 500:
        raise OperationalLogError("limit must be between 1 and 500")
    require_log_reader()
    ensure_schema()
    with database.clone_log_reader_connection() as conn:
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
    require_log_reader()
    ensure_schema()
    from greenco_agent_communication import CLONE_AGENT_IDS
    allowed_ids = sorted(CLONE_AGENT_IDS)
    with database.clone_log_reader_connection() as conn:
        rows = conn.execute("""
            SELECT system_id,COUNT(*)::bigint AS event_count,
                   MAX(occurred_at) AS last_event_at,
                   (ARRAY_AGG(event_type ORDER BY event_seq DESC))[1] AS last_event_type
            FROM greenco_operational_events
            WHERE system_id = ANY(%s)
            GROUP BY system_id ORDER BY system_id LIMIT %s
        """, (allowed_ids, limit)).fetchall()
    return [dict(row) for row in rows]


def verify_chain(system_id: str, *, limit: int = 500) -> dict:
    """Verify the latest bounded section of one stream, including its internal links."""
    if isinstance(limit, bool) or not isinstance(limit, int) or not 1 <= limit <= 500:
        raise OperationalLogError("limit must be between 1 and 500")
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
