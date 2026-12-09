"""Bounded local-evidence triage worker for the GreenCo knowledge research queue.

This worker does not browse the public internet or claim research completion. It
moves tasks to awaiting_review when approved local evidence is found, or blocked
when the local matrix has no evidence. External acquisition remains separate.
"""
from __future__ import annotations

import json
import os
import threading
import time

import database
import greenco_knowledge_matrix as matrix

BATCH_SIZE = 1
POLL_SECONDS = 60
STALE_MINUTES = 15
CLONE_SERVICE_ID = "srv-dc9j8jou01pc73a9sa10"
CLONE_REQUESTER = "greenco-knowledge-population-clone"
_worker_stop = threading.Event()

def evaluate_worker_gate(*, service_id, matrix_isolated, matrix_enabled, database_writes_enabled):
    """Pure fail-closed readiness contract; performs no database or network access."""
    if service_id != CLONE_SERVICE_ID:
        return {"ready": False, "reason": "isolated_clone_only"}
    if matrix_isolated is not True:
        return {"ready": False, "reason": "clone_matrix_isolation_not_verified"}
    if matrix_enabled is not True:
        return {"ready": False, "reason": "clone_matrix_access_gate_disabled"}
    if database_writes_enabled is not True:
        return {"ready": False, "reason": "clone_database_isolation_not_verified"}
    return {"ready": True, "reason": "ready"}


def process_one_task() -> dict:
    """Claim one queued task safely across workers and triage local evidence."""
    service_id = os.environ.get("RENDER_SERVICE_ID", "").strip()
    matrix_isolated = os.environ.get("GREENCO_CLONE_MATRIX_ISOLATED", "").strip().lower() == "true"
    matrix_enabled = os.environ.get("GREENCO_CLONE_MATRIX_ENABLED", "").strip().lower() == "true"
    preflight = evaluate_worker_gate(
        service_id=service_id, matrix_isolated=matrix_isolated,
        matrix_enabled=matrix_enabled, database_writes_enabled=False,
    )
    if preflight["reason"] != "clone_database_isolation_not_verified":
        return {"processed": False, "reason": preflight["reason"]}
    if not database.database_writes_enabled():
        return {"processed": False, "reason": "clone_database_isolation_not_verified"}
    if not evaluate_worker_gate(
        service_id=service_id, matrix_isolated=matrix_isolated,
        matrix_enabled=matrix_enabled, database_writes_enabled=True,
    )["ready"]:
        return {"processed": False, "reason": "clone_database_isolation_not_verified"}
    matrix.ensure_schema()
    with database.connection() as conn:
        row = conn.execute(
            """
            WITH candidate AS (
                SELECT task_id
                FROM knowledge_research_tasks
                WHERE requested_by=%s AND (
                    status='queued'
                    OR (status='researching' AND updated_at < NOW() - (%s * INTERVAL '1 minute'))
                )
                ORDER BY priority DESC, created_at ASC
                FOR UPDATE SKIP LOCKED
                LIMIT 1
            )
            UPDATE knowledge_research_tasks AS task
            SET status='researching', updated_at=NOW()
            FROM candidate
            WHERE task.task_id=candidate.task_id
            RETURNING task.task_id::text AS task_id, task.query_text,
                      task.jurisdiction_code, task.requested_by, task.priority
            """,
            (CLONE_REQUESTER, STALE_MINUTES),
        ).fetchone()
    if not row:
        return {"processed": False, "reason": "queue_empty"}

    task = dict(row)
    try:
        evidence = matrix.search(
            task["query_text"], limit=5,
            jurisdiction_code=task.get("jurisdiction_code"),
        )
        evidence_refs = [
            {
                "title": item.get("title"),
                "source": item.get("source"),
                "source_id": item.get("source_id"),
                "chunk_id": item.get("chunk_id"),
                "authority_level": item.get("authority_level"),
            }
            for item in evidence
        ]
        if evidence_refs:
            status = "awaiting_review"
            summary = (
                "Local approved-matrix evidence found. Human review is required; "
                "this worker does not certify the research question as answered."
            )
        else:
            status = "blocked"
            summary = (
                "No matching approved local-matrix evidence was found. "
                "External research is not enabled; administrator or approved "
                "research-adapter action is required."
            )
        with database.connection() as conn:
            conn.execute(
                """
                UPDATE knowledge_research_tasks
                SET status=%s, result_summary=%s, evidence=%s::jsonb, updated_at=NOW()
                WHERE task_id=%s::uuid AND requested_by=%s AND status='researching'
                """,
                (status, summary, json.dumps(evidence_refs), task["task_id"], CLONE_REQUESTER),
            )
            conn.execute(
                """
                INSERT INTO knowledge_access_audit
                    (actor, action, object_type, object_ref, details)
                VALUES (%s, 'research_task_triage', 'research_task', %s, %s::jsonb)
                """,
                (
                    "greenco-local-research-worker",
                    task["task_id"],
                    json.dumps({"status": status, "evidence_count": len(evidence_refs)}),
                ),
            )
        return {
            "processed": True, "task_id": task["task_id"],
            "status": status, "evidence_count": len(evidence_refs),
        }
    except Exception as exc:
        with database.connection() as conn:
            conn.execute(
                """
                UPDATE knowledge_research_tasks
                SET status='queued',
                    result_summary=%s,
                    updated_at=NOW()
                WHERE task_id=%s::uuid AND requested_by=%s AND status='researching'
                """,
                ("Transient local triage error: " + type(exc).__name__, task["task_id"], CLONE_REQUESTER),
            )
        raise


def run_once() -> dict:
    """Process at most one task; useful for acceptance tests and operator checks."""
    return process_one_task()


def worker_loop() -> None:
    """Run only when explicitly enabled on the isolated test service."""
    while not _worker_stop.is_set():
        try:
            result = process_one_task()
            if result.get("processed"):
                print("GREENCO_RESEARCH_WORKER " + json.dumps(result), flush=True)
        except Exception as exc:
            print("GREENCO_RESEARCH_WORKER error=" + type(exc).__name__, flush=True)
        _worker_stop.wait(POLL_SECONDS)


def start() -> dict:
    if os.environ.get("RENDER_SERVICE_ID", "").strip() != "srv-dc9j8jou01pc73a9sa10":
        return {"started": False, "reason": "isolated_clone_only"}
    if os.environ.get("GREENCO_KNOWLEDGE_RESEARCH_WORKER_ENABLED", "").strip().lower() != "true":
        return {"started": False, "reason": "feature_flag_disabled"}
    if os.environ.get("GREENCO_CLONE_MATRIX_ISOLATED", "").strip().lower() != "true":
        return {"started": False, "reason": "clone_matrix_isolation_not_verified"}
    if os.environ.get("GREENCO_CLONE_MATRIX_ENABLED", "").strip().lower() != "true":
        return {"started": False, "reason": "clone_matrix_access_gate_disabled"}
    if not database.database_writes_enabled():
        return {"started": False, "reason": "clone_database_isolation_not_verified"}
    thread = threading.Thread(
        target=worker_loop, name="greenco-knowledge-research-worker", daemon=True
    )
    thread.start()
    return {"started": True, "poll_seconds": POLL_SECONDS, "batch_size": BATCH_SIZE}


def stop() -> None:
    _worker_stop.set()
