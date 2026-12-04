"""Member-reviewed delivery manifests and acceptance records.

A manifest describes clean-scanned project files and the evidence needed to
review a deliverable. Acceptance is not an IP clearance or production-release
authorization.
"""
from __future__ import annotations

import hashlib
import json
import re
import uuid

import database
import member_projects
import project_files

MAX_FILES = 20
MAX_LIST_ITEMS = 30
ALLOWED_ROLES = {
    "source", "editable", "design", "document", "test_report",
    "build_script", "data", "other",
}
CODE_EXTENSIONS = {".py", ".js", ".html", ".css"}


class DeliveryManifestError(ValueError):
    pass


def initialize():
    with database.connection() as conn:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS member_project_deliveries (
                delivery_id UUID PRIMARY KEY,
                member_id UUID NOT NULL REFERENCES member_accounts(member_id) ON DELETE CASCADE,
                project_id UUID NOT NULL REFERENCES member_projects(project_id) ON DELETE CASCADE,
                version VARCHAR(40) NOT NULL,
                title VARCHAR(160) NOT NULL,
                status VARCHAR(24) NOT NULL DEFAULT 'ready_for_review'
                    CHECK (status IN ('ready_for_review', 'accepted', 'rejected', 'superseded')),
                manifest JSONB NOT NULL,
                review_note VARCHAR(1000),
                created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
                updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
                reviewed_at TIMESTAMPTZ,
                UNIQUE(project_id, version)
            )
        """)
        conn.execute("""
            CREATE INDEX IF NOT EXISTS member_project_deliveries_owner_idx
            ON member_project_deliveries(member_id, project_id, created_at DESC)
        """)
        conn.execute("""
            CREATE TABLE IF NOT EXISTS member_project_delivery_files (
                delivery_id UUID NOT NULL REFERENCES member_project_deliveries(delivery_id) ON DELETE CASCADE,
                member_id UUID NOT NULL REFERENCES member_accounts(member_id) ON DELETE CASCADE,
                project_id UUID NOT NULL REFERENCES member_projects(project_id) ON DELETE CASCADE,
                file_id UUID NOT NULL REFERENCES member_project_files(file_id) ON DELETE RESTRICT,
                sha256 CHAR(64) NOT NULL,
                role VARCHAR(24) NOT NULL,
                PRIMARY KEY(delivery_id, file_id)
            )
        """)


def _text(value, field, limit, required=True):
    if not isinstance(value, str):
        raise DeliveryManifestError(f"{field} must be text.")
    value = value.strip()
    if required and not value:
        raise DeliveryManifestError(f"{field} is required.")
    if len(value) > limit or any(ord(ch) < 32 and ch not in "\n\r\t" for ch in value):
        raise DeliveryManifestError(f"{field} is too long or contains unsupported control characters.")
    return value


def _list(value, field, *, required=True):
    if not isinstance(value, list) or len(value) > MAX_LIST_ITEMS:
        raise DeliveryManifestError(f"{field} must be a list of up to {MAX_LIST_ITEMS} items.")
    if required and not value:
        raise DeliveryManifestError(f"{field} must contain at least one item.")
    return [_text(item, field + " item", 500) for item in value]


def _count(value, field):
    if not isinstance(value, int) or isinstance(value, bool) or value < 0 or value > 100000:
        raise DeliveryManifestError(f"{field} must be a non-negative integer.")
    return value


def validate_manifest(member_id, project_id, payload):
    if not isinstance(payload, dict):
        raise DeliveryManifestError("Provide a delivery manifest.")
    project = member_projects.get_project(member_id, project_id)
    if project is None:
        return None
    if project.get("status") != "review":
        raise DeliveryManifestError("A project must be in review before a delivery can be submitted.")

    title = _text(payload.get("title"), "Title", 160)
    version = _text(payload.get("version"), "Version", 40)
    if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._+-]{0,39}", version):
        raise DeliveryManifestError("Version must use letters, numbers, dots, underscores, plus signs or hyphens.")
    build_instructions = _text(payload.get("build_instructions"), "Build instructions", 8000)
    run_instructions = _text(payload.get("run_instructions"), "Run instructions", 8000)
    dependencies = _list(payload.get("dependencies", []), "Dependencies", required=False)
    licenses = _list(payload.get("licenses", []), "Licenses", required=False)
    limitations = _list(payload.get("limitations"), "Limitations")
    change_log = _list(payload.get("change_log"), "Change log")
    acceptance_criteria = _list(payload.get("acceptance_criteria"), "Acceptance criteria")

    tests = payload.get("tests")
    if not isinstance(tests, dict):
        raise DeliveryManifestError("A test report summary is required.")
    passed = _count(tests.get("passed"), "Tests passed")
    failed = _count(tests.get("failed"), "Tests failed")
    skipped = _count(tests.get("skipped", 0), "Tests skipped")
    test_summary = _text(tests.get("summary"), "Test summary", 3000)
    if failed:
        raise DeliveryManifestError("A deliverable with failing tests cannot be marked ready for review.")

    files = payload.get("files")
    if not isinstance(files, list) or not files or len(files) > MAX_FILES:
        raise DeliveryManifestError(f"Attach between 1 and {MAX_FILES} clean-scanned project files.")
    verified_files = []
    seen = set()
    contains_code = False
    has_test_report = False
    for item in files:
        if not isinstance(item, dict):
            raise DeliveryManifestError("Each deliverable file needs a file reference and role.")
        try:
            file_id = str(uuid.UUID(str(item.get("file_id"))))
        except (ValueError, TypeError, AttributeError) as exc:
            raise DeliveryManifestError("A deliverable file reference is invalid.") from exc
        if file_id in seen:
            raise DeliveryManifestError("A deliverable file may be listed only once.")
        seen.add(file_id)
        role = item.get("role")
        if role not in ALLOWED_ROLES:
            raise DeliveryManifestError("A deliverable file role is not supported.")
        stored = project_files.get_file(member_id, project_id, file_id)
        if stored is None:
            raise DeliveryManifestError("A deliverable file is missing or does not belong to this project.")
        if stored.get("scan_status") != "clean":
            raise DeliveryManifestError("Every deliverable file must have a completed clean malware scan.")
        content = stored.get("content")
        if not isinstance(content, (bytes, bytearray)):
            raise DeliveryManifestError("A deliverable file could not be verified.")
        actual_hash = hashlib.sha256(bytes(content)).hexdigest()
        if actual_hash != stored.get("sha256") or item.get("sha256") != actual_hash:
            raise DeliveryManifestError("A deliverable file hash does not match the stored file.")
        if stored.get("extension") in CODE_EXTENSIONS:
            contains_code = True
        if role == "test_report":
            has_test_report = True
        verified_files.append({
            "file_id": file_id,
            "filename": stored["original_filename"],
            "extension": stored["extension"],
            "size_bytes": stored["size_bytes"],
            "sha256": actual_hash,
            "role": role,
        })
    if not has_test_report:
        raise DeliveryManifestError("Include a clean-scanned test report file.")
    if contains_code and passed < 1:
        raise DeliveryManifestError("A software deliverable needs at least one passing test.")
    return {
        "title": title,
        "version": version,
        "build_instructions": build_instructions,
        "run_instructions": run_instructions,
        "dependencies": dependencies,
        "licenses": licenses,
        "tests": {
            "passed": passed,
            "failed": failed,
            "skipped": skipped,
            "summary": test_summary,
        },
        "limitations": limitations,
        "change_log": change_log,
        "acceptance_criteria": acceptance_criteria,
        "files": verified_files,
        "release_note": "Customer acceptance does not grant IP clearance or authorize production, publishing, vendor handoff or deployment.",
    }


def create_delivery(member_id, project_id, payload):
    manifest = validate_manifest(member_id, project_id, payload)
    if manifest is None:
        return None
    delivery_id = str(uuid.uuid4())
    with database.connection() as conn:
        project = conn.execute("""
            SELECT status FROM member_projects
            WHERE member_id=%s::uuid AND project_id=%s::uuid FOR UPDATE
        """, (member_id, project_id)).fetchone()
        if project is None:
            return None
        if project["status"] != "review":
            raise DeliveryManifestError("The project must remain in review while the delivery is recorded.")
        for item in manifest["files"]:
            stored = conn.execute("""
                SELECT scan_status, sha256 FROM member_project_files
                WHERE member_id=%s::uuid AND project_id=%s::uuid AND file_id=%s::uuid
                FOR UPDATE
            """, (member_id, project_id, item["file_id"])).fetchone()
            if stored is None or stored["scan_status"] != "clean" or stored["sha256"] != item["sha256"]:
                raise DeliveryManifestError("A deliverable file changed or is no longer clean-scanned.")
        row = conn.execute("""
            INSERT INTO member_project_deliveries(
                delivery_id, member_id, project_id, version, title, manifest
            ) VALUES (%s::uuid, %s::uuid, %s::uuid, %s, %s, %s::jsonb)
            ON CONFLICT (project_id, version) DO NOTHING
            RETURNING delivery_id
        """, (delivery_id, member_id, project_id, manifest["version"],
              manifest["title"], json.dumps(manifest))).fetchone()
        if row is None:
            raise DeliveryManifestError("That delivery version already exists for this project.")
        for item in manifest["files"]:
            conn.execute("""
                INSERT INTO member_project_delivery_files(
                    delivery_id, member_id, project_id, file_id, sha256, role
                ) VALUES (%s::uuid, %s::uuid, %s::uuid, %s::uuid, %s, %s)
            """, (delivery_id, member_id, project_id, item["file_id"],
                  item["sha256"], item["role"]))
        conn.execute("""
            INSERT INTO member_project_events(project_id, member_id, event_type, note)
            VALUES (%s::uuid, %s::uuid, 'delivery_ready_for_review', %s)
        """, (project_id, member_id, "Delivery " + manifest["version"] + " submitted for member review"))
    return get_delivery(member_id, project_id, delivery_id)


def _serialize(row):
    if row is None:
        return None
    result = dict(row)
    for key in ("delivery_id", "member_id", "project_id"):
        result[key] = str(result[key])
    if isinstance(result.get("manifest"), str):
        try:
            result["manifest"] = json.loads(result["manifest"])
        except ValueError:
            result["manifest"] = {}
    return result


def get_delivery(member_id, project_id, delivery_id):
    try:
        member_id = str(uuid.UUID(str(member_id)))
        project_id = str(uuid.UUID(str(project_id)))
        delivery_id = str(uuid.UUID(str(delivery_id)))
    except (ValueError, TypeError, AttributeError):
        return None
    with database.connection() as conn:
        row = conn.execute("""
            SELECT delivery_id, member_id, project_id, version, title, status,
                   manifest, review_note, created_at, updated_at, reviewed_at
            FROM member_project_deliveries
            WHERE member_id=%s::uuid AND project_id=%s::uuid AND delivery_id=%s::uuid
        """, (member_id, project_id, delivery_id)).fetchone()
    return _serialize(row)


def list_deliveries(member_id, project_id, limit=20):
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
            SELECT delivery_id, member_id, project_id, version, title, status,
                   manifest, review_note, created_at, updated_at, reviewed_at
            FROM member_project_deliveries
            WHERE member_id=%s::uuid AND project_id=%s::uuid
            ORDER BY created_at DESC LIMIT %s
        """, (member_id, project_id, limit)).fetchall()
    return [_serialize(row) for row in rows]


def accept_delivery(member_id, project_id, delivery_id, *, member_approved):
    if member_approved is not True:
        raise DeliveryManifestError("Explicit member acceptance is required.")
    try:
        member_id = str(uuid.UUID(str(member_id)))
        project_id = str(uuid.UUID(str(project_id)))
        delivery_id = str(uuid.UUID(str(delivery_id)))
    except (ValueError, TypeError, AttributeError) as exc:
        raise DeliveryManifestError("The delivery reference is invalid.") from exc
    with database.connection() as conn:
        project = conn.execute("""
            SELECT status FROM member_projects
            WHERE member_id=%s::uuid AND project_id=%s::uuid FOR UPDATE
        """, (member_id, project_id)).fetchone()
        if project is None:
            return None
        if project["status"] != "review":
            raise DeliveryManifestError("The project is no longer awaiting delivery acceptance.")
        delivery_record = conn.execute("""
            SELECT version, manifest FROM member_project_deliveries
            WHERE member_id=%s::uuid AND project_id=%s::uuid
              AND delivery_id=%s::uuid AND status='ready_for_review'
            FOR UPDATE
        """, (member_id, project_id, delivery_id)).fetchone()
        if delivery_record is None:
            return None
        manifest = delivery_record["manifest"]
        if isinstance(manifest, str):
            manifest = json.loads(manifest)
        for item in manifest.get("files", []):
            stored = conn.execute("""
                SELECT scan_status, sha256 FROM member_project_files
                WHERE member_id=%s::uuid AND project_id=%s::uuid AND file_id=%s::uuid
                FOR UPDATE
            """, (member_id, project_id, item["file_id"])).fetchone()
            if stored is None or stored["scan_status"] != "clean" or stored["sha256"] != item["sha256"]:
                raise DeliveryManifestError("A deliverable file is no longer clean-scanned or its hash changed.")
        delivery = conn.execute("""
            UPDATE member_project_deliveries
            SET status='accepted', updated_at=NOW(), reviewed_at=NOW()
            WHERE member_id=%s::uuid AND project_id=%s::uuid
              AND delivery_id=%s::uuid AND status='ready_for_review'
            RETURNING version
        """, (member_id, project_id, delivery_id)).fetchone()
        if delivery is None:
            return None
        conn.execute("""
            UPDATE member_projects SET status='delivered', updated_at=NOW()
            WHERE member_id=%s::uuid AND project_id=%s::uuid
        """, (member_id, project_id))
        conn.execute("""
            INSERT INTO member_project_events(project_id, member_id, event_type, from_status, to_status, note)
            VALUES (%s::uuid, %s::uuid, 'delivery_accepted', 'review', 'delivered', %s)
        """, (project_id, member_id, "Member accepted delivery version " + delivery["version"]))
    return get_delivery(member_id, project_id, delivery_id)


def reject_delivery(member_id, project_id, delivery_id, note=""):
    note = _text(note, "Review note", 1000, required=False)
    try:
        member_id = str(uuid.UUID(str(member_id)))
        project_id = str(uuid.UUID(str(project_id)))
        delivery_id = str(uuid.UUID(str(delivery_id)))
    except (ValueError, TypeError, AttributeError):
        return None
    with database.connection() as conn:
        row = conn.execute("""
            UPDATE member_project_deliveries
            SET status='rejected', review_note=%s, updated_at=NOW(), reviewed_at=NOW()
            WHERE member_id=%s::uuid AND project_id=%s::uuid
              AND delivery_id=%s::uuid AND status='ready_for_review'
            RETURNING version
        """, (note, member_id, project_id, delivery_id)).fetchone()
        if row is None:
            return None
        conn.execute("""
            INSERT INTO member_project_events(project_id, member_id, event_type, note)
            VALUES (%s::uuid, %s::uuid, 'delivery_rejected', %s)
        """, (project_id, member_id, "Member rejected delivery version " + row["version"]))
    return get_delivery(member_id, project_id, delivery_id)


def capability_status():
    return {
        "delivery_manifest_validation": True,
        "clean_scan_required": True,
        "test_report_required": True,
        "customer_acceptance_required": True,
        "production_release_authorized": False,
        "ip_clearance_bypassed": False,
        "artifact_build_and_download": False,
    }
