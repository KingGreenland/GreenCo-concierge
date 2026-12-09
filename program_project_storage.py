"""Owner-scoped durable storage for multi-file generated project versions."""
from __future__ import annotations

import hashlib
import json
import re
from pathlib import PurePosixPath
from typing import Any

import database

MAX_FILES = 80
MAX_FILE_BYTES = 1_000_000
MAX_TOTAL_BYTES = 5_000_000


class ProjectStorageError(ValueError):
    """Raised when a project artifact cannot be safely stored or retrieved."""


def ensure_schema() -> None:
    """Create the additive project-version table and indexes."""
    with database.connection() as conn:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS program_project_versions (
                artifact_id VARCHAR(36) PRIMARY KEY,
                owner_email VARCHAR(180) NOT NULL,
                project_id VARCHAR(100) NOT NULL,
                title VARCHAR(160) NOT NULL,
                version VARCHAR(40) NOT NULL,
                parent_version VARCHAR(40),
                manifest JSONB NOT NULL,
                files JSONB NOT NULL,
                source_sha256 CHAR(64) NOT NULL,
                created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
                expires_at TIMESTAMPTZ NOT NULL DEFAULT NOW() + INTERVAL '30 days',
                UNIQUE(owner_email, project_id, version)
            )
        """)
        conn.execute("""
            CREATE INDEX IF NOT EXISTS program_project_versions_owner_idx
            ON program_project_versions (owner_email, project_id, created_at DESC)
        """)
        conn.execute("""
            CREATE INDEX IF NOT EXISTS program_project_versions_expiry_idx
            ON program_project_versions (expires_at)
        """)


def _validate_files(files: Any) -> tuple[dict[str, str], str]:
    if not isinstance(files, dict) or not files or len(files) > MAX_FILES:
        raise ProjectStorageError("Project must contain between 1 and 80 files.")
    safe = {}
    total = 0
    for raw_path, source in files.items():
        if not isinstance(raw_path, str) or not isinstance(source, str):
            raise ProjectStorageError("Project paths and contents must be text.")
        if "\\" in raw_path or raw_path.startswith("/"):
            raise ProjectStorageError("Project paths must be relative POSIX paths.")
        path = PurePosixPath(raw_path)
        if str(path) != raw_path or any(part in {"", ".", ".."} for part in path.parts):
            raise ProjectStorageError("Project path traversal is not allowed.")
        try:
            encoded = source.encode("utf-8")
        except UnicodeEncodeError:
            raise ProjectStorageError("Project content must be valid UTF-8.") from None
        if len(encoded) > MAX_FILE_BYTES:
            raise ProjectStorageError("A project file exceeds the 1 MB limit.")
        total += len(encoded)
        if total > MAX_TOTAL_BYTES:
            raise ProjectStorageError("Project exceeds the 5 MB aggregate limit.")
        safe[raw_path] = source
    safe = dict(sorted(safe.items()))
    canonical = json.dumps(safe, sort_keys=True, separators=(",", ":"), ensure_ascii=False)
    return safe, hashlib.sha256(canonical.encode("utf-8")).hexdigest()


def create_project_version(data: dict[str, Any]) -> dict:
    """Persist one immutable project version; duplicate owner/project/version is rejected."""
    if not isinstance(data, dict):
        raise ProjectStorageError("Project version data must be an object.")
    for field, limit in (("artifact_id", 36), ("owner_email", 180), ("project_id", 100),
                         ("title", 160), ("version", 40)):
        value = data.get(field)
        if not isinstance(value, str) or not value.strip() or len(value) > limit:
            raise ProjectStorageError(field + " is missing or exceeds its limit.")
    if not re.fullmatch(r"[0-9a-fA-F-]{36}", data["artifact_id"]):
        raise ProjectStorageError("Artifact ID is invalid.")
    parent = data.get("parent_version")
    if parent is not None and (not isinstance(parent, str) or not parent.strip() or len(parent) > 40):
        raise ProjectStorageError("Parent version must be text or null.")
    files, digest = _validate_files(data.get("files"))
    manifest = data.get("manifest")
    if not isinstance(manifest, dict):
        raise ProjectStorageError("A version manifest is required.")
    if manifest.get("project_id") != data["project_id"] or manifest.get("version") != data["version"]:
        raise ProjectStorageError("Manifest project/version does not match the stored record.")
    entries = manifest.get("files")
    if not isinstance(entries, list) or len(entries) != len(files):
        raise ProjectStorageError("Manifest does not cover every project file.")
    indexed = {entry.get("path"): entry for entry in entries if isinstance(entry, dict)}
    if set(indexed) != set(files):
        raise ProjectStorageError("Manifest file paths do not match project contents.")
    for path, source in files.items():
        entry = indexed[path]
        if entry.get("sha256") != hashlib.sha256(source.encode("utf-8")).hexdigest():
            raise ProjectStorageError("Manifest checksum mismatch for " + path)
    if data.get("source_sha256") != digest:
        raise ProjectStorageError("Project aggregate checksum does not match its contents.")

    with database.connection() as conn:
        row = conn.execute("""
            INSERT INTO program_project_versions (
                artifact_id, owner_email, project_id, title, version, parent_version,
                manifest, files, source_sha256
            ) VALUES (%s, %s, %s, %s, %s, %s, %s::jsonb, %s::jsonb, %s)
            RETURNING artifact_id, owner_email, project_id, title, version, parent_version,
                      source_sha256, created_at, expires_at
        """, (
            data["artifact_id"], data["owner_email"], data["project_id"], data["title"],
            data["version"], parent, json.dumps(manifest), json.dumps(files), digest,
        )).fetchone()
    return row


def get_project_version(artifact_id: str, owner_email: str) -> dict | None:
    """Fetch an unexpired project version only for its authenticated owner."""
    with database.connection() as conn:
        return conn.execute("""
            SELECT artifact_id, owner_email, project_id, title, version, parent_version,
                   manifest, files, source_sha256, created_at, expires_at
            FROM program_project_versions
            WHERE artifact_id = %s AND owner_email = %s AND expires_at > NOW()
        """, (artifact_id, owner_email)).fetchone()


def list_project_versions(owner_email: str, project_id: str) -> list[dict]:
    """List immutable version metadata without returning source contents."""
    with database.connection() as conn:
        return conn.execute("""
            SELECT artifact_id, project_id, title, version, parent_version,
                   source_sha256, created_at, expires_at
            FROM program_project_versions
            WHERE owner_email = %s AND project_id = %s AND expires_at > NOW()
            ORDER BY created_at ASC, version ASC
        """, (owner_email, project_id)).fetchall()
