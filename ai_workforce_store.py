"""Persistent GreenCo workforce registry, per-worker notes and bounded task routing.

This is the control-plane storage layer. It does not launch model processes or
claim a worker is live; routing requires a recent heartbeat from a registered
runtime instance.
"""
from __future__ import annotations

import re
import json
import secrets

import database
from ai_workforce import ROLE_BY_ID, WorkforceValidationError, build_work_contract


SAFE_WORKER_ID = re.compile(r"^[a-zA-Z0-9][a-zA-Z0-9_.:-]{1,99}$")
SAFE_TASK_REF = re.compile(r"^[a-zA-Z0-9][a-zA-Z0-9_.:-]{1,99}$")
ALLOWED_LIFECYCLE = {"planned", "registered", "standby"}
ALLOWED_RUNTIME_STATUS = {"active", "idle", "draining"}
WORKER_MAX_CONCURRENCY = 3
WORKER_HEARTBEAT_MAX_AGE_SECONDS = 120
TASK_LEASE_SECONDS = 300
WORKER_HEARTBEAT_HISTORY_LIMIT = 100


def _validate_identifier(value: str, pattern: re.Pattern, label: str) -> str:
    if not isinstance(value, str) or not pattern.fullmatch(value):
        raise WorkforceValidationError("Invalid " + label)
    return value


def _append_note_to_matrix(conn, worker_id, work_table_id, note_type, summary, task_ref=None, artifact_ref=None, evidence_refs=None, project_ref=None):
    evidence_refs = evidence_refs or []
    note = conn.execute(
        """
        INSERT INTO ai_worker_work_notes
            (work_table_id, task_ref, note_type, summary, artifact_ref, evidence_refs)
        VALUES (%s, %s, %s, %s, %s, %s::jsonb)
        RETURNING id, task_ref, note_type, summary, artifact_ref, created_at
        """,
        (work_table_id, task_ref, note_type, summary.strip(), artifact_ref, json.dumps(evidence_refs)),
    ).fetchone()
    matrix_ref = "MTR-" + secrets.token_hex(12)
    matrix = conn.execute(
        """
        INSERT INTO ai_information_matrix_entries
            (matrix_ref, source_worker_id, source_work_note_id, task_ref, project_ref,
             entry_type, summary, artifact_ref, evidence_refs, visibility_scope)
        VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s::jsonb, %s)
        RETURNING id, matrix_ref
        """,
        (matrix_ref, worker_id, note["id"], task_ref, project_ref, note_type,
         summary.strip(), artifact_ref, json.dumps(evidence_refs),
         "project_scoped" if project_ref else "internal"),
    ).fetchone()
    conn.execute("UPDATE ai_worker_work_notes SET matrix_entry_id = %s WHERE id = %s", (matrix["id"], note["id"]))
    result = dict(note)
    result["matrix_ref"] = matrix["matrix_ref"]
    return result

def register_worker(worker_id: str, role_id: str, lifecycle_status: str = "registered",
                    runtime_instance_id: str | None = None, worker_version: str = "1") -> dict:
    """Register a logical worker and automatically create its individual work table."""
    _validate_identifier(worker_id, SAFE_WORKER_ID, "worker_id")
    role = ROLE_BY_ID.get(role_id)
    if role is None:
        raise WorkforceValidationError("Unknown specialist role")
    if lifecycle_status not in ALLOWED_LIFECYCLE:
        raise WorkforceValidationError("New workers must be planned, registered or standby")
    if runtime_instance_id is not None:
        _validate_identifier(runtime_instance_id, SAFE_WORKER_ID, "runtime_instance_id")
    if not isinstance(worker_version, str) or not worker_version.strip() or len(worker_version) > 80:
        raise WorkforceValidationError("Invalid worker version")
    table_key = "work_" + worker_id
    with database.connection() as conn:
        row = conn.execute(
            """
            INSERT INTO ai_worker_registry
                (worker_id, role_id, floor_id, lifecycle_status, runtime_instance_id, worker_version, work_contract)
            VALUES (%s, %s, %s, %s, %s, %s, %s::jsonb)
            ON CONFLICT (worker_id) DO NOTHING
            RETURNING worker_id, role_id, floor_id, lifecycle_status, worker_version, work_contract
            """,
            (worker_id, role_id, role["floor_id"], lifecycle_status, runtime_instance_id,
             worker_version, json.dumps(build_work_contract(role_id))),
        ).fetchone()
        if row is None:
            raise ValueError("Worker already exists; use a reviewed lifecycle update")
        work_table = conn.execute(
            """
            INSERT INTO ai_worker_work_tables (worker_id, table_key)
            VALUES (%s, %s)
            RETURNING id, table_key
            """,
            (worker_id, table_key),
        ).fetchone()
        conn.execute(
            "UPDATE ai_floor_registry SET floor_status = 'registered', updated_at = NOW() WHERE floor_id = %s AND floor_status = 'planned'",
            (role["floor_id"],),
        )
        result = dict(row)
        result["work_table"] = dict(work_table)
        return result



def transition_worker_lifecycle(worker_id: str, target_status: str, actor_ref: str, reason: str) -> dict:
    """Safely park, re-register or disable a worker with an immutable audit event.

    Returning a standby worker to registered does not activate it. A fresh
    identified runtime heartbeat is still required before task routing.
    """
    _validate_identifier(worker_id, SAFE_WORKER_ID, "worker_id")
    _validate_identifier(actor_ref, SAFE_WORKER_ID, "actor_ref")
    if target_status not in {"registered", "standby", "disabled"}:
        raise WorkforceValidationError("Lifecycle target must be registered, standby or disabled")
    if not isinstance(reason, str) or not reason.strip() or len(reason) > 500:
        raise WorkforceValidationError("A lifecycle reason of 1-500 characters is required")
    with database.connection() as conn:
        worker = conn.execute(
            "SELECT floor_id, lifecycle_status FROM ai_worker_registry WHERE worker_id = %s FOR UPDATE",
            (worker_id,),
        ).fetchone()
        if worker is None:
            raise ValueError("Worker is not registered")
        previous = worker["lifecycle_status"]
        transitions = {
            "planned": {"registered", "standby", "disabled"},
            "registered": {"standby", "disabled"},
            "active": {"standby", "disabled"},
            "standby": {"registered", "disabled"},
            "disabled": set(),
        }
        if target_status not in transitions.get(previous, set()):
            raise WorkforceValidationError("Unsupported worker lifecycle transition")
        if target_status in {"standby", "disabled"}:
            active = conn.execute(
                """
                SELECT COUNT(*) AS count FROM ai_work_items
                WHERE assigned_worker_id = %s AND status IN ('assigned', 'running', 'blocked')
                """,
                (worker_id,),
            ).fetchone()["count"]
            if active:
                raise WorkforceValidationError("Worker must drain all assigned and running tasks before parking or disabling")
        updated = conn.execute(
            """
            UPDATE ai_worker_registry
            SET lifecycle_status = %s,
                runtime_instance_id = CASE WHEN %s = 'registered' THEN NULL ELSE runtime_instance_id END,
                updated_at = NOW()
            WHERE worker_id = %s
            RETURNING worker_id, role_id, floor_id, lifecycle_status, runtime_instance_id, worker_version
            """,
            (target_status, target_status, worker_id),
        ).fetchone()
        event = conn.execute(
            """
            INSERT INTO ai_worker_lifecycle_events
                (worker_id, previous_status, new_status, actor_ref, reason)
            VALUES (%s, %s, %s, %s, %s)
            RETURNING id, created_at
            """,
            (worker_id, previous, target_status, actor_ref, reason.strip()),
        ).fetchone()
        conn.execute(
            """
            UPDATE ai_floor_registry f
            SET floor_status = CASE
                WHEN EXISTS (
                    SELECT 1 FROM ai_worker_registry w
                    JOIN LATERAL (
                        SELECT runtime_status, heartbeat_at
                        FROM ai_worker_heartbeats
                        WHERE worker_id = w.worker_id
                        ORDER BY heartbeat_at DESC LIMIT 1
                    ) h ON TRUE
                    WHERE w.floor_id = f.floor_id AND w.lifecycle_status = 'active'
                      AND h.heartbeat_at >= NOW() - (%s * INTERVAL '1 second')
                      AND h.runtime_status IN ('active', 'idle')
                ) THEN 'active'
                WHEN EXISTS (
                    SELECT 1 FROM ai_worker_registry w
                    WHERE w.floor_id = f.floor_id AND w.lifecycle_status IN ('registered', 'standby')
                ) THEN 'registered'
                WHEN EXISTS (
                    SELECT 1 FROM ai_worker_registry w
                    WHERE w.floor_id = f.floor_id AND w.lifecycle_status = 'planned'
                ) THEN 'planned'
                WHEN EXISTS (
                    SELECT 1 FROM ai_worker_registry w
                    WHERE w.floor_id = f.floor_id
                ) THEN 'disabled'
                ELSE 'planned'
            END,
            updated_at = NOW()
            WHERE f.floor_id = %s
            """,
            (WORKER_HEARTBEAT_MAX_AGE_SECONDS, worker["floor_id"]),
        )
        result = dict(updated)
        result["lifecycle_event_id"] = event["id"]
        result["previous_status"] = previous
        return result

def record_heartbeat(worker_id: str, runtime_instance_id: str, worker_version: str,
                     runtime_status: str, active_task_count: int = 0) -> dict:
    """Persist a heartbeat; only registered/active workers can become active."""
    _validate_identifier(worker_id, SAFE_WORKER_ID, "worker_id")
    _validate_identifier(runtime_instance_id, SAFE_WORKER_ID, "runtime_instance_id")
    if runtime_status not in ALLOWED_RUNTIME_STATUS:
        raise WorkforceValidationError("Invalid runtime status")
    if not isinstance(active_task_count, int) or isinstance(active_task_count, bool) or active_task_count < 0:
        raise WorkforceValidationError("active_task_count must be a non-negative integer")
    if not isinstance(worker_version, str) or not worker_version.strip() or len(worker_version) > 80:
        raise WorkforceValidationError("Invalid worker version")
    with database.connection() as conn:
        worker = conn.execute(
            """
            SELECT lifecycle_status FROM ai_worker_registry
            WHERE worker_id = %s FOR UPDATE
            """,
            (worker_id,),
        ).fetchone()
        if worker is None:
            raise ValueError("Worker is not registered")
        if worker["lifecycle_status"] not in {"registered", "active"}:
            raise ValueError("Standby, planned or disabled workers cannot send active heartbeats")
        row = conn.execute(
            """
            INSERT INTO ai_worker_heartbeats
                (worker_id, runtime_instance_id, worker_version, runtime_status, active_task_count)
            VALUES (%s, %s, %s, %s, %s)
            RETURNING id, worker_id, runtime_instance_id, runtime_status, active_task_count, heartbeat_at
            """,
            (worker_id, runtime_instance_id, worker_version, runtime_status, active_task_count),
        ).fetchone()
        conn.execute(
            """
            UPDATE ai_worker_registry
            SET lifecycle_status = 'active', runtime_instance_id = %s,
                worker_version = %s, updated_at = NOW()
            WHERE worker_id = %s
            """,
            (runtime_instance_id, worker_version, worker_id),
        )
        conn.execute(
            """
            DELETE FROM ai_worker_heartbeats
            WHERE worker_id = %s
              AND id NOT IN (
                  SELECT id FROM ai_worker_heartbeats
                  WHERE worker_id = %s
                  ORDER BY heartbeat_at DESC, id DESC
                  LIMIT %s
              )
            """,
            (worker_id, worker_id, WORKER_HEARTBEAT_HISTORY_LIMIT),
        )
        conn.execute(
            """
            UPDATE ai_floor_registry
            SET floor_status = 'active', updated_at = NOW()
            WHERE floor_id = (SELECT floor_id FROM ai_worker_registry WHERE worker_id = %s)
            """,
            (worker_id,),
        )
        return dict(row)


def enqueue_work_item(task_ref: str, task_type: str, required_specialty: str,
                      project_ref: str | None = None, input_ref: str | None = None,
                      priority: int = 50) -> dict:
    _validate_identifier(task_ref, SAFE_TASK_REF, "task_ref")
    known_specialties = {role["specialty"] for role in ROLE_BY_ID.values()}
    if required_specialty not in known_specialties:
        raise WorkforceValidationError("Unknown task specialty")
    if not isinstance(task_type, str) or not task_type.strip() or len(task_type) > 100:
        raise WorkforceValidationError("Invalid task type")
    if not isinstance(priority, int) or isinstance(priority, bool) or not 0 <= priority <= 100:
        raise WorkforceValidationError("Priority must be between 0 and 100")
    for value, label in ((project_ref, "project_ref"), (input_ref, "input_ref")):
        if value is not None and (not isinstance(value, str) or len(value) > 500):
            raise WorkforceValidationError("Invalid " + label)
    with database.connection() as conn:
        row = conn.execute(
            """
            INSERT INTO ai_work_items
                (task_ref, task_type, required_specialty, project_ref, input_ref, priority)
            VALUES (%s, %s, %s, %s, %s, %s)
            RETURNING id, task_ref, required_specialty, status, priority, created_at
            """,
            (task_ref, task_type.strip(), required_specialty, project_ref, input_ref, priority),
        ).fetchone()
        return dict(row)


def route_next_task(required_specialty: str, actor_ref: str = "master_control") -> dict | None:
    """Atomically lease one queued task to a matching worker with a fresh heartbeat."""
    known_specialties = {role["specialty"] for role in ROLE_BY_ID.values()}
    if required_specialty not in known_specialties:
        raise WorkforceValidationError("Unknown task specialty")
    _validate_identifier(actor_ref, SAFE_WORKER_ID, "actor_ref")
    role_ids = [role_id for role_id, role in ROLE_BY_ID.items() if role["specialty"] == required_specialty]
    with database.connection() as conn:
        task = conn.execute(
            """
            SELECT id, task_ref, required_specialty, priority, project_ref
            FROM ai_work_items
            WHERE status = 'queued' AND required_specialty = %s
            ORDER BY priority DESC, created_at
            FOR UPDATE SKIP LOCKED
            LIMIT 1
            """,
            (required_specialty,),
        ).fetchone()
        if task is None:
            return None

        # First obtain an ordered candidate list. Lock each candidate separately,
        # then re-check its heartbeat and queue load in fresh statements after the
        # lock is held. This prevents concurrent routers over-assigning one worker.
        candidates = conn.execute(
            """
            SELECT w.worker_id
            FROM ai_worker_registry w
            JOIN LATERAL (
                SELECT runtime_status, active_task_count, heartbeat_at
                FROM ai_worker_heartbeats
                WHERE worker_id = w.worker_id
                ORDER BY heartbeat_at DESC
                LIMIT 1
            ) h ON TRUE
            WHERE w.lifecycle_status = 'active'
              AND w.role_id = ANY(%s)
              AND h.heartbeat_at >= NOW() - (%s * INTERVAL '1 second')
              AND h.runtime_status IN ('active', 'idle')
              AND h.active_task_count < %s
            ORDER BY h.active_task_count, w.worker_id
            """,
            (role_ids, WORKER_HEARTBEAT_MAX_AGE_SECONDS, WORKER_MAX_CONCURRENCY),
        ).fetchall()

        worker = None
        for candidate in candidates:
            locked = conn.execute(
                """
                SELECT worker_id FROM ai_worker_registry
                WHERE worker_id = %s AND lifecycle_status = 'active'
                FOR UPDATE
                """,
                (candidate["worker_id"],),
            ).fetchone()
            if locked is None:
                continue
            latest = conn.execute(
                """
                SELECT runtime_instance_id, runtime_status, active_task_count,
                       heartbeat_at >= NOW() - (%s * INTERVAL '1 second') AS fresh
                FROM ai_worker_heartbeats
                WHERE worker_id = %s
                ORDER BY heartbeat_at DESC
                LIMIT 1
                """,
                (WORKER_HEARTBEAT_MAX_AGE_SECONDS, candidate["worker_id"]),
            ).fetchone()
            if (latest is None or not latest["fresh"]
                    or latest["runtime_status"] not in {"active", "idle"}
                    or latest["active_task_count"] >= WORKER_MAX_CONCURRENCY):
                continue
            active_count = conn.execute(
                """
                SELECT COUNT(*) AS count FROM ai_work_items
                WHERE assigned_worker_id = %s AND status IN ('assigned', 'running')
                """,
                (candidate["worker_id"],),
            ).fetchone()["count"]
            if active_count >= WORKER_MAX_CONCURRENCY:
                continue
            worker = {
                "worker_id": candidate["worker_id"],
                "runtime_instance_id": latest["runtime_instance_id"],
                "active_task_count": latest["active_task_count"],
            }
            break

        if worker is None:
            return None
        updated = conn.execute(
            """
            UPDATE ai_work_items
            SET status = 'assigned', assigned_worker_id = %s,
                lease_expires_at = NOW() + (%s * INTERVAL '1 second'), updated_at = NOW()
            WHERE id = %s AND status = 'queued'
            RETURNING id, task_ref, required_specialty, status, assigned_worker_id, lease_expires_at
            """,
            (worker["worker_id"], TASK_LEASE_SECONDS, task["id"]),
        ).fetchone()
        if updated is None:
            return None
        conn.execute(
            """
            INSERT INTO ai_work_routing_events (task_id, worker_id, event_type, actor_ref, details)
            VALUES (%s, %s, 'assigned', %s, %s::jsonb)
            """,
            (task["id"], worker["worker_id"], actor_ref,
             json.dumps({"runtime_instance_id": worker["runtime_instance_id"], "lease_seconds": TASK_LEASE_SECONDS})),
        )
        table = conn.execute(
            "SELECT id FROM ai_worker_work_tables WHERE worker_id = %s",
            (worker["worker_id"],),
        ).fetchone()
        if table is None:
            raise ValueError("Worker work table is not registered")
        _append_note_to_matrix(
            conn, worker["worker_id"], table["id"], "task_assigned",
            "Task " + task["task_ref"] + " assigned to worker",
            task["task_ref"], None, [], task["project_ref"],
        )
        return dict(updated)


def record_work_note(worker_id: str, note_type: str, summary: str,
                     task_ref: str | None = None, artifact_ref: str | None = None,
                     evidence_refs: list[str] | None = None,
                     project_ref: str | None = None) -> dict:
    """Append a worker note and a corresponding internal/project-scoped Matrix record."""
    _validate_identifier(worker_id, SAFE_WORKER_ID, "worker_id")
    if not isinstance(note_type, str) or not note_type.strip() or len(note_type) > 40:
        raise WorkforceValidationError("Invalid note type")
    if not isinstance(summary, str) or not summary.strip() or len(summary) > 1000:
        raise WorkforceValidationError("Summary must be 1-1000 characters")
    if task_ref is not None:
        _validate_identifier(task_ref, SAFE_TASK_REF, "task_ref")
    if artifact_ref is not None and (not isinstance(artifact_ref, str) or len(artifact_ref) > 500):
        raise WorkforceValidationError("Invalid artifact reference")
    if project_ref is not None and (not isinstance(project_ref, str) or len(project_ref) > 120):
        raise WorkforceValidationError("Invalid project reference")
    evidence_refs = evidence_refs or []
    if not isinstance(evidence_refs, list) or len(evidence_refs) > 30 or any(not isinstance(x, str) or len(x) > 500 for x in evidence_refs):
        raise WorkforceValidationError("Invalid evidence references")
    with database.connection() as conn:
        table = conn.execute(
            "SELECT id FROM ai_worker_work_tables WHERE worker_id = %s",
            (worker_id,),
        ).fetchone()
        if table is None:
            raise ValueError("Worker work table is not registered")
        return _append_note_to_matrix(
            conn, worker_id, table["id"], note_type, summary, task_ref, artifact_ref, evidence_refs, project_ref
        )


def transition_work_item(task_ref: str, worker_id: str, target_status: str,
                         result_ref: str | None = None, failure_code: str | None = None) -> dict:
    """Advance a task only by its currently assigned worker and valid state transition."""
    _validate_identifier(task_ref, SAFE_TASK_REF, "task_ref")
    _validate_identifier(worker_id, SAFE_WORKER_ID, "worker_id")
    allowed = {
        "assigned": {"running", "blocked"},
        "running": {"completed", "failed", "blocked"},
    }
    if target_status not in {"running", "completed", "failed", "blocked"}:
        raise WorkforceValidationError("Unsupported task transition")
    if result_ref is not None and (not isinstance(result_ref, str) or len(result_ref) > 500):
        raise WorkforceValidationError("Invalid result reference")
    if failure_code is not None and (not isinstance(failure_code, str) or len(failure_code) > 80):
        raise WorkforceValidationError("Invalid failure code")
    with database.connection() as conn:
        current = conn.execute(
            """
            SELECT id, status, project_ref FROM ai_work_items
            WHERE task_ref = %s AND assigned_worker_id = %s FOR UPDATE
            """,
            (task_ref, worker_id),
        ).fetchone()
        if current is None:
            raise ValueError("Task is not assigned to this worker")
        if target_status not in allowed.get(current["status"], set()):
            raise WorkforceValidationError("Invalid task state transition")
        row = conn.execute(
            """
            UPDATE ai_work_items
            SET status = %s, result_ref = COALESCE(%s, result_ref),
                failure_code = COALESCE(%s, failure_code),
                lease_expires_at = CASE WHEN %s IN ('completed', 'failed', 'blocked')
                                        THEN NULL ELSE NOW() + (%s * INTERVAL '1 second') END,
                updated_at = NOW()
            WHERE id = %s
            RETURNING id, task_ref, status, assigned_worker_id, result_ref, failure_code
            """,
            (target_status, result_ref, failure_code, target_status, TASK_LEASE_SECONDS, current["id"]),
        ).fetchone()
        conn.execute(
            """
            INSERT INTO ai_work_routing_events (task_id, worker_id, event_type, actor_ref, details)
            VALUES (%s, %s, %s, %s, %s::jsonb)
            """,
            (current["id"], worker_id, target_status, worker_id,
             json.dumps({"result_ref": result_ref, "failure_code": failure_code})),
        )
        table = conn.execute(
            "SELECT id FROM ai_worker_work_tables WHERE worker_id = %s",
            (worker_id,),
        ).fetchone()
        if table is None:
            raise ValueError("Worker work table is not registered")
        _append_note_to_matrix(
            conn, worker_id, table["id"], "task_" + target_status,
            "Task " + task_ref + " moved to " + target_status, task_ref, result_ref, [], current["project_ref"]
        )
        return dict(row)



def requeue_blocked_work_item(task_ref: str, actor_ref: str, reason: str) -> dict:
    """Return a blocked task to the queue after an explicit control-plane review."""
    _validate_identifier(task_ref, SAFE_TASK_REF, "task_ref")
    _validate_identifier(actor_ref, SAFE_WORKER_ID, "actor_ref")
    if not isinstance(reason, str) or not reason.strip() or len(reason) > 500:
        raise WorkforceValidationError("A requeue reason of 1-500 characters is required")
    with database.connection() as conn:
        task = conn.execute(
            """
            SELECT id, project_ref, assigned_worker_id
            FROM ai_work_items
            WHERE task_ref = %s AND status = 'blocked'
            FOR UPDATE
            """,
            (task_ref,),
        ).fetchone()
        if task is None:
            raise ValueError("Blocked task was not found")
        updated = conn.execute(
            """
            UPDATE ai_work_items
            SET status = 'queued', assigned_worker_id = NULL,
                lease_expires_at = NULL, updated_at = NOW()
            WHERE id = %s
            RETURNING id, task_ref, required_specialty, status, assigned_worker_id
            """,
            (task["id"],),
        ).fetchone()
        conn.execute(
            """
            INSERT INTO ai_work_routing_events (task_id, worker_id, event_type, actor_ref, details)
            VALUES (%s, %s, 'blocked_requeued', %s, %s::jsonb)
            """,
            (task["id"], task["assigned_worker_id"], actor_ref, json.dumps({"reason": reason.strip()})),
        )
        if task["assigned_worker_id"]:
            table = conn.execute(
                "SELECT id FROM ai_worker_work_tables WHERE worker_id = %s",
                (task["assigned_worker_id"],),
            ).fetchone()
            if table:
                _append_note_to_matrix(
                    conn, task["assigned_worker_id"], table["id"], "task_requeued",
                    "Blocked task " + task_ref + " returned to the queue: " + reason.strip(),
                    task_ref, None, [], task["project_ref"],
                )
        return dict(updated)


def requeue_expired_leases(limit: int = 100) -> int:
    """Recover abandoned leases; preserve routing history and never discard task data."""
    if not isinstance(limit, int) or isinstance(limit, bool) or not 1 <= limit <= 500:
        raise WorkforceValidationError("Recovery batch limit must be between 1 and 500")
    with database.connection() as conn:
        rows = conn.execute(
            """
            SELECT id, task_ref, assigned_worker_id, project_ref
            FROM ai_work_items
            WHERE status IN ('assigned', 'running')
              AND lease_expires_at < NOW()
            ORDER BY lease_expires_at
            FOR UPDATE SKIP LOCKED
            LIMIT %s
            """,
            (limit,),
        ).fetchall()
        for row in rows:
            conn.execute(
                """
                UPDATE ai_work_items
                SET status = 'queued', assigned_worker_id = NULL,
                    lease_expires_at = NULL, updated_at = NOW()
                WHERE id = %s
                """,
                (row["id"],),
            )
            conn.execute(
                """
                INSERT INTO ai_work_routing_events (task_id, worker_id, event_type, actor_ref, details)
                VALUES (%s, %s, 'lease_expired_requeued', 'system_recovery', '{}'::jsonb)
                """,
                (row["id"], row["assigned_worker_id"]),
            )
            if row["assigned_worker_id"]:
                table = conn.execute(
                    "SELECT id FROM ai_worker_work_tables WHERE worker_id = %s",
                    (row["assigned_worker_id"],),
                ).fetchone()
                if table:
                    _append_note_to_matrix(
                        conn, row["assigned_worker_id"], table["id"], "task_lease_expired",
                        "Task " + row["task_ref"] + " lease expired and was returned to the queue",
                        row["task_ref"], None, [], row["project_ref"],
                    )
        return len(rows)


def list_matrix_entries(project_ref: str | None = None, source_worker_id: str | None = None,
                        entry_type: str | None = None, limit: int = 100) -> list[dict]:
    """Retrieve central Matrix records by bounded filters for authorized internal callers."""
    if project_ref is not None and (not isinstance(project_ref, str) or len(project_ref) > 120):
        raise WorkforceValidationError("Invalid project reference")
    if source_worker_id is not None:
        _validate_identifier(source_worker_id, SAFE_WORKER_ID, "worker_id")
    if entry_type is not None and (not isinstance(entry_type, str) or not entry_type.strip() or len(entry_type) > 40):
        raise WorkforceValidationError("Invalid entry type")
    if not isinstance(limit, int) or isinstance(limit, bool) or not 1 <= limit <= 500:
        raise WorkforceValidationError("Matrix query limit must be between 1 and 500")
    with database.connection() as conn:
        rows = conn.execute(
            """
            SELECT matrix_ref, source_worker_id, source_work_note_id, task_ref,
                   project_ref, entry_type, summary, artifact_ref, evidence_refs,
                   visibility_scope, created_at
            FROM ai_information_matrix_entries
            WHERE (%s::varchar IS NULL OR project_ref = %s)
              AND (%s::varchar IS NULL OR source_worker_id = %s)
              AND (%s::varchar IS NULL OR entry_type = %s)
            ORDER BY created_at DESC
            LIMIT %s
            """,
            (project_ref, project_ref, source_worker_id, source_worker_id,
             entry_type, entry_type, limit),
        ).fetchall()
        return [dict(row) for row in rows]
