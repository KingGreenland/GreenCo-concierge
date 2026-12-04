"""Private, quarantined project-file storage and validation.

Uploads are stored as PostgreSQL BYTEA records scoped to the authenticated member
and project. No uploaded content is executed, rendered inline, sent to third parties,
or exposed to AI agents. Every new file remains quarantined until a scanner/reviewer
is explicitly integrated.
"""
from __future__ import annotations

import hashlib
from email import policy
from email.parser import BytesParser
import io
import json
import re
import unicodedata
import uuid
import zipfile

import database
import file_scanner
import clamd_scanner

MAX_FILE_BYTES = 10 * 1024 * 1024
MAX_PROJECT_BYTES = 30 * 1024 * 1024
MAX_MEMBER_BYTES = 100 * 1024 * 1024
MAX_FILES_PER_PROJECT = 30
MAX_ARCHIVE_ENTRIES = 1000
MAX_ARCHIVE_UNCOMPRESSED_BYTES = 30 * 1024 * 1024

# These are stored as inert attachments. Allowing source-code extensions never
# authorizes execution or import by the application.
TEXT_TYPES = {
    ".txt": "text/plain", ".md": "text/markdown", ".csv": "text/csv",
    ".json": "application/json", ".yaml": "text/yaml", ".yml": "text/yaml",
    ".py": "text/plain", ".js": "text/plain", ".html": "text/plain",
    ".css": "text/plain", ".xml": "text/plain", ".dxf": "text/plain",
    ".step": "text/plain", ".stp": "text/plain", ".obj": "text/plain",
    ".mtl": "text/plain",
}
BINARY_TYPES = {
    ".png": "image/png", ".jpg": "image/jpeg", ".jpeg": "image/jpeg",
    ".gif": "image/gif", ".webp": "image/webp", ".pdf": "application/pdf",
    ".stl": "model/stl",
    ".heic": "image/heic", ".heif": "image/heif", ".avif": "image/avif",
    ".mp4": "video/mp4", ".mov": "video/quicktime", ".webm": "video/webm",
    ".mp3": "audio/mpeg", ".wav": "audio/wav", ".m4a": "audio/mp4",
    ".docx": "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
    ".xlsx": "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
    ".pptx": "application/vnd.openxmlformats-officedocument.presentationml.presentation",
}
ALLOWED_EXTENSIONS = frozenset(TEXT_TYPES) | frozenset(BINARY_TYPES)
OFFICE_REQUIRED_ENTRIES = {
    ".docx": "word/document.xml",
    ".xlsx": "xl/workbook.xml",
    ".pptx": "ppt/presentation.xml",
}


class ProjectFileError(ValueError):
    pass


def initialize():
    with database.connection() as conn:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS member_project_files (
                file_id UUID PRIMARY KEY,
                project_id UUID NOT NULL REFERENCES member_projects(project_id) ON DELETE CASCADE,
                member_id UUID NOT NULL REFERENCES member_accounts(member_id) ON DELETE CASCADE,
                original_filename VARCHAR(255) NOT NULL,
                extension VARCHAR(16) NOT NULL,
                content_type VARCHAR(128) NOT NULL,
                size_bytes BIGINT NOT NULL CHECK (size_bytes > 0),
                sha256 CHAR(64) NOT NULL,
                scan_status VARCHAR(24) NOT NULL DEFAULT 'quarantined',
                scan_attempts INTEGER NOT NULL DEFAULT 0,
                scan_claimed_at TIMESTAMPTZ,
                scan_error TEXT,
                scanner_version VARCHAR(120),
                scanned_at TIMESTAMPTZ,
                content BYTEA NOT NULL,
                created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
            )
        """)
        conn.execute("ALTER TABLE member_project_files ADD COLUMN IF NOT EXISTS scan_attempts INTEGER NOT NULL DEFAULT 0")
        conn.execute("ALTER TABLE member_project_files ADD COLUMN IF NOT EXISTS scan_claimed_at TIMESTAMPTZ")
        conn.execute("ALTER TABLE member_project_files ADD COLUMN IF NOT EXISTS scan_error TEXT")
        conn.execute("ALTER TABLE member_project_files ADD COLUMN IF NOT EXISTS scanner_version VARCHAR(120)")
        conn.execute("ALTER TABLE member_project_files ADD COLUMN IF NOT EXISTS scanned_at TIMESTAMPTZ")
        conn.execute("CREATE INDEX IF NOT EXISTS member_project_files_owner_idx ON member_project_files(member_id, project_id, created_at DESC)")
        conn.execute("CREATE INDEX IF NOT EXISTS member_project_files_project_idx ON member_project_files(project_id, created_at DESC)")
        conn.execute("CREATE INDEX IF NOT EXISTS member_project_files_scan_queue_idx ON member_project_files(scan_status, scan_claimed_at, created_at)")
        conn.execute("""
            CREATE TABLE IF NOT EXISTS member_project_file_scan_events (
                event_id BIGSERIAL PRIMARY KEY,
                file_id UUID NOT NULL REFERENCES member_project_files(file_id) ON DELETE CASCADE,
                project_id UUID NOT NULL REFERENCES member_projects(project_id) ON DELETE CASCADE,
                member_id UUID NOT NULL REFERENCES member_accounts(member_id) ON DELETE CASCADE,
                result VARCHAR(24) NOT NULL,
                scanner_version VARCHAR(120),
                error_summary VARCHAR(500),
                created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
            )
        """)


def parse_multipart_file(content_type, body):
    """Parse one bounded multipart/form-data upload containing only a file field."""
    if not isinstance(content_type, str) or len(content_type) > 512:
        raise ProjectFileError("The upload content type is invalid.")
    if not isinstance(body, (bytes, bytearray)) or not body or len(body) > MAX_FILE_BYTES + 65536:
        raise ProjectFileError("The upload request is empty or exceeds the request size limit.")
    try:
        header = ("Content-Type: " + content_type + "\r\nMIME-Version: 1.0\r\n\r\n").encode("ascii")
        message = BytesParser(policy=policy.default).parsebytes(header + bytes(body))
    except Exception as exc:
        raise ProjectFileError("The multipart upload could not be parsed.") from exc
    if not message.is_multipart() or message.get_content_type().lower() != "multipart/form-data":
        raise ProjectFileError("Send the file as multipart form data.")
    file_parts = []
    for part in message.iter_parts():
        if part.get_content_disposition() != "form-data":
            raise ProjectFileError("The multipart upload contains an unsupported part.")
        field_name = part.get_param("name", header="content-disposition")
        if field_name != "file":
            raise ProjectFileError("Only one file field is accepted in a project upload.")
        filename = part.get_filename()
        if not filename:
            raise ProjectFileError("Choose a file to upload.")
        file_parts.append((filename, part.get_payload(decode=True), part.get_content_type()))
    if len(file_parts) != 1:
        raise ProjectFileError("Upload exactly one file at a time.")
    return file_parts[0]


def sanitize_filename(filename):
    if not isinstance(filename, str) or not filename.strip():
        raise ProjectFileError("Choose a file with a name.")
    filename = unicodedata.normalize("NFKC", filename).replace("\\", "/").rsplit("/", 1)[-1].strip()
    filename = re.sub(r"[\x00-\x1f\x7f]", "", filename)
    filename = re.sub(r"[^A-Za-z0-9._ -]", "_", filename)
    filename = re.sub(r"\s+", "_", filename).strip(" ._")
    if not filename or len(filename) > 255 or filename.startswith("."):
        raise ProjectFileError("The file name is invalid or too long.")
    if ".." in filename or "/" in filename or "\\" in filename:
        raise ProjectFileError("The file name contains an unsafe path.")
    return filename


def _validate_office_archive(data, extension):
    try:
        with zipfile.ZipFile(io.BytesIO(data)) as archive:
            entries = archive.infolist()
            if not entries or len(entries) > MAX_ARCHIVE_ENTRIES:
                raise ProjectFileError("The office document contains an unsupported number of archive entries.")
            total = 0
            names = set()
            for entry in entries:
                name = entry.filename.replace("\\", "/")
                normalized = name.rstrip("/")
                if not normalized or normalized.startswith("/") or any(part in (".", "..") for part in normalized.split("/")):
                    raise ProjectFileError("The office document contains an unsafe internal path.")
                if (entry.external_attr >> 16) & 0o170000 == 0o120000:
                    raise ProjectFileError("The office document contains an unsupported symbolic link.")
                if entry.flag_bits & 0x1:
                    raise ProjectFileError("Encrypted office documents are not accepted.")
                total += entry.file_size
                if total > MAX_ARCHIVE_UNCOMPRESSED_BYTES:
                    raise ProjectFileError("The expanded office document exceeds the safe size limit.")
                if entry.file_size and entry.compress_size == 0:
                    raise ProjectFileError("The office document has an invalid compressed entry.")
                if entry.compress_size and entry.file_size / entry.compress_size > 100:
                    raise ProjectFileError("The office document has an unsafe compression ratio.")
                names.add(name)
            if OFFICE_REQUIRED_ENTRIES[extension] not in names:
                raise ProjectFileError("The file does not contain the expected office document structure.")
            if any(name.lower().endswith(("vbaproject.bin", ".xlsm")) for name in names):
                raise ProjectFileError("Macro-enabled office documents are not accepted.")
    except zipfile.BadZipFile as exc:
        raise ProjectFileError("The office document is not a valid Open XML archive.") from exc


def validate_upload(filename, data, declared_content_type=None):
    safe_name = sanitize_filename(filename)
    extension = "." + safe_name.rsplit(".", 1)[-1].lower() if "." in safe_name else ""
    if extension not in ALLOWED_EXTENSIONS:
        raise ProjectFileError("This file type is not supported. Choose an image, PDF, office document, text/code file or common CAD file.")
    if not isinstance(data, (bytes, bytearray)):
        raise ProjectFileError("The uploaded file could not be read.")
    data = bytes(data)
    if not data:
        raise ProjectFileError("The selected file is empty.")
    if len(data) > MAX_FILE_BYTES:
        raise ProjectFileError("Each file must be 10 MB or smaller.")

    if extension in TEXT_TYPES:
        try:
            text = data.decode("utf-8-sig")
        except UnicodeDecodeError as exc:
            raise ProjectFileError("This file must contain valid UTF-8 text.") from exc
        if "\x00" in text:
            raise ProjectFileError("Binary content is not accepted for this text file type.")
        if extension == ".json":
            try:
                json.loads(text)
            except json.JSONDecodeError as exc:
                raise ProjectFileError("The JSON file is not valid JSON.") from exc
        if extension in (".step", ".stp") and not text.lstrip("\ufeff\r\n ").upper().startswith("ISO-10303-21;"):
            raise ProjectFileError("The STEP file does not have a valid ISO-10303-21 header.")
        if extension == ".dxf" and not re.search(r"(?m)^\s*0\s*\r?\nSECTION\s*$", text, re.IGNORECASE):
            raise ProjectFileError("The DXF file does not contain a recognizable section header.")
        content_type = TEXT_TYPES[extension]
    elif extension == ".png":
        if not data.startswith(b"\x89PNG\r\n\x1a\n"):
            raise ProjectFileError("The file contents do not match a PNG image.")
        content_type = BINARY_TYPES[extension]
    elif extension in (".jpg", ".jpeg"):
        if not data.startswith(b"\xff\xd8\xff") or not data.endswith(b"\xff\xd9"):
            raise ProjectFileError("The file contents do not match a JPEG image.")
        content_type = BINARY_TYPES[extension]
    elif extension == ".gif":
        if not data.startswith((b"GIF87a", b"GIF89a")):
            raise ProjectFileError("The file contents do not match a GIF image.")
        content_type = BINARY_TYPES[extension]
    elif extension == ".webp":
        if len(data) < 12 or data[:4] != b"RIFF" or data[8:12] != b"WEBP":
            raise ProjectFileError("The file contents do not match a WebP image.")
        content_type = BINARY_TYPES[extension]
    elif extension == ".pdf":
        if not data.startswith(b"%PDF-"):
            raise ProjectFileError("The file contents do not match a PDF document.")
        content_type = BINARY_TYPES[extension]
    elif extension in OFFICE_REQUIRED_ENTRIES:
        _validate_office_archive(data, extension)
        content_type = BINARY_TYPES[extension]
    elif extension == ".stl":
        if len(data) < 15:
            raise ProjectFileError("The STL file is too small to be a valid model.")
        is_ascii = data.lstrip().lower().startswith(b"solid") and b"endsolid" in data[-256:].lower()
        is_binary = len(data) >= 84 and 84 + int.from_bytes(data[80:84], "little") * 50 == len(data)
        if not (is_ascii or is_binary):
            raise ProjectFileError("The file contents do not match an ASCII or binary STL model.")
        content_type = BINARY_TYPES[extension]
    elif extension in (".heic", ".heif", ".avif", ".mp4", ".mov", ".m4a"):
        if len(data) < 12 or data[4:8] != b"ftyp":
            raise ProjectFileError("The file does not contain a recognized ISO base media header.")
        brand = data[8:12].lower()
        allowed_brands = {
            ".heic": (b"heic", b"heix", b"hevc", b"hevx", b"mif1", b"msf1"),
            ".heif": (b"heic", b"heix", b"hevc", b"hevx", b"mif1", b"msf1"),
            ".avif": (b"avif", b"avis"),
            ".mp4": (b"isom", b"iso2", b"mp41", b"mp42", b"avc1", b"m4v "),
            ".mov": (b"qt  ",),
            ".m4a": (b"m4a ", b"mp42", b"isom"),
        }[extension]
        if brand not in allowed_brands:
            raise ProjectFileError("The file brand does not match its selected media type.")
        content_type = BINARY_TYPES[extension]
    elif extension == ".webm":
        if not data.startswith(b"\x1a\x45\xdf\xa3"):
            raise ProjectFileError("The file contents do not match a WebM media container.")
        content_type = BINARY_TYPES[extension]
    elif extension == ".mp3":
        frame_sync = len(data) >= 2 and data[0] == 0xff and (data[1] & 0xe0) == 0xe0
        if not (data.startswith(b"ID3") or frame_sync):
            raise ProjectFileError("The file contents do not match an MP3 audio stream.")
        content_type = BINARY_TYPES[extension]
    elif extension == ".wav":
        if len(data) < 12 or data[:4] != b"RIFF" or data[8:12] != b"WAVE":
            raise ProjectFileError("The file contents do not match a WAV audio container.")
        content_type = BINARY_TYPES[extension]
    else:
        raise ProjectFileError("This file type is not supported.")

    # Client MIME types are deliberately ignored; server-detected content type is authoritative.
    return {
        "original_filename": safe_name,
        "extension": extension,
        "content_type": content_type,
        "size_bytes": len(data),
        "sha256": hashlib.sha256(data).hexdigest(),
        "scan_status": "quarantined",
        "ai_access": False,
    }, data


def _metadata(row):
    if row is None:
        return None
    result = dict(row)
    for key in ("file_id", "project_id", "member_id"):
        if key in result:
            result[key] = str(result[key])
    result.pop("content", None)
    return result


def store_file(member_id, project_id, filename, data, declared_content_type=None):
    try:
        project_id = str(uuid.UUID(str(project_id)))
        member_id = str(uuid.UUID(str(member_id)))
    except (ValueError, TypeError, AttributeError) as exc:
        raise ProjectFileError("The project or member reference is invalid.") from exc
    metadata, data = validate_upload(filename, data, declared_content_type)
    scan = file_scanner.scan_bytes(data)
    metadata["scan_status"] = scan["status"]
    metadata["scan_engine"] = scan["engine"]
    metadata["scan_detail"] = scan["detail"]
    file_id = uuid.uuid4()
    with database.connection() as conn:
        member = conn.execute("""
            SELECT member_id FROM member_accounts WHERE member_id=%s::uuid FOR UPDATE
        """, (member_id,)).fetchone()
        if member is None:
            return None
        project = conn.execute("""
            SELECT project_id FROM member_projects
            WHERE member_id=%s::uuid AND project_id=%s::uuid FOR UPDATE
        """, (member_id, project_id)).fetchone()
        if project is None:
            return None
        project_usage = conn.execute("""
            SELECT COUNT(*) AS file_count, COALESCE(SUM(size_bytes), 0) AS total_bytes
            FROM member_project_files WHERE member_id=%s::uuid AND project_id=%s::uuid
        """, (member_id, project_id)).fetchone()
        if project_usage["file_count"] >= MAX_FILES_PER_PROJECT:
            raise ProjectFileError("This project has reached its 30-file limit.")
        if project_usage["total_bytes"] + metadata["size_bytes"] > MAX_PROJECT_BYTES:
            raise ProjectFileError("This project has reached its 30 MB attachment limit.")
        member_usage = conn.execute("""
            SELECT COALESCE(SUM(size_bytes), 0) AS total_bytes
            FROM member_project_files WHERE member_id=%s::uuid
        """, (member_id,)).fetchone()
        if member_usage["total_bytes"] + metadata["size_bytes"] > MAX_MEMBER_BYTES:
            raise ProjectFileError("Your account has reached its 100 MB total attachment limit.")
        row = conn.execute("""
            INSERT INTO member_project_files(
                file_id, project_id, member_id, original_filename, extension,
                content_type, size_bytes, sha256, scan_status, scan_engine, scan_detail, content
            ) VALUES (%s::uuid, %s::uuid, %s::uuid, %s, %s, %s, %s, %s, %s, %s, %s, %s)
            RETURNING file_id, project_id, member_id, original_filename, extension,
                      content_type, size_bytes, sha256, scan_status, scan_engine, scan_detail, created_at
        """, (file_id, project_id, member_id, metadata["original_filename"],
              metadata["extension"], metadata["content_type"], metadata["size_bytes"],
              metadata["sha256"], metadata["scan_status"], metadata["scan_engine"],
              metadata["scan_detail"], data)).fetchone()
        conn.execute("""
            INSERT INTO member_project_events(project_id, member_id, event_type, note)
            VALUES (%s::uuid, %s::uuid, 'file_uploaded', %s)
        """, (project_id, member_id, "Attachment uploaded: " + metadata["original_filename"]))
    result = _metadata(row)
    result["ai_access"] = False
    return result


def list_files(member_id, project_id):
    try:
        project_id = str(uuid.UUID(str(project_id)))
        member_id = str(uuid.UUID(str(member_id)))
    except (ValueError, TypeError, AttributeError) as exc:
        raise ProjectFileError("The project or member reference is invalid.") from exc
    with database.connection() as conn:
        owner = conn.execute("""
            SELECT project_id FROM member_projects
            WHERE member_id=%s::uuid AND project_id=%s::uuid
        """, (member_id, project_id)).fetchone()
        if owner is None:
            return None
        rows = conn.execute("""
            SELECT file_id, project_id, member_id, original_filename, extension,
                   content_type, size_bytes, sha256, scan_status, scan_engine, scan_detail, created_at
            FROM member_project_files
            WHERE member_id=%s::uuid AND project_id=%s::uuid
            ORDER BY created_at DESC
        """, (member_id, project_id)).fetchall()
    return [_metadata(row) for row in rows]


def get_file(member_id, project_id, file_id):
    try:
        project_id = str(uuid.UUID(str(project_id)))
        member_id = str(uuid.UUID(str(member_id)))
        file_id = str(uuid.UUID(str(file_id)))
    except (ValueError, TypeError, AttributeError) as exc:
        raise ProjectFileError("The project or file reference is invalid.") from exc
    with database.connection() as conn:
        row = conn.execute("""
            SELECT file_id, project_id, member_id, original_filename, extension,
                   content_type, size_bytes, sha256, scan_status, scan_engine, scan_detail, content, created_at
            FROM member_project_files
            WHERE member_id=%s::uuid AND project_id=%s::uuid AND file_id=%s::uuid
        """, (member_id, project_id, file_id)).fetchone()
    if row is None or row["scan_status"] == "rejected":
        return None
    result = _metadata(row)
    result["content"] = bytes(row["content"])
    return result


def delete_file(member_id, project_id, file_id):
    try:
        project_id = str(uuid.UUID(str(project_id)))
        member_id = str(uuid.UUID(str(member_id)))
        file_id = str(uuid.UUID(str(file_id)))
    except (ValueError, TypeError, AttributeError) as exc:
        raise ProjectFileError("The project or file reference is invalid.") from exc
    with database.connection() as conn:
        row = conn.execute("""
            DELETE FROM member_project_files
            WHERE member_id=%s::uuid AND project_id=%s::uuid AND file_id=%s::uuid
            RETURNING original_filename
        """, (member_id, project_id, file_id)).fetchone()
        if row is None:
            return False
        conn.execute("""
            INSERT INTO member_project_events(project_id, member_id, event_type, note)
            VALUES (%s::uuid, %s::uuid, 'file_deleted', %s)
        """, (project_id, member_id, "Attachment deleted: " + row["original_filename"]))
    return True


def claim_scan_batch(limit=10):
    """Atomically claim a bounded batch so concurrent workers do not scan the same file."""
    if not isinstance(limit, int) or isinstance(limit, bool):
        limit = 10
    limit = max(1, min(limit, 20))
    with database.connection() as conn:
        rows = conn.execute("""
            WITH candidates AS (
                SELECT file_id FROM member_project_files
                WHERE scan_status='quarantined' AND scan_attempts < 3
                  AND (scan_claimed_at IS NULL OR scan_claimed_at < NOW() - INTERVAL '10 minutes')
                ORDER BY created_at, file_id
                LIMIT %s
                FOR UPDATE SKIP LOCKED
            )
            UPDATE member_project_files AS files
            SET scan_claimed_at=NOW(), scan_attempts=files.scan_attempts + 1,
                scan_error=NULL
            FROM candidates
            WHERE files.file_id=candidates.file_id
            RETURNING files.file_id, files.project_id, files.member_id, files.content
        """, (limit,)).fetchall()
    return [{"file_id": str(row["file_id"]), "project_id": str(row["project_id"]),
             "member_id": str(row["member_id"]), "content": bytes(row["content"])} for row in rows]


def record_scan_result(file_id, status, scanner_version=None, error_summary=None):
    if status not in ("clean", "rejected", "quarantined"):
        raise ProjectFileError("Unsupported malware scan result.")
    if scanner_version is not None:
        scanner_version = str(scanner_version)[:120]
    if error_summary is not None:
        error_summary = re.sub(r"[\x00-\x1f\x7f]", " ", str(error_summary))[:500]
    try:
        file_id = str(uuid.UUID(str(file_id)))
    except (ValueError, TypeError, AttributeError) as exc:
        raise ProjectFileError("Invalid project file reference.") from exc
    with database.connection() as conn:
        row = conn.execute("""
            UPDATE member_project_files
            SET scan_status=%s, scan_claimed_at=NULL, scanner_version=%s, scan_error=%s,
                scanned_at=CASE WHEN %s IN ('clean', 'rejected') THEN NOW() ELSE NULL END
            WHERE file_id=%s::uuid AND scan_status='quarantined' AND scan_claimed_at IS NOT NULL
            RETURNING file_id, project_id, member_id
        """, (status, scanner_version, error_summary, status, file_id)).fetchone()
        if row is None:
            return False
        conn.execute("""
            INSERT INTO member_project_file_scan_events(
                file_id, project_id, member_id, result, scanner_version, error_summary
            ) VALUES (%s::uuid, %s::uuid, %s::uuid, %s, %s, %s)
        """, (row["file_id"], row["project_id"], row["member_id"], status,
              scanner_version, error_summary))
        conn.execute("""
            INSERT INTO member_project_events(project_id, member_id, event_type, note)
            VALUES (%s::uuid, %s::uuid, %s, %s)
        """, (row["project_id"], row["member_id"], "file_scan_" + status,
              "Attachment security scan result: " + status))
    return True


def get_ai_eligible_file(member_id, project_id, file_id):
    """Future agent gateway may read only files with a clean scanner verdict."""
    try:
        project_id = str(uuid.UUID(str(project_id)))
        member_id = str(uuid.UUID(str(member_id)))
        file_id = str(uuid.UUID(str(file_id)))
    except (ValueError, TypeError, AttributeError) as exc:
        raise ProjectFileError("The project or file reference is invalid.") from exc
    with database.connection() as conn:
        row = conn.execute("""
            SELECT file_id, project_id, member_id, original_filename, extension,
                   content_type, size_bytes, sha256, scan_status, content, created_at
            FROM member_project_files
            WHERE member_id=%s::uuid AND project_id=%s::uuid
              AND file_id=%s::uuid AND scan_status='clean'
        """, (member_id, project_id, file_id)).fetchone()
    if row is None:
        return None
    result = _metadata(row)
    result["content"] = bytes(row["content"])
    return result


def capability_status():
    return {
        "private_project_file_storage": bool(database.database_url()),
        "allowed_extensions": sorted(ALLOWED_EXTENSIONS),
        "max_file_bytes": MAX_FILE_BYTES,
        "max_project_bytes": MAX_PROJECT_BYTES,
        "max_member_bytes": MAX_MEMBER_BYTES,
        "storage": "private_postgresql_bytea",
        "scan_status": "quarantined_until_clean_scan",
        "ai_access": False,
        "public_file_urls": False,
        "file_execution": False,
        "external_scanner_configured": clamd_scanner.is_configured(),
        "scanner": clamd_scanner.capability_status(),
        "scan_queue": "durable_quarantined_queue",
        "ai_access_after_clean_scan": "gateway_not_yet_connected",
    }
