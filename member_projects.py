"""Tenant-isolated, durable project workspace and governed workflow foundation.

This module stores member-owned project briefs and lifecycle events. It does not call
models, execute code, access external accounts, charge money, or deploy deliverables.
"""
from __future__ import annotations

import json
import re
import uuid
from datetime import datetime, timezone

import database

MAX_TITLE = 160
MAX_DESCRIPTION = 12000
MAX_TAGS = 20
STATUSES = {
    "draft", "requirements", "research", "scoped", "awaiting_approval",
    "approved", "declined", "building", "testing", "review",
    "delivered", "support", "blocked", "cancelled",
}
TRANSITIONS = {
    "draft": {"requirements", "cancelled"},
    "requirements": {"research", "blocked", "cancelled"},
    "research": {"scoped", "blocked", "cancelled"},
    "scoped": {"awaiting_approval", "blocked", "cancelled"},
    "awaiting_approval": {"approved", "declined", "blocked", "cancelled"},
    "approved": {"building", "cancelled"},
    "building": {"testing", "blocked"},
    "testing": {"review", "building", "blocked"},
    "review": {"delivered", "building", "blocked"},
    "delivered": {"support"},
    "support": {"blocked", "cancelled"},
    "declined": set(),
    "blocked": {"requirements", "research", "scoped", "building", "testing", "review", "cancelled"},
    "cancelled": set(),
}
CUSTOMER_APPROVAL_REQUIRED = {"approved", "delivered"}
EXTERNAL_ACTIONS_ENABLED = False
INITIALIZE_ADVISORY_LOCK_KEY = 731947201


class ProjectValidationError(ValueError):
    pass


def initialize():
    with database.connection() as conn:
        # Serialize first-time DDL across concurrent requests and app workers.
        conn.execute("SELECT pg_advisory_xact_lock(%s)", (INITIALIZE_ADVISORY_LOCK_KEY,))
        conn.execute("""
            CREATE TABLE IF NOT EXISTS member_projects (
                project_id UUID PRIMARY KEY,
                member_id UUID NOT NULL REFERENCES member_accounts(member_id) ON DELETE CASCADE,
                title VARCHAR(160) NOT NULL,
                description TEXT NOT NULL,
                category VARCHAR(48) NOT NULL DEFAULT 'custom',
                status VARCHAR(32) NOT NULL DEFAULT 'draft',
                tags JSONB NOT NULL DEFAULT '[]'::jsonb,
                metadata JSONB NOT NULL DEFAULT '{}'::jsonb,
                created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
                updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
            )
        """)
        conn.execute("CREATE INDEX IF NOT EXISTS member_projects_owner_updated_idx ON member_projects(member_id, updated_at DESC)")
        conn.execute("""
            CREATE TABLE IF NOT EXISTS member_project_events (
                event_id BIGSERIAL PRIMARY KEY,
                project_id UUID NOT NULL REFERENCES member_projects(project_id) ON DELETE CASCADE,
                member_id UUID NOT NULL REFERENCES member_accounts(member_id) ON DELETE CASCADE,
                event_type VARCHAR(48) NOT NULL,
                from_status VARCHAR(32),
                to_status VARCHAR(32),
                note VARCHAR(1000) NOT NULL DEFAULT '',
                created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
            )
        """)
        conn.execute("CREATE INDEX IF NOT EXISTS member_project_events_project_idx ON member_project_events(project_id, created_at)")


def _text(value, field, limit, required=False):
    if not isinstance(value, str):
        if required:
            raise ProjectValidationError(f"{field} is required.")
        return ""
    value = value.strip()
    if required and not value:
        raise ProjectValidationError(f"{field} is required.")
    if len(value) > limit:
        raise ProjectValidationError(f"{field} must be {limit} characters or fewer.")
    if any((ord(ch) < 32 and ch not in "\n\t\r") or ord(ch) == 127 for ch in value):
        raise ProjectValidationError(f"{field} contains unsupported control characters.")
    return value


def _tags(value):
    if value is None:
        return []
    if not isinstance(value, list) or len(value) > MAX_TAGS:
        raise ProjectValidationError("Tags must be a list of up to 20 text values.")
    result = []
    for tag in value:
        clean = _text(tag, "Tag", 40, required=True)
        if clean and clean.casefold() not in {item.casefold() for item in result}:
            result.append(clean)
    return result


def validate_brief(payload):
    if not isinstance(payload, dict):
        raise ProjectValidationError("Provide a project brief.")
    title = _text(payload.get("title"), "Title", MAX_TITLE, required=True)
    description = _text(payload.get("description"), "Description", MAX_DESCRIPTION, required=True)
    if "category" in payload and not isinstance(payload.get("category"), str):
        raise ProjectValidationError("Category must be text.")
    category = _text(payload.get("category", "custom"), "Category", 48) or "custom"
    if not re.fullmatch(r"[a-z][a-z0-9_-]{0,47}", category):
        raise ProjectValidationError("Category must use lowercase letters, numbers, underscores or hyphens.")
    tags = _tags(payload.get("tags"))
    return {"title": title, "description": description, "category": category, "tags": tags}


def _serialize(row):
    if row is None:
        return None
    result = dict(row)
    for key in ("project_id", "member_id"):
        if key in result:
            result[key] = str(result[key])
    for key in ("tags", "metadata"):
        if isinstance(result.get(key), str):
            try:
                result[key] = json.loads(result[key])
            except ValueError:
                result[key] = [] if key == "tags" else {}
    return result


def create_project(member_id, payload):
    brief = validate_brief(payload)
    project_id = uuid.uuid4()
    with database.connection() as conn:
        row = conn.execute("""
            INSERT INTO member_projects(project_id, member_id, title, description, category, tags)
            VALUES (%s, %s::uuid, %s, %s, %s, %s::jsonb)
            RETURNING project_id, member_id, title, description, category, status,
                      tags, metadata, created_at, updated_at
        """, (project_id, member_id, brief["title"], brief["description"],
              brief["category"], json.dumps(brief["tags"]))).fetchone()
        conn.execute("""
            INSERT INTO member_project_events(project_id, member_id, event_type, from_status, to_status, note)
            VALUES (%s, %s::uuid, 'project_created', NULL, 'draft', 'Member created project workspace')
        """, (project_id, member_id))
    return _serialize(row)


def list_projects(member_id, limit=50):
    if not isinstance(limit, int) or isinstance(limit, bool):
        limit = 50
    limit = max(1, min(limit, 100))
    with database.connection() as conn:
        rows = conn.execute("""
            SELECT project_id, member_id, title, description, category, status,
                   tags, metadata, created_at, updated_at
            FROM member_projects WHERE member_id=%s::uuid
            ORDER BY updated_at DESC LIMIT %s
        """, (member_id, limit)).fetchall()
    return [_serialize(row) for row in rows]


def get_project(member_id, project_id):
    try:
        project_id = str(uuid.UUID(str(project_id)))
    except (ValueError, TypeError, AttributeError):
        raise ProjectValidationError("Invalid project reference.")
    with database.connection() as conn:
        row = conn.execute("""
            SELECT project_id, member_id, title, description, category, status,
                   tags, metadata, created_at, updated_at
            FROM member_projects WHERE member_id=%s::uuid AND project_id=%s::uuid
        """, (member_id, project_id)).fetchone()
        if row is None:
            return None
        events = conn.execute("""
            SELECT event_type, from_status, to_status, note, created_at
            FROM member_project_events
            WHERE member_id=%s::uuid AND project_id=%s::uuid
            ORDER BY created_at, event_id
        """, (member_id, project_id)).fetchall()
    result = _serialize(row)
    result["events"] = [dict(event) for event in events]
    return result


def transition_project(member_id, project_id, new_status, note="", member_approved=False):
    try:
        project_id = str(uuid.UUID(str(project_id)))
    except (ValueError, TypeError, AttributeError):
        raise ProjectValidationError("Invalid project reference.")
    if not isinstance(new_status, str) or new_status not in STATUSES:
        raise ProjectValidationError("Unsupported project status.")
    note = _text(note, "Note", 1000)
    with database.connection() as conn:
        row = conn.execute("""
            SELECT status FROM member_projects
            WHERE member_id=%s::uuid AND project_id=%s::uuid FOR UPDATE
        """, (member_id, project_id)).fetchone()
        if row is None:
            return None
        current = row["status"]
        if new_status == current:
            return {"project_id": project_id, "status": current, "changed": False}
        if new_status not in TRANSITIONS.get(current, set()):
            raise ProjectValidationError(f"Project cannot move from {current} to {new_status}.")
        if new_status in CUSTOMER_APPROVAL_REQUIRED and member_approved is not True:
            raise PermissionError("Explicit member approval is required for this project milestone.")
        conn.execute("""
            UPDATE member_projects SET status=%s, updated_at=NOW()
            WHERE member_id=%s::uuid AND project_id=%s::uuid
        """, (new_status, member_id, project_id))
        conn.execute("""
            INSERT INTO member_project_events(project_id, member_id, event_type, from_status, to_status, note)
            VALUES (%s::uuid, %s::uuid, 'status_changed', %s, %s, %s)
        """, (project_id, member_id, current, new_status, note))
    return {"project_id": project_id, "status": new_status, "changed": True}



def update_project(member_id, project_id, payload):
    try:
        project_id = str(uuid.UUID(str(project_id)))
    except (ValueError, TypeError, AttributeError):
        raise ProjectValidationError("Invalid project reference.")
    if not isinstance(payload, dict):
        raise ProjectValidationError("Provide project changes.")
    with database.connection() as conn:
        current = conn.execute("""
            SELECT title, description, category, tags
            FROM member_projects WHERE member_id=%s::uuid AND project_id=%s::uuid
            FOR UPDATE
        """, (member_id, project_id)).fetchone()
        if current is None:
            return None
        current_tags = current["tags"]
        if isinstance(current_tags, str):
            current_tags = json.loads(current_tags)
        brief = validate_brief({
            "title": payload.get("title", current["title"]),
            "description": payload.get("description", current["description"]),
            "category": payload.get("category", current["category"]),
            "tags": payload.get("tags", current_tags),
        })
        row = conn.execute("""
            UPDATE member_projects
            SET title=%s, description=%s, category=%s, tags=%s::jsonb, updated_at=NOW()
            WHERE member_id=%s::uuid AND project_id=%s::uuid
            RETURNING project_id, member_id, title, description, category, status,
                      tags, metadata, created_at, updated_at
        """, (brief["title"], brief["description"], brief["category"],
              json.dumps(brief["tags"]), member_id, project_id)).fetchone()
        conn.execute("""
            INSERT INTO member_project_events(project_id, member_id, event_type, note)
            VALUES (%s::uuid, %s::uuid, 'project_updated', 'Member updated project details')
        """, (project_id, member_id))
    return _serialize(row)


def delete_project(member_id, project_id):
    try:
        project_id = str(uuid.UUID(str(project_id)))
    except (ValueError, TypeError, AttributeError):
        raise ProjectValidationError("Invalid project reference.")
    with database.connection() as conn:
        row = conn.execute("""
            DELETE FROM member_projects
            WHERE member_id=%s::uuid AND project_id=%s::uuid
            RETURNING project_id
        """, (member_id, project_id)).fetchone()
    return str(row["project_id"]) if row else None


def capability_status():
    return {
        "project_workspaces": True,
        "durable_project_storage": bool(database.database_url()),
        "member_isolation": "member_id_scoped",
        "model_execution": False,
        "code_execution": False,
        "external_connectors": False,
        "payments": False,
        "deployment": False,
        "external_actions_enabled": EXTERNAL_ACTIONS_ENABLED,
    }
