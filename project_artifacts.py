"""Versioned, tenant-scoped project artifact storage.

Artifacts are private downloads only. They are never executed, rendered inline,
indexed for AI, or released to production by this module.
"""
from __future__ import annotations

import uuid

import database
import member_accounts
import member_projects
import project_files
import file_scanner


MAX_ARTIFACTS_PER_PROJECT = 100
MAX_PROJECT_ARTIFACT_BYTES = 50 * 1024 * 1024
MAX_MEMBER_ARTIFACT_BYTES = 100 * 1024 * 1024


def initialize():
    member_accounts.initialize()
    member_projects.initialize()
    with database.connection() as conn:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS member_project_artifacts (
                artifact_id UUID PRIMARY KEY,
                member_id UUID NOT NULL REFERENCES member_accounts(member_id) ON DELETE CASCADE,
                project_id UUID NOT NULL REFERENCES member_projects(project_id) ON DELETE CASCADE,
                filename VARCHAR(255) NOT NULL,
                relative_path VARCHAR(255) NOT NULL,
                artifact_type VARCHAR(24) NOT NULL
                    CHECK (artifact_type IN ('code', 'cad', 'image', 'document', 'data', 'other')),
                content_type VARCHAR(128) NOT NULL,
                size_bytes BIGINT NOT NULL CHECK (size_bytes > 0),
                sha256 CHAR(64) NOT NULL,
                version INTEGER NOT NULL CHECK (version > 0),
                status VARCHAR(16) NOT NULL DEFAULT 'draft'
                    CHECK (status IN ('draft', 'validated', 'approved', 'delivered', 'rejected')),
                source VARCHAR(16) NOT NULL DEFAULT 'user'
                    CHECK (source IN ('user', 'assistant', 'tool')),
                security_status VARCHAR(16) NOT NULL DEFAULT 'unscanned'
                    CHECK (security_status IN ('unscanned', 'clean', 'rejected')),
                content BYTEA NOT NULL,
                created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
                updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
                UNIQUE(member_id, project_id, relative_path, version)
            )
        """)
        conn.execute("CREATE INDEX IF NOT EXISTS member_project_artifacts_owner_idx ON member_project_artifacts(member_id, project_id, created_at DESC)")
        conn.execute("ALTER TABLE member_project_artifacts ADD COLUMN IF NOT EXISTS scan_attempts INTEGER NOT NULL DEFAULT 0")
        conn.execute("ALTER TABLE member_project_artifacts ADD COLUMN IF NOT EXISTS scan_claimed_at TIMESTAMPTZ")
        conn.execute("ALTER TABLE member_project_artifacts ADD COLUMN IF NOT EXISTS scan_error TEXT")
        conn.execute("ALTER TABLE member_project_artifacts ADD COLUMN IF NOT EXISTS scanner_version VARCHAR(120)")
        conn.execute("ALTER TABLE member_project_artifacts ADD COLUMN IF NOT EXISTS scanned_at TIMESTAMPTZ")
        conn.execute("CREATE INDEX IF NOT EXISTS member_project_artifacts_scan_queue_idx ON member_project_artifacts(security_status, scan_claimed_at, created_at)")
        conn.execute("CREATE INDEX IF NOT EXISTS member_project_artifacts_path_idx ON member_project_artifacts(member_id, project_id, relative_path, version DESC)")


def _artifact_type(extension):
    if extension in (".py", ".js", ".ts", ".jsx", ".tsx", ".c", ".h", ".cpp", ".java", ".go", ".rs"):
        return "code"
    if extension in (".dxf", ".stl", ".step", ".stp", ".obj", ".mtl", ".scad", ".gcode"):
        return "cad"
    if extension in (".png", ".jpg", ".jpeg", ".gif", ".webp"):
        return "image"
    if extension in (".pdf", ".docx", ".xlsx", ".pptx", ".txt", ".md", ".html", ".css", ".svg"):
        return "document"
    if extension in (".csv", ".json", ".yaml", ".yml", ".toml", ".xml"):
        return "data"
    return "other"


def _artifact_dict(row, include_content=False):
    if row is None:
        return None
    result = dict(row)
    for key in ("artifact_id", "member_id", "project_id"):
        if key in result:
            result[key] = str(result[key])
    if not include_content:
        result.pop("content", None)
    else:
        result["content"] = bytes(result["content"])
    result["ai_access"] = False
    result["executable"] = False
    result["inline_preview"] = False
    return result


def create_artifact(member_id, project_id, filename, data, source="user"):
    if source not in ("user", "assistant", "tool"):
        raise ValueError("The artifact source is invalid.")
    try:
        member_id = str(uuid.UUID(str(member_id)))
        project_id = str(uuid.UUID(str(project_id)))
    except (ValueError, TypeError, AttributeError) as exc:
        raise ValueError("The project or member reference is invalid.") from exc
    metadata, data = project_files.validate_upload(filename, data)
    initialize()
    artifact_id = uuid.uuid4()
    artifact_type = _artifact_type(metadata["extension"])
    with database.connection() as conn:
        project = conn.execute("""
            SELECT project_id FROM member_projects
            WHERE member_id=%s::uuid AND project_id=%s::uuid FOR UPDATE
        """, (member_id, project_id)).fetchone()
        if project is None:
            return None
        project_usage = conn.execute("""
            SELECT COUNT(*) AS artifact_count, COALESCE(SUM(size_bytes), 0) AS total_bytes
            FROM member_project_artifacts WHERE member_id=%s::uuid AND project_id=%s::uuid
        """, (member_id, project_id)).fetchone()
        if project_usage["artifact_count"] >= MAX_ARTIFACTS_PER_PROJECT:
            raise project_files.ProjectFileError("This project has reached its 100-artifact limit.")
        if project_usage["total_bytes"] + metadata["size_bytes"] > MAX_PROJECT_ARTIFACT_BYTES:
            raise project_files.ProjectFileError("This project has reached its 50 MB artifact limit.")
        member_usage = conn.execute("""
            SELECT COALESCE(SUM(size_bytes), 0) AS total_bytes
            FROM member_project_artifacts WHERE member_id=%s::uuid
        """, (member_id,)).fetchone()
        if member_usage["total_bytes"] + metadata["size_bytes"] > MAX_MEMBER_ARTIFACT_BYTES:
            raise project_files.ProjectFileError("Your account has reached its 100 MB artifact limit.")
        version_row = conn.execute("""
            SELECT COALESCE(MAX(version), 0) AS latest_version
            FROM member_project_artifacts
            WHERE member_id=%s::uuid AND project_id=%s::uuid AND relative_path=%s
        """, (member_id, project_id, metadata["original_filename"])).fetchone()
        version = int(version_row["latest_version"]) + 1
        row = conn.execute("""
            INSERT INTO member_project_artifacts(
                artifact_id, member_id, project_id, filename, relative_path,
                artifact_type, content_type, size_bytes, sha256, version,
                status, source, security_status, content
            ) VALUES (
                %s::uuid, %s::uuid, %s::uuid, %s, %s, %s, %s, %s, %s,
                %s, 'draft', %s, 'unscanned', %s
            )
            RETURNING artifact_id, member_id, project_id, filename, relative_path,
                      artifact_type, content_type, size_bytes, sha256, version,
                      status, source, security_status, scan_attempts, scan_error, scanner_version, scanned_at, created_at, updated_at
        """, (
            artifact_id, member_id, project_id, metadata["original_filename"],
            metadata["original_filename"], artifact_type, metadata["content_type"],
            metadata["size_bytes"], metadata["sha256"], version, source, data,
        )).fetchone()
        conn.execute("""
            INSERT INTO member_project_events(project_id, member_id, event_type, note)
            VALUES (%s::uuid, %s::uuid, 'artifact_created', %s)
        """, (project_id, member_id, "Created draft artifact: " + metadata["original_filename"][:300]))
    result = _artifact_dict(row)
    result["ai_access"] = False
    return result


def list_artifacts(member_id, project_id):
    try:
        member_id = str(uuid.UUID(str(member_id)))
        project_id = str(uuid.UUID(str(project_id)))
    except (ValueError, TypeError, AttributeError) as exc:
        raise ValueError("The project or member reference is invalid.") from exc
    initialize()
    with database.connection() as conn:
        owner = conn.execute("""
            SELECT project_id FROM member_projects
            WHERE member_id=%s::uuid AND project_id=%s::uuid
        """, (member_id, project_id)).fetchone()
        if owner is None:
            return None
        rows = conn.execute("""
            SELECT artifact_id, member_id, project_id, filename, relative_path,
                   artifact_type, content_type, size_bytes, sha256, version,
                   status, source, security_status, scan_attempts, scan_error, scanner_version, scanned_at, created_at, updated_at
            FROM member_project_artifacts
            WHERE member_id=%s::uuid AND project_id=%s::uuid
            ORDER BY relative_path ASC, version DESC
        """, (member_id, project_id)).fetchall()
    return [_artifact_dict(row) for row in rows]


def get_artifact(member_id, project_id, artifact_id):
    try:
        member_id = str(uuid.UUID(str(member_id)))
        project_id = str(uuid.UUID(str(project_id)))
        artifact_id = str(uuid.UUID(str(artifact_id)))
    except (ValueError, TypeError, AttributeError) as exc:
        raise ValueError("The project or artifact reference is invalid.") from exc
    initialize()
    with database.connection() as conn:
        row = conn.execute("""
            SELECT artifact_id, member_id, project_id, filename, relative_path,
                   artifact_type, content_type, size_bytes, sha256, version,
                   status, source, security_status, scan_attempts, scan_error, scanner_version, scanned_at, content, created_at, updated_at
            FROM member_project_artifacts
            WHERE member_id=%s::uuid AND project_id=%s::uuid AND artifact_id=%s::uuid
        """, (member_id, project_id, artifact_id)).fetchone()
    if row is None or row["security_status"] == "rejected":
        return None
    return _artifact_dict(row, include_content=True)


def claim_scan_batch(limit=10):
    """Claim a bounded batch of unscanned artifacts using expiring leases."""
    if not isinstance(limit, int) or isinstance(limit, bool):
        limit = 10
    limit = max(1, min(limit, 20))
    initialize()
    with database.connection() as conn:
        rows = conn.execute("""
            WITH candidates AS (
                SELECT artifact_id FROM member_project_artifacts
                WHERE security_status='unscanned' AND scan_attempts < 3
                  AND (scan_claimed_at IS NULL OR scan_claimed_at < NOW() - INTERVAL '10 minutes')
                ORDER BY created_at, artifact_id
                LIMIT %s
                FOR UPDATE SKIP LOCKED
            )
            UPDATE member_project_artifacts AS artifacts
            SET scan_claimed_at=NOW(), scan_attempts=artifacts.scan_attempts + 1,
                scan_error=NULL
            FROM candidates
            WHERE artifacts.artifact_id=candidates.artifact_id
            RETURNING artifacts.artifact_id, artifacts.project_id,
                      artifacts.member_id, artifacts.content
        """, (limit,)).fetchall()
    return [{
        "artifact_id": str(row["artifact_id"]),
        "project_id": str(row["project_id"]),
        "member_id": str(row["member_id"]),
        "content": bytes(row["content"]),
    } for row in rows]


def record_scan_result(artifact_id, status, scanner_version=None, error_summary=None):
    """Record a scanner verdict; scanner failures always leave the artifact unscanned."""
    if status not in ("clean", "rejected", "unscanned"):
        raise ValueError("Unsupported artifact security scan result.")
    if scanner_version is not None:
        scanner_version = str(scanner_version)[:120]
    if error_summary is not None:
        import re
        error_summary = re.sub(r"[\\x00-\\x1f\\x7f]", " ", str(error_summary))[:500]
    try:
        artifact_id = str(uuid.UUID(str(artifact_id)))
    except (ValueError, TypeError, AttributeError) as exc:
        raise ValueError("Invalid artifact reference.") from exc
    with database.connection() as conn:
        row = conn.execute("""
            UPDATE member_project_artifacts
            SET security_status=%s, scan_claimed_at=NULL, scanner_version=%s,
                scan_error=%s,
                scanned_at=CASE WHEN %s IN ('clean', 'rejected') THEN NOW() ELSE NULL END,
                updated_at=NOW()
            WHERE artifact_id=%s::uuid AND security_status='unscanned'
              AND scan_claimed_at IS NOT NULL
            RETURNING project_id, member_id, filename
        """, (status, scanner_version, error_summary, status, artifact_id)).fetchone()
        if row is None:
            return False
        conn.execute("""
            INSERT INTO member_project_events(project_id, member_id, event_type, note)
            VALUES (%s::uuid, %s::uuid, %s, %s)
        """, (
            row["project_id"], row["member_id"], "artifact_scan_" + status,
            "Artifact security scan result: " + status + ": " + row["filename"][:200],
        ))
    return True


def set_artifact_status(member_id, project_id, artifact_id, status, member_approved=False):
    if status not in ("approved", "delivered", "rejected") or member_approved is not True:
        raise PermissionError("A member must explicitly approve this artifact status change.")
    try:
        member_id = str(uuid.UUID(str(member_id)))
        project_id = str(uuid.UUID(str(project_id)))
        artifact_id = str(uuid.UUID(str(artifact_id)))
    except (ValueError, TypeError, AttributeError) as exc:
        raise ValueError("The project or artifact reference is invalid.") from exc
    initialize()
    with database.connection() as conn:
        row = conn.execute("""
            SELECT filename, status, security_status FROM member_project_artifacts
            WHERE member_id=%s::uuid AND project_id=%s::uuid AND artifact_id=%s::uuid
            FOR UPDATE
        """, (member_id, project_id, artifact_id)).fetchone()
        if row is None:
            return False
        current = row["status"]
        allowed = (
            (status == "approved" and current in ("draft", "validated") and row["security_status"] == "clean")
            or (status == "delivered" and current == "approved")
            or (status == "rejected" and current in ("draft", "validated", "approved"))
        )
        if not allowed:
            raise ValueError("That artifact status transition is not allowed.")
        conn.execute("""
            UPDATE member_project_artifacts SET status=%s, updated_at=NOW()
            WHERE member_id=%s::uuid AND project_id=%s::uuid AND artifact_id=%s::uuid
        """, (status, member_id, project_id, artifact_id))
        conn.execute("""
            INSERT INTO member_project_events(project_id, member_id, event_type, note)
            VALUES (%s::uuid, %s::uuid, %s, %s)
        """, (
            project_id, member_id,
            "artifact_" + status,
            "Member marked artifact " + status + ": " + row["filename"][:300],
        ))
    return True


def delete_artifact(member_id, project_id, artifact_id):
    try:
        member_id = str(uuid.UUID(str(member_id)))
        project_id = str(uuid.UUID(str(project_id)))
        artifact_id = str(uuid.UUID(str(artifact_id)))
    except (ValueError, TypeError, AttributeError) as exc:
        raise ValueError("The project or artifact reference is invalid.") from exc
    initialize()
    with database.connection() as conn:
        row = conn.execute("""
            DELETE FROM member_project_artifacts
            WHERE member_id=%s::uuid AND project_id=%s::uuid AND artifact_id=%s::uuid
              AND status IN ('draft', 'rejected')
            RETURNING filename
        """, (member_id, project_id, artifact_id)).fetchone()
        if row is None:
            return False
        conn.execute("""
            INSERT INTO member_project_events(project_id, member_id, event_type, note)
            VALUES (%s::uuid, %s::uuid, 'artifact_deleted', %s)
        """, (project_id, member_id, "Deleted draft artifact: " + row["filename"][:300]))
    return True


def capability_status():
    return {
        "private_versioned_artifacts": bool(database.database_url()),
        "storage": "private_postgresql_bytea",
        "max_file_bytes": project_files.MAX_FILE_BYTES,
        "max_project_bytes": MAX_PROJECT_ARTIFACT_BYTES,
        "max_member_bytes": MAX_MEMBER_ARTIFACT_BYTES,
        "max_artifacts_per_project": MAX_ARTIFACTS_PER_PROJECT,
        "version_history": True,
        "member_approval_required_for_approval_or_delivery": True,
        "security_scan_configured": file_scanner.capability_status()["configured"],\n        "security_scan_engine": "ClamAV" if project_files.file_scanner.capability_status()["configured"] else None,\n        "security_scan_fail_closed": True,
        "ai_access": False,
        "inline_preview": False,
        "file_execution": False,
        "public_urls": False,
    }
