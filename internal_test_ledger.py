"""Durable, redacted event ledger for GreenCo internal testing and agent operations.

Records are stored in the existing PostgreSQL database. This module never creates
its own connection string, reads secrets, or performs schema changes. The table is
created by the normal database.initialize() migration path.
"""
from __future__ import annotations

import hashlib
import json
import re
import uuid
from typing import Any

_ACTOR = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._:-]{0,79}$")
_COMPONENT = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._:-]{0,119}$")
_EVENT_TYPES = frozenset({"test_run", "test_event", "agent_operation", "system_event"})
_STATUSES = frozenset({"passed", "failed", "blocked", "not_run", "inconclusive", "started", "completed"})
_SENSITIVE_KEY = re.compile(r"(secret|password|token|credential|authorization|api.?key|private.?key|cookie)", re.I)
_SECRET_VALUE = re.compile(r"(?i)\b(password|token|secret|api[_-]?key|authorization|credential)\s*[:=]\s*[^\s,;]+")
_BEARER_VALUE = re.compile(r"(?i)\bBearer\s+[^\s,;]+")
_EMAIL_VALUE = re.compile(r"\b[A-Z0-9._%+-]+@[A-Z0-9.-]+\.[A-Z]{2,}\b", re.I)
_PHONE_VALUE = re.compile(r"(?<!\w)\+?\d[\d .()\ -]{7,}\d(?!\w)")
_MAX_DETAILS_BYTES = 8192


class LedgerError(ValueError):
    """Raised when a ledger event is invalid or cannot be safely persisted."""


def _scrub_text(value: str) -> str:
    value = _BEARER_VALUE.sub("Bearer [REDACTED]", value)
    value = _SECRET_VALUE.sub(r"\1=[REDACTED]", value)
    value = _EMAIL_VALUE.sub("[REDACTED_EMAIL]", value)
    return _PHONE_VALUE.sub("[REDACTED_PHONE]", value)[:1000]


def sanitize_log_text(value: str) -> str:
    """Return bounded text with credential and personal-identifier patterns redacted."""
    return _scrub_text(str(value))


def sanitize_log_details(value: dict | None) -> dict:
    """Return a bounded JSON-safe mapping with sensitive keys and values redacted."""
    if value is None:
        return {}
    if not isinstance(value, dict):
        raise LedgerError("Log details must be an object")
    return _clean(value)


def _clean(value: Any, *, depth: int = 0) -> Any:
    if depth > 6:
        return "[depth-limited]"
    if value is None or isinstance(value, (bool, int, float)):
        return value
    if isinstance(value, str):
        return _scrub_text(value)
    if isinstance(value, (list, tuple)):
        return [_clean(item, depth=depth + 1) for item in list(value)[:50]]
    if isinstance(value, dict):
        result = {}
        for key, item in list(value.items())[:100]:
            name = str(key)[:100]
            result[name] = "[REDACTED]" if _SENSITIVE_KEY.search(name) else _clean(item, depth=depth + 1)
        return result
    return "[unsupported-value]"


def record_event(*, event_type: str, actor_id: str, summary: str,
                 status: str = "completed", run_id: str | None = None,
                 component_id: str | None = None, code_revision: str | None = None,
                 environment_id: str | None = None, profile: str | None = None,
                 details: dict | None = None, initialize_schema: bool = True) -> dict:
    """Append one redacted event. No update/delete API is exposed."""
    if not isinstance(actor_id, str):
        raise LedgerError("A valid actor_id is required")
    actor = actor_id.strip()
    if not _ACTOR.fullmatch(actor):
        raise LedgerError("A valid actor_id is required")
    if event_type not in _EVENT_TYPES:
        raise LedgerError("Unsupported ledger event type")
    if status not in _STATUSES:
        raise LedgerError("Unsupported ledger status")
    if component_id is not None and (not isinstance(component_id, str) or not _COMPONENT.fullmatch(component_id)):
        raise LedgerError("Invalid component identifier")
    if code_revision is not None and (not isinstance(code_revision, str) or not re.fullmatch(r"[A-Fa-f0-9]{7,64}", code_revision)):
        raise LedgerError("Invalid code revision")
    if not isinstance(summary, str) or not summary.strip():
        raise LedgerError("A non-empty summary is required")
    if details is not None and not isinstance(details, dict):
        raise LedgerError("Event details must be an object")
    if run_id is not None:
        try:
            run_id = str(uuid.UUID(str(run_id)))
        except (ValueError, TypeError, AttributeError) as exc:
            raise LedgerError("Invalid run identifier") from exc

    safe_summary = _scrub_text(str(summary))[:500]
    safe_details = sanitize_log_details(details)
    encoded = json.dumps(safe_details, sort_keys=True, separators=(",", ":"), ensure_ascii=True)
    if len(encoded.encode("utf-8")) > _MAX_DETAILS_BYTES:
        raise LedgerError("Event details exceed the permitted size")
    digest = hashlib.sha256(encoded.encode("utf-8")).hexdigest()
    event_id = str(uuid.uuid4())

    # Lazy import avoids coupling the offline static suite to the live database.
    import database
    if initialize_schema:
        database.initialize_internal_test_ledger()
    with database.ledger_connection() as conn:
        row = conn.execute(
            """
            INSERT INTO greenco_internal_test_events (
                event_id, run_id, event_type, actor_id, component_id, status,
                code_revision, environment_id, profile, summary,
                evidence_sha256, details
            ) VALUES (
                %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s::jsonb
            )
            RETURNING id, event_id, run_id, created_at
            """,
            (event_id, run_id, event_type, actor, component_id, status,
             str(code_revision)[:64] if code_revision else None,
             str(environment_id)[:120] if environment_id else None,
             str(profile)[:60] if profile else None,
             safe_summary, digest, encoded),
        ).fetchone()
    return {
        "id": row["id"], "event_id": str(row["event_id"]),
        "run_id": str(row["run_id"]) if row["run_id"] else None,
        "created_at": row["created_at"].isoformat(),
        "evidence_sha256": digest,
    }


def record_system_startup_events(module_names, *, service_id: str | None = None,
                                 code_revision: str | None = None) -> dict:
    """Batch-create a startup log entry for each loaded GreenCo system module."""
    names = sorted({str(name).strip() for name in module_names if str(name).strip()})
    if code_revision and not re.fullmatch(r"[a-fA-F0-9]{7,64}", str(code_revision)):
        code_revision = None
    if not names:
        return {"recorded": 0, "events": []}
    import database
    database.initialize_internal_test_ledger()
    events = []
    with database.ledger_connection() as conn:
        for module_name in names:
            component = module_name[:120]
            if not _COMPONENT.fullmatch(component):
                continue
            actor = "greenco-system-" + re.sub(r"[^A-Za-z0-9._:-]", "-", module_name)[:60]
            event_id = str(uuid.uuid4())
            details = _clean({
                "lifecycle_event": "module_startup_and_shared_test_access_bound",
                "module": module_name, "service_id": service_id,
                "code_revision": code_revision,
            })
            encoded = json.dumps(details, sort_keys=True, separators=(",", ":"), ensure_ascii=True)
            digest = hashlib.sha256(encoded.encode("utf-8")).hexdigest()
            row = conn.execute(
                """
                INSERT INTO greenco_internal_test_events (
                    event_id, event_type, actor_id, component_id, status,
                    code_revision, environment_id, summary, evidence_sha256, details
                ) VALUES (%s, 'system_event', %s, %s, 'completed', %s, %s, %s, %s, %s::jsonb)
                RETURNING id, event_id, created_at
                """,
                (event_id, actor, component, code_revision,
                 str(service_id)[:120] if service_id else None,
                 "System module loaded and shared testing interface bound", digest, encoded),
            ).fetchone()
            events.append({
                "id": row["id"], "event_id": str(row["event_id"]),
                "component_id": component, "actor_id": actor,
                "created_at": row["created_at"].isoformat(),
                "evidence_sha256": digest,
            })
    return {"recorded": len(events), "events": events}


def record_test_run(*, actor_id: str, status: str, summary: str,
                    code_revision: str | None = None,
                    environment_id: str | None = None,
                    profile: str = "offline_static_and_synthetic",
                    details: dict | None = None,
                    initialize_schema: bool = True) -> dict:
    run_id = str(uuid.uuid4())
    event = record_event(
        event_type="test_run", actor_id=actor_id, run_id=run_id,
        status=status, summary=summary, code_revision=code_revision,
        environment_id=environment_id, profile=profile, details=details,
        initialize_schema=initialize_schema,
    )
    return {"run_id": run_id, **event}


def record_agent_operation(*, actor_id: str, component_id: str,
                           summary: str, status: str = "completed",
                           run_id: str | None = None,
                           details: dict | None = None) -> dict:
    return record_event(
        event_type="agent_operation", actor_id=actor_id,
        component_id=component_id, summary=summary,
        status=status, run_id=run_id, details=details,
    )


def list_events(*, actor_id: str | None = None, run_id: str | None = None,
                limit: int = 100) -> list[dict]:
    """Read recent ledger rows; bounded and read-only."""
    limit = max(1, min(int(limit), 500))
    if actor_id is not None and not _ACTOR.fullmatch(str(actor_id).strip()):
        raise LedgerError("Invalid actor identifier")
    if run_id is not None:
        try:
            run_id = str(uuid.UUID(str(run_id)))
        except (ValueError, TypeError, AttributeError) as exc:
            raise LedgerError("Invalid run identifier") from exc
    import database
    clauses, params = [], []
    if actor_id is not None:
        clauses.append("actor_id = %s")
        params.append(str(actor_id).strip())
    if run_id is not None:
        clauses.append("run_id = %s")
        params.append(run_id)
    where = ("WHERE " + " AND ".join(clauses)) if clauses else ""
    params.append(limit)
    with database.read_only_connection() as conn:
        rows = conn.execute(
            f"""
            SELECT id, event_id, run_id, event_type, actor_id, component_id,
                   status, code_revision, environment_id, profile, summary,
                   evidence_sha256, details, created_at
            FROM greenco_internal_test_events
            {where}
            ORDER BY created_at DESC, id DESC
            LIMIT %s
            """,
            tuple(params),
        ).fetchall()
    return [dict(row) for row in rows]
