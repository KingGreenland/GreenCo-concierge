"""Tenant-scoped durable metadata for isolated sandbox execution jobs.

Source code and stdout/stderr are deliberately not persisted here. The database
stores ownership, source hash, lifecycle state, provider resource ID and cleanup
evidence only.
"""
from __future__ import annotations

import re
import uuid

import database

JOB_STATUSES = {
    "queued", "running", "completed", "failed", "timeout", "unknown",
    "cleanup_unconfirmed", "rejected",
}
TERMINAL_STATUSES = {
    "completed", "failed", "timeout", "unknown", "cleanup_unconfirmed", "rejected",
}


class SandboxJobError(ValueError):
    pass


def initialize():
    with database.connection() as conn:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS member_sandbox_jobs (
                job_id UUID PRIMARY KEY,
                member_id UUID NOT NULL REFERENCES member_accounts(member_id) ON DELETE CASCADE,
                project_id UUID NOT NULL REFERENCES member_projects(project_id) ON DELETE CASCADE,
                source_file_id UUID NOT NULL REFERENCES member_project_files(file_id) ON DELETE RESTRICT,
                source_sha256 CHAR(64) NOT NULL,
                language VARCHAR(20) NOT NULL CHECK (language = 'python'),
                status VARCHAR(32) NOT NULL CHECK (status IN (
                    'queued', 'running', 'completed', 'failed', 'timeout',
                    'unknown', 'cleanup_unconfirmed', 'rejected'
                )),
                sandbox_id VARCHAR(120),
                exit_code INTEGER,
                cleanup_confirmed BOOLEAN NOT NULL DEFAULT FALSE,
                error_code VARCHAR(80),
                created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
                started_at TIMESTAMPTZ,
                finished_at TIMESTAMPTZ,
                updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
            )
        """)
        conn.execute("""
            CREATE INDEX IF NOT EXISTS member_sandbox_jobs_owner_idx
            ON member_sandbox_jobs(member_id, project_id, created_at DESC)
        """)
        conn.execute("""
            CREATE INDEX IF NOT EXISTS member_sandbox_jobs_recovery_idx
            ON member_sandbox_jobs(status, updated_at)
        """)


def create_job(member_id, project_id, source_file_id):
    try:
        member_id = str(uuid.UUID(str(member_id)))
        project_id = str(uuid.UUID(str(project_id)))
        source_file_id = str(uuid.UUID(str(source_file_id)))
    except (ValueError, TypeError, AttributeError) as exc:
        raise SandboxJobError("The member, project or source file reference is invalid.") from exc

    job_id = str(uuid.uuid4())
    with database.connection() as conn:
        source = conn.execute("""
            SELECT p.status AS project_status, f.extension, f.scan_status, f.sha256
            FROM member_projects p
            JOIN member_project_files f
              ON f.project_id=p.project_id AND f.member_id=p.member_id
            WHERE p.member_id=%s::uuid AND p.project_id=%s::uuid
              AND f.file_id=%s::uuid
            FOR UPDATE OF p, f
        """, (member_id, project_id, source_file_id)).fetchone()
        if source is None:
            return None
        if source["project_status"] not in {"approved", "building", "testing"}:
            raise SandboxJobError("The project must be approved before code execution.")
        if source["scan_status"] != "clean":
            raise SandboxJobError("Only files with a completed clean malware scan can be executed.")
        if source["extension"] != ".py":
            raise SandboxJobError("Only Python source files can be executed in this stage.")
        conn.execute("""
            INSERT INTO member_sandbox_jobs(
                job_id, member_id, project_id, source_file_id,
                source_sha256, language, status
            ) VALUES (%s::uuid, %s::uuid, %s::uuid, %s::uuid, %s, 'python', 'queued')
        """, (job_id, member_id, project_id, source_file_id, source["sha256"]))
        conn.execute("""
            INSERT INTO member_project_events(project_id, member_id, event_type, note)
            VALUES (%s::uuid, %s::uuid, 'sandbox_job_queued', 'Member requested isolated Python execution')
        """, (project_id, member_id))
    return get_job(member_id, project_id, job_id)


def update_job(member_id, project_id, job_id, *, status, sandbox_id=None,
               exit_code=None, cleanup_confirmed=False, error_code=None):
    if status not in JOB_STATUSES:
        raise SandboxJobError("Unsupported sandbox job status.")
    try:
        member_id = str(uuid.UUID(str(member_id)))
        project_id = str(uuid.UUID(str(project_id)))
        job_id = str(uuid.UUID(str(job_id)))
    except (ValueError, TypeError, AttributeError) as exc:
        raise SandboxJobError("The job reference is invalid.") from exc
    sandbox_id = str(sandbox_id)[:120] if sandbox_id else None
    if error_code is not None:
        error_code = re.sub(r"[^a-zA-Z0-9_.-]", "", str(error_code))[:80] or None
    with database.connection() as conn:
        row = conn.execute("""
            UPDATE member_sandbox_jobs
            SET status=%s, sandbox_id=COALESCE(%s, sandbox_id),
                exit_code=%s, cleanup_confirmed=%s, error_code=%s,
                started_at=CASE WHEN %s='running' THEN COALESCE(started_at, NOW()) ELSE started_at END,
                finished_at=CASE WHEN %s = ANY(%s) THEN NOW() ELSE finished_at END,
                updated_at=NOW()
            WHERE job_id=%s::uuid AND member_id=%s::uuid AND project_id=%s::uuid
            RETURNING job_id
        """, (status, sandbox_id, exit_code, cleanup_confirmed, error_code,
              status, status, list(TERMINAL_STATUSES), job_id, member_id, project_id)).fetchone()
        if row is None:
            return None
        conn.execute("""
            INSERT INTO member_project_events(project_id, member_id, event_type, note)
            VALUES (%s::uuid, %s::uuid, %s, %s)
        """, (project_id, member_id, "sandbox_job_" + status,
              "Isolated execution job status: " + status))
    return get_job(member_id, project_id, job_id)


def get_job(member_id, project_id, job_id):
    try:
        member_id = str(uuid.UUID(str(member_id)))
        project_id = str(uuid.UUID(str(project_id)))
        job_id = str(uuid.UUID(str(job_id)))
    except (ValueError, TypeError, AttributeError):
        return None
    with database.connection() as conn:
        row = conn.execute("""
            SELECT job_id, member_id, project_id, source_file_id, source_sha256,
                   language, status, sandbox_id, exit_code, cleanup_confirmed,
                   error_code, created_at, started_at, finished_at, updated_at
            FROM member_sandbox_jobs
            WHERE member_id=%s::uuid AND project_id=%s::uuid AND job_id=%s::uuid
        """, (member_id, project_id, job_id)).fetchone()
    if row is None:
        return None
    result = dict(row)
    for key in ("job_id", "member_id", "project_id", "source_file_id"):
        result[key] = str(result[key])
    return result


def list_jobs(member_id, project_id, limit=20):
    try:
        member_id = str(uuid.UUID(str(member_id)))
        project_id = str(uuid.UUID(str(project_id)))
    except (ValueError, TypeError, AttributeError):
        return None
    if not isinstance(limit, int) or isinstance(limit, bool):
        limit = 20
    limit = max(1, min(limit, 50))
    with database.connection() as conn:
        owner = conn.execute("""
            SELECT project_id FROM member_projects
            WHERE member_id=%s::uuid AND project_id=%s::uuid
        """, (member_id, project_id)).fetchone()
        if owner is None:
            return None
        rows = conn.execute("""
            SELECT job_id, member_id, project_id, source_file_id, source_sha256,
                   language, status, sandbox_id, exit_code, cleanup_confirmed,
                   error_code, created_at, started_at, finished_at, updated_at
            FROM member_sandbox_jobs
            WHERE member_id=%s::uuid AND project_id=%s::uuid
            ORDER BY created_at DESC LIMIT %s
        """, (member_id, project_id, limit)).fetchall()
    result = []
    for row in rows:
        item = dict(row)
        for key in ("job_id", "member_id", "project_id", "source_file_id"):
            item[key] = str(item[key])
        result.append(item)
    return result


def capability_status():
    return {
        "durable_job_metadata": bool(database.database_url()),
        "member_project_scoped": True,
        "source_code_persisted": False,
        "stdout_stderr_persisted": False,
        "source_file_must_be_clean_scanned": True,
        "project_approval_required": True,
        "idempotency": False,
        "background_queue": False,
        "cancellation": False,
    }
