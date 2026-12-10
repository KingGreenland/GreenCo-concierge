"""Clone Matrix archive lifecycle.

The Matrix remains the authoritative catalog. This module archives approved,
rights-cleared document bodies and chunk payloads; it never deletes or overwrites source rows.
All database writes are guarded by the existing Clone identity/isolation gate.
"""
from __future__ import annotations

import json
import os
import tempfile
import uuid
from pathlib import Path
from typing import Callable

import database
from greenco_librarian_archive import pack_archive, read_archive_member, unpack_archive

ROOT = Path(__file__).resolve().parent
MAX_BATCH_MEMBERS = 100
MAX_BATCH_BYTES = 100 * 1024 * 1024
MAX_ESTIMATED_BATCH_BYTES = 90 * 1024 * 1024
MAX_MEMBER_BYTES = 20 * 1024 * 1024

CANDIDATE_SQL = """
SELECT d.document_id::text AS document_id, s.source_id::text AS source_id,
       d.content_sha256 AS version_id, d.title, d.document_status,
       COALESCE(octet_length(d.content_text),0)
         + COALESCE(SUM(octet_length(c.chunk_text)),0) AS size_bytes
FROM knowledge_documents d
JOIN knowledge_sources s ON s.source_id=d.source_id
LEFT JOIN knowledge_chunks c ON c.document_id=d.document_id
WHERE d.document_status IN ('active','superseded')
  AND s.review_status='approved'
  AND s.license_status IN ('approved_storage','public_domain','internal')
  AND (%s::uuid[] IS NULL OR d.document_id=ANY(%s::uuid[]))
  AND NOT EXISTS (
      SELECT 1 FROM knowledge_archive_members m
      JOIN knowledge_archives a ON a.archive_id=m.archive_id
      WHERE m.document_id=d.document_id AND m.version_id=d.content_sha256
        AND a.archive_status IN ('verified','active','restore_tested')
  )
GROUP BY d.document_id,s.source_id,d.content_sha256,d.title,d.document_status,d.content_text
HAVING COALESCE(octet_length(d.content_text),0)
         + COALESCE(SUM(octet_length(c.chunk_text)),0) <= %s
ORDER BY size_bytes DESC,d.document_id
LIMIT %s
"""


def _configured_external_root(env_name: str) -> Path:
    configured = os.environ.get(env_name, "").strip()
    if not configured:
        raise RuntimeError(env_name + " is not configured.")
    root = Path(configured)
    if not root.is_absolute():
        raise RuntimeError(env_name + " must be an absolute persistent-storage path.")
    preliminary = root.resolve(strict=False)
    try:
        preliminary.relative_to(ROOT)
    except ValueError:
        pass
    else:
        raise RuntimeError("Persistent archive/restore storage must be outside the application source tree.")
    root.mkdir(parents=True, exist_ok=True)
    resolved = root.resolve(strict=True)
    try:
        resolved.relative_to(ROOT)
    except ValueError:
        return resolved
    raise RuntimeError("Persistent archive/restore storage must be outside the application source tree.")


def _archive_root() -> Path:
    return _configured_external_root("GREENCO_CLONE_ARCHIVE_ROOT")


def _restore_root() -> Path:
    return _configured_external_root("GREENCO_CLONE_RESTORE_ROOT")


def _validated_archive_path(stored_path: str) -> Path:
    root = _archive_root()
    original = Path(stored_path)
    if original.is_symlink():
        raise RuntimeError("Matrix archive path must not be a symbolic link.")
    path = original.resolve(strict=True)
    try:
        path.relative_to(root)
    except ValueError:
        raise RuntimeError("Matrix archive path is outside the configured archive storage root.") from None
    if not path.is_file() or path.is_symlink():
        raise RuntimeError("Matrix archive path is not a regular file.")
    return path


def _normalize_document_ids(document_ids: list[str] | None) -> list[str] | None:
    if document_ids is None:
        return None
    if not isinstance(document_ids, list) or not 1 <= len(document_ids) <= MAX_BATCH_MEMBERS:
        raise ValueError("document_ids must be a list of 1 to 100 document UUIDs.")
    normalized = []
    for value in document_ids:
        try:
            item = str(uuid.UUID(value))
        except (ValueError, TypeError, AttributeError):
            raise ValueError("document_ids must contain valid UUIDs.") from None
        if item not in normalized:
            normalized.append(item)
    return normalized


def _select_bounded(rows: list[dict], *, max_members: int, max_bytes: int) -> list[dict]:
    selected, total = [], 0
    for row in rows:
        size = int(row["size_bytes"])
        if size <= 0 or size > MAX_MEMBER_BYTES:
            continue
        if len(selected) >= max_members or total + size > max_bytes:
            continue
        selected.append(row)
        total += size
    return selected


def preview_archive_candidates(*, limit: int = 100, document_ids: list[str] | None = None) -> dict:
    """Read-only preview; it does not create archives or change Matrix state."""
    if isinstance(limit, bool) or not isinstance(limit, int) or not 1 <= limit <= MAX_BATCH_MEMBERS:
        raise ValueError("limit must be from 1 to 100.")
    document_ids = _normalize_document_ids(document_ids)
    import greenco_knowledge_matrix as matrix
    matrix.require_clone_owner()
    with database.matrix_archive_read_only_connection() as conn:
        rows = conn.execute(
            CANDIDATE_SQL,
            (document_ids, document_ids, MAX_MEMBER_BYTES - 1024 * 1024, limit),
        ).fetchall()
        totals = conn.execute(
            """SELECT COUNT(*) AS indexed_files, COALESCE(SUM(size_bytes),0) AS indexed_bytes
               FROM knowledge_file_registry WHERE file_status='indexed'"""
        ).fetchone()
        archive_totals = conn.execute(
            """SELECT COUNT(*) AS archives,
                      COALESCE(SUM(uncompressed_bytes),0) AS archived_uncompressed_bytes,
                      COALESCE(SUM(encrypted_bytes),0) AS archived_encrypted_bytes
               FROM knowledge_archives WHERE archive_status IN ('verified','active','restore_tested')"""
        ).fetchone()
    selected = _select_bounded([dict(r) for r in rows], max_members=limit, max_bytes=MAX_ESTIMATED_BATCH_BYTES)
    return {
        "read_only": True,
        "candidate_count": len(selected),
        "candidate_bytes": sum(int(row["size_bytes"]) for row in selected),
        "indexed_files": int(totals["indexed_files"]),
        "indexed_bytes": int(totals["indexed_bytes"]),
        "archives": int(archive_totals["archives"]),
        "archived_uncompressed_bytes": int(archive_totals["archived_uncompressed_bytes"]),
        "archived_encrypted_bytes": int(archive_totals["archived_encrypted_bytes"]),
        "candidates": [
            {"title": row["title"], "document_id": row["document_id"],
             "source_id": row["source_id"], "version_id": row["version_id"],
             "estimated_database_bytes": int(row["size_bytes"])}
            for row in selected
        ],
        "source_files_preserved": True,
        "deletion_performed": False,
    }


def create_approved_archive(*, approved_by: str, approval_ref: str,
                            key_provider: Callable[[], tuple[bytes, str]],
                            limit: int = 100, document_ids: list[str] | None = None) -> dict:
    """Archive an owner-approved bounded batch; source files are never removed.

    key_provider must return (32-byte AES key, managed key reference). Key material
    is used only in memory and is never written to the database or manifest.
    """
    import greenco_knowledge_matrix as matrix
    matrix.require_clone_owner()
    if not isinstance(approved_by, str) or not approved_by.strip() or len(approved_by) > 160:
        raise ValueError("approved_by is required.")
    try:
        approval_ref = str(uuid.UUID(approval_ref))
    except (ValueError, TypeError, AttributeError):
        raise ValueError("A valid approved work-order UUID is required.") from None
    if isinstance(limit, bool) or not isinstance(limit, int) or not 1 <= limit <= MAX_BATCH_MEMBERS:
        raise ValueError("limit must be from 1 to 100.")
    if not callable(key_provider):
        raise ValueError("A managed key provider is required.")
    document_ids = _normalize_document_ids(document_ids)

    root = _archive_root()
    archive_id = str(uuid.uuid4())
    key = b""
    key_ref = ""
    archive_path = root / (archive_id + ".gca")
    published = False
    try:
        with database.connection() as conn:
            approval = conn.execute(
                """SELECT approval_id FROM concierge_work_order_approval_audit
                   WHERE work_order_id=%s::uuid AND approved_by=%s AND action='approved'
                   LIMIT 1""", (approval_ref, approved_by.strip())
            ).fetchone()
            if not approval:
                raise PermissionError("Archive creation requires a matching owner-approved work order.")
            rows = conn.execute(
                CANDIDATE_SQL,
                (document_ids, document_ids, MAX_MEMBER_BYTES - 1024 * 1024, limit),
            ).fetchall()
            selected = _select_bounded([dict(row) for row in rows],
                                       max_members=limit, max_bytes=MAX_ESTIMATED_BATCH_BYTES)
            if not selected:
                raise RuntimeError("No approved, indexed archive candidates are available.")
            key, key_ref = key_provider()
            if not isinstance(key, bytes) or len(key) != 32:
                raise ValueError("Managed key provider did not return a valid AES-256 key.")
            if not isinstance(key_ref, str) or not key_ref.strip():
                raise ValueError("Managed key reference is required.")
            descriptors = []
            with tempfile.TemporaryDirectory(prefix="greenco-matrix-archive-stage-") as stage_name:
                stage_root = Path(stage_name)
                for row in selected:
                    document = conn.execute(
                        """SELECT document_id::text AS document_id,source_id::text AS source_id,
                                  title,language_code,content_sha256,content_chars,document_status,
                                  content_text,metadata
                           FROM knowledge_documents WHERE document_id=%s::uuid""",
                        (row["document_id"],),
                    ).fetchone()
                    chunks = conn.execute(
                        """SELECT chunk_id::text AS chunk_id,chunk_index,chunk_text,token_count,content_sha256
                           FROM knowledge_chunks WHERE document_id=%s::uuid ORDER BY chunk_index""",
                        (row["document_id"],),
                    ).fetchall()
                    if not document:
                        raise RuntimeError("Matrix document disappeared during archive staging.")
                    package = {
                        "package_format": "greenco-matrix-document",
                        "package_version": 1,
                        "document": dict(document),
                        "chunks": [dict(chunk) for chunk in chunks],
                    }
                    member_path = "documents/" + row["document_id"] + "/" + row["version_id"] + ".json"
                    output = stage_root.joinpath(*Path(member_path).parts)
                    output.parent.mkdir(parents=True, exist_ok=True)
                    output.write_text(json.dumps(package, ensure_ascii=False, sort_keys=True,
                                                 separators=(",", ":")), encoding="utf-8")
                    descriptors.append({
                        "path": member_path, "document_id": row["document_id"],
                        "version_id": row["version_id"], "source_id": row["source_id"],
                        "retention_class": "knowledge",
                    })
                packed = pack_archive(
                    source_root=stage_root, members=descriptors, output_path=archive_path,
                    key=key, key_ref=key_ref, archive_id=archive_id,
                )
            published = True
            # Re-open the published envelope and verify every member before catalog registration.
            for item in packed["manifest"]["members"]:
                verified_bytes = read_archive_member(
                    archive_path=archive_path, member_path=item["path"], key=key
                )
                if len(verified_bytes) != item["size"] or __import__("hashlib").sha256(verified_bytes).hexdigest() != item["sha256"]:
                    raise RuntimeError("Published archive member failed post-pack verification.")
            conn.execute(
                """INSERT INTO knowledge_archives
                   (archive_id, archive_path, archive_sha256, compression_format,
                    encryption_format, key_ref, archive_status, member_count,
                    uncompressed_bytes, encrypted_bytes, created_by, approval_ref, verified_at)
                   VALUES (%s::uuid,%s,%s,'ZIP_DEFLATED','AES-256-GCM',%s,
                           'verified',%s,%s,%s,%s,%s::uuid,NOW())""",
                (archive_id, str(archive_path), packed["archive_sha256"], key_ref,
                 packed["member_count"], packed["uncompressed_bytes"],
                 packed["encrypted_bytes"], approved_by.strip(), approval_ref),
            )
            for item in packed["manifest"]["members"]:
                conn.execute(
                    """INSERT INTO knowledge_archive_members
                       (archive_id, document_id, source_id, version_id, member_path,
                        content_sha256, size_bytes, retention_class)
                       VALUES (%s::uuid,%s::uuid,%s::uuid,%s,%s,%s,%s,%s)""",
                    (archive_id, item["document_id"], item["source_id"], item["version_id"],
                     item["path"], item["sha256"], item["size"], item["retention_class"]),
                )
            conn.execute(
                """INSERT INTO knowledge_maintenance_events
                   (event_type,severity,object_ref,details)
                   VALUES ('knowledge_archive_created','info',%s,%s::jsonb)""",
                (archive_id, __import__("json").dumps({
                    "member_count": packed["member_count"],
                    "uncompressed_bytes": packed["uncompressed_bytes"],
                    "encrypted_bytes": packed["encrypted_bytes"],
                    "archive_sha256": packed["archive_sha256"],
                    "source_files_preserved": True,
                    "approval_ref": approval_ref,
                })),
            )
        return {
            "verified": True, "archive_id": archive_id, "archive_sha256": packed["archive_sha256"],
            "member_count": packed["member_count"], "uncompressed_bytes": packed["uncompressed_bytes"],
            "encrypted_bytes": packed["encrypted_bytes"], "key_ref": key_ref,
            "source_files_preserved": True, "deletion_performed": False,
        }
    except Exception:
        if published:
            try:
                archive_path.unlink(missing_ok=True)
            except OSError:
                pass
        raise
    finally:
        key = b""


def retrieve_member(*, archive_id: str, member_path: str,
                    key_provider: Callable[[str], bytes]) -> bytes:
    """Authorize against the Matrix catalog, then authenticate and verify archive bytes."""
    import greenco_knowledge_matrix as matrix
    matrix.require_clone_owner()
    try:
        archive_id = str(uuid.UUID(archive_id))
    except (ValueError, TypeError, AttributeError):
        raise ValueError("Invalid archive ID.") from None
    with database.matrix_archive_read_only_connection() as conn:
        row = conn.execute(
            """SELECT a.archive_path,a.key_ref,a.archive_status,m.document_id::text AS document_id,
                      d.document_status,s.review_status,s.license_status
               FROM knowledge_archives a
               JOIN knowledge_archive_members m ON m.archive_id=a.archive_id
               JOIN knowledge_documents d ON d.document_id=m.document_id
               JOIN knowledge_sources s ON s.source_id=m.source_id
               WHERE a.archive_id=%s::uuid AND m.member_path=%s""",
            (archive_id, member_path),
        ).fetchone()
    if not row or row["archive_status"] not in {"verified", "active", "restore_tested"}:
        raise PermissionError("Archive member is not available through the active Matrix catalog.")
    if row["document_status"] not in {"active", "superseded"} or row["review_status"] != "approved" or row["license_status"] not in {"approved_storage", "public_domain", "internal"}:
        raise PermissionError("Matrix source or rights policy does not permit this retrieval.")
    archive_path = _validated_archive_path(row["archive_path"])
    key = key_provider(row["key_ref"])
    if not isinstance(key, bytes) or len(key) != 32:
        raise RuntimeError("Managed key provider returned an invalid key.")
    try:
        return read_archive_member(archive_path=archive_path, member_path=member_path, key=key)
    finally:
        key = b""


def storage_report() -> dict:
    """Return Matrix file/archive byte totals without modifying records."""
    import greenco_knowledge_matrix as matrix
    matrix.require_clone_owner()
    with database.matrix_archive_read_only_connection() as conn:
        files = conn.execute(
            """SELECT COUNT(*) AS file_count, COALESCE(SUM(size_bytes),0) AS file_bytes,
                      COUNT(*) FILTER (WHERE file_status='duplicate') AS duplicate_count
               FROM knowledge_file_registry"""
        ).fetchone()
        matrix_data = conn.execute(
            """SELECT COUNT(*) AS document_count,
                      COALESCE(SUM(octet_length(d.content_text)),0) AS document_text_bytes,
                      (SELECT COALESCE(SUM(octet_length(c.chunk_text)),0) FROM knowledge_chunks c) AS chunk_text_bytes
               FROM knowledge_documents d"""
        ).fetchone()
        archives = conn.execute(
            """SELECT COUNT(*) AS archive_count,
                      COALESCE(SUM(uncompressed_bytes),0) AS archived_uncompressed_bytes,
                      COALESCE(SUM(encrypted_bytes),0) AS archived_encrypted_bytes
               FROM knowledge_archives WHERE archive_status IN ('verified','active','restore_tested')"""
        ).fetchone()
    return {
        "read_only": True, "file_count": int(files["file_count"]),
        "file_bytes": int(files["file_bytes"]), "duplicate_count": int(files["duplicate_count"]),
        "matrix_document_count": int(matrix_data["document_count"]),
        "matrix_document_text_bytes": int(matrix_data["document_text_bytes"]),
        "matrix_chunk_text_bytes": int(matrix_data["chunk_text_bytes"]),
        "matrix_text_bytes": int(matrix_data["document_text_bytes"]) + int(matrix_data["chunk_text_bytes"]),
        "archive_count": int(archives["archive_count"]),
        "archived_uncompressed_bytes": int(archives["archived_uncompressed_bytes"]),
        "archived_encrypted_bytes": int(archives["archived_encrypted_bytes"]),
        "source_files_deleted": False, "matrix_rows_compacted": False,
        "storage_reclamation_status": "not_yet_enabled; archive copies are retained alongside live Matrix text",
    }


def restore_archive_to_new_directory(*, archive_id: str, approved_by: str,
                                     approval_ref: str,
                                     key_provider: Callable[[str], bytes]) -> dict:
    """Owner-approved integrity restore to a fresh, non-overwriting directory."""
    import json
    import uuid as uuid_module
    import greenco_knowledge_matrix as matrix
    matrix.require_clone_owner()
    try:
        archive_id = str(uuid_module.UUID(archive_id))
        approval_ref = str(uuid_module.UUID(approval_ref))
    except (ValueError, TypeError, AttributeError):
        raise ValueError("Valid archive and approval UUIDs are required.") from None
    if not isinstance(approved_by, str) or not approved_by.strip() or len(approved_by) > 160:
        raise ValueError("approved_by is required.")
    with database.connection() as conn:
        approval = conn.execute(
            """SELECT approval_id FROM concierge_work_order_approval_audit
               WHERE work_order_id=%s::uuid AND approved_by=%s AND action='approved' LIMIT 1""",
            (approval_ref, approved_by.strip()),
        ).fetchone()
        if not approval:
            raise PermissionError("Archive restore requires a matching owner-approved work order.")
        row = conn.execute(
            """SELECT archive_path,key_ref,archive_status FROM knowledge_archives
               WHERE archive_id=%s::uuid""", (archive_id,)
        ).fetchone()
        if not row or row["archive_status"] not in {"verified", "active", "restore_tested"}:
            raise PermissionError("Archive is not eligible for restore.")
    archive_path = _validated_archive_path(row["archive_path"])
    key = key_provider(row["key_ref"])
    if not isinstance(key, bytes) or len(key) != 32:
        raise RuntimeError("Managed key provider returned an invalid key.")
    destination = _restore_root() / (archive_id + "-" + str(uuid_module.uuid4()))
    try:
        restored = unpack_archive(archive_path=archive_path, destination=destination, key=key)
    finally:
        key = b""
    with database.connection() as conn:
        conn.execute(
            "UPDATE knowledge_archives SET archive_status='restore_tested',verified_at=NOW() WHERE archive_id=%s::uuid",
            (archive_id,),
        )
        conn.execute(
            """INSERT INTO knowledge_maintenance_events(event_type,severity,object_ref,details)
               VALUES('knowledge_archive_restore_tested','info',%s,%s::jsonb)""",
            (archive_id, json.dumps({
                "destination": str(destination), "member_count": restored["member_count"],
                "total_uncompressed_bytes": restored["total_uncompressed_bytes"],
                "verified": restored["verified"], "approval_ref": approval_ref,
                "source_files_preserved": True,
            })),
        )
    return {
        "verified": restored["verified"], "archive_id": archive_id,
        "restore_directory": str(destination), "member_count": restored["member_count"],
        "total_uncompressed_bytes": restored["total_uncompressed_bytes"],
        "source_files_preserved": True,
    }


def retrieve_document_version(*, document_id: str, version_id: str,
                              key_provider: Callable[[str], bytes]) -> dict:
    """Retrieve a complete archived Matrix document and its ordered chunks on demand."""
    try:
        document_id = str(uuid.UUID(document_id))
    except (ValueError, TypeError, AttributeError):
        raise ValueError("Invalid document ID.") from None
    if not isinstance(version_id, str) or len(version_id) != 64 or any(
        char not in "0123456789abcdef" for char in version_id.lower()
    ):
        raise ValueError("version_id must be a SHA-256 hex digest.")
    version_id = version_id.lower()
    import greenco_knowledge_matrix as matrix
    matrix.require_clone_owner()
    with database.matrix_archive_read_only_connection() as conn:
        rows = conn.execute(
            """SELECT a.archive_id::text AS archive_id,m.member_path
               FROM knowledge_archive_members m
               JOIN knowledge_archives a ON a.archive_id=m.archive_id
               JOIN knowledge_documents d ON d.document_id=m.document_id
               JOIN knowledge_sources s ON s.source_id=m.source_id
               WHERE m.document_id=%s::uuid AND m.version_id=%s
                 AND a.archive_status IN ('verified','active','restore_tested')
                 AND d.document_status IN ('active','superseded')
                 AND s.review_status='approved'
                 AND s.license_status IN ('approved_storage','public_domain','internal')
               ORDER BY a.created_at DESC""",
            (document_id, version_id),
        ).fetchall()
    for row in rows:
        raw = retrieve_member(
            archive_id=row["archive_id"], member_path=row["member_path"],
            key_provider=key_provider,
        )
        try:
            package = json.loads(raw.decode("utf-8"))
        except (UnicodeDecodeError, ValueError):
            continue
        if not isinstance(package, dict):
            continue
        document = package.get("document")
        if (package.get("package_format") == "greenco-matrix-document"
                and package.get("package_version") == 1
                and isinstance(document, dict)
                and document.get("document_id") == document_id
                and str(document.get("content_sha256", "")).strip() == version_id
                and isinstance(package.get("chunks"), list)):
            return package
    raise LookupError("No verified, rights-cleared archive contains this Matrix document version.")
