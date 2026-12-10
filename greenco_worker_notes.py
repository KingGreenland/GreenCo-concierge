"""Append-only specialist work notes with a central Librarian audit handoff.

A note records the coordinator runtime separately from an optional specialist AI ID.
No note is treated as proof that a separate model/process exists.
"""
from __future__ import annotations

import json
import uuid

import database


class WorkerNoteError(ValueError):
    """Invalid worker note."""


def _text(value, field, limit, required=True):
    if value is None and not required:
        return None
    if not isinstance(value, str):
        raise WorkerNoteError(field + " must be text")
    value = value.strip()
    if required and not value:
        raise WorkerNoteError(field + " is required")
    if len(value) > limit:
        raise WorkerNoteError(field + " is too long")
    return value or None


def normalize_note(*, work_order_id, worker_id, event_type, domain, summary,
                   specialist_ai_id=None, evidence_ref=None, details=None):
    try:
        work_order_id = str(uuid.UUID(str(work_order_id)))
    except (TypeError, ValueError, AttributeError):
        raise WorkerNoteError("work_order_id must be a UUID") from None
    if event_type not in {"started", "completed", "failed"}:
        raise WorkerNoteError("Unsupported note event_type")
    if not isinstance(details or {}, dict):
        raise WorkerNoteError("details must be an object")
    try:
        safe_details = json.loads(json.dumps(details or {}, sort_keys=True, separators=(",", ":")))
    except (TypeError, ValueError):
        raise WorkerNoteError("details must be JSON serializable") from None
    if len(json.dumps(safe_details).encode("utf-8")) > 4000:
        raise WorkerNoteError("details exceed the size limit")
    return {
        "work_order_id": work_order_id,
        "worker_id": _text(worker_id, "worker_id", 160),
        "specialist_ai_id": _text(specialist_ai_id, "specialist_ai_id", 80, False),
        "event_type": event_type,
        "domain": _text(domain, "domain", 40),
        "summary": _text(summary, "summary", 1000),
        "evidence_ref": _text(evidence_ref, "evidence_ref", 500, False),
        "details": safe_details,
    }


def ensure_schema():
    database.initialize_once()
    with database.connection() as conn:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS greenco_ai_worker_notes (
                note_id UUID PRIMARY KEY,
                work_order_id UUID NOT NULL REFERENCES concierge_work_orders(work_order_id) ON DELETE RESTRICT,
                worker_id VARCHAR(160) NOT NULL,
                specialist_ai_id VARCHAR(80) REFERENCES greenco_ai_registry(ai_id) ON DELETE RESTRICT,
                event_type VARCHAR(20) NOT NULL CHECK (event_type IN ('started','completed','failed')),
                domain VARCHAR(40) NOT NULL,
                summary VARCHAR(1000) NOT NULL,
                evidence_ref VARCHAR(500),
                details JSONB NOT NULL DEFAULT '{}'::jsonb,
                created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
            )
        """)
        conn.execute("CREATE INDEX IF NOT EXISTS greenco_ai_worker_notes_ai_idx ON greenco_ai_worker_notes(specialist_ai_id,created_at DESC)")
        conn.execute("CREATE INDEX IF NOT EXISTS greenco_ai_worker_notes_work_idx ON greenco_ai_worker_notes(work_order_id,created_at DESC)")


def record_note(*, work_order_id, worker_id, event_type, domain, summary,
                specialist_ai_id=None, evidence_ref=None, details=None):
    note = normalize_note(
        work_order_id=work_order_id, worker_id=worker_id, event_type=event_type,
        domain=domain, summary=summary, specialist_ai_id=specialist_ai_id,
        evidence_ref=evidence_ref, details=details,
    )
    import greenco_ai_registry
    if note["specialist_ai_id"]:
        note["specialist_ai_id"] = greenco_ai_registry._scope_ai_id(note["specialist_ai_id"])
    greenco_ai_registry.ensure_schema()
    import coordinator_work_orders
    coordinator_work_orders.initialize()
    import greenco_knowledge_matrix
    greenco_knowledge_matrix.ensure_schema()
    ensure_schema()
    note_id = str(uuid.uuid4())
    matrix_details = {
        "note_id": note_id,
        "work_order_id": note["work_order_id"],
        "worker_id": note["worker_id"],
        "specialist_ai_id": note["specialist_ai_id"],
        "event_type": note["event_type"],
        "domain": note["domain"],
        "summary": note["summary"],
        "evidence_ref": note["evidence_ref"],
        "details": note["details"],
    }
    with database.connection() as conn:
        conn.execute("""
            INSERT INTO greenco_ai_worker_notes
                (note_id,work_order_id,worker_id,specialist_ai_id,event_type,domain,summary,evidence_ref,details)
            VALUES(%s::uuid,%s::uuid,%s,%s,%s,%s,%s,%s,%s::jsonb)
        """, (
            note_id, note["work_order_id"], note["worker_id"], note["specialist_ai_id"],
            note["event_type"], note["domain"], note["summary"], note["evidence_ref"],
            json.dumps(note["details"]),
        ))
        conn.execute("""
            INSERT INTO knowledge_access_audit(actor,action,object_type,object_ref,details)
            VALUES(%s,%s,'work_order',%s,%s::jsonb)
        """, (
            note["worker_id"], "worker_note_" + note["event_type"],
            note["work_order_id"], json.dumps(matrix_details),
        ))
    return {"note_id": note_id, "matrix_reported": True, "specialist_ai_id": note["specialist_ai_id"]}


def list_notes(*, specialist_ai_id=None, work_order_id=None, limit=50, service_scope=None):
    if isinstance(limit, bool) or not isinstance(limit, int) or not 1 <= limit <= 100:
        raise WorkerNoteError("limit must be between 1 and 100")
    specialist = _text(specialist_ai_id, "specialist_ai_id", 80, False)
    if specialist:
        import greenco_ai_registry
        specialist = greenco_ai_registry._scope_ai_id(specialist)
    scope = _text(service_scope, "service_scope", 40, False)
    work_id = None
    if work_order_id is not None:
        try:
            work_id = str(uuid.UUID(str(work_order_id)))
        except (TypeError, ValueError, AttributeError):
            raise WorkerNoteError("work_order_id must be a UUID") from None
    # Ensure the existing parent stores exist before creating/querying the note table.
    import greenco_ai_registry
    greenco_ai_registry.ensure_schema()
    import coordinator_work_orders
    coordinator_work_orders.initialize()
    import greenco_knowledge_matrix
    greenco_knowledge_matrix.ensure_schema()
    ensure_schema()
    with database.connection() as conn:
        rows = conn.execute("""
            SELECT n.note_id::text AS note_id,n.work_order_id::text AS work_order_id,
                   n.worker_id,n.specialist_ai_id,n.event_type,n.domain,n.summary,n.evidence_ref,
                   n.details,n.created_at
            FROM greenco_ai_worker_notes AS n
            JOIN concierge_work_orders AS w ON w.work_order_id=n.work_order_id
            WHERE (%s::text IS NULL OR n.specialist_ai_id=%s)
              AND (%s::uuid IS NULL OR n.work_order_id=%s::uuid)
              AND (%s::text IS NULL OR w.service_scope=%s)
            ORDER BY n.created_at DESC LIMIT %s
        """, (specialist,specialist,work_id,work_id,scope,scope,limit)).fetchall()
    return [dict(row) for row in rows]
