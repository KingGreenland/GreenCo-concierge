"""Durable tenant-scoped queue for isolated code validation jobs."""
from __future__ import annotations

import json
import uuid

import database
import member_accounts
import member_projects
import sandbox_runner


def initialize():
    member_accounts.initialize()
    member_projects.initialize()
    with database.connection() as conn:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS member_project_code_jobs (
                job_id UUID PRIMARY KEY,
                member_id UUID NOT NULL REFERENCES member_accounts(member_id) ON DELETE CASCADE,
                project_id UUID NOT NULL REFERENCES member_projects(project_id) ON DELETE CASCADE,
                job_type VARCHAR(32) NOT NULL,
                status VARCHAR(16) NOT NULL DEFAULT 'queued'
                    CHECK (status IN ('queued', 'running', 'succeeded', 'failed', 'canceled')),
                request_json JSONB NOT NULL,
                result_json JSONB,
                error_code VARCHAR(80) NOT NULL DEFAULT '',
                sandbox_id VARCHAR(80) NOT NULL DEFAULT '',
                worker_id VARCHAR(120) NOT NULL DEFAULT '',
                attempt_count INTEGER NOT NULL DEFAULT 0 CHECK (attempt_count >= 0),
                created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
                started_at TIMESTAMPTZ,
                finished_at TIMESTAMPTZ,
                lease_expires_at TIMESTAMPTZ
            )
        """)
        conn.execute("CREATE INDEX IF NOT EXISTS member_project_code_jobs_owner_idx ON member_project_code_jobs(member_id, project_id, created_at DESC)")
        conn.execute("CREATE INDEX IF NOT EXISTS member_project_code_jobs_queue_idx ON member_project_code_jobs(status, created_at) WHERE status='queued'")
        conn.execute("""
            CREATE TABLE IF NOT EXISTS member_project_code_worker_heartbeats (
                worker_id VARCHAR(120) PRIMARY KEY,
                state VARCHAR(16) NOT NULL CHECK (state IN ('ready', 'stopping')),
                last_seen_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
            )
        """)


def _owned_project(conn, member_id, project_id):
    return conn.execute("""
        SELECT project_id FROM member_projects
        WHERE member_id=%s::uuid AND project_id=%s::uuid
    """, (member_id, project_id)).fetchone()


def _job_dict(row, include_result=True):
    if row is None:
        return None
    result = dict(row)
    for key in ("job_id", "member_id", "project_id"):
        if key in result:
            result[key] = str(result[key])
    if isinstance(result.get("result_json"), str):
        try:
            result["result_json"] = json.loads(result["result_json"])
        except json.JSONDecodeError:
            result["result_json"] = None
    if not include_result:
        result.pop("result_json", None)
    result.pop("request_json", None)
    return result


def create_code_job(member_id, project_id, job_type, files):
    sandbox_runner.validate_config(sandbox_runner.load_config(), require_api_key=False)
    if not worker_status()["ready"]:
        raise sandbox_runner.SandboxDisabled("The dedicated code testing worker is not currently online.")
    normalized = sandbox_runner.validate_manifest(job_type, files)
    try:
        member_id = str(uuid.UUID(str(member_id)))
        project_id = str(uuid.UUID(str(project_id)))
    except (ValueError, TypeError, AttributeError) as exc:
        raise ValueError("The project or member reference is invalid.") from exc
    initialize()
    job_id = uuid.uuid4()
    request = {"job_type": job_type, "files": normalized}
    with database.connection() as conn:
        if _owned_project(conn, member_id, project_id) is None:
            return None
        row = conn.execute("""
            INSERT INTO member_project_code_jobs(job_id, member_id, project_id, job_type, request_json)
            VALUES (%s::uuid, %s::uuid, %s::uuid, %s, %s::jsonb)
            RETURNING job_id, member_id, project_id, job_type, status, error_code,
                      sandbox_id, attempt_count, created_at, started_at, finished_at
        """, (job_id, member_id, project_id, job_type, json.dumps(request))).fetchone()
        conn.execute("""
            INSERT INTO member_project_events(project_id, member_id, event_type, note)
            VALUES (%s::uuid, %s::uuid, 'code_validation_queued', %s)
        """, (project_id, member_id, "Queued isolated " + job_type + " validation"))
    return _job_dict(row, include_result=False)


def list_code_jobs(member_id, project_id, limit=20):
    try:
        member_id = str(uuid.UUID(str(member_id)))
        project_id = str(uuid.UUID(str(project_id)))
    except (ValueError, TypeError, AttributeError) as exc:
        raise ValueError("The project or member reference is invalid.") from exc
    initialize()
    with database.connection() as conn:
        if _owned_project(conn, member_id, project_id) is None:
            return None
        rows = conn.execute("""
            SELECT job_id, member_id, project_id, job_type, status, result_json,
                   error_code, sandbox_id, attempt_count, created_at, started_at, finished_at
            FROM member_project_code_jobs
            WHERE member_id=%s::uuid AND project_id=%s::uuid
            ORDER BY created_at DESC LIMIT %s
        """, (member_id, project_id, max(1, min(50, int(limit))))).fetchall()
    return [_job_dict(row) for row in rows]


def get_code_job(member_id, project_id, job_id):
    try:
        member_id = str(uuid.UUID(str(member_id)))
        project_id = str(uuid.UUID(str(project_id)))
        job_id = str(uuid.UUID(str(job_id)))
    except (ValueError, TypeError, AttributeError) as exc:
        raise ValueError("The project or job reference is invalid.") from exc
    initialize()
    with database.connection() as conn:
        row = conn.execute("""
            SELECT job_id, member_id, project_id, job_type, status, result_json,
                   error_code, sandbox_id, attempt_count, created_at, started_at, finished_at
            FROM member_project_code_jobs
            WHERE member_id=%s::uuid AND project_id=%s::uuid AND job_id=%s::uuid
        """, (member_id, project_id, job_id)).fetchone()
    return _job_dict(row)


def cancel_code_job(member_id, project_id, job_id):
    try:
        member_id = str(uuid.UUID(str(member_id)))
        project_id = str(uuid.UUID(str(project_id)))
        job_id = str(uuid.UUID(str(job_id)))
    except (ValueError, TypeError, AttributeError) as exc:
        raise ValueError("The project or job reference is invalid.") from exc
    initialize()
    with database.connection() as conn:
        row = conn.execute("""
            UPDATE member_project_code_jobs SET status='canceled', finished_at=NOW()
            WHERE member_id=%s::uuid AND project_id=%s::uuid AND job_id=%s::uuid
              AND status='queued'
            RETURNING job_id
        """, (member_id, project_id, job_id)).fetchone()
    return row is not None


def delete_code_job(member_id, project_id, job_id):
    try:
        member_id = str(uuid.UUID(str(member_id)))
        project_id = str(uuid.UUID(str(project_id)))
        job_id = str(uuid.UUID(str(job_id)))
    except (ValueError, TypeError, AttributeError) as exc:
        raise ValueError("The project or job reference is invalid.") from exc
    initialize()
    with database.connection() as conn:
        row = conn.execute("""
            DELETE FROM member_project_code_jobs
            WHERE member_id=%s::uuid AND project_id=%s::uuid AND job_id=%s::uuid
              AND status IN ('succeeded', 'failed', 'canceled')
            RETURNING job_type
        """, (member_id, project_id, job_id)).fetchone()
        if row is None:
            return False
        conn.execute("""
            INSERT INTO member_project_events(project_id, member_id, event_type, note)
            VALUES (%s::uuid, %s::uuid, 'code_validation_deleted', %s)
        """, (project_id, member_id, "Deleted completed " + row["job_type"] + " validation record"))
    return True


def claim_next_job(worker_id):
    if not isinstance(worker_id, str) or not worker_id or len(worker_id) > 120:
        raise ValueError("A valid worker ID is required.")
    initialize()
    max_concurrent = sandbox_runner.load_config().max_concurrent_sandboxes
    with database.connection() as conn:
        conn.execute("SELECT pg_advisory_xact_lock(hashtext('greenco_sandbox_job_queue'))")
        conn.execute("""
            UPDATE member_project_code_jobs
            SET status=CASE WHEN attempt_count >= 2 THEN 'failed' ELSE 'queued' END,
                error_code=CASE WHEN attempt_count >= 2 THEN 'worker_lease_expired' ELSE '' END,
                finished_at=CASE WHEN attempt_count >= 2 THEN NOW() ELSE NULL END,
                lease_expires_at=NULL, worker_id=''
            WHERE status='running' AND lease_expires_at < NOW()
        """)
        active = conn.execute("""
            SELECT COUNT(*) AS active_count
            FROM member_project_code_jobs
            WHERE status='running' AND lease_expires_at > NOW()
        """).fetchone()
        if active["active_count"] >= max_concurrent:
            return None
        row = conn.execute("""
            SELECT job_id, member_id, project_id, job_type, request_json, attempt_count
            FROM member_project_code_jobs
            WHERE status='queued'
            ORDER BY created_at ASC LIMIT 1
            FOR UPDATE SKIP LOCKED
        """).fetchone()
        if row is None:
            return None
        updated = conn.execute("""
            UPDATE member_project_code_jobs
            SET status='running', worker_id=%s, attempt_count=attempt_count+1,
                started_at=COALESCE(started_at, NOW()),
                lease_expires_at=NOW() + INTERVAL '15 minutes'
            WHERE job_id=%s::uuid
            RETURNING job_id, member_id, project_id, job_type, request_json, attempt_count
        """, (worker_id, row["job_id"])).fetchone()
    result = dict(updated)
    for key in ("job_id", "member_id", "project_id"):
        result[key] = str(result[key])
    if isinstance(result["request_json"], str):
        result["request_json"] = json.loads(result["request_json"])
    return result


def finish_job(job_id, status, result=None, error_code="", sandbox_id="", worker_id=None):
    if status not in ("succeeded", "failed"):
        raise ValueError("A code job can only finish as succeeded or failed.")
    try:
        job_id = str(uuid.UUID(str(job_id)))
    except (ValueError, TypeError, AttributeError) as exc:
        raise ValueError("The job reference is invalid.") from exc
    result = result if isinstance(result, dict) else {}
    where = "WHERE job_id=%s::uuid AND status='running'"
    params = [status, json.dumps(result), str(error_code)[:80], str(sandbox_id)[:80], job_id]
    if worker_id is not None:
        where += " AND worker_id=%s"
        params.append(worker_id)
    with database.connection() as conn:
        row = conn.execute("""
            UPDATE member_project_code_jobs
            SET status=%s, result_json=%s::jsonb, error_code=%s,
                sandbox_id=%s, finished_at=NOW(), lease_expires_at=NULL
            """ + where + """
            RETURNING member_id, project_id, job_type
        """, tuple(params)).fetchone()
        if row is None:
            return False
        conn.execute("""
            INSERT INTO member_project_events(project_id, member_id, event_type, note)
            VALUES (%s::uuid, %s::uuid, 'code_validation_completed', %s)
        """, (row["project_id"], row["member_id"], "Isolated " + row["job_type"] + " validation " + status))
    return True


def record_worker_heartbeat(worker_id, state="ready"):
    if not isinstance(worker_id, str) or not worker_id or len(worker_id) > 120:
        raise ValueError("A valid worker ID is required.")
    if state not in ("ready", "stopping"):
        raise ValueError("The worker state is invalid.")
    initialize()
    with database.connection() as conn:
        conn.execute("""
            INSERT INTO member_project_code_worker_heartbeats(worker_id, state, last_seen_at)
            VALUES (%s, %s, NOW())
            ON CONFLICT(worker_id) DO UPDATE
            SET state=EXCLUDED.state, last_seen_at=NOW()
        """, (worker_id, state))
        conn.execute("""
            DELETE FROM member_project_code_worker_heartbeats
            WHERE last_seen_at < NOW() - INTERVAL '7 days'
              AND worker_id <> %s
        """, (worker_id,))


def worker_status():
    initialize()
    with database.connection() as conn:
        row = conn.execute("""
            SELECT worker_id, state, last_seen_at
            FROM member_project_code_worker_heartbeats
            ORDER BY last_seen_at DESC LIMIT 1
        """).fetchone()
    if row is None:
        return {"ready": False, "worker_id": "", "last_seen_at": None}
    last_seen = row["last_seen_at"]
    from datetime import datetime, timezone
    age = (datetime.now(timezone.utc) - last_seen).total_seconds()
    ready = row["state"] == "ready" and age <= 90
    return {"ready": ready, "worker_id": row["worker_id"] if ready else "", "last_seen_at": last_seen}


def capability_status():
    status = sandbox_runner.capability_status()
    try:
        worker = worker_status()
    except Exception:
        worker = {"ready": False, "worker_id": "", "last_seen_at": None}
    status["worker_ready"] = worker["ready"]
    status["worker_last_seen_at"] = worker["last_seen_at"]
    status["enabled"] = bool(status["enabled"] and worker["ready"])
    if not worker["ready"]:
        status["reason"] = "dedicated_worker_not_heartbeat_ready"
    return status
