"""Master Concierge orchestration, coordinator controls, and durable task queue.

The request path is deterministic and safe by default. Optional PostgreSQL
persistence is enabled only with MASTER_TASK_STORE_ENABLED=true and DATABASE_URL.
No background worker is started here; claim/complete/fail operations are exposed
for a separately supervised worker. External research and model calls are never
made implicitly.
"""
from __future__ import annotations

from copy import deepcopy
import hashlib
import json
import os
import time

MAX_REQUEST_CHARS = 1200
MAX_FINDING_CHARS = 2000
LEASE_SECONDS = 90
MAX_ATTEMPTS = 3

COORDINATORS = {
    "intake": {"domains": {"general", "research", "engineering", "operations"}, "limit": 1},
    "research": {"domains": {"general", "research", "engineering", "operations"}, "limit": 1},
    "safety": {"domains": {"general", "research", "engineering", "operations"}, "limit": 1},
    "synthesis": {"domains": {"general", "research", "engineering", "operations"}, "limit": 1},
}


class MasterOrchestrationError(ValueError):
    """Invalid request, coordinator assignment, or task transition."""


def _domain(message: str) -> str:
    text = message.casefold()
    if any(word in text for word in ("code", "program", "app", "software", "website", "build")):
        return "engineering"
    if any(word in text for word in ("factory", "manufactur", "plant", "workflow", "operation")):
        return "operations"
    if any(word in text for word in ("research", "study", "investigate", "compare", "evidence")):
        return "research"
    return "general"


def _stage(coordinator: str, task_id: str, domain: str, payload: dict) -> dict:
    contract = COORDINATORS.get(coordinator)
    if not contract or domain not in contract["domains"]:
        raise MasterOrchestrationError("Coordinator is not authorized for this domain.")
    if contract["limit"] < 1:
        raise MasterOrchestrationError("Coordinator workload limit has been reached.")
    return {
        "coordinator": coordinator,
        "task_id": task_id,
        "domain": domain,
        "status": "staged",
        "workload_limit": contract["limit"],
        "findings": deepcopy(payload),
    }


def _database_store_enabled() -> bool:
    return (os.environ.get("MASTER_TASK_STORE_ENABLED", "").strip().lower() == "true"
            and bool(os.environ.get("DATABASE_URL", "").strip()))


def _store_task(task_id: str, message: str, domain: str, package: dict) -> dict:
    """Idempotently persist a task and its coordinator stages in PostgreSQL."""
    import database

    with database.connection() as conn:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS master_concierge_tasks (
                task_id VARCHAR(24) PRIMARY KEY,
                request_text VARCHAR(1200) NOT NULL,
                domain VARCHAR(24) NOT NULL,
                status VARCHAR(24) NOT NULL DEFAULT 'staged'
                    CHECK (status IN ('staged','processing','completed','failed','needs_review')),
                package JSONB NOT NULL,
                attempts INTEGER NOT NULL DEFAULT 0 CHECK (attempts >= 0),
                lease_owner VARCHAR(120),
                lease_until TIMESTAMPTZ,
                last_error VARCHAR(500) NOT NULL DEFAULT '',
                created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
                updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
            )
        """)
        conn.execute("""
            CREATE TABLE IF NOT EXISTS master_concierge_task_stages (
                task_id VARCHAR(24) NOT NULL REFERENCES master_concierge_tasks(task_id) ON DELETE CASCADE,
                coordinator VARCHAR(32) NOT NULL,
                domain VARCHAR(24) NOT NULL,
                status VARCHAR(24) NOT NULL DEFAULT 'staged'
                    CHECK (status IN ('staged','processing','completed','failed','skipped')),
                findings JSONB NOT NULL DEFAULT '{}'::jsonb,
                attempts INTEGER NOT NULL DEFAULT 0 CHECK (attempts >= 0),
                lease_owner VARCHAR(120),
                lease_until TIMESTAMPTZ,
                updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
                PRIMARY KEY (task_id, coordinator)
            )
        """)
        conn.execute("ALTER TABLE master_concierge_task_stages ADD COLUMN IF NOT EXISTS lease_owner VARCHAR(120)")
        conn.execute("ALTER TABLE master_concierge_task_stages ADD COLUMN IF NOT EXISTS lease_until TIMESTAMPTZ")
        conn.execute("CREATE INDEX IF NOT EXISTS master_concierge_tasks_status_created_idx ON master_concierge_tasks (status, created_at)")
        conn.execute("CREATE INDEX IF NOT EXISTS master_concierge_stages_coordinator_status_idx ON master_concierge_task_stages (coordinator, status, lease_until)")
        conn.execute("""
            CREATE TABLE IF NOT EXISTS master_concierge_coordinator_metrics (
                coordinator VARCHAR(32) PRIMARY KEY,
                completed_count BIGINT NOT NULL DEFAULT 0,
                failed_count BIGINT NOT NULL DEFAULT 0,
                last_completed_at TIMESTAMPTZ,
                last_failed_at TIMESTAMPTZ,
                updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
            )
        """)
        conn.execute("""
            CREATE TABLE IF NOT EXISTS master_concierge_coordinators (
                coordinator VARCHAR(32) PRIMARY KEY,
                domains TEXT[] NOT NULL,
                workload_limit INTEGER NOT NULL CHECK (workload_limit > 0),
                enabled BOOLEAN NOT NULL DEFAULT TRUE,
                updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
            )
        """)
        for name, contract in COORDINATORS.items():
            conn.execute("""
                INSERT INTO master_concierge_coordinator_metrics (coordinator)
                VALUES (%s) ON CONFLICT (coordinator) DO NOTHING
            """, (name,))
            conn.execute("""
                INSERT INTO master_concierge_coordinators
                    (coordinator, domains, workload_limit, enabled)
                VALUES (%s, %s, %s, TRUE)
                ON CONFLICT (coordinator) DO UPDATE SET
                    domains = EXCLUDED.domains,
                    workload_limit = EXCLUDED.workload_limit,
                    updated_at = NOW()
            """, (name, sorted(contract["domains"]), contract["limit"]))
        conn.execute("""
            INSERT INTO master_concierge_tasks (task_id, request_text, domain, package)
            VALUES (%s, %s, %s, %s::jsonb)
            ON CONFLICT (task_id) DO NOTHING
        """, (task_id, message, domain, json.dumps(package, ensure_ascii=False)))
        for stage in package["coordinators"]:
            conn.execute("""
                INSERT INTO master_concierge_task_stages
                    (task_id, coordinator, domain, findings)
                VALUES (%s, %s, %s, %s::jsonb)
                ON CONFLICT (task_id, coordinator) DO NOTHING
            """, (task_id, stage["coordinator"], domain,
                  json.dumps(stage["findings"], ensure_ascii=False)))
    return {"enabled": True, "persisted": True, "store": "postgresql"}


def claim_next_stage(coordinator: str, worker_id: str, lease_seconds: int = LEASE_SECONDS):
    """Lease one coordinator stage while enforcing its shared in-flight limit."""
    if coordinator not in COORDINATORS:
        raise MasterOrchestrationError("Unknown coordinator.")
    if not isinstance(worker_id, str) or not worker_id.strip() or len(worker_id) > 120:
        raise MasterOrchestrationError("A valid worker identifier is required.")
    if not isinstance(lease_seconds, int) or not 10 <= lease_seconds <= 600:
        raise MasterOrchestrationError("Lease duration must be between 10 and 600 seconds.")
    if not _database_store_enabled():
        raise MasterOrchestrationError("Durable task storage is not enabled.")
    import database
    with database.connection() as conn:
        conn.execute("""
            UPDATE master_concierge_task_stages
            SET status = 'failed', lease_owner = NULL, lease_until = NULL, updated_at = NOW(),
                findings = findings || '{"last_error":"worker lease expired after maximum attempts"}'::jsonb
            WHERE status = 'processing' AND attempts >= %s AND lease_until < NOW()
        """, (MAX_ATTEMPTS,))
        conn.execute("""
            UPDATE master_concierge_tasks AS t
            SET status = 'needs_review', last_error = 'Coordinator lease expired after maximum attempts',
                lease_owner = NULL, lease_until = NULL, updated_at = NOW()
            WHERE t.status = 'processing' AND EXISTS (
                SELECT 1 FROM master_concierge_task_stages AS s
                WHERE s.task_id = t.task_id AND s.status = 'failed'
            )
        """)
        registry = conn.execute("""
            SELECT workload_limit, enabled FROM master_concierge_coordinators
            WHERE coordinator = %s FOR UPDATE
        """, (coordinator,)).fetchone()
        if not registry or not registry["enabled"]:
            return None
        active = conn.execute("""
            SELECT COUNT(*) AS active_count
            FROM master_concierge_task_stages
            WHERE coordinator = %s AND status = 'processing' AND lease_until > NOW()
        """, (coordinator,)).fetchone()
        if active and active["active_count"] >= registry["workload_limit"]:
            return None
        row = conn.execute("""
            SELECT s.task_id, s.coordinator, s.domain, s.findings, t.request_text, t.package
            FROM master_concierge_task_stages AS s
            JOIN master_concierge_tasks AS t ON t.task_id = s.task_id
            WHERE s.coordinator = %s AND s.attempts < %s AND (
                s.status = 'staged' OR
                (s.status = 'processing' AND s.lease_until < NOW())
            ) AND t.status NOT IN ('completed','needs_review')
            ORDER BY t.created_at ASC
            LIMIT 1 FOR UPDATE OF s SKIP LOCKED
        """, (coordinator, MAX_ATTEMPTS)).fetchone()
        if not row:
            return None
        conn.execute("""
            UPDATE master_concierge_task_stages
            SET status = 'processing', attempts = attempts + 1,
                lease_owner = %s, lease_until = NOW() + (%s * INTERVAL '1 second'),
                updated_at = NOW()
            WHERE task_id = %s AND coordinator = %s
        """, (worker_id.strip(), lease_seconds, row["task_id"], coordinator))
        conn.execute("""
            UPDATE master_concierge_tasks
            SET status = 'processing', updated_at = NOW()
            WHERE task_id = %s AND status = 'staged'
        """, (row["task_id"],))
        return dict(row)


def complete_stage(task_id: str, coordinator: str, worker_id: str, findings: dict) -> bool:
    """Complete only the stage lease owned by the calling worker."""
    if not isinstance(findings, dict):
        raise MasterOrchestrationError("Coordinator findings must be structured.")
    if not _database_store_enabled():
        raise MasterOrchestrationError("Durable task storage is not enabled.")
    import database
    with database.connection() as conn:
        row = conn.execute("""
            UPDATE master_concierge_task_stages
            SET status = 'completed', findings = findings || %s::jsonb,
                lease_owner = NULL, lease_until = NULL, updated_at = NOW()
            WHERE task_id = %s AND coordinator = %s AND status = 'processing'
                AND lease_owner = %s AND lease_until > NOW()
            RETURNING task_id
        """, (json.dumps(findings, ensure_ascii=False), task_id, coordinator, worker_id)).fetchone()
        if not row:
            return False
        conn.execute("""
            INSERT INTO master_concierge_coordinator_metrics
                (coordinator, completed_count, last_completed_at, updated_at)
            VALUES (%s, 1, NOW(), NOW())
            ON CONFLICT (coordinator) DO UPDATE SET
                completed_count = master_concierge_coordinator_metrics.completed_count + 1,
                last_completed_at = NOW(), updated_at = NOW()
        """, (coordinator,))
        remaining = conn.execute("""
            SELECT COUNT(*) AS remaining
            FROM master_concierge_task_stages
            WHERE task_id = %s AND status <> 'completed'
        """, (task_id,)).fetchone()
        if remaining and remaining["remaining"] == 0:
            conn.execute("""
                UPDATE master_concierge_tasks
                SET status = 'completed', lease_owner = NULL, lease_until = NULL, updated_at = NOW()
                WHERE task_id = %s
            """, (task_id,))
        return True


def fail_stage(task_id: str, coordinator: str, worker_id: str, error: str) -> str:
    """Release a failed coordinator stage for failover, or require human review."""
    if not _database_store_enabled():
        raise MasterOrchestrationError("Durable task storage is not enabled.")
    import database
    with database.connection() as conn:
        row = conn.execute("""
            UPDATE master_concierge_task_stages
            SET status = CASE WHEN attempts >= %s THEN 'failed' ELSE 'staged' END,
                lease_owner = NULL, lease_until = NULL, updated_at = NOW(),
                findings = findings || %s::jsonb
            WHERE task_id = %s AND coordinator = %s AND status = 'processing'
                AND lease_owner = %s
            RETURNING status
        """, (MAX_ATTEMPTS, json.dumps({"last_error": str(error)[:500]}),
              task_id, coordinator, worker_id)).fetchone()
        if not row:
            raise MasterOrchestrationError("Stage lease is missing, expired, or owned by another worker.")
        conn.execute("""
            INSERT INTO master_concierge_coordinator_metrics
                (coordinator, failed_count, last_failed_at, updated_at)
            VALUES (%s, 1, NOW(), NOW())
            ON CONFLICT (coordinator) DO UPDATE SET
                failed_count = master_concierge_coordinator_metrics.failed_count + 1,
                last_failed_at = NOW(), updated_at = NOW()
        """, (coordinator,))
        if row["status"] == "failed":
            conn.execute("""
                UPDATE master_concierge_tasks
                SET status = 'needs_review', last_error = %s, lease_owner = NULL,
                    lease_until = NULL, updated_at = NOW()
                WHERE task_id = %s
            """, (str(error)[:500], task_id))
        else:
            conn.execute("""
                UPDATE master_concierge_tasks
                SET status = 'staged', lease_owner = NULL, lease_until = NULL, updated_at = NOW()
                WHERE task_id = %s AND status = 'processing'
            """, (task_id,))
        return row["status"]


def coordinator_performance() -> list:
    """Return aggregate coordinator performance counters for internal diagnostics."""
    if not _database_store_enabled():
        raise MasterOrchestrationError("Durable task storage is not enabled.")
    import database
    with database.connection() as conn:
        rows = conn.execute("""
            SELECT coordinator, completed_count, failed_count,
                   last_completed_at, last_failed_at, updated_at
            FROM master_concierge_coordinator_metrics ORDER BY coordinator
        """).fetchall()
        return [dict(row) for row in rows]


def get_task(task_id: str) -> dict | None:
    """Return a durable task and its stage records for authorized internal tooling."""
    if not isinstance(task_id, str) or len(task_id) != 24:
        raise MasterOrchestrationError("Invalid task identifier.")
    if not _database_store_enabled():
        raise MasterOrchestrationError("Durable task storage is not enabled.")
    import database
    with database.connection() as conn:
        task = conn.execute("""
            SELECT task_id, request_text, domain, status, package, attempts,
                   last_error, created_at, updated_at
            FROM master_concierge_tasks WHERE task_id = %s
        """, (task_id,)).fetchone()
        if not task:
            return None
        stages = conn.execute("""
            SELECT coordinator, domain, status, findings, attempts, updated_at
            FROM master_concierge_task_stages
            WHERE task_id = %s ORDER BY coordinator
        """, (task_id,)).fetchall()
        result = dict(task)
        result["stages"] = [dict(stage) for stage in stages]
        return result


def orchestrate(message: str, concierge_result: dict, *, research_evidence=None) -> dict:
    """Stage an API request through bounded coordinators under Master authority."""
    if not isinstance(message, str) or not message.strip() or len(message) > MAX_REQUEST_CHARS:
        raise MasterOrchestrationError("Request must contain 1 to 1,200 characters.")
    if not isinstance(concierge_result, dict):
        raise MasterOrchestrationError("Concierge result must be a structured object.")
    if research_evidence is None:
        research_evidence = []
    if not isinstance(research_evidence, list) or len(research_evidence) > 20:
        raise MasterOrchestrationError("Research evidence must be a list of at most 20 items.")
    for item in research_evidence:
        if (not isinstance(item, dict) or not isinstance(item.get("summary"), str)
                or not item.get("summary", "").strip()):
            raise MasterOrchestrationError("Each research evidence item must include a non-empty structured summary.")
        if len(item.get("summary", "")) > MAX_FINDING_CHARS:
            raise MasterOrchestrationError("A research evidence summary exceeds the size limit.")
        for field in ("claim_key", "claim_value"):
            value = item.get(field)
            if value is not None and (not isinstance(value, str) or len(value) > 160):
                raise MasterOrchestrationError("Structured research claims must be short text values.")

    clean_message = message.strip()
    domain = _domain(clean_message)
    canonical = json.dumps(
        {"message": clean_message, "result": concierge_result, "evidence": research_evidence},
        sort_keys=True, separators=(",", ":"), ensure_ascii=False, default=str,
    )
    task_id = hashlib.sha256(canonical.encode("utf-8")).hexdigest()[:24]
    intake = _stage("intake", task_id, domain, {
        "request": clean_message, "received_at": int(time.time()),
        "source": "concierge_command_api_context",
    })
    research = _stage("research", task_id, domain, {
        "scope": "submitted_evidence_and_existing_application_result",
        "external_research_performed": False,
        "evidence": str(concierge_result.get("message", ""))[:MAX_FINDING_CHARS],
        "supplied_evidence": deepcopy(research_evidence),
        "actions": deepcopy(concierge_result.get("actions", [])),
    })
    safety = _stage("safety", task_id, domain, {
        "external_actions_authorized": False,
        "payment_or_purchase_authorized": False,
        "deployment_authorized": False,
        "permission_note": "Destination routes retain their own server-side access checks.",
    })
    claim_values = {}
    conflicts = []
    for item in research_evidence:
        key, value = item.get("claim_key"), item.get("claim_value")
        if key and value is not None:
            prior = claim_values.get(key)
            if prior is not None and prior != value:
                conflicts.append({"claim_key": key, "values": [prior, value],
                                  "resolution": "master_review_required"})
            else:
                claim_values[key] = value
    synthesis = _stage("synthesis", task_id, domain, {
        "status": concierge_result.get("status", "unknown"),
        "staged_coordinator_count": 3,
        "evidence_sources": ["existing_concierge_result"] + [
            str(item.get("source", "user_supplied"))[:160] for item in research_evidence
        ],
        "conflicts_requiring_review": conflicts,
        "limitations": [
            "No external research provider was invoked.",
            "No model-provider reasoning was invoked.",
            "Coordinator execution requires a separately supervised worker.",
        ],
    })
    package = {
        "version": "greenco.master-coordinator.v2",
        "master": "master-concierge",
        "authority": "master_only",
        "execution_mode": "request_scoped_staging",
        "task_id": task_id,
        "domain": domain,
        "status": "staged_for_master_review",
        "coordinators": [intake, research, safety, synthesis],
        "master_package": {
            "request": clean_message,
            "concierge_result": deepcopy(concierge_result),
            "coordinator_findings": {
                "intake": intake["findings"], "research": research["findings"],
                "safety": safety["findings"], "synthesis": synthesis["findings"],
            },
            "master_decision": "awaiting_master_reasoning_provider",
        },
        "capabilities": {
            "live_model_reasoning": False,
            "external_research": False,
            "durable_queue": False,
            "cross_request_workload_tracking": _database_store_enabled(),
            "external_actions": False,
        },
    }
    store_enabled = _database_store_enabled()
    package["task_store"] = {
        "enabled": store_enabled,
        "persisted": store_enabled,
        "store": "postgresql" if store_enabled else None,
        "reason": None if store_enabled else "disabled_or_unconfigured",
    }
    package["capabilities"]["durable_queue"] = store_enabled
    package["capabilities"]["cross_request_workload_tracking"] = store_enabled
    if store_enabled:
        _store_task(task_id, clean_message, domain, package)
    return package
