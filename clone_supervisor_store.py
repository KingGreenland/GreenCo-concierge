"""Durable PostgreSQL state for the Clone supervisor test-window controller.

Schema creation is migration-only. Runtime paths are read/write only after the
shared database module has attested the isolated Clone database identity.
"""
from __future__ import annotations

import json
import database

VERSION = "clone-supervisor-store/1.0.0"
ACTIVE_STATUSES = ("opening", "active", "closing", "rollback_incomplete", "restore_failed")


class SupervisorStoreError(RuntimeError):
    pass


def verify_schema() -> dict:
    query = """
    SELECT to_regclass('clone_supervisor_windows') AS windows,
           to_regclass('clone_supervisor_events') AS events,
           to_regclass('clone_supervisor_one_active_window_idx') AS active_window_index
    """
    with database.connection() as conn:
        row = conn.execute(query).fetchone()
    if (not row or not row.get("windows") or not row.get("events")
            or not row.get("active_window_index")):
        raise SupervisorStoreError("clone_supervisor_schema_or_atomic_index_unavailable")
    return {
        "ready": True,
        "tables": ["clone_supervisor_windows", "clone_supervisor_events"],
        "indexes": ["clone_supervisor_one_active_window_idx"],
    }


def _event(conn, window_id: str, actor: str, event_type: str, details=None):
    conn.execute(
        """INSERT INTO clone_supervisor_events(window_id,actor,event_type,details)
           VALUES(%s,%s,%s,%s::jsonb)""",
        (window_id, actor, event_type, json.dumps(details or {}, sort_keys=True, default=str)),
    )


def _row(row) -> dict:
    result = dict(row)
    for key in ("started_at", "expires_at", "finished_at", "created_at", "updated_at"):
        value = result.get(key)
        if hasattr(value, "isoformat"):
            result[key] = value.isoformat()
    snapshot = result.get("regular_mode_snapshot")
    if isinstance(snapshot, str):
        snapshot = json.loads(snapshot)
    result["regular_mode_snapshot"] = snapshot or {}
    errors = result.get("rollback_errors")
    if isinstance(errors, str):
        errors = json.loads(errors)
    result["rollback_errors"] = errors or []
    return result


def reserve_window(window: dict) -> bool:
    if not isinstance(window, dict) or not window.get("window_id") or not window.get("actor"):
        raise SupervisorStoreError("invalid_supervisor_window")
    verify_schema()
    with database.connection() as conn:
        row = conn.execute(
            """INSERT INTO clone_supervisor_windows
               (window_id,actor,status,started_at,expires_at,regular_mode_snapshot,internal_open)
               VALUES(%s,%s,'opening',%s,%s,%s::jsonb,FALSE)
               ON CONFLICT DO NOTHING RETURNING window_id""",
            (window["window_id"], window["actor"], window["started_at"],
             window["expires_at"], json.dumps(window.get("regular_mode_snapshot") or {}, sort_keys=True)),
        ).fetchone()
        if not row:
            return False
        _event(conn, window["window_id"], window["actor"], "test_window_reserved", {
            "scope": "clone_only", "expires_at": window["expires_at"],
        })
        return True


def save_window(window: dict) -> None:
    if not isinstance(window, dict) or not window.get("window_id"):
        raise SupervisorStoreError("invalid_supervisor_window")
    verify_schema()
    status = window.get("status")
    if status not in ACTIVE_STATUSES + ("failed_closed", "closed_and_restored"):
        raise SupervisorStoreError("invalid_supervisor_window_status")
    errors = window.get("rollback_errors", [])
    with database.connection() as conn:
        row = conn.execute(
            """UPDATE clone_supervisor_windows
               SET status=%s,regular_mode_snapshot=%s::jsonb,rollback_errors=%s::jsonb,
                   internal_open=CASE
                       WHEN %s='active' THEN TRUE
                       WHEN %s IN ('failed_closed','closed_and_restored') THEN FALSE
                       ELSE internal_open
                   END,
                   updated_at=NOW()
               WHERE window_id=%s RETURNING window_id""",
            (status, json.dumps(window.get("regular_mode_snapshot") or {}, sort_keys=True),
             json.dumps(errors, sort_keys=True), status, status, window["window_id"]),
        ).fetchone()
        if not row:
            raise SupervisorStoreError("supervisor_window_not_found")
        _event(conn, window["window_id"], window.get("actor", "clone-supervisor"),
               "test_window_state_saved", {"status": status, "rollback_errors": errors})


def get_active_windows() -> list[dict]:
    verify_schema()
    with database.connection() as conn:
        rows = conn.execute(
            """SELECT window_id,actor,status,started_at,expires_at,regular_mode_snapshot,
                      internal_open,finished_at,finish_reason,rollback_errors
               FROM clone_supervisor_windows
               WHERE status = ANY(%s)
               ORDER BY started_at""",
            (list(ACTIVE_STATUSES),),
        ).fetchall()
    return [_row(row) for row in rows]


def get_window(window_id: str) -> dict | None:
    verify_schema()
    with database.connection() as conn:
        row = conn.execute(
            """SELECT window_id,actor,status,started_at,expires_at,regular_mode_snapshot,
                      internal_open,finished_at,finish_reason,rollback_errors
               FROM clone_supervisor_windows WHERE window_id=%s""",
            (window_id,),
        ).fetchone()
    return _row(row) if row else None


def mark_internal_open(window_id: str, actor: str) -> None:
    verify_schema()
    with database.connection() as conn:
        row = conn.execute(
            """UPDATE clone_supervisor_windows SET status='active',internal_open=TRUE,updated_at=NOW()
               WHERE window_id=%s AND status='opening' RETURNING window_id""",
            (window_id,),
        ).fetchone()
        if not row:
            raise SupervisorStoreError("supervisor_window_not_opening")
        _event(conn, window_id, actor, "internal_test_window_opened", {})


def mark_internal_closed(window_id: str, actor: str, reason: str) -> None:
    verify_schema()
    with database.connection() as conn:
        row = conn.execute(
            """UPDATE clone_supervisor_windows SET status='closing',internal_open=FALSE,
                      finish_reason=%s,updated_at=NOW()
               WHERE window_id=%s AND status IN ('active','opening','closing','rollback_incomplete','restore_failed')
               RETURNING window_id""",
            (reason[:160], window_id),
        ).fetchone()
        if not row:
            raise SupervisorStoreError("supervisor_window_not_closable")
        _event(conn, window_id, actor, "internal_test_window_closed", {"reason": reason[:160]})


def internal_window_is_open() -> bool:
    verify_schema()
    with database.connection() as conn:
        row = conn.execute(
            "SELECT EXISTS(SELECT 1 FROM clone_supervisor_windows WHERE internal_open=TRUE AND status='active') AS active"
        ).fetchone()
    return bool(row and row.get("active"))


def finish_window(window_id: str, *, status: str, finished_at: str, actor: str,
                  reason: str = "") -> None:
    if status not in {"closed_and_restored", "restore_failed", "failed_closed", "rollback_incomplete"}:
        raise SupervisorStoreError("invalid_supervisor_finish_status")
    verify_schema()
    with database.connection() as conn:
        # A failed close/restore must never overwrite an observed-open flag.
        # Only a fully restored or explicitly failed-closed window can clear it.
        row = conn.execute(
            """UPDATE clone_supervisor_windows
               SET status=%s,
                   internal_open=CASE
                       WHEN %s IN ('closed_and_restored','failed_closed') THEN FALSE
                       ELSE internal_open
                   END,
                   finished_at=%s,finish_reason=%s,updated_at=NOW()
               WHERE window_id=%s RETURNING window_id""",
            (status, status, finished_at, reason[:160], window_id),
        ).fetchone()
        if not row:
            raise SupervisorStoreError("supervisor_window_not_found")
        _event(conn, window_id, actor, "test_window_finished", {"status": status, "reason": reason[:160]})


def audit(event: str, details: dict, *, actor: str, window_id: str = "control-plane") -> None:
    verify_schema()
    with database.connection() as conn:
        _event(conn, window_id, actor, event, details)
