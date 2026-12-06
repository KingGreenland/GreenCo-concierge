"""Tenant-scoped Business Operations project intake and tracking.

This module stores customer briefs only. It does not generate code, execute jobs,
authorize spending, or deploy changes.
"""
import greenco_ai_logic_framework

import json
import re
import threading
import uuid
from dataclasses import asdict

import database
from program_creation_ai import ProgramRequestError, create_program_plan
import automation_capabilities


PROJECT_STATES = {"submitted", "scoping", "design", "awaiting_customer_approval",
                  "approved_for_build", "building", "testing",
                  "awaiting_release_approval", "complete", "paused"}
SECRET_PATTERNS = (
    re.compile(r"-----BEGIN (?:RSA |EC |OPENSSH )?PRIVATE KEY-----", re.I),
    re.compile(r"\b(?:api[_ -]?key|access[_ -]?token|password|secret)\s*[:=]", re.I),
    re.compile(r"\bsk_(?:live|test)_[A-Za-z0-9]{8,}\b", re.I),
)


class BusinessProjectError(ValueError):
    pass


_INITIALIZE_LOCK = threading.Lock()
_INITIALIZED_DATABASE_URL = None
_INITIALIZE_ADVISORY_KEY = 741092813


_SCHEMA_LOCK = threading.Lock()
_SCHEMA_READY_URL = None
_SCHEMA_ADVISORY_KEY = 741092816


def initialize():
    """Initialize business project schema once per process and serialize DDL across instances."""
    global _SCHEMA_READY_URL
    current_url = database.database_url()
    if _SCHEMA_READY_URL == current_url:
        return
    with _SCHEMA_LOCK:
        if _SCHEMA_READY_URL == current_url:
            return
        database.initialize_once()
        with database.connection() as lock_conn:
            lock_conn.execute("SELECT pg_advisory_lock(%s)", (_SCHEMA_ADVISORY_KEY,))
            try:
                _initialize_unlocked()
            finally:
                lock_conn.execute("SELECT pg_advisory_unlock(%s)", (_SCHEMA_ADVISORY_KEY,))
        _SCHEMA_READY_URL = current_url


def _initialize_unlocked():
    """Create business project tables once per process and serialize DDL across instances."""
    global _INITIALIZED_DATABASE_URL
    current_url = database.database_url()
    if not current_url:
        raise RuntimeError("DATABASE_URL is not configured")
    if _INITIALIZED_DATABASE_URL == current_url:
        return
    with _INITIALIZE_LOCK:
        if _INITIALIZED_DATABASE_URL == current_url:
            return
        with database.connection() as conn:
            conn.execute("SELECT pg_advisory_lock(%s)", (_INITIALIZE_ADVISORY_KEY,))
            try:
                conn.execute("""
                    CREATE TABLE IF NOT EXISTS business_workspaces (
                        workspace_id UUID PRIMARY KEY,
                        owner_member_id UUID NOT NULL REFERENCES member_accounts(member_id) ON DELETE CASCADE,
                        business_name VARCHAR(160) NOT NULL,
                        business_name_key VARCHAR(160) NOT NULL,
                        created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
                        updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
                        UNIQUE(owner_member_id, business_name_key)
                    )
                """)
                conn.execute("""
                    CREATE TABLE IF NOT EXISTS business_projects (
                        project_id UUID PRIMARY KEY,
                        workspace_id UUID NOT NULL REFERENCES business_workspaces(workspace_id) ON DELETE CASCADE,
                        created_by_member_id UUID NOT NULL REFERENCES member_accounts(member_id) ON DELETE CASCADE,
                        title VARCHAR(160) NOT NULL,
                        description TEXT NOT NULL,
                        objectives TEXT NOT NULL DEFAULT '',
                        current_workflow TEXT NOT NULL DEFAULT '',
                        existing_systems TEXT NOT NULL DEFAULT '',
                        constraints TEXT NOT NULL DEFAULT '',
                        requested_capabilities JSONB NOT NULL DEFAULT '[]'::jsonb,
                        development_plan JSONB NOT NULL DEFAULT '{}'::jsonb,
                        status VARCHAR(40) NOT NULL DEFAULT 'submitted'
                            CHECK (status IN ('submitted','scoping','design','awaiting_customer_approval',
                                              'approved_for_build','building','testing',
                                              'awaiting_release_approval','complete','paused')),
                        created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
                        updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
                    )
                """)
                conn.execute("ALTER TABLE business_projects ADD COLUMN IF NOT EXISTS development_plan JSONB NOT NULL DEFAULT '{}'::jsonb")
                conn.execute("CREATE INDEX IF NOT EXISTS business_projects_workspace_idx ON business_projects(workspace_id, created_at DESC)")
                conn.execute("""
                    CREATE TABLE IF NOT EXISTS business_project_events (
                        event_id BIGSERIAL PRIMARY KEY,
                        project_id UUID NOT NULL REFERENCES business_projects(project_id) ON DELETE CASCADE,
                        actor_member_id UUID REFERENCES member_accounts(member_id) ON DELETE SET NULL,
                        event_type VARCHAR(48) NOT NULL,
                        details JSONB NOT NULL DEFAULT '{}'::jsonb,
                        created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
                    )
                """)
                conn.execute("CREATE INDEX IF NOT EXISTS business_project_events_idx ON business_project_events(project_id, created_at DESC)")
            finally:
                conn.execute("SELECT pg_advisory_unlock(%s)", (_INITIALIZE_ADVISORY_KEY,))
        _INITIALIZED_DATABASE_URL = current_url


def _field(data, key, maximum, required=False):
    value = data.get(key, "")
    if not isinstance(value, str):
        raise BusinessProjectError(key.replace("_", " ").capitalize() + " must be text.")
    value = value.strip()
    if required and not value:
        raise BusinessProjectError(key.replace("_", " ").capitalize() + " is required.")
    if len(value) > maximum:
        raise BusinessProjectError(key.replace("_", " ").capitalize() + " is too long.")
    if any((ord(ch) < 32 and ch not in "\\n\\r\\t") or ord(ch) == 127 for ch in value):
        raise BusinessProjectError(key.replace("_", " ").capitalize() + " contains unsupported control characters.")
    if any(pattern.search(value) for pattern in SECRET_PATTERNS):
        raise BusinessProjectError("The brief appears to contain a password, secret or API credential. Remove credentials and submit the requirements without them.")
    return value


def validate_project(data):
    if not isinstance(data, dict):
        raise BusinessProjectError("A valid business project brief is required.")
    business_name = _field(data, "business_name", 160, required=True)
    title = _field(data, "title", 160) or "Business development request"
    description = _field(data, "description", 12000, required=True)
    objectives = _field(data, "objectives", 4000)
    current_workflow = _field(data, "current_workflow", 4000)
    existing_systems = _field(data, "existing_systems", 2000)
    constraints = _field(data, "constraints", 3000)
    capabilities = data.get("requested_capabilities", [])
    if not isinstance(capabilities, list) or len(capabilities) > 12:
        raise BusinessProjectError("Choose no more than 12 requested capabilities.")
    clean_capabilities = []
    for item in capabilities:
        if not isinstance(item, str) or not item.strip() or len(item.strip()) > 100:
            raise BusinessProjectError("Each requested capability must be a short text label.")
        label = item.strip()
        if any(ord(ch) < 32 or ord(ch) == 127 for ch in label):
            raise BusinessProjectError("Requested capabilities cannot contain control characters.")
        if any(pattern.search(label) for pattern in SECRET_PATTERNS):
            raise BusinessProjectError("Remove credentials from requested capability labels.")
        if label not in clean_capabilities:
            clean_capabilities.append(label)
    return {
        "business_name": business_name,
        "business_name_key": business_name.casefold(),
        "title": title,
        "description": description,
        "objectives": objectives,
        "current_workflow": current_workflow,
        "existing_systems": existing_systems,
        "constraints": constraints,
        "requested_capabilities": clean_capabilities,
        "source_mode": data.get("source_mode", "plain_language"),
        "target_systems": data.get("target_systems", []),
        "requested_outputs": data.get("requested_outputs", []),
    }




@greenco_ai_logic_framework.with_operating_contract("greenco-business-operations-ai")
def build_development_plan(clean):
    """Create a reviewable deterministic plan; this is not a model-backed AI build."""
    payload = {
        "title": clean["title"],
        "description": clean["description"],
        "constraints": [clean["constraints"]] if clean.get("constraints") else [],
        "data_sensitivity": "unknown",
    }
    try:
        plan = asdict(create_program_plan(payload))
        plan["automation_capabilities"] = automation_capabilities.build_capability_plan({
            "description": clean["description"],
            "source_mode": clean.get("source_mode", "plain_language"),
            "target_systems": clean.get("target_systems", []),
            "requested_outputs": clean.get("requested_outputs", []),
            "requested_capabilities": [
                value for value in clean.get("requested_capabilities", [])
                if value in automation_capabilities.CAPABILITY_CATALOG
            ],
        })
        return plan
    except (ProgramRequestError, automation_capabilities.CapabilityRequestError) as exc:
        raise BusinessProjectError(str(exc)) from exc


@greenco_ai_logic_framework.with_operating_contract("greenco-business-operations-ai")
def create_project(member_id, data):
    try:
        owner_id = uuid.UUID(str(member_id))
    except (ValueError, TypeError, AttributeError) as exc:
        raise BusinessProjectError("A valid signed-in business account is required.") from exc
    clean = validate_project(data)
    development_plan = build_development_plan(clean)
    project_id = uuid.uuid4()
    with database.connection() as conn:
        workspace = conn.execute("""
            INSERT INTO business_workspaces (
                workspace_id, owner_member_id, business_name, business_name_key
            ) VALUES (%s, %s, %s, %s)
            ON CONFLICT (owner_member_id, business_name_key)
            DO UPDATE SET updated_at = NOW()
            RETURNING workspace_id
        """, (uuid.uuid4(), owner_id, clean["business_name"], clean["business_name_key"])).fetchone()
        row = conn.execute("""
            INSERT INTO business_projects (
                project_id, workspace_id, created_by_member_id, title, description,
                objectives, current_workflow, existing_systems, constraints,
                requested_capabilities, development_plan, status
            ) VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s::jsonb, %s::jsonb, 'submitted')
            RETURNING project_id, workspace_id, title, description, objectives,
                      current_workflow, existing_systems, constraints,
                      requested_capabilities, development_plan, status, created_at, updated_at
        """, (
            project_id, workspace["workspace_id"], owner_id, clean["title"],
            clean["description"], clean["objectives"], clean["current_workflow"],
            clean["existing_systems"], clean["constraints"],
            json.dumps(clean["requested_capabilities"]), json.dumps(development_plan),
        )).fetchone()
        conn.execute("""
            INSERT INTO business_project_events(project_id, actor_member_id, event_type, details)
            VALUES (%s, %s, 'project_submitted', %s::jsonb)
        """, (project_id, owner_id, json.dumps({"business_name": clean["business_name"]})))
        result = dict(row)
        result["business_name"] = clean["business_name"]
        return result


def list_projects(member_id, limit=50):
    owner_id = uuid.UUID(str(member_id))
    with database.connection() as conn:
        rows = conn.execute("""
            SELECT p.project_id, p.workspace_id, w.business_name, p.title, p.description,
                   p.objectives, p.current_workflow, p.existing_systems, p.constraints,
                   p.requested_capabilities, p.development_plan, p.status, p.created_at, p.updated_at
            FROM business_projects p
            JOIN business_workspaces w ON w.workspace_id = p.workspace_id
            WHERE w.owner_member_id = %s
            ORDER BY p.created_at DESC
            LIMIT %s
        """, (owner_id, max(1, min(int(limit), 100)))).fetchall()
        return [dict(row) for row in rows]


def get_project(member_id, project_id):
    owner_id = uuid.UUID(str(member_id))
    try:
        project_uuid = uuid.UUID(str(project_id))
    except (ValueError, TypeError, AttributeError):
        return None
    with database.connection() as conn:
        row = conn.execute("""
            SELECT p.project_id, p.workspace_id, w.business_name, p.title, p.description,
                   p.objectives, p.current_workflow, p.existing_systems, p.constraints,
                   p.requested_capabilities, p.development_plan, p.status, p.created_at, p.updated_at
            FROM business_projects p
            JOIN business_workspaces w ON w.workspace_id = p.workspace_id
            WHERE p.project_id = %s AND w.owner_member_id = %s
        """, (project_uuid, owner_id)).fetchone()
        return dict(row) if row else None
