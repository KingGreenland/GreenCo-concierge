"""Per-AI durable workspaces and telemetry-governed logical capacity.

Each registered AI receives a stable logical workspace in the shared GreenCo
PostgreSQL database. Work items and notes are normalized, owner-scoped rows;
the system deliberately avoids creating a physical SQL table per AI.

The Master Concierge may request bounded logical burst capacity from fresh
Program Evolution telemetry. This never provisions cloud services or starts
unregistered code. Permanent workspaces and audit history are never deleted.
"""
from __future__ import annotations

import json
import os
import threading
import time
import uuid
from datetime import datetime, timezone

import database

AI_ID = "greenco-ai-workspace-manager"
SERVICE_ID = "srv-dc9j8jou01pc73a9sa10"
DEFAULT_CONCURRENCY = 2
MAX_CONCURRENCY = 4
MAX_BURST_WORKSPACES = 4
METRICS_MAX_AGE_SECONDS = 180
SCALE_UP_QUEUE_THRESHOLD = 20
SCALE_UP_QUEUE_WAIT_SECONDS = 60
SCALE_UP_SITE_P95_MS = 400
SCALE_UP_DATABASE_MS = 150
OVERLOAD_SITE_P95_MS = 1500
OVERLOAD_DATABASE_MS = 500
LOW_LOAD_QUEUE_THRESHOLD = 3
LOW_LOAD_SITE_P95_MS = 250
LOW_LOAD_DATABASE_MS = 100
LOW_LOAD_HOLD_SECONDS = 900
SCALE_ACTION_COOLDOWN_SECONDS = 300
BURST_RETENTION_DAYS = 7
ALLOWED_NOTE_TYPES = {"self_report", "assignment", "progress", "result", "handoff", "observation", "decision"}

_SCHEMA_READY_URL = None
_SCHEMA_LOCK = threading.Lock()
_MANAGER_THREAD = None
_MANAGER_STOP = threading.Event()


class WorkspaceError(ValueError):
    """Invalid workspace or capacity request."""


def enabled() -> bool:
    return (
        os.environ.get("GREENCO_AI_WORKSPACES_ENABLED", "").strip().lower() == "true"
        and os.environ.get("RENDER_SERVICE_ID", "").strip() == SERVICE_ID
        and os.environ.get("GREENCO_DATABASE_ENVIRONMENT", "").strip().lower() == "isolated-test"
        and bool(os.environ.get("GREENCO_AI_WORKSPACES_EXPECTED_DATABASE", "").strip())
        and bool(database.database_url())
    )


def _verify_isolated_database() -> bool:
    """Require an explicit environment label and exact non-secret DB-name match before DDL."""
    expected = os.environ.get("GREENCO_AI_WORKSPACES_EXPECTED_DATABASE", "").strip()
    if os.environ.get("GREENCO_DATABASE_ENVIRONMENT", "").strip().lower() != "isolated-test" or not expected:
        return False
    try:
        with database.connection() as conn:
            row = conn.execute("SELECT current_database() AS database_name").fetchone()
        return bool(row and row.get("database_name") == expected)
    except Exception:
        return False


def _guard() -> None:
    import founder_runtime_guard
    founder_runtime_guard.assert_execution_allowed()


def _text(value, field, maximum, required=True):
    if not isinstance(value, str):
        raise WorkspaceError(f"{field} must be text.")
    value = value.strip()
    if required and not value:
        raise WorkspaceError(f"{field} is required.")
    if len(value) > maximum:
        raise WorkspaceError(f"{field} is too long.")
    return value


def ensure_schema() -> None:
    """Create workspace tables only when the isolated feature is explicitly enabled."""
    global _SCHEMA_READY_URL
    if not enabled():
        raise WorkspaceError("AI workspace manager is disabled outside a labeled isolated development database.")
    _guard()
    if not _verify_isolated_database():
        raise WorkspaceError("Isolated database identity is not verified; workspace schema changes are blocked.")
    import greenco_ai_registry
    greenco_ai_registry.ensure_schema()
    current_url = database.database_url()
    if _SCHEMA_READY_URL == current_url:
        return
    with _SCHEMA_LOCK:
        if _SCHEMA_READY_URL == current_url:
            return
        database.initialize_once()
        with database.connection() as conn:
            conn.execute("SELECT pg_advisory_xact_lock(%s)", (741092817,))
            conn.execute("""
                CREATE TABLE IF NOT EXISTS greenco_ai_workspaces (
                    workspace_id UUID PRIMARY KEY,
                    ai_id VARCHAR(80) NOT NULL REFERENCES greenco_ai_registry(ai_id) ON DELETE RESTRICT,
                    parent_workspace_id UUID REFERENCES greenco_ai_workspaces(workspace_id) ON DELETE RESTRICT,
                    workspace_key VARCHAR(180) NOT NULL UNIQUE,
                    workspace_type VARCHAR(16) NOT NULL CHECK (workspace_type IN ('permanent','burst')),
                    state VARCHAR(16) NOT NULL DEFAULT 'active'
                        CHECK (state IN ('active','idle','archived')),
                    created_by_ai_id VARCHAR(80) NOT NULL,
                    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
                    last_activity_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
                    idle_since TIMESTAMPTZ,
                    archived_at TIMESTAMPTZ,
                    metadata JSONB NOT NULL DEFAULT '{}'::jsonb
                )
            """)
            conn.execute("""
                CREATE UNIQUE INDEX IF NOT EXISTS greenco_ai_one_permanent_workspace_idx
                ON greenco_ai_workspaces(ai_id) WHERE workspace_type='permanent'
            """)
            conn.execute("""
                CREATE INDEX IF NOT EXISTS greenco_ai_workspace_state_idx
                ON greenco_ai_workspaces(state,workspace_type,last_activity_at DESC)
            """)
            conn.execute("""
                CREATE TABLE IF NOT EXISTS greenco_ai_work_items (
                    item_id UUID PRIMARY KEY,
                    workspace_id UUID NOT NULL REFERENCES greenco_ai_workspaces(workspace_id) ON DELETE RESTRICT,
                    ai_id VARCHAR(80) NOT NULL REFERENCES greenco_ai_registry(ai_id) ON DELETE RESTRICT,
                    work_order_id UUID,
                    item_type VARCHAR(32) NOT NULL,
                    title VARCHAR(240) NOT NULL,
                    body JSONB NOT NULL DEFAULT '{}'::jsonb,
                    state VARCHAR(16) NOT NULL DEFAULT 'open'
                        CHECK (state IN ('open','in_progress','blocked','completed','archived')),
                    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
                    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
                    expires_at TIMESTAMPTZ
                )
            """)
            conn.execute("""
                CREATE INDEX IF NOT EXISTS greenco_ai_work_items_owner_idx
                ON greenco_ai_work_items(ai_id,state,updated_at DESC)
            """)
            conn.execute("""
                CREATE INDEX IF NOT EXISTS greenco_ai_work_items_order_idx
                ON greenco_ai_work_items(work_order_id)
            """)
            conn.execute("""
                CREATE UNIQUE INDEX IF NOT EXISTS greenco_ai_work_items_ai_order_idx
                ON greenco_ai_work_items(ai_id,work_order_id) WHERE work_order_id IS NOT NULL
            """)
            conn.execute("""
                CREATE TABLE IF NOT EXISTS greenco_ai_work_notes (
                    note_id UUID PRIMARY KEY,
                    workspace_id UUID NOT NULL REFERENCES greenco_ai_workspaces(workspace_id) ON DELETE RESTRICT,
                    ai_id VARCHAR(80) NOT NULL REFERENCES greenco_ai_registry(ai_id) ON DELETE RESTRICT,
                    work_order_id UUID,
                    note_type VARCHAR(24) NOT NULL,
                    note_text TEXT NOT NULL,
                    evidence JSONB NOT NULL DEFAULT '{}'::jsonb,
                    recorded_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
                )
            """)
            conn.execute("""
                CREATE INDEX IF NOT EXISTS greenco_ai_work_notes_owner_idx
                ON greenco_ai_work_notes(ai_id,recorded_at DESC)
            """)
            conn.execute("""
                CREATE TABLE IF NOT EXISTS greenco_ai_knowledge_outbox (
                    note_id UUID PRIMARY KEY REFERENCES greenco_ai_work_notes(note_id) ON DELETE RESTRICT,
                    ai_id VARCHAR(80) NOT NULL REFERENCES greenco_ai_registry(ai_id) ON DELETE RESTRICT,
                    status VARCHAR(16) NOT NULL DEFAULT 'pending'
                        CHECK (status IN ('pending','retry','filed','quarantined')),
                    attempts INTEGER NOT NULL DEFAULT 0,
                    last_error VARCHAR(120),
                    filed_at TIMESTAMPTZ,
                    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
                    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
                )
            """)
            conn.execute("""
                CREATE INDEX IF NOT EXISTS greenco_ai_knowledge_outbox_due_idx
                ON greenco_ai_knowledge_outbox(status,created_at)
            """)
            conn.execute("""
                CREATE TABLE IF NOT EXISTS greenco_ai_workspace_events (
                    event_id BIGSERIAL PRIMARY KEY,
                    workspace_id UUID NOT NULL REFERENCES greenco_ai_workspaces(workspace_id) ON DELETE RESTRICT,
                    ai_id VARCHAR(80) NOT NULL REFERENCES greenco_ai_registry(ai_id) ON DELETE RESTRICT,
                    event_type VARCHAR(32) NOT NULL,
                    actor_ai_id VARCHAR(80) NOT NULL,
                    details JSONB NOT NULL DEFAULT '{}'::jsonb,
                    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
                )
            """)
            conn.execute("""
                CREATE TABLE IF NOT EXISTS greenco_ai_capacity_state (
                    service_id VARCHAR(120) PRIMARY KEY,
                    desired_concurrency SMALLINT NOT NULL DEFAULT 2 CHECK (desired_concurrency BETWEEN 1 AND 4),
                    active_burst_workspaces SMALLINT NOT NULL DEFAULT 0,
                    low_load_since TIMESTAMPTZ,
                    last_scale_action_at TIMESTAMPTZ,
                    last_decision VARCHAR(32) NOT NULL DEFAULT 'hold',
                    last_metrics JSONB NOT NULL DEFAULT '{}'::jsonb,
                    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
                )
            """)
            conn.execute("""
                CREATE TABLE IF NOT EXISTS greenco_ai_capacity_slots (
                    slot_id UUID PRIMARY KEY,
                    service_id VARCHAR(120) NOT NULL,
                    slot_index SMALLINT NOT NULL CHECK (slot_index BETWEEN 1 AND 4),
                    ai_id VARCHAR(80) NOT NULL REFERENCES greenco_ai_registry(ai_id) ON DELETE RESTRICT,
                    workspace_id UUID REFERENCES greenco_ai_workspaces(workspace_id) ON DELETE RESTRICT,
                    state VARCHAR(16) NOT NULL CHECK (state IN ('active','retired')),
                    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
                    retired_at TIMESTAMPTZ,
                    UNIQUE(service_id,slot_index)
                )
            """)
            conn.execute("""
                CREATE TABLE IF NOT EXISTS greenco_ai_capacity_events (
                    event_id BIGSERIAL PRIMARY KEY,
                    service_id VARCHAR(120) NOT NULL,
                    actor_ai_id VARCHAR(80) NOT NULL,
                    decision VARCHAR(32) NOT NULL,
                    previous_concurrency SMALLINT NOT NULL,
                    new_concurrency SMALLINT NOT NULL,
                    metrics JSONB NOT NULL DEFAULT '{}'::jsonb,
                    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
                )
            """)
            conn.execute("""
                CREATE INDEX IF NOT EXISTS greenco_ai_capacity_events_idx
                ON greenco_ai_capacity_events(service_id,created_at DESC)
            """)
        _SCHEMA_READY_URL = current_url


def ensure_ai_workspace(ai_id: str, *, created_by_ai_id: str = "greenco-master-concierge") -> dict:
    """Create or return one permanent logical workspace for a registered AI."""
    ai_id = _text(ai_id, "ai_id", 80)
    created_by_ai_id = _text(created_by_ai_id, "created_by_ai_id", 80)
    if created_by_ai_id not in {ai_id, "greenco-master-concierge"}:
        raise WorkspaceError("Only the AI itself or the Master Concierge may create its workspace.")
    ensure_schema()
    with database.connection() as conn:
        ai = conn.execute("SELECT ai_id FROM greenco_ai_registry WHERE ai_id=%s", (ai_id,)).fetchone()
        if not ai:
            raise WorkspaceError("AI must be registered before a workspace can be created.")
        row = conn.execute("""
            INSERT INTO greenco_ai_workspaces
                (workspace_id,ai_id,workspace_key,workspace_type,state,created_by_ai_id)
            VALUES (%s::uuid,%s,%s,'permanent','active',%s)
            ON CONFLICT (ai_id) WHERE workspace_type='permanent'
            DO UPDATE SET state='active',last_activity_at=NOW()
            RETURNING workspace_id::text AS workspace_id,ai_id,workspace_key,workspace_type,state
        """, (str(uuid.uuid4()), ai_id, "ai:" + ai_id, created_by_ai_id)).fetchone()
    return dict(row)


def bootstrap_registered_workspaces(*, created_by_ai_id: str = "greenco-master-concierge") -> dict:
    """Give every currently registered AI its own stable workspace."""
    ensure_schema()
    with database.connection() as conn:
        rows = conn.execute("SELECT ai_id FROM greenco_ai_registry ORDER BY ai_id").fetchall()
    workspaces = [ensure_ai_workspace(row["ai_id"], created_by_ai_id=created_by_ai_id) for row in rows]
    return {"registered_ai_count": len(rows), "workspace_count": len(workspaces), "workspaces": workspaces}


def record_note(ai_id: str, note_text: str, *, note_type: str = "progress",
                work_order_id: str | None = None, evidence: dict | None = None,
                actor_ai_id: str | None = None) -> dict:
    """Append an AI-owned note; existing notes are never overwritten."""
    ai_id = _text(ai_id, "ai_id", 80)
    note_text = _text(note_text, "note_text", 12000)
    actor_ai_id = _text(actor_ai_id or ai_id, "actor_ai_id", 80)
    if actor_ai_id not in {ai_id, "greenco-master-concierge"}:
        raise WorkspaceError("Only the owning AI or the Master Concierge may write this workspace.")
    if note_type not in ALLOWED_NOTE_TYPES:
        raise WorkspaceError("Unsupported note type.")
    if not isinstance(evidence or {}, dict):
        raise WorkspaceError("evidence must be an object.")
    if work_order_id is not None:
        import uuid as _uuid
        try:
            work_order_id = str(_uuid.UUID(str(work_order_id)))
        except (TypeError, ValueError, AttributeError):
            raise WorkspaceError("work_order_id must be a UUID.") from None
    workspace = ensure_ai_workspace(ai_id, created_by_ai_id=actor_ai_id or "greenco-master-concierge")
    note_id = str(uuid.uuid4())
    with database.connection() as conn:
        row = conn.execute("""
            INSERT INTO greenco_ai_work_notes
                (note_id,workspace_id,ai_id,work_order_id,note_type,note_text,evidence)
            VALUES (%s::uuid,%s::uuid,%s,%s::uuid,%s,%s,%s::jsonb)
            RETURNING note_id::text AS note_id,recorded_at
        """, (note_id, workspace["workspace_id"], ai_id, work_order_id, note_type,
              note_text, json.dumps(evidence, default=str))).fetchone()
        conn.execute("""
            UPDATE greenco_ai_workspaces SET last_activity_at=NOW(),state='active',idle_since=NULL
            WHERE workspace_id=%s::uuid
        """, (workspace["workspace_id"],))
        conn.execute("""
            INSERT INTO greenco_ai_knowledge_outbox(note_id,ai_id,status)
            VALUES (%s::uuid,%s,'pending') ON CONFLICT(note_id) DO NOTHING
        """, (row["note_id"], ai_id))
    filing_trigger = "not_queued"
    try:
        # Queue only the batch operation; omit ai_id from its payload so the
        # coordinator does not create another AI-workspace note for the trigger.
        import coordinator_work_orders
        coordinator_work_orders.enqueue_work_order(
            source="specialist_module", domain="knowledge",
            objective="File pending AI workspace notes through the Librarian",
            priority=65, idempotency_key="librarian-agent-notes:" + ai_id + ":" + datetime.now(timezone.utc).strftime("%Y%m%d%H%M"),
            required_capabilities=["knowledge_matrix_index", "knowledge_retrieval"],
            requires_approval=False, payload={"operation": "file_agent_notes"},
        )
        filing_trigger = "queued"
    except Exception as error:
        print("Librarian note filing trigger deferred: " + type(error).__name__, flush=True)
    return {"note_id": row["note_id"], "ai_id": ai_id, "workspace_id": workspace["workspace_id"],
            "recorded_at": row["recorded_at"], "knowledge_filing_state": "pending",
            "librarian_trigger": filing_trigger}


def enqueue_existing_notes_for_librarian() -> dict:
    """Backfill every historical workspace note into the durable Librarian outbox."""
    ensure_schema()
    with database.connection() as conn:
        rows = conn.execute("""
            INSERT INTO greenco_ai_knowledge_outbox(note_id,ai_id,status)
            SELECT n.note_id,n.ai_id,'pending'
            FROM greenco_ai_work_notes n
            ON CONFLICT(note_id) DO NOTHING
            RETURNING note_id::text AS note_id
        """).fetchall()
        total = conn.execute("SELECT COUNT(*) AS n FROM greenco_ai_knowledge_outbox WHERE status IN ('pending','retry')").fetchone()["n"]
    return {"backfilled": len(rows), "pending": int(total)}


def list_pending_notes_for_librarian(*, limit: int = 100) -> list[dict]:
    """Return bounded notes awaiting durable Matrix staging; no notes are removed."""
    if isinstance(limit, bool) or not isinstance(limit, int) or not 1 <= limit <= 500:
        raise WorkspaceError("limit must be between 1 and 500.")
    ensure_schema()
    with database.connection() as conn:
        rows = conn.execute("""
            SELECT n.note_id::text AS note_id,n.workspace_id::text AS workspace_id,
                   n.ai_id,n.work_order_id::text AS work_order_id,n.note_type,
                   n.note_text,n.evidence,n.recorded_at,o.attempts
            FROM greenco_ai_knowledge_outbox o
            JOIN greenco_ai_work_notes n ON n.note_id=o.note_id
            WHERE o.status IN ('pending','retry')
            ORDER BY n.recorded_at,n.note_id
            LIMIT %s
        """, (limit,)).fetchall()
    return [dict(row) for row in rows]


def mark_note_filed(note_id: str, *, status: str, error_code: str | None = None) -> dict:
    """Advance an outbox note only after the Librarian reports a Matrix staging receipt."""
    try:
        note_id = str(uuid.UUID(str(note_id)))
    except (TypeError, ValueError, AttributeError):
        raise WorkspaceError("note_id must be a UUID.") from None
    if status not in {"filed","quarantined","retry"}:
        raise WorkspaceError("Unsupported Librarian outbox status.")
    if error_code is not None:
        error_code = _text(error_code, "error_code", 120)
    ensure_schema()
    with database.connection() as conn:
        row = conn.execute("""
            UPDATE greenco_ai_knowledge_outbox
            SET status=%s,attempts=attempts+CASE WHEN %s='retry' THEN 1 ELSE 0 END,
                last_error=%s,filed_at=CASE WHEN %s IN ('filed','quarantined') THEN NOW() ELSE NULL END,
                updated_at=NOW()
            WHERE note_id=%s::uuid
            RETURNING note_id::text AS note_id,status,attempts,filed_at
        """, (status,status,error_code,status,note_id)).fetchone()
    if not row:
        raise WorkspaceError("Librarian outbox note was not found.")
    return dict(row)


def record_work_order_event(ai_id: str, work_order_id: str, event: str, details: dict | None = None) -> dict | None:
    if not enabled():
        return None
    _guard()
    ai_id = _text(ai_id, "ai_id", 80)
    work_order_id = str(uuid.UUID(str(work_order_id)))
    if event not in {"assigned", "started", "progress", "blocked", "failed", "completed"}:
        raise WorkspaceError("Unsupported work-order event.")
    details = details if isinstance(details, dict) else {}
    state = {
        "assigned": "open", "started": "in_progress", "progress": "in_progress",
        "blocked": "blocked", "failed": "blocked", "completed": "completed",
    }[event]
    note_type = "assignment" if event == "assigned" else "result" if event == "completed" else "progress"
    title = _text(str(details.get("objective") or event.replace("_", " ").title()), "title", 240)
    permanent = ensure_ai_workspace(ai_id)
    with database.connection() as conn:
        existing = conn.execute("""
            SELECT workspace_id::text AS workspace_id,state
            FROM greenco_ai_work_items WHERE ai_id=%s AND work_order_id=%s::uuid
        """, (ai_id, work_order_id)).fetchone()
        if existing and (
            existing["state"] == state
            or event == "assigned"
            or (existing["state"] == "completed" and event != "completed")
        ):
            return {"status": "already_recorded", "ai_id": ai_id,
                    "work_order_id": work_order_id, "state": existing["state"]}
        if existing:
            workspace_id = existing["workspace_id"]
            burst_row = conn.execute("""
                SELECT workspace_type FROM greenco_ai_workspaces WHERE workspace_id=%s::uuid
            """, (workspace_id,)).fetchone()
            is_burst_workspace = bool(burst_row and burst_row["workspace_type"] == "burst")
        else:
            burst = conn.execute("""
                SELECT workspace_id::text AS workspace_id FROM greenco_ai_workspaces
                WHERE ai_id=%s AND workspace_type='burst' AND state='active'
                ORDER BY created_at DESC LIMIT 1
            """, (ai_id,)).fetchone()
            workspace_id = burst["workspace_id"] if burst else permanent["workspace_id"]
            is_burst_workspace = bool(burst)
        conn.execute("""
            INSERT INTO greenco_ai_work_items
                (item_id,workspace_id,ai_id,work_order_id,item_type,title,body,state,expires_at)
            VALUES (%s::uuid,%s::uuid,%s,%s::uuid,'work_order',%s,%s::jsonb,%s,
                    CASE WHEN %s THEN NOW()+INTERVAL '30 days' ELSE NULL END)
            ON CONFLICT (ai_id,work_order_id) WHERE work_order_id IS NOT NULL
            DO UPDATE SET body=EXCLUDED.body,state=EXCLUDED.state,updated_at=NOW(),
                          expires_at=EXCLUDED.expires_at
        """, (str(uuid.uuid4()),workspace_id,ai_id,work_order_id,title,
              json.dumps(details,default=str),state,is_burst_workspace))
        conn.execute("""
            UPDATE greenco_ai_workspaces
            SET last_activity_at=NOW(),state='active',idle_since=NULL
            WHERE workspace_id=%s::uuid
        """, (workspace_id,))
        conn.execute("""
            INSERT INTO greenco_ai_workspace_events(workspace_id,ai_id,event_type,actor_ai_id,details)
            VALUES (%s::uuid,%s,%s,'greenco-master-concierge',%s::jsonb)
        """, (workspace_id,ai_id,"work_order_"+event,
              json.dumps({"work_order_id":work_order_id,**details},default=str)))
    return record_note(ai_id, event, note_type=note_type, work_order_id=work_order_id,
                       evidence=details, actor_ai_id="greenco-master-concierge")


def list_work_items(ai_id: str, *, requester_ai_id: str, limit: int = 100) -> list[dict]:
    """Read only the requested AI's own work items or allow Master Concierge oversight."""
    ai_id = _text(ai_id, "ai_id", 80)
    requester_ai_id = _text(requester_ai_id, "requester_ai_id", 80)
    if requester_ai_id not in {ai_id, "greenco-master-concierge"}:
        raise WorkspaceError("Only the owning AI or Master Concierge may read these work items.")
    if isinstance(limit, bool) or not isinstance(limit, int) or not 1 <= limit <= 500:
        raise WorkspaceError("limit must be between 1 and 500.")
    ensure_schema()
    with database.connection() as conn:
        rows = conn.execute("""
            SELECT item_id::text AS item_id,workspace_id::text AS workspace_id,
                   work_order_id::text AS work_order_id,item_type,title,body,state,
                   created_at,updated_at,expires_at
            FROM greenco_ai_work_items WHERE ai_id=%s
            ORDER BY updated_at DESC LIMIT %s
        """, (ai_id,limit)).fetchall()
    return [dict(row) for row in rows]


def list_work_notes(ai_id: str, *, requester_ai_id: str, limit: int = 100) -> list[dict]:
    """Read only the requested AI's own append-only notes or allow Master oversight."""
    ai_id = _text(ai_id, "ai_id", 80)
    requester_ai_id = _text(requester_ai_id, "requester_ai_id", 80)
    if requester_ai_id not in {ai_id, "greenco-master-concierge"}:
        raise WorkspaceError("Only the owning AI or Master Concierge may read these notes.")
    if isinstance(limit, bool) or not isinstance(limit, int) or not 1 <= limit <= 500:
        raise WorkspaceError("limit must be between 1 and 500.")
    ensure_schema()
    with database.connection() as conn:
        rows = conn.execute("""
            SELECT note_id::text AS note_id,workspace_id::text AS workspace_id,
                   work_order_id::text AS work_order_id,note_type,note_text,evidence,recorded_at
            FROM greenco_ai_work_notes WHERE ai_id=%s
            ORDER BY recorded_at DESC LIMIT %s
        """, (ai_id,limit)).fetchall()
    return [dict(row) for row in rows]


def latest_capacity_metrics() -> dict:
    """Read the latest Evolver monitor sample; never invent missing site-speed metrics."""
    ensure_schema()
    import greenco_system_monitor
    greenco_system_monitor.ensure_schema()
    with database.connection() as conn:
        row = conn.execute("""
            SELECT sampled_at,health_state,database_latency_ms,process_max_rss_kb,
                   load_average_1m,queued_work_orders,processing_work_orders,
                   retry_work_orders,dead_letter_work_orders,avg_queue_wait_seconds,
                   avg_processing_seconds,p95_processing_seconds,
                   http_request_count,http_latency_p95_ms,http_error_rate
            FROM greenco_system_performance_log
            WHERE service_id=%s ORDER BY sampled_at DESC LIMIT 1
        """, (SERVICE_ID,)).fetchone()
    if not row:
        return {"available": False, "reason": "no_evolver_performance_sample"}
    metrics = dict(row)
    sampled = metrics.get("sampled_at")
    if sampled and sampled.tzinfo is None:
        sampled = sampled.replace(tzinfo=timezone.utc)
    age = (datetime.now(timezone.utc) - sampled.astimezone(timezone.utc)).total_seconds() if sampled else None
    metrics["sample_age_seconds"] = age
    metrics["available"] = True
    metrics["fresh"] = age is not None and age <= METRICS_MAX_AGE_SECONDS
    return metrics


def decide_capacity(metrics: dict, *, current_concurrency: int = DEFAULT_CONCURRENCY,
                    low_load_seconds: float = 0) -> dict:
    """Pure, conservative scaling policy. Missing/stale telemetry always means hold."""
    if not isinstance(metrics, dict) or not metrics.get("available") or not metrics.get("fresh"):
        return {"decision": "hold", "reason": "missing_or_stale_evolver_telemetry",
                "desired_concurrency": current_concurrency, "create_burst_workspace": False}
    required = ("database_latency_ms", "http_latency_p95_ms", "http_error_rate",
                "queued_work_orders", "processing_work_orders", "dead_letter_work_orders", "health_state")
    if any(metrics.get(key) is None for key in required):
        return {"decision": "hold", "reason": "required_site_or_database_metric_missing",
                "desired_concurrency": current_concurrency, "create_burst_workspace": False}
    site_p95 = float(metrics["http_latency_p95_ms"])
    db_ms = float(metrics["database_latency_ms"])
    queued = int(metrics["queued_work_orders"])
    processing = int(metrics["processing_work_orders"])
    dead = int(metrics["dead_letter_work_orders"])
    error_rate = float(metrics["http_error_rate"])
    if (metrics["health_state"] != "healthy" or dead > 0
            or site_p95 >= OVERLOAD_SITE_P95_MS or db_ms >= OVERLOAD_DATABASE_MS
            or error_rate > 0.05):
        target = max(1, current_concurrency - 1)
        return {"decision": "scale_down" if target < current_concurrency else "hold",
                "reason": "protect_site_latency_database_or_reliability",
                "desired_concurrency": target, "create_burst_workspace": False}
    queue_wait = metrics.get("avg_queue_wait_seconds")
    if (queued >= SCALE_UP_QUEUE_THRESHOLD
            and queue_wait is not None and float(queue_wait) >= SCALE_UP_QUEUE_WAIT_SECONDS
            and site_p95 <= SCALE_UP_SITE_P95_MS and db_ms <= SCALE_UP_DATABASE_MS
            and error_rate <= 0.02):
        target = min(MAX_CONCURRENCY, current_concurrency + 1)
        return {"decision": "scale_up" if target > current_concurrency else "hold",
                "reason": "sustained_queue_pressure_with_healthy_site_and_database",
                "desired_concurrency": target,
                "create_burst_workspace": target > current_concurrency}
    if (queued < LOW_LOAD_QUEUE_THRESHOLD and processing == 0
            and site_p95 <= LOW_LOAD_SITE_P95_MS and db_ms <= LOW_LOAD_DATABASE_MS
            and low_load_seconds >= LOW_LOAD_HOLD_SECONDS):
        target = max(1, current_concurrency - 1)
        return {"decision": "scale_down" if target < current_concurrency else "hold",
                "reason": "sustained_low_load_and_fast_site",
                "desired_concurrency": target, "create_burst_workspace": False}
    return {"decision": "hold", "reason": "within_safe_capacity_band",
            "desired_concurrency": current_concurrency, "create_burst_workspace": False}


def _most_loaded_ai(conn) -> str:
    row = conn.execute("""
        SELECT COALESCE(payload->>'ai_id',payload->>'recipient_ai_id') AS ai_id,COUNT(*) AS queued
        FROM concierge_work_orders
        WHERE status IN ('queued','retry_wait')
          AND (payload ? 'ai_id' OR payload ? 'recipient_ai_id')
        GROUP BY COALESCE(payload->>'ai_id',payload->>'recipient_ai_id')
        ORDER BY queued DESC LIMIT 1
    """).fetchone()
    if row and row.get("ai_id"):
        exists = conn.execute("SELECT ai_id FROM greenco_ai_registry WHERE ai_id=%s", (row["ai_id"],)).fetchone()
        if exists:
            return row["ai_id"]
    return "greenco-master-concierge"


def reconcile_capacity(*, requester_ai_id: str, metrics: dict | None = None) -> dict:
    """Master Concierge command: adjust logical slots only from fresh Evolver telemetry."""
    if requester_ai_id != "greenco-master-concierge":
        raise WorkspaceError("Only the Master Concierge may reconcile AI workspace capacity.")
    if not enabled():
        return {"status": "disabled", "changed": False}
    _guard()
    ensure_schema()
    metrics = metrics or latest_capacity_metrics()
    with database.connection() as conn:
        current = conn.execute("""
            SELECT desired_concurrency,low_load_since,active_burst_workspaces,last_scale_action_at
            FROM greenco_ai_capacity_state WHERE service_id=%s FOR UPDATE
        """, (SERVICE_ID,)).fetchone()
        if current is None:
            conn.execute("""
                INSERT INTO greenco_ai_capacity_state(service_id,desired_concurrency)
                VALUES(%s,%s) ON CONFLICT(service_id) DO NOTHING
            """, (SERVICE_ID, DEFAULT_CONCURRENCY))
            current_concurrency = DEFAULT_CONCURRENCY
            low_since = None
            active_bursts = 0
            last_scale_action_at = None
        else:
            current_concurrency = int(current["desired_concurrency"])
            low_since = current["low_load_since"]
            active_bursts = int(current["active_burst_workspaces"])
            last_scale_action_at = current["last_scale_action_at"]
        low_seconds = (datetime.now(timezone.utc) - low_since).total_seconds() if low_since else 0
        if metrics.get("available") and metrics.get("fresh") and int(metrics.get("queued_work_orders") or 0) < LOW_LOAD_QUEUE_THRESHOLD:
            if low_since is None:
                conn.execute("UPDATE greenco_ai_capacity_state SET low_load_since=NOW() WHERE service_id=%s", (SERVICE_ID,))
                low_seconds = 0
        else:
            conn.execute("UPDATE greenco_ai_capacity_state SET low_load_since=NULL WHERE service_id=%s", (SERVICE_ID,))
            low_seconds = 0
        decision = decide_capacity(metrics, current_concurrency=current_concurrency, low_load_seconds=low_seconds)
        if last_scale_action_at is not None:
            if last_scale_action_at.tzinfo is None:
                last_scale_action_at = last_scale_action_at.replace(tzinfo=timezone.utc)
            since_action = (datetime.now(timezone.utc) - last_scale_action_at.astimezone(timezone.utc)).total_seconds()
            is_protective_downscale = (
                decision["decision"] == "scale_down"
                and decision["reason"] == "protect_site_latency_database_or_reliability"
            )
            if since_action < SCALE_ACTION_COOLDOWN_SECONDS and not is_protective_downscale:
                decision = {**decision, "decision": "hold",
                            "reason": "scale_action_cooldown",
                            "desired_concurrency": current_concurrency,
                            "create_burst_workspace": False}
        target = int(decision["desired_concurrency"])
        created_workspace = None
        if decision["create_burst_workspace"] and active_bursts < MAX_BURST_WORKSPACES:
            ai_id = _most_loaded_ai(conn)
            parent = conn.execute("""
                SELECT workspace_id::text AS workspace_id FROM greenco_ai_workspaces
                WHERE ai_id=%s AND workspace_type='permanent' AND state <> 'archived'
            """, (ai_id,)).fetchone()
            if parent:
                burst_id = str(uuid.uuid4())
                key = "burst:%s:%s" % (ai_id, burst_id[:8])
                created_workspace = conn.execute("""
                    INSERT INTO greenco_ai_workspaces
                        (workspace_id,ai_id,parent_workspace_id,workspace_key,workspace_type,state,created_by_ai_id)
                    VALUES (%s::uuid,%s,%s::uuid,%s,'burst','active','greenco-master-concierge')
                    RETURNING workspace_id::text AS workspace_id,workspace_key,ai_id
                """, (burst_id, ai_id, parent["workspace_id"], key)).fetchone()
                conn.execute("""
                    INSERT INTO greenco_ai_capacity_slots
                        (slot_id,service_id,slot_index,ai_id,workspace_id,state)
                    VALUES (%s::uuid,%s,%s,%s,%s::uuid,'active')
                    ON CONFLICT(service_id,slot_index) DO UPDATE
                    SET ai_id=EXCLUDED.ai_id,workspace_id=EXCLUDED.workspace_id,state='active',retired_at=NULL
                """, (str(uuid.uuid4()),SERVICE_ID,target,ai_id,created_workspace["workspace_id"]))
                active_bursts += 1
            else:
                decision = {**decision, "decision": "hold", "reason": "target_ai_has_no_permanent_workspace",
                            "desired_concurrency": current_concurrency, "create_burst_workspace": False}
                target = current_concurrency
        if decision["decision"] == "scale_down" and active_bursts:
            burst = conn.execute("""
                SELECT workspace_id::text AS workspace_id,ai_id FROM greenco_ai_workspaces
                WHERE workspace_type='burst' AND state='active'
                ORDER BY last_activity_at ASC LIMIT 1 FOR UPDATE
            """).fetchone()
            if burst:
                has_open = conn.execute("""
                    SELECT 1 FROM greenco_ai_work_items
                    WHERE workspace_id=%s::uuid AND state IN ('open','in_progress','blocked') LIMIT 1
                """, (burst["workspace_id"],)).fetchone()
                if not has_open:
                    conn.execute("""
                        UPDATE greenco_ai_workspaces SET state='archived',archived_at=NOW(),idle_since=NOW()
                        WHERE workspace_id=%s::uuid
                    """, (burst["workspace_id"],))
                    conn.execute("""
                        UPDATE greenco_ai_capacity_slots SET state='retired',retired_at=NOW()
                        WHERE service_id=%s AND slot_index=%s AND state='active'
                    """, (SERVICE_ID,current_concurrency))
                    active_bursts = max(0, active_bursts - 1)
        conn.execute("""
            INSERT INTO greenco_ai_capacity_state
                (service_id,desired_concurrency,active_burst_workspaces,last_scale_action_at,last_decision,last_metrics)
            VALUES (%s,%s,%s,CASE WHEN %s IN ('scale_up','scale_down') THEN NOW() ELSE NULL END,%s,%s::jsonb)
            ON CONFLICT(service_id) DO UPDATE SET
                desired_concurrency=EXCLUDED.desired_concurrency,
                active_burst_workspaces=EXCLUDED.active_burst_workspaces,
                last_scale_action_at=CASE WHEN EXCLUDED.last_decision IN ('scale_up','scale_down')
                                          THEN NOW() ELSE greenco_ai_capacity_state.last_scale_action_at END,
                last_decision=EXCLUDED.last_decision,last_metrics=EXCLUDED.last_metrics,updated_at=NOW()
        """, (SERVICE_ID,target,active_bursts,decision["decision"],decision["decision"],json.dumps(metrics,default=str)))
        if decision["decision"] in {"scale_up","scale_down"}:
            conn.execute("""
                INSERT INTO greenco_ai_capacity_events
                    (service_id,actor_ai_id,decision,previous_concurrency,new_concurrency,metrics)
                VALUES (%s,'greenco-master-concierge',%s,%s,%s,%s::jsonb)
            """, (SERVICE_ID,decision["decision"],current_concurrency,target,json.dumps(metrics,default=str)))
    return {"status": "reconciled", "changed": decision["decision"] in {"scale_up","scale_down"},
            "decision": decision, "created_workspace": dict(created_workspace) if created_workspace else None,
            "desired_concurrency": target, "active_burst_workspaces": active_bursts}


def recommended_concurrency(default: int = DEFAULT_CONCURRENCY) -> int:
    """Return only the bounded concurrency value committed by the Master Concierge."""
    if not enabled():
        return default
    try:
        ensure_schema()
        with database.connection() as conn:
            row = conn.execute("SELECT desired_concurrency FROM greenco_ai_capacity_state WHERE service_id=%s",
                               (SERVICE_ID,)).fetchone()
        return max(1, min(MAX_CONCURRENCY, int(row["desired_concurrency"]))) if row else default
    except Exception:
        return default


def archive_idle_burst_workspaces() -> int:
    """Archive empty burst workspaces after load falls; retain all permanent spaces and notes."""
    if not enabled():
        return 0
    _guard()
    ensure_schema()
    with database.connection() as conn:
        rows = conn.execute("""
            UPDATE greenco_ai_workspaces w
            SET state='archived',archived_at=NOW(),idle_since=COALESCE(idle_since,NOW())
            WHERE workspace_type='burst' AND state='active'
              AND last_activity_at < NOW()-INTERVAL '15 minutes'
              AND NOT EXISTS (SELECT 1 FROM greenco_ai_work_items i
                              WHERE i.workspace_id=w.workspace_id AND i.state IN ('open','in_progress','blocked'))
            RETURNING workspace_id::text AS workspace_id,ai_id
        """).fetchall()
        for row in rows:
            conn.execute("""
                INSERT INTO greenco_ai_workspace_events(workspace_id,ai_id,event_type,actor_ai_id,details)
                VALUES (%s::uuid,%s,'burst_workspace_archived','greenco-master-concierge',%s::jsonb)
            """, (row["workspace_id"],row["ai_id"],json.dumps({"reason":"idle_after_load_spike"})))
            conn.execute("""
                UPDATE greenco_ai_capacity_slots SET state='retired',retired_at=NOW()
                WHERE workspace_id=%s::uuid AND state='active'
            """, (row["workspace_id"],))
        conn.execute("""
            UPDATE greenco_ai_capacity_state
            SET active_burst_workspaces=(
                SELECT COUNT(*)::smallint FROM greenco_ai_workspaces
                WHERE workspace_type='burst' AND state='active'
            ),updated_at=NOW()
            WHERE service_id=%s
        """, (SERVICE_ID,))
    return len(rows)


def cleanup_expired_transient_items() -> int:
    """Archive expired transient work items; never delete AI notes, work history or audit events."""
    if not enabled():
        return 0
    _guard()
    ensure_schema()
    with database.connection() as conn:
        rows = conn.execute("""
            UPDATE greenco_ai_work_items
            SET state='archived',updated_at=NOW()
            WHERE state='completed' AND expires_at IS NOT NULL AND expires_at < NOW()
            RETURNING item_id
        """).fetchall()
    return len(rows)


def manager_cycle() -> dict:
    """Run one bounded telemetry-driven reconciliation pass."""
    if not enabled():
        return {"status": "disabled"}
    _guard()
    bootstrap = bootstrap_registered_workspaces()
    capacity = reconcile_capacity(requester_ai_id="greenco-master-concierge")
    archived = archive_idle_burst_workspaces()
    cleaned = cleanup_expired_transient_items()
    return {"status": "completed", "workspace_bootstrap": bootstrap["workspace_count"],
            "capacity": capacity, "archived_burst_workspaces": archived,
            "archived_transient_items": cleaned}


def _manager_loop() -> None:
    while not _MANAGER_STOP.is_set():
        try:
            import greenco_master_control
            result = greenco_master_control.manage_adaptive_workspaces()
            print("GreenCo Master Concierge workspace command: " + json.dumps(result, default=str), flush=True)
        except Exception as exc:
            print("GreenCo AI workspace manager deferred: " + type(exc).__name__, flush=True)
        _MANAGER_STOP.wait(60)


def start() -> dict:
    global _MANAGER_THREAD
    if not enabled():
        return {"started": False, "reason": "feature flag off, wrong service, or database unavailable"}
    # Start the supervisor thread without bypassing founder HOLD. Each manager
    # cycle checks the durable founder gate before any schema or workspace write.
    if _MANAGER_THREAD and _MANAGER_THREAD.is_alive():
        return {"started": True, "already_running": True, "execution_gated_per_cycle": True}
    _MANAGER_STOP.clear()
    _MANAGER_THREAD = threading.Thread(target=_manager_loop, name="greenco-ai-workspace-manager", daemon=True)
    _MANAGER_THREAD.start()
    return {"started": True, "interval_seconds": 60, "service_id": SERVICE_ID,
            "execution_gated_per_cycle": True}
