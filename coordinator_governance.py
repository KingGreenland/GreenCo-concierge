"""Per-coordinator assignment, workload ceilings, and append-only performance history.

This is a logical policy layer in the shared process, not a separately deployed AI.
Member identifiers are opaque GreenCo IDs; never store email addresses or credentials here.
The master Concierge retains routing override and final authority.
"""
import hashlib
import hmac
import json
import re
import secrets
import time
import uuid
from datetime import datetime, timezone

import database

class GovernanceError(ValueError):
    pass

ALLOWED_DOMAINS = {"general", "security", "software", "program_creation", "research", "operations", "video", "member_support", "billing", "finance", "investment", "payments", "infrastructure", "identity", "creator", "engineering", "manufacturing", "legal", "testing", "knowledge", "support"}

def _member_ids(value):
    values = _string_list(value, "assigned_user_ids")
    if any("@" in item or any(ch.isspace() for ch in item) for item in values):
        raise GovernanceError("assigned_user_ids must contain opaque GreenCo IDs, not email addresses or names.")
    return values

def _uuid(value, field):
    try:
        return str(uuid.UUID(str(value)))
    except (TypeError, ValueError, AttributeError):
        raise GovernanceError(f"{field} must be a valid identifier.") from None

def _string_list(value, field, maximum=100):
    if not isinstance(value, list) or len(value) > maximum:
        raise GovernanceError(f"{field} must be a list of no more than {maximum} entries.")
    cleaned = []
    for item in value:
        if not isinstance(item, str) or not item.strip() or len(item.strip()) > 120:
            raise GovernanceError(f"{field} entries must be non-empty strings of at most 120 characters.")
        cleaned.append(item.strip())
    if len(set(cleaned)) != len(cleaned):
        raise GovernanceError(f"{field} cannot contain duplicates.")
    return cleaned

_SCHEMA_LOCK = __import__("threading").Lock()
_SCHEMA_READY = False
_SCHEMA_ADVISORY_KEY = 741092813


def ensure_schema():
    """Initialize coordinator tables once per process and serialize cross-process DDL."""
    global _SCHEMA_READY
    if _SCHEMA_READY:
        return
    with _SCHEMA_LOCK:
        if _SCHEMA_READY:
            return
        with database.connection() as lock_conn:
            lock_conn.execute("SELECT pg_advisory_lock(%s)", (_SCHEMA_ADVISORY_KEY,))
            try:
                database.initialize_once()
                with database.connection() as conn:
                    conn.execute("""
                        CREATE TABLE IF NOT EXISTS concierge_coordinator_governance (
                            coordinator_id UUID PRIMARY KEY REFERENCES concierge_coordinator_nodes(coordinator_id) ON DELETE CASCADE,
                            max_active_workloads INTEGER NOT NULL CHECK (max_active_workloads BETWEEN 1 AND 500),
                            assigned_user_ids JSONB NOT NULL DEFAULT '[]'::jsonb,
                            allowed_domains JSONB NOT NULL DEFAULT '[]'::jsonb,
                            updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
                        )
                    """)
                    conn.execute("""
                        CREATE TABLE IF NOT EXISTS concierge_coordinator_performance (
                            record_id UUID PRIMARY KEY,
                            coordinator_id UUID NOT NULL REFERENCES concierge_coordinator_nodes(coordinator_id) ON DELETE CASCADE,
                            workload_id VARCHAR(120) NOT NULL,
                            member_id VARCHAR(120),
                            domain VARCHAR(40) NOT NULL,
                            outcome VARCHAR(24) NOT NULL CHECK (outcome IN ('completed','failed','cancelled','reassigned')),
                            quality_score DOUBLE PRECISION CHECK (quality_score BETWEEN 0 AND 1),
                            latency_ms INTEGER CHECK (latency_ms >= 0),
                            error_code VARCHAR(80),
                            notes VARCHAR(500),
                            recorded_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
                        )
                    """)
                    conn.execute("CREATE INDEX IF NOT EXISTS concierge_coord_perf_history_idx ON concierge_coordinator_performance (coordinator_id, recorded_at DESC)")
                    conn.execute("CREATE INDEX IF NOT EXISTS concierge_coord_perf_member_idx ON concierge_coordinator_performance (member_id, recorded_at DESC)")
                    conn.execute("""
                        CREATE TABLE IF NOT EXISTS concierge_coordinator_workload_leases (
                            lease_id UUID PRIMARY KEY,
                            coordinator_id UUID NOT NULL REFERENCES concierge_coordinator_nodes(coordinator_id) ON DELETE CASCADE,
                            workload_id VARCHAR(120) NOT NULL,
                            member_id VARCHAR(120),
                            domain VARCHAR(40) NOT NULL,
                            status VARCHAR(24) NOT NULL DEFAULT 'active' CHECK (status IN ('active','completed','failed','cancelled','reassigned','expired')),
                            expires_at TIMESTAMPTZ NOT NULL DEFAULT (NOW() + INTERVAL '30 minutes'),
                            created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
                            updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
                            UNIQUE (coordinator_id, workload_id)
                        )
                    """)
                    conn.execute("CREATE INDEX IF NOT EXISTS concierge_coord_leases_active_idx ON concierge_coordinator_workload_leases (coordinator_id, status, expires_at)")
                    conn.execute("""
                        CREATE TABLE IF NOT EXISTS concierge_coordinator_credentials (
                            coordinator_id UUID PRIMARY KEY REFERENCES concierge_coordinator_nodes(coordinator_id) ON DELETE CASCADE,
                            token_sha256 CHAR(64) NOT NULL,
                            status VARCHAR(16) NOT NULL DEFAULT 'active' CHECK (status IN ('active','revoked')),
                            created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
                            updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
                            last_authenticated_at TIMESTAMPTZ
                        )
                    """)
                    conn.execute("""
                        CREATE TABLE IF NOT EXISTS concierge_coordinator_nonces (
                            coordinator_id UUID NOT NULL REFERENCES concierge_coordinator_nodes(coordinator_id) ON DELETE CASCADE,
                            nonce VARCHAR(128) NOT NULL,
                            created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
                            PRIMARY KEY (coordinator_id, nonce)
                        )
                    """)
                _SCHEMA_READY = True
            finally:
                lock_conn.execute("SELECT pg_advisory_unlock(%s)", (_SCHEMA_ADVISORY_KEY,))

def issue_remote_credential(coordinator_id):
    """Create or rotate a remote node's HMAC credential; raw secret is returned once."""
    coordinator_id = _uuid(coordinator_id, "coordinator_id")
    ensure_schema()
    token = "gcn_" + secrets.token_urlsafe(40)
    digest = hashlib.sha256(token.encode("utf-8")).hexdigest()
    with database.connection() as conn:
        exists = conn.execute(
            "SELECT coordinator_id FROM concierge_coordinator_nodes WHERE coordinator_id=%s",
            (coordinator_id,)
        ).fetchone()
        if exists is None:
            raise GovernanceError("Coordinator node was not found.")
        conn.execute("""
            INSERT INTO concierge_coordinator_credentials (coordinator_id,token_sha256,status)
            VALUES (%s,%s,'active')
            ON CONFLICT (coordinator_id) DO UPDATE SET
                token_sha256=EXCLUDED.token_sha256,status='active',updated_at=NOW(),
                last_authenticated_at=NULL
        """, (coordinator_id,digest))
    return {
        "coordinator_id": coordinator_id, "credential": token,
        "credential_display": "shown_once", "transport": "https_hmac_sha256",
        "status": "active", "clock_skew_seconds": 300
    }


def revoke_remote_credential(coordinator_id):
    """Revoke the active remote HMAC credential without exposing or retaining its raw value."""
    coordinator_id = _uuid(coordinator_id, "coordinator_id")
    ensure_schema()
    with database.connection() as conn:
        row = conn.execute("""
            UPDATE concierge_coordinator_credentials
            SET status='revoked',updated_at=NOW()
            WHERE coordinator_id=%s AND status='active'
            RETURNING coordinator_id,status
        """,(coordinator_id,)).fetchone()
    return {
        "coordinator_id": coordinator_id,
        "revoked": row is not None,
        "status": row["status"] if row is not None else "not_active_or_missing"
    }


def sign_remote_report(token, method, path, timestamp, nonce, raw_body=b""):
    """Reference signing helper for remote Concierge coordinator clients."""
    canonical = str(timestamp).encode() + b"\n" + nonce.encode() + b"\n" + method.upper().encode() + b"\n" + path.encode() + b"\n" + raw_body
    return hmac.new(token.encode("utf-8"), canonical, hashlib.sha256).hexdigest()


def authenticate_remote_report(coordinator_id, headers, method, path, raw_body):
    """Authenticate a remote coordinator report and reject stale or replayed requests."""
    coordinator_id = _uuid(coordinator_id, "coordinator_id")
    if len(raw_body) > 12000:
        raise GovernanceError("Remote coordinator report exceeds the allowed size.")
    authorization = headers.get("Authorization", "")
    if not authorization.startswith("Bearer gcn_"):
        raise PermissionError("Remote coordinator credential is required.")
    token = authorization[7:]
    timestamp = headers.get("X-GreenCo-Timestamp", "")
    nonce = headers.get("X-GreenCo-Nonce", "")
    signature = headers.get("X-GreenCo-Signature", "")
    if not re.fullmatch(r"\d{10}", timestamp) or abs(int(time.time()) - int(timestamp)) > 300:
        raise PermissionError("Remote coordinator report timestamp is invalid or expired.")
    if not re.fullmatch(r"[A-Za-z0-9_-]{16,128}", nonce):
        raise PermissionError("Remote coordinator report nonce is invalid.")
    if not re.fullmatch(r"[0-9a-f]{64}", signature):
        raise PermissionError("Remote coordinator report signature is invalid.")
    ensure_schema()
    with database.connection() as conn:
        row = conn.execute("""
            SELECT token_sha256 FROM concierge_coordinator_credentials
            WHERE coordinator_id=%s AND status='active'
        """, (coordinator_id,)).fetchone()
        if not row or not hmac.compare_digest(
            row["token_sha256"], hashlib.sha256(token.encode("utf-8")).hexdigest()
        ):
            raise PermissionError("Remote coordinator credential was not accepted.")
        canonical = timestamp.encode() + b"\n" + nonce.encode() + b"\n" + method.upper().encode() + b"\n" + path.encode() + b"\n" + raw_body
        expected = hmac.new(token.encode("utf-8"), canonical, hashlib.sha256).hexdigest()
        if not hmac.compare_digest(expected, signature):
            raise PermissionError("Remote coordinator report integrity check failed.")
        conn.execute(
            "DELETE FROM concierge_coordinator_nonces WHERE coordinator_id=%s AND created_at < NOW() - INTERVAL '15 minutes'",
            (coordinator_id,)
        )
        inserted = conn.execute("""
            INSERT INTO concierge_coordinator_nonces (coordinator_id,nonce)
            VALUES (%s,%s) ON CONFLICT DO NOTHING RETURNING nonce
        """, (coordinator_id,nonce)).fetchone()
        if not inserted:
            raise PermissionError("Remote coordinator report nonce has already been used.")
        conn.execute("""
            UPDATE concierge_coordinator_credentials SET last_authenticated_at=NOW(),updated_at=NOW()
            WHERE coordinator_id=%s
        """, (coordinator_id,))
    return True


def configure_coordinator(coordinator_id, max_active_workloads, assigned_user_ids, allowed_domains):
    coordinator_id = _uuid(coordinator_id, "coordinator_id")
    if isinstance(max_active_workloads, bool) or not isinstance(max_active_workloads, int) or not 1 <= max_active_workloads <= 500:
        raise GovernanceError("max_active_workloads must be an integer from 1 to 500.")
    users = _member_ids(assigned_user_ids)
    domains = _string_list(allowed_domains, "allowed_domains", 20)
    if not domains:
        raise GovernanceError("At least one allowed domain is required.")
    if any(domain not in ALLOWED_DOMAINS for domain in domains):
        raise GovernanceError("An allowed domain is not recognized by the coordinator registry.")
    ensure_schema()
    with database.connection() as conn:
        node = conn.execute("SELECT tested_capacity FROM concierge_coordinator_nodes WHERE coordinator_id=%s", (coordinator_id,)).fetchone()
        if node is None:
            raise GovernanceError("Coordinator node was not found.")
        if max_active_workloads > node["tested_capacity"]:
            raise GovernanceError("The workload ceiling cannot exceed the coordinator's tested capacity.")
        row = conn.execute("""
            INSERT INTO concierge_coordinator_governance
                (coordinator_id,max_active_workloads,assigned_user_ids,allowed_domains,updated_at)
            VALUES (%s,%s,%s::jsonb,%s::jsonb,NOW())
            ON CONFLICT (coordinator_id) DO UPDATE SET
                max_active_workloads=EXCLUDED.max_active_workloads,
                assigned_user_ids=EXCLUDED.assigned_user_ids,
                allowed_domains=EXCLUDED.allowed_domains,
                updated_at=NOW()
            RETURNING *
        """, (coordinator_id,max_active_workloads,json.dumps(users),json.dumps(domains))).fetchone()
    return _normalize(row)

def _normalize(row):
    if row is None:
        return None
    result = dict(row)
    for key in ("assigned_user_ids","allowed_domains"):
        if isinstance(result.get(key), str):
            result[key] = json.loads(result[key])
    if result.get("updated_at"):
        result["updated_at"] = result["updated_at"].isoformat()
    return result

def get_assignments():
    ensure_schema()
    with database.connection() as conn:
        rows = conn.execute("""
            SELECT n.coordinator_id,n.display_name,n.domain,n.status,n.tested_capacity,
                   n.active_workloads,n.queued_workloads,
                   LEAST(COALESCE(g.max_active_workloads,n.tested_capacity),n.tested_capacity) AS max_active_workloads,
                   COALESCE(g.assigned_user_ids,'[]'::jsonb) AS assigned_user_ids,
                   COALESCE(g.allowed_domains,jsonb_build_array(n.domain)) AS allowed_domains,
                   g.updated_at
            FROM concierge_coordinator_nodes n
            LEFT JOIN concierge_coordinator_governance g USING (coordinator_id)
            ORDER BY n.generation,n.created_at
        """).fetchall()
    return [dict(row) for row in rows]

def route_workload(domain, member_id=None, scope=None, workload_id=None):
    """Select and atomically reserve capacity on a healthy assigned coordinator."""
    ensure_schema()
    if not isinstance(domain,str) or not domain.strip():
        raise GovernanceError("domain is required.")
    if member_id is not None:
        member_id = _member_ids([member_id])[0]
    workload_id = _string_list([workload_id or str(uuid.uuid4())], "workload_id", 1)[0]
    with database.connection() as conn:
        rows = conn.execute("""
            SELECT n.coordinator_id,n.domain,n.status,n.tested_capacity,n.active_workloads,
                   n.queued_workloads,n.p95_latency_ms,n.quality_score,
                   LEAST(COALESCE(g.max_active_workloads,n.tested_capacity),n.tested_capacity) AS max_active_workloads,
                   COALESCE(g.assigned_user_ids,'[]'::jsonb) AS assigned_user_ids,
                   COALESCE(g.allowed_domains,jsonb_build_array(n.domain)) AS allowed_domains,
                   n.assigned_scopes
            FROM concierge_coordinator_nodes n
            LEFT JOIN concierge_coordinator_governance g USING (coordinator_id)
            WHERE n.status='active'
            ORDER BY n.active_workloads::float / GREATEST(1,LEAST(COALESCE(g.max_active_workloads,n.tested_capacity),n.tested_capacity)),
                     n.p95_latency_ms,n.quality_score DESC
        """).fetchall()
    candidates=[]
    for row in rows:
        users = row["assigned_user_ids"] if isinstance(row["assigned_user_ids"],list) else json.loads(row["assigned_user_ids"])
        domains = row["allowed_domains"] if isinstance(row["allowed_domains"],list) else json.loads(row["allowed_domains"])
        scopes = row["assigned_scopes"] if isinstance(row["assigned_scopes"],list) else json.loads(row["assigned_scopes"])
        user_ok = not users or (member_id is not None and member_id in users)
        domain_ok = domain in domains or (row["domain"] == "general" and "general" in domains)
        scope_ok = scope is None or scope in scopes or row["domain"] == "general"
        capacity_ok = row["active_workloads"] < row["max_active_workloads"]
        if user_ok and domain_ok and scope_ok and capacity_ok:
            candidates.append(row)
    for selected in candidates:
        coordinator_id = str(selected["coordinator_id"])
        lease_id = str(uuid.uuid4())
        with database.connection() as conn:
            # Serialize reservations per coordinator so concurrent requests cannot oversubscribe it.
            locked = conn.execute(
                "SELECT coordinator_id FROM concierge_coordinator_nodes WHERE coordinator_id=%s AND status='active' FOR UPDATE",
                (coordinator_id,)
            ).fetchone()
            if locked is None:
                continue
            active = conn.execute("""
                SELECT COUNT(*) AS active_count FROM concierge_coordinator_workload_leases
                WHERE coordinator_id=%s AND status='active' AND expires_at>NOW()
            """,(coordinator_id,)).fetchone()
            active_count = int(active["active_count"])
            if active_count >= int(selected["max_active_workloads"]):
                continue
            reservation = conn.execute("""
                INSERT INTO concierge_coordinator_workload_leases
                    (lease_id,coordinator_id,workload_id,member_id,domain,status)
                VALUES (%s,%s,%s,%s,%s,'active')
                ON CONFLICT (coordinator_id,workload_id) DO UPDATE
                    SET updated_at=NOW()
                    WHERE concierge_coordinator_workload_leases.status='active'
                      AND concierge_coordinator_workload_leases.expires_at>NOW()
                RETURNING lease_id
            """,(lease_id,coordinator_id,workload_id,member_id,domain)).fetchone()
            if reservation is None:
                continue
            lease_id = str(reservation["lease_id"])
            return {"assigned":True,"coordinator_id":coordinator_id,"domain":domain,
                    "workload_id":workload_id,"lease_id":lease_id,
                    "available_capacity":max(0,int(selected["max_active_workloads"])-active_count-1),
                    "max_active_workloads":int(selected["max_active_workloads"]),
                    "lease_expires_minutes":30,"master_retains_authority":True}
    return {"assigned":False,"reason":"No healthy coordinator matches this member/domain/scope within its individual workload ceiling.","master_retains_authority":True}

def record_performance(coordinator_id, workload_id, domain, outcome, quality_score=None, latency_ms=None, member_id=None, error_code=None, notes=None):
    ensure_schema()
    coordinator_id=_uuid(coordinator_id,"coordinator_id")
    workload_id=_string_list([workload_id],"workload_id",1)[0]
    if not isinstance(domain,str) or not domain.strip() or len(domain)>40:
        raise GovernanceError("domain must be a non-empty string of at most 40 characters.")
    if outcome not in {"completed","failed","cancelled","reassigned"}:
        raise GovernanceError("Unsupported workload outcome.")
    if quality_score is not None and (isinstance(quality_score,bool) or not isinstance(quality_score,(int,float)) or not 0<=quality_score<=1):
        raise GovernanceError("quality_score must be between 0 and 1.")
    if latency_ms is not None and (isinstance(latency_ms,bool) or not isinstance(latency_ms,int) or latency_ms<0):
        raise GovernanceError("latency_ms must be a non-negative integer.")
    if member_id is not None:
        member_id=_member_ids([member_id])[0]
    if error_code is not None and (not isinstance(error_code,str) or len(error_code)>80):
        raise GovernanceError("error_code must be at most 80 characters.")
    if notes is not None and (not isinstance(notes,str) or len(notes)>500):
        raise GovernanceError("notes must be at most 500 characters.")
    record_id=str(uuid.uuid4())
    with database.connection() as conn:
        row=conn.execute("""
            INSERT INTO concierge_coordinator_performance
                (record_id,coordinator_id,workload_id,member_id,domain,outcome,quality_score,latency_ms,error_code,notes)
            VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)
            RETURNING record_id,coordinator_id,workload_id,member_id,domain,outcome,quality_score,latency_ms,error_code,notes,recorded_at
        """,(record_id,coordinator_id,workload_id,member_id,domain,outcome,quality_score,latency_ms,error_code,notes)).fetchone()
        conn.execute("""
            UPDATE concierge_coordinator_workload_leases
            SET status=%s,updated_at=NOW()
            WHERE coordinator_id=%s AND workload_id=%s AND status='active'
        """,(outcome,coordinator_id,workload_id))
    result=dict(row)
    for key in ("record_id","coordinator_id"):
        result[key]=str(result[key])
    result["recorded_at"]=result["recorded_at"].isoformat()
    return result

def refresh_coordinator_health(coordinator_id, minimum_sample=10, window_size=100):
    """Recompute routing health from recent outcomes; weak nodes are automatically quarantined."""
    coordinator_id = _uuid(coordinator_id, "coordinator_id")
    if isinstance(minimum_sample, bool) or not isinstance(minimum_sample, int) or not 5 <= minimum_sample <= 100:
        raise GovernanceError("minimum_sample must be between 5 and 100.")
    if isinstance(window_size, bool) or not isinstance(window_size, int) or not minimum_sample <= window_size <= 500:
        raise GovernanceError("window_size must be between minimum_sample and 500.")
    ensure_schema()
    with database.connection() as conn:
        stats = conn.execute("""
            SELECT COUNT(*) AS sample_count,
                   COUNT(*) FILTER (WHERE outcome='completed') AS completed,
                   COUNT(*) FILTER (WHERE outcome='failed') AS failed,
                   AVG(quality_score) AS average_quality,
                   percentile_cont(0.95) WITHIN GROUP (ORDER BY latency_ms)
                       FILTER (WHERE latency_ms IS NOT NULL) AS p95_latency_ms
            FROM (
                SELECT outcome,quality_score,latency_ms
                FROM concierge_coordinator_performance
                WHERE coordinator_id=%s
                ORDER BY recorded_at DESC LIMIT %s
            ) recent
        """, (coordinator_id, window_size)).fetchone()
        sample_count = int(stats["sample_count"] or 0)
        if sample_count < minimum_sample:
            return {"updated": False, "sample_count": sample_count, "reason": "More verified outcomes are needed before changing routing health."}
        scored = int(stats["completed"] or 0) + int(stats["failed"] or 0)
        if scored == 0:
            return {"updated": False, "sample_count": sample_count, "reason": "No completed or failed outcomes are available."}
        success_rate = int(stats["completed"] or 0) / scored
        error_rate = int(stats["failed"] or 0) / scored
        quality = float(stats["average_quality"]) if stats["average_quality"] is not None else None
        status = "degraded" if (
            success_rate < 0.98 or error_rate > 0.02 or (quality is not None and quality < 0.95)
        ) else "active"
        conn.execute("""
            UPDATE concierge_coordinator_nodes
            SET success_rate=%s,error_rate=%s,
                quality_score=COALESCE(%s,quality_score),
                p95_latency_ms=COALESCE(%s,p95_latency_ms),
                status=%s,updated_at=NOW()
            WHERE coordinator_id=%s
        """, (success_rate,error_rate,quality,stats["p95_latency_ms"],status,coordinator_id))
    return {
        "updated": True, "sample_count": sample_count, "success_rate": success_rate,
        "error_rate": error_rate, "quality_score": quality, "status": status,
        "p95_latency_ms": stats["p95_latency_ms"]
    }


def finish_workload(lease_id, outcome, quality_score=None, latency_ms=None, error_code=None, notes=None):
    """Close a reserved workload once and append its measured result for evolution."""
    lease_id = _uuid(lease_id, "lease_id")
    if outcome not in {"completed", "failed", "cancelled", "reassigned"}:
        raise GovernanceError("Unsupported workload outcome.")
    if quality_score is not None and (isinstance(quality_score, bool) or not isinstance(quality_score, (int, float)) or not 0 <= quality_score <= 1):
        raise GovernanceError("quality_score must be between 0 and 1.")
    if latency_ms is not None and (isinstance(latency_ms, bool) or not isinstance(latency_ms, int) or latency_ms < 0):
        raise GovernanceError("latency_ms must be a non-negative integer.")
    if error_code is not None and (not isinstance(error_code, str) or len(error_code) > 80):
        raise GovernanceError("error_code must be at most 80 characters.")
    if notes is not None and (not isinstance(notes, str) or len(notes) > 500):
        raise GovernanceError("notes must be at most 500 characters.")
    ensure_schema()
    with database.connection() as conn:
        lease = conn.execute("""
            UPDATE concierge_coordinator_workload_leases
            SET status=%s, updated_at=NOW()
            WHERE lease_id=%s AND status='active'
            RETURNING coordinator_id,workload_id,member_id,domain
        """, (outcome, lease_id)).fetchone()
        if lease is None:
            return {"recorded": False, "reason": "Lease is missing, expired, or already closed."}
        conn.execute("""
            INSERT INTO concierge_coordinator_performance
                (record_id,coordinator_id,workload_id,member_id,domain,outcome,quality_score,latency_ms,error_code,notes)
            VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)
        """, (str(uuid.uuid4()), lease["coordinator_id"], lease["workload_id"], lease["member_id"],
              lease["domain"], outcome, quality_score, latency_ms, error_code, notes))
    health = refresh_coordinator_health(str(lease["coordinator_id"]))
    return {"recorded": True, "lease_id": lease_id, "outcome": outcome, "health_update": health}


def performance_summary(limit=100):
    ensure_schema()
    if isinstance(limit,bool) or not isinstance(limit,int):
        raise GovernanceError("limit must be an integer.")
    limit=max(1,min(limit,500))
    with database.connection() as conn:
        rows=conn.execute("""
            SELECT coordinator_id,COUNT(*) AS total_workloads,
              COUNT(*) FILTER (WHERE outcome='completed') AS completed,
              COUNT(*) FILTER (WHERE outcome='failed') AS failed,
              COUNT(*) FILTER (WHERE outcome='cancelled') AS cancelled,
              COUNT(*) FILTER (WHERE outcome='reassigned') AS reassigned,
              AVG(quality_score) AS average_quality,
              percentile_cont(0.95) WITHIN GROUP (ORDER BY latency_ms) FILTER (WHERE latency_ms IS NOT NULL) AS p95_latency_ms,
              MAX(recorded_at) AS last_recorded_at
            FROM concierge_coordinator_performance
            GROUP BY coordinator_id ORDER BY MAX(recorded_at) DESC LIMIT %s
        """,(limit,)).fetchall()
    output=[]
    for row in rows:
        item=dict(row)
        item["coordinator_id"]=str(item["coordinator_id"])
        if item.get("last_recorded_at"):
            item["last_recorded_at"]=item["last_recorded_at"].isoformat()
        output.append(item)
    return {"records":output,"history_is_append_only":True,"master_retains_authority":True}
