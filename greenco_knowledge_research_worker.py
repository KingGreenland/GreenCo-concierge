"""Bounded local-evidence triage worker for the GreenCo knowledge research queue.

This worker never browses the public internet or claims research completion. It
moves tasks to awaiting_review when approved local evidence is found, or blocked
when the local matrix has no evidence. Transient errors receive bounded retries.
"""
from __future__ import annotations

import hashlib
import json
import os
import threading

import database
import greenco_knowledge_matrix as matrix
import greenco_operational_log as operational_log

BATCH_SIZE = 1
POLL_SECONDS = 60
STALE_MINUTES = 15
MAX_ATTEMPTS = 5
_worker_stop = threading.Event()
_worker_lock = threading.Lock()
_worker_thread = None


def process_one_task() -> dict:
    """Claim one queued task safely across workers and triage local evidence."""
    matrix.ensure_schema()
    with database.connection() as conn:
        conn.execute(
            """
            UPDATE knowledge_research_tasks
            SET status='failed', result_summary='Retry limit reached; administrator review required.',
                last_error_code='retry_limit_exceeded', updated_at=NOW()
            WHERE attempt_count >= %s
              AND (status='queued'
                   OR (status='researching' AND updated_at < NOW() - (%s * INTERVAL '1 minute')))
            """,
            (MAX_ATTEMPTS, STALE_MINUTES),
        )
        row = conn.execute(
            """
            WITH candidate AS (
                SELECT task_id
                FROM knowledge_research_tasks
                WHERE attempt_count < %s
                  AND (status='queued'
                       OR (status='researching' AND updated_at < NOW() - (%s * INTERVAL '1 minute')))
                ORDER BY priority DESC, created_at ASC
                FOR UPDATE SKIP LOCKED
                LIMIT 1
            )
            UPDATE knowledge_research_tasks AS task
            SET status='researching', attempt_count=task.attempt_count+1,
                last_error_code=NULL, updated_at=NOW()
            FROM candidate
            WHERE task.task_id=candidate.task_id
            RETURNING task.task_id::text AS task_id, task.query_text,
                      task.jurisdiction_code, task.requested_by, task.priority,
                      task.attempt_count
            """,
            (MAX_ATTEMPTS, STALE_MINUTES),
        ).fetchone()
    if not row:
        return {"processed": False, "reason": "queue_empty"}

    task = dict(row)
    operational_log.record_event(
        "greenco-librarian-research-worker", "research_task.claimed",
        metadata={
            "task_id": task["task_id"],
            "attempt_count": task.get("attempt_count", 1),
            "requested_by": task.get("requested_by"),
            "query_sha256": hashlib.sha256(task["query_text"].encode("utf-8")).hexdigest(),
        },
    )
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
                SET status=%s, result_summary=%s, evidence=%s::jsonb,
                    last_error_code=NULL, updated_at=NOW()
                WHERE task_id=%s::uuid AND status='researching'
                """,
                (status, summary, json.dumps(evidence_refs), task["task_id"]),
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
                    json.dumps({
                        "status": status, "evidence_count": len(evidence_refs),
                        "attempt_count": task.get("attempt_count", 1),
                    }),
                ),
            )
        operational_log.record_event(
            "greenco-librarian-research-worker", "research_task.triaged",
            severity="info" if status == "awaiting_review" else "warning",
            metadata={"task_id": task["task_id"], "status": status,
                      "evidence_count": len(evidence_refs),
                      "attempt_count": task.get("attempt_count", 1)},
        )
        return {
            "processed": True, "task_id": task["task_id"],
            "status": status, "evidence_count": len(evidence_refs),
            "attempt_count": task.get("attempt_count", 1),
        }
    except Exception as exc:
        error_code = type(exc).__name__[:80]
        terminal = task.get("attempt_count", 1) >= MAX_ATTEMPTS
        operational_log.record_error(
            "greenco-librarian-research-worker", "process_one_task", exc,
            severity="error",
            metadata={"task_id": task["task_id"], "terminal": terminal,
                      "attempt_count": task.get("attempt_count", 1)},
        )
        with database.connection() as conn:
            conn.execute(
                """
                UPDATE knowledge_research_tasks
                SET status=%s, result_summary=%s, last_error_code=%s, updated_at=NOW()
                WHERE task_id=%s::uuid AND status='researching'
                """,
                (
                    "failed" if terminal else "queued",
                    "Local triage error; " + ("retry limit reached" if terminal else "bounded retry scheduled"),
                    error_code,
                    task["task_id"],
                ),
            )
        raise


def run_once() -> dict:
    """Process at most one task; useful for acceptance tests and operator checks."""
    return process_one_task()


def worker_loop() -> None:
    """Poll the local research queue while explicitly enabled by configuration."""
    while not _worker_stop.is_set():
        try:
            result = process_one_task()
            if result.get("processed"):
                print("GREENCO_RESEARCH_WORKER " + json.dumps(result), flush=True)
        except Exception as exc:
            print("GREENCO_RESEARCH_WORKER error=" + type(exc).__name__, flush=True)
        _worker_stop.wait(POLL_SECONDS)


def start() -> dict:
    """Start once when the owner-controlled feature flag and DB are available."""
    global _worker_thread
    if os.environ.get("GREENCO_KNOWLEDGE_RESEARCH_WORKER_ENABLED", "").strip().lower() != "true":
        return {"started": False, "reason": "feature_flag_disabled"}
    if not database.database_url():
        return {"started": False, "reason": "database_not_configured"}
    try:
        if not database.ping():
            return {"started": False, "reason": "database_unavailable"}
    except Exception:
        return {"started": False, "reason": "database_unavailable"}
    with _worker_lock:
        if _worker_thread and _worker_thread.is_alive():
            return {"started": False, "reason": "already_running"}
        _worker_stop.clear()
        _worker_thread = threading.Thread(
            target=worker_loop, name="greenco-knowledge-research-worker", daemon=True
        )
        _worker_thread.start()
    operational_log.record_startup(
        "greenco-librarian-research-worker", version="greenco-knowledge-research-worker/1.0",
        instance_id=os.environ.get("GREENCO_INSTANCE_ID") or os.environ.get("GREENCO_SERVICE_ID") or "greenco-local",
    )
    return {"started": True, "poll_seconds": POLL_SECONDS, "batch_size": BATCH_SIZE}


def stop() -> None:
    """Request a graceful stop; no new queue items are claimed afterward."""
    _worker_stop.set()
    thread = _worker_thread
    if thread and thread.is_alive():
        thread.join(timeout=POLL_SECONDS + 5)
    operational_log.record_event(
        "greenco-librarian-research-worker", "worker.stop_requested",
        metadata={"thread_alive_after_join": bool(thread and thread.is_alive())},
    )
