"""Encrypted, tenant-isolated member artifact storage.

Uploads are scanned before encryption or persistence. The scanner and encryption
key are mandatory; failure is closed. Artifacts are immutable versions identified
by UUID and are never executed or served inline.
"""
from __future__ import annotations

import base64
import hashlib
import os
import uuid
from cryptography.fernet import Fernet, InvalidToken

import database
import artifact_security

MAX_ARTIFACT_BYTES = artifact_security.MAX_ARTIFACT_BYTES
MAX_VERSIONS_PER_FILE = 100
MAX_ARTIFACTS_PER_MEMBER = 100
MAX_MEMBER_ARTIFACT_BYTES = 100 * 1024 * 1024
SUPPORTED_MEMBER_TYPES = {
    "application/pdf", "image/jpeg", "image/png", "image/gif",
    "image/webp", "text/plain", "message/rfc822",
}


class MemberArtifactError(ValueError):
    """Invalid member artifact request."""


class ArtifactEncryptionUnavailable(RuntimeError):
    """The dedicated member artifact encryption key is unavailable."""


class ArtifactIntegrityError(RuntimeError):
    """Stored ciphertext or metadata failed integrity verification."""


def _member_id(value):
    try:
        return str(uuid.UUID(str(value)))
    except (ValueError, TypeError, AttributeError):
        raise MemberArtifactError("A valid signed-in member is required.") from None


def _fernet():
    key = os.environ.get("MEMBER_ARTIFACT_ENCRYPTION_KEY", "").strip()
    if not key:
        raise ArtifactEncryptionUnavailable(
            "Member artifact encryption is not configured; uploads remain blocked."
        )
    try:
        return Fernet(key.encode("ascii"))
    except (ValueError, UnicodeEncodeError):
        raise ArtifactEncryptionUnavailable(
            "Member artifact encryption key is invalid; uploads remain blocked."
        ) from None


def decode_content(value):
    if not isinstance(value, str) or not value:
        raise MemberArtifactError("Artifact content must be base64 text.")
    if len(value) > ((MAX_ARTIFACT_BYTES + 2) // 3) * 4:
        raise MemberArtifactError("Artifact exceeds the upload size limit.")
    try:
        raw = base64.b64decode(value, validate=True)
    except (ValueError, base64.binascii.Error):
        raise MemberArtifactError("Artifact content is not valid base64.") from None
    if not raw or len(raw) > MAX_ARTIFACT_BYTES:
        raise MemberArtifactError("Artifact is empty or exceeds the upload size limit.")
    return raw


def initialize():
    with database.connection() as conn:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS member_artifacts (
                artifact_id UUID PRIMARY KEY,
                member_id UUID NOT NULL REFERENCES member_accounts(member_id) ON DELETE CASCADE,
                filename VARCHAR(180) NOT NULL,
                filename_key VARCHAR(180) NOT NULL,
                version_number INTEGER NOT NULL CHECK (version_number > 0),
                media_type VARCHAR(120) NOT NULL,
                byte_length BIGINT NOT NULL CHECK (byte_length > 0),
                sha256 CHAR(64) NOT NULL,
                scan_status VARCHAR(16) NOT NULL CHECK (scan_status = 'clean'),
                encrypted_content BYTEA NOT NULL,
                created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
                UNIQUE(member_id, filename_key, version_number)
            )
        """)
        conn.execute("""
            CREATE INDEX IF NOT EXISTS member_artifacts_owner_created_idx
            ON member_artifacts(member_id, created_at DESC)
        """)
        conn.execute("""
            CREATE INDEX IF NOT EXISTS member_artifacts_version_idx
            ON member_artifacts(member_id, filename_key, version_number DESC)
        """)
        conn.execute("""
            CREATE TABLE IF NOT EXISTS member_artifact_audit (
                event_id BIGSERIAL PRIMARY KEY,
                member_id UUID NOT NULL REFERENCES member_accounts(member_id) ON DELETE CASCADE,
                artifact_id UUID NOT NULL,
                filename VARCHAR(180) NOT NULL,
                version_number INTEGER NOT NULL,
                action VARCHAR(24) NOT NULL CHECK (action IN ('uploaded', 'deleted')),
                created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
            )
        """)
        conn.execute("""
            CREATE INDEX IF NOT EXISTS member_artifact_audit_owner_created_idx
            ON member_artifact_audit(member_id, created_at DESC)
        """)


def _metadata(row):
    return {
        "artifact_id": str(row["artifact_id"]),
        "filename": row["filename"],
        "version_number": int(row["version_number"]),
        "media_type": row["media_type"],
        "byte_length": int(row["byte_length"]),
        "sha256": row["sha256"].strip(),
        "scan_status": row["scan_status"],
        "created_at": row["created_at"],
    }


def create_artifact(member_id, filename, media_type, data):
    owner = _member_id(member_id)
    encryptor = _fernet()
    if not isinstance(media_type, str) or media_type.strip().lower() not in SUPPORTED_MEMBER_TYPES:
        raise MemberArtifactError("This member file type is not supported.")
    inspected = artifact_security.inspect_upload(filename, media_type, data)
    encrypted = encryptor.encrypt(data)
    filename_key = inspected["filename"].casefold()
    if len(filename_key) > 180:
        raise MemberArtifactError("Normalized filename is too long.")
    artifact_id = str(uuid.uuid4())
    with database.connection() as conn:
        # Serialize quota and version assignment for this member before checking usage.
        conn.execute("SELECT pg_advisory_xact_lock(hashtextextended(%s, 0))", (owner,))
        lock_key = owner + ":" + filename_key
        conn.execute("SELECT pg_advisory_xact_lock(hashtextextended(%s, 0))", (lock_key,))
        usage = conn.execute("""
            SELECT COUNT(*) AS artifact_count, COALESCE(SUM(byte_length), 0) AS total_bytes
            FROM member_artifacts WHERE member_id=%s
        """, (owner,)).fetchone()
        if int(usage["artifact_count"]) >= MAX_ARTIFACTS_PER_MEMBER:
            raise MemberArtifactError("This member account has reached its file version limit.")
        if int(usage["total_bytes"]) + inspected["byte_length"] > MAX_MEMBER_ARTIFACT_BYTES:
            raise MemberArtifactError("This member account has reached its 100 MiB file storage limit.")
        row = conn.execute("""
            SELECT COALESCE(MAX(version_number), 0) AS latest
            FROM member_artifacts
            WHERE member_id=%s AND filename_key=%s
        """, (owner, filename_key)).fetchone()
        version = int(row["latest"]) + 1
        if version > MAX_VERSIONS_PER_FILE:
            raise MemberArtifactError("This file has reached its retained version limit.")
        stored = conn.execute("""
            INSERT INTO member_artifacts(
                artifact_id, member_id, filename, filename_key, version_number,
                media_type, byte_length, sha256, scan_status, encrypted_content
            ) VALUES (%s,%s,%s,%s,%s,%s,%s,%s,'clean',%s)
            RETURNING artifact_id, filename, version_number, media_type,
                      byte_length, sha256, scan_status, created_at
        """, (
            artifact_id, owner, inspected["filename"], filename_key, version,
            inspected["media_type"], inspected["byte_length"], inspected["sha256"], encrypted,
        )).fetchone()
        # The artifact and its audit event are committed in the same transaction.
        conn.execute("""
            INSERT INTO member_artifact_audit(member_id, artifact_id, filename, version_number, action)
            VALUES (%s,%s,%s,%s,'uploaded')
        """, (owner, artifact_id, inspected["filename"], version))
    return _metadata(stored)


def list_artifacts(member_id):
    owner = _member_id(member_id)
    with database.connection() as conn:
        rows = conn.execute("""
            SELECT artifact_id, filename, version_number, media_type, byte_length,
                   sha256, scan_status, created_at
            FROM member_artifacts
            WHERE member_id=%s
            ORDER BY created_at DESC, filename_key, version_number DESC
            LIMIT 500
        """, (owner,)).fetchall()
    return [_metadata(row) for row in rows]


def get_artifact(member_id, artifact_id):
    owner = _member_id(member_id)
    try:
        identifier = str(uuid.UUID(str(artifact_id)))
    except (ValueError, TypeError, AttributeError):
        raise MemberArtifactError("Artifact identifier is invalid.") from None
    with database.connection() as conn:
        row = conn.execute("""
            SELECT artifact_id, filename, version_number, media_type, byte_length,
                   sha256, scan_status, created_at, encrypted_content
            FROM member_artifacts WHERE member_id=%s AND artifact_id=%s
        """, (owner, identifier)).fetchone()
    if row is None:
        return None
    try:
        raw = _fernet().decrypt(bytes(row["encrypted_content"]))
    except (InvalidToken, TypeError, ValueError):
        raise ArtifactIntegrityError("Stored artifact could not be decrypted.") from None
    digest = hashlib.sha256(raw).hexdigest()
    if len(raw) != int(row["byte_length"]) or digest != row["sha256"].strip():
        raise ArtifactIntegrityError("Stored artifact failed its integrity check.")
    return {"metadata": _metadata(row), "content": raw}


def delete_artifact(member_id, artifact_id):
    owner = _member_id(member_id)
    try:
        identifier = str(uuid.UUID(str(artifact_id)))
    except (ValueError, TypeError, AttributeError):
        raise MemberArtifactError("Artifact identifier is invalid.") from None
    with database.connection() as conn:
        row = conn.execute("""
            DELETE FROM member_artifacts
            WHERE member_id=%s AND artifact_id=%s
            RETURNING artifact_id, filename, version_number
        """, (owner, identifier)).fetchone()
        if row:
            conn.execute("""
                INSERT INTO member_artifact_audit(member_id, artifact_id, filename, version_number, action)
                VALUES (%s,%s,%s,%s,'deleted')
            """, (owner, row["artifact_id"], row["filename"], row["version_number"]))
    return str(row["artifact_id"]) if row else None


def list_artifact_events(member_id):
    owner = _member_id(member_id)
    with database.connection() as conn:
        rows = conn.execute("""
            SELECT artifact_id, filename, version_number, action, created_at
            FROM member_artifact_audit
            WHERE member_id=%s
            ORDER BY created_at DESC, event_id DESC
            LIMIT 500
        """, (owner,)).fetchall()
    return [{
        "artifact_id": str(row["artifact_id"]),
        "filename": row["filename"],
        "version_number": int(row["version_number"]),
        "action": row["action"],
        "created_at": row["created_at"],
    } for row in rows]
