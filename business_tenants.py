"""Tenant-scoped business matrix settings and local Concierge identity.

A member who creates a matrix becomes its initial owner. Owners, admins, and assigned managers
may change the Concierge display name or Plant Automation opt-in. The setting only
enables demand matching/planning; it never authorizes procurement or machine control.
"""
import uuid
import threading

import database

class BusinessMatrixError(ValueError):
    pass

class BusinessMatrixNotFound(BusinessMatrixError):
    pass

def _company_name(value):
    if not isinstance(value, str):
        raise BusinessMatrixError("A business name is required.")
    if any(ord(ch) < 32 or ord(ch) == 127 for ch in value):
        raise BusinessMatrixError("Business name cannot contain control characters.")
    value = " ".join(value.split())
    if not value or len(value) > 160:
        raise BusinessMatrixError("Business name must contain 1 to 160 characters.")
    return value

def _concierge_name(value):
    if not isinstance(value, str):
        raise BusinessMatrixError("A Concierge display name is required.")
    if any(ord(ch) < 32 or ord(ch) == 127 for ch in value):
        raise BusinessMatrixError("Concierge name cannot contain control characters.")
    value = " ".join(value.split())
    if not value or len(value) > 100:
        raise BusinessMatrixError("Concierge name must contain 1 to 100 characters.")
    return value

def _company_uuid(value):
    try:
        return str(uuid.UUID(str(value)))
    except (ValueError, TypeError, AttributeError) as exc:
        raise BusinessMatrixError("A valid business matrix ID is required.") from exc

def _public_record(row):
    if not row:
        return None
    return {
        "company_id": str(row["company_id"]),
        "business_name": row["business_name"],
        "concierge_name": row["concierge_name"],
        "role": row["role"],
        "plant_automation_enabled": bool(row["plant_automation_enabled"]),
        "opportunity_matching_enabled": bool(row["opportunity_matching_enabled"]),
        "automatic_material_purchase": False,
        "machine_dispatch_enabled": False,
        "human_acceptance_required": True,
        "material_purchase_approval_required": True,
        "registration_status": "local_matrix_configured",
        "created_at": row.get("created_at"),
        "updated_at": row.get("updated_at"),
    }

_SCHEMA_LOCK = threading.Lock()
_SCHEMA_READY_URL = None
_SCHEMA_ADVISORY_KEY = 741092815


def initialize():
    """Initialize tenant schema once per process and serialize first-time DDL across instances."""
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
    with database.connection() as conn:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS business_matrices (
                company_id UUID PRIMARY KEY,
                business_name VARCHAR(160) NOT NULL,
                concierge_name VARCHAR(100) NOT NULL,
                plant_automation_enabled BOOLEAN NOT NULL DEFAULT FALSE,
                opportunity_matching_enabled BOOLEAN NOT NULL DEFAULT FALSE,
                created_by UUID NOT NULL REFERENCES member_accounts(member_id) ON DELETE RESTRICT,
                created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
                updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
                CHECK (opportunity_matching_enabled = plant_automation_enabled)
            )
        """)
        conn.execute("""
            CREATE TABLE IF NOT EXISTS business_matrix_memberships (
                company_id UUID NOT NULL REFERENCES business_matrices(company_id) ON DELETE CASCADE,
                member_id UUID NOT NULL REFERENCES member_accounts(member_id) ON DELETE CASCADE,
                role VARCHAR(24) NOT NULL CHECK (role IN ('owner','admin','manager','operator','billing')),
                created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
                PRIMARY KEY (company_id, member_id)
            )
        """)
        conn.execute("ALTER TABLE business_matrix_memberships DROP CONSTRAINT IF EXISTS business_matrix_memberships_role_check")
        conn.execute("ALTER TABLE business_matrix_memberships ADD CONSTRAINT business_matrix_memberships_role_check CHECK (role IN ('owner','admin','manager','operator','billing'))")
        conn.execute("CREATE INDEX IF NOT EXISTS business_matrix_memberships_member_idx ON business_matrix_memberships (member_id, company_id)")

def create_business(member_id, payload):
    if not isinstance(payload, dict):
        raise BusinessMatrixError("A valid business matrix request is required.")
    try:
        member_id = str(uuid.UUID(str(member_id)))
    except (ValueError, TypeError, AttributeError):
        raise BusinessMatrixError("A valid signed-in member is required.") from None
    business_name = _company_name(payload.get("business_name"))
    concierge_name = _concierge_name(payload.get("concierge_name") or (business_name[:88] + " Concierge"))
    company_id = str(uuid.uuid4())
    with database.connection() as conn:
        conn.execute("""
            INSERT INTO business_matrices (company_id, business_name, concierge_name, created_by)
            VALUES (%s::uuid, %s, %s, %s::uuid)
        """, (company_id, business_name, concierge_name, member_id))
        conn.execute("""
            INSERT INTO business_matrix_memberships (company_id, member_id, role)
            VALUES (%s::uuid, %s::uuid, 'owner')
        """, (company_id, member_id))
    return get_business(member_id, company_id)

def list_businesses(member_id):
    try:
        member_id = str(uuid.UUID(str(member_id)))
    except (ValueError, TypeError, AttributeError):
        raise BusinessMatrixError("A valid signed-in member is required.") from None
    with database.connection() as conn:
        rows = conn.execute("""
            SELECT b.company_id::text AS company_id, b.business_name, b.concierge_name,
                   m.role, b.plant_automation_enabled, b.opportunity_matching_enabled,
                   b.created_at, b.updated_at
            FROM business_matrices b
            JOIN business_matrix_memberships m ON m.company_id = b.company_id
            WHERE m.member_id = %s::uuid
            ORDER BY b.created_at ASC
        """, (member_id,)).fetchall()
    return [_public_record(row) for row in rows]

def get_business(member_id, company_id):
    try:
        member_id = str(uuid.UUID(str(member_id)))
    except (ValueError, TypeError, AttributeError):
        raise BusinessMatrixError("A valid signed-in member is required.") from None
    company_id = _company_uuid(company_id)
    with database.connection() as conn:
        row = conn.execute("""
            SELECT b.company_id::text AS company_id, b.business_name, b.concierge_name,
                   m.role, b.plant_automation_enabled, b.opportunity_matching_enabled,
                   b.created_at, b.updated_at
            FROM business_matrices b
            JOIN business_matrix_memberships m ON m.company_id = b.company_id
            WHERE m.member_id = %s::uuid AND b.company_id = %s::uuid
        """, (member_id, company_id)).fetchone()
    return _public_record(row)

def assign_member_role(actor_member_id, company_id, target_member_id, role):
    """Trusted administrative helper; callers must authenticate the actor before use."""
    try:
        actor_member_id = str(uuid.UUID(str(actor_member_id)))
        target_member_id = str(uuid.UUID(str(target_member_id)))
    except (ValueError, TypeError, AttributeError):
        raise BusinessMatrixError("Valid actor and target member IDs are required.") from None
    company_id = _company_uuid(company_id)
    if role not in {"admin", "manager", "operator", "billing"}:
        raise BusinessMatrixError("A supported non-owner company role is required.")
    with database.connection() as conn:
        actor = conn.execute("""
            SELECT role FROM business_matrix_memberships
            WHERE company_id = %s::uuid AND member_id = %s::uuid
            FOR UPDATE
        """, (company_id, actor_member_id)).fetchone()
        if not actor or actor["role"] not in {"owner", "admin"}:
            raise PermissionError("Only a company owner or administrator may assign company roles.")
        if actor["role"] == "admin" and role == "admin":
            raise PermissionError("Only the company owner may appoint another administrator.")
        conn.execute("""
            INSERT INTO business_matrix_memberships (company_id, member_id, role)
            VALUES (%s::uuid, %s::uuid, %s)
            ON CONFLICT (company_id, member_id) DO UPDATE SET role = EXCLUDED.role
            WHERE business_matrix_memberships.role <> 'owner'
        """, (company_id, target_member_id, role))
    return get_business(target_member_id, company_id)


def update_settings(member_id, company_id, payload):
    company_id = _company_uuid(company_id)
    if not isinstance(payload, dict) or not payload:
        raise BusinessMatrixError("Provide at least one business matrix setting.")
    allowed = {"business_name", "concierge_name", "plant_automation_enabled"}
    unknown = set(payload) - allowed
    if unknown:
        raise BusinessMatrixError("Unsupported business matrix setting.")
    values = {}
    if "business_name" in payload:
        values["business_name"] = _company_name(payload["business_name"])
    if "concierge_name" in payload:
        values["concierge_name"] = _concierge_name(payload["concierge_name"])
    if "plant_automation_enabled" in payload:
        if type(payload["plant_automation_enabled"]) is not bool:
            raise BusinessMatrixError("Plant Automation must be true or false.")
        values["plant_automation_enabled"] = payload["plant_automation_enabled"]
        values["opportunity_matching_enabled"] = payload["plant_automation_enabled"]
    with database.connection() as conn:
        membership = conn.execute("""
            SELECT role FROM business_matrix_memberships
            WHERE company_id = %s::uuid AND member_id = %s::uuid
            FOR UPDATE
        """, (company_id, member_id)).fetchone()
        if not membership:
            raise BusinessMatrixNotFound("Business matrix not found.")
        if membership["role"] not in {"owner", "admin", "manager"}:
            raise PermissionError("Only an assigned company owner, administrator, or manager can change these settings.")
        assignments = ", ".join(key + " = %s" for key in values)
        params = list(values.values()) + [company_id, company_id, member_id]
        conn.execute(
            "UPDATE business_matrices SET " + assignments +
            ", updated_at = NOW() WHERE company_id = %s::uuid AND EXISTS "
            "(SELECT 1 FROM business_matrix_memberships WHERE company_id = %s::uuid AND member_id = %s::uuid AND role IN ('owner','admin','manager'))",
            params,
        )
    return get_business(member_id, company_id)
