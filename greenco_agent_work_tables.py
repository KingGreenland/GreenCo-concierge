"""Per-agent durable work tables backed by the application PostgreSQL database.

The shared coordinator queue remains the dispatch/lease authority. This module
creates one physical work table per registered AI and mirrors only bounded task
metadata and outcome receipts into that AI's own table. It deliberately avoids
copying raw payloads, credentials, or customer content; the canonical payload
remains in the authorized coordinator work-order record.
"""
from __future__ import annotations

import hashlib
import re
import uuid
from typing import Any

import database


class AgentWorkTableError(RuntimeError):
    """Agent identity or per-agent work-table operation failed."""


def _validate_ai_id(ai_id: str) -> str:
    if not isinstance(ai_id, str) or not re.fullmatch(r"[a-z0-9][a-z0-9-]{1,79}", ai_id):
        raise AgentWorkTableError("A registered, normalized AI identity is required.")
    return ai_id


def table_name_for(ai_id: str) -> str:
    """Return a deterministic, PostgreSQL-safe table name for one AI identity."""
    ai_id = _validate_ai_id(ai_id)
    slug = ai_id.replace("-", "_")
    if len(slug) > 42:
        slug = slug[:31] + "_" + hashlib.sha256(ai_id.encode("utf-8")).hexdigest()[:10]
    return "greenco_ai_work_" + slug


def _registered(ai_id: str) -> None:
    try:
        import greenco_ai_registry
        row = greenco_ai_registry.get_ai(ai_id)
    except Exception as exc:
        raise AgentWorkTableError("AI registry could not verify the work-table owner: " + type(exc).__name__) from None
    if not row:
        raise AgentWorkTableError("Unregistered AI identities cannot create or access work tables.")


def ensure_agent_work_table(ai_id: str) -> str:
    """Create one dedicated work table for an existing registered AI."""
    ai_id = _validate_ai_id(ai_id)
    _registered(ai_id)
    table = table_name_for(ai_id)
    quoted = '"' + table + '"'
    index_name = "idx_" + table[-42:] + "_status"
    with database.connection() as conn:
        conn.execute(f"""
            CREATE TABLE IF NOT EXISTS {quoted} (
                work_item_id UUID PRIMARY KEY,
                source_work_order_id UUID NOT NULL UNIQUE,
                ai_id VARCHAR(80) NOT NULL,
                domain VARCHAR(40) NOT NULL,
                objective VARCHAR(1200) NOT NULL,
                priority INTEGER NOT NULL DEFAULT 50,
                required_capabilities JSONB NOT NULL DEFAULT '[]'::jsonb,
                dependencies JSONB NOT NULL DEFAULT '[]'::jsonb,
                status VARCHAR(24) NOT NULL DEFAULT 'queued'
                    CHECK (status IN ('queued','processing','result_recorded','completed','retry_wait','dead_letter','blocked')),
                attempts INTEGER NOT NULL DEFAULT 0,
                result_summary VARCHAR(1200),
                evidence_ref VARCHAR(500),
                error_code VARCHAR(120),
                notes JSONB NOT NULL DEFAULT '[]'::jsonb,
                created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
                started_at TIMESTAMPTZ,
                completed_at TIMESTAMPTZ,
                updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
            )
        """)
        conn.execute(f'CREATE INDEX IF NOT EXISTS "{index_name}" ON {quoted} (status, updated_at DESC)')
    return table


def record_assignment(ai_id: str, work_order: dict[str, Any]) -> dict:
    """Create or reconcile the agent's private metadata row for a shared work order."""
    ai_id = _validate_ai_id(ai_id)
    if not isinstance(work_order, dict):
        raise AgentWorkTableError("A work-order object is required.")
    try:
        work_id = str(uuid.UUID(str(work_order.get("work_order_id"))))
    except (ValueError, TypeError, AttributeError):
        raise AgentWorkTableError("The source work-order ID is invalid.") from None
    objective = work_order.get("objective")
    domain = work_order.get("domain")
    priority = work_order.get("priority", 50)
    capabilities = work_order.get("required_capabilities", [])
    dependencies = work_order.get("dependencies", [])
    if not isinstance(objective, str) or not objective.strip() or len(objective) > 1200:
        raise AgentWorkTableError("The work objective is invalid or exceeds its storage bound.")
    if not isinstance(domain, str) or not re.fullmatch(r"[a-z_]{2,40}", domain):
        raise AgentWorkTableError("The work domain is invalid.")
    if isinstance(priority, bool) or not isinstance(priority, int) or not 0 <= priority <= 100:
        raise AgentWorkTableError("The work priority is invalid.")
    if not isinstance(capabilities, list) or len(capabilities) > 40 or not all(isinstance(x, str) and len(x) <= 100 for x in capabilities):
        raise AgentWorkTableError("Required capabilities are invalid.")
    if not isinstance(dependencies, list) or len(dependencies) > 40:
        raise AgentWorkTableError("Work dependencies are invalid.")
    table = ensure_agent_work_table(ai_id)
    quoted = '"' + table + '"'
    import json
    with database.connection() as conn:
        row = conn.execute(f"""
            INSERT INTO {quoted}
                (work_item_id, source_work_order_id, ai_id, domain, objective, priority,
                 required_capabilities, dependencies, status, attempts)
            VALUES (%s::uuid, %s::uuid, %s, %s, %s, %s, %s::jsonb, %s::jsonb, 'queued', %s)
            ON CONFLICT (source_work_order_id) DO UPDATE
                SET objective=EXCLUDED.objective, priority=EXCLUDED.priority,
                    required_capabilities=EXCLUDED.required_capabilities,
                    dependencies=EXCLUDED.dependencies, updated_at=NOW()
            RETURNING work_item_id::text AS work_item_id, source_work_order_id::text AS source_work_order_id,
                      ai_id, status, attempts
        """, (
            work_id, work_id, ai_id, domain, objective.strip(), priority,
            json.dumps(capabilities), json.dumps(dependencies),
            max(0, int(work_order.get("attempts", 0))),
        )).fetchone()
    return dict(row)


def mark_started(ai_id: str, work_order_id: str, attempts: int) -> bool:
    ai_id = _validate_ai_id(ai_id)
    try:
        work_id = str(uuid.UUID(str(work_order_id)))
    except (ValueError, TypeError):
        raise AgentWorkTableError("The source work-order ID is invalid.") from None
    if isinstance(attempts, bool) or not isinstance(attempts, int) or attempts < 0:
        raise AgentWorkTableError("The attempt count is invalid.")
    table = ensure_agent_work_table(ai_id)
    with database.connection() as conn:
        row = conn.execute(f"""
            UPDATE "{table}" SET status='processing', attempts=%s,
                started_at=COALESCE(started_at,NOW()), updated_at=NOW()
            WHERE source_work_order_id=%s::uuid
            RETURNING work_item_id
        """, (attempts, work_id)).fetchone()
    return row is not None


def record_result(ai_id: str, work_order_id: str, result: dict) -> bool:
    """Store a bounded outcome receipt without duplicating the full result payload."""
    ai_id = _validate_ai_id(ai_id)
    try:
        work_id = str(uuid.UUID(str(work_order_id)))
    except (ValueError, TypeError):
        raise AgentWorkTableError("The source work-order ID is invalid.") from None
    if not isinstance(result, dict):
        raise AgentWorkTableError("A structured result is required.")
    summary = result.get("summary") or result.get("completion_kind") or result.get("status") or "Verified result recorded."
    evidence = result.get("evidence_ref")
    if not isinstance(summary, str):
        summary = str(summary)
    if evidence is not None and not isinstance(evidence, str):
        evidence = str(evidence)
    notes = result.get("work_notes", [])
    if not isinstance(notes, list):
        notes = []
    bounded_notes = [str(note)[:500] for note in notes[:20]]
    import json
    table = ensure_agent_work_table(ai_id)
    with database.connection() as conn:
        row = conn.execute(f"""
            UPDATE "{table}" SET status='result_recorded',
                result_summary=%s, evidence_ref=%s, notes=%s::jsonb, updated_at=NOW()
            WHERE source_work_order_id=%s::uuid
            RETURNING work_item_id
        """, (summary[:1200], evidence[:500] if evidence else None,
              json.dumps(bounded_notes), work_id)).fetchone()
    return row is not None


def mark_completed(ai_id: str, work_order_id: str) -> bool:
    ai_id = _validate_ai_id(ai_id)
    try:
        work_id = str(uuid.UUID(str(work_order_id)))
    except (ValueError, TypeError):
        raise AgentWorkTableError("The source work-order ID is invalid.") from None
    table = ensure_agent_work_table(ai_id)
    with database.connection() as conn:
        row = conn.execute(f"""
            UPDATE "{table}" SET status='completed', completed_at=NOW(), updated_at=NOW()
            WHERE source_work_order_id=%s::uuid AND status='result_recorded'
            RETURNING work_item_id
        """, (work_id,)).fetchone()
    return row is not None


def mark_failure(ai_id: str, work_order_id: str, status: str, error_code: str) -> bool:
    ai_id = _validate_ai_id(ai_id)
    if status not in {"retry_wait", "dead_letter", "blocked"}:
        raise AgentWorkTableError("Unsupported work-table failure status.")
    try:
        work_id = str(uuid.UUID(str(work_order_id)))
    except (ValueError, TypeError):
        raise AgentWorkTableError("The source work-order ID is invalid.") from None
    table = ensure_agent_work_table(ai_id)
    with database.connection() as conn:
        row = conn.execute(f"""
            UPDATE "{table}" SET status=%s, error_code=%s, updated_at=NOW()
            WHERE source_work_order_id=%s::uuid
            RETURNING work_item_id
        """, (status, str(error_code)[:120], work_id)).fetchone()
    return row is not None


def list_agent_work_items(ai_id: str, limit: int = 50) -> list[dict]:
    """Return metadata and notes for the owning agent only; no raw payloads are copied."""
    ai_id = _validate_ai_id(ai_id)
    if isinstance(limit, bool) or not isinstance(limit, int) or not 1 <= limit <= 200:
        raise AgentWorkTableError("limit must be between 1 and 200.")
    table = ensure_agent_work_table(ai_id)
    with database.connection() as conn:
        rows = conn.execute(f"""
            SELECT work_item_id::text AS work_item_id,
                   source_work_order_id::text AS source_work_order_id,
                   ai_id, domain, objective, priority, status, attempts,
                   result_summary, evidence_ref, error_code, notes,
                   created_at, started_at, completed_at, updated_at
            FROM "{table}" ORDER BY updated_at DESC LIMIT %s
        """, (limit,)).fetchall()
    return [dict(row) for row in rows]
