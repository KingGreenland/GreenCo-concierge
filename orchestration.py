"""Persistent, approval-bounded task orchestration for GreenCo.

This module routes and tracks work; it does not execute arbitrary code or call
external providers. Specialist execution adapters are deliberately separate.
"""
import json
import os
import time
import threading
import uuid
from dataclasses import dataclass
from typing import Iterable

import database

_SCHEMA_READY = False
_SCHEMA_LOCK = threading.Lock()

SCHEMA = (
    """
    CREATE TABLE IF NOT EXISTS gc_resources (
      resource_id TEXT PRIMARY KEY,
      tenant_id TEXT NOT NULL,
      resource_kind TEXT NOT NULL,
      purpose TEXT NOT NULL,
      provider TEXT NOT NULL DEFAULT 'internal',
      status TEXT NOT NULL DEFAULT 'active'
        CHECK (status IN ('active','degraded','paused','retired')),
      capacity INTEGER NOT NULL CHECK (capacity > 0),
      used_capacity INTEGER NOT NULL DEFAULT 0 CHECK (used_capacity >= 0),
      isolated BOOLEAN NOT NULL DEFAULT TRUE,
      monthly_cost_usd NUMERIC(10,2) NOT NULL DEFAULT 0 CHECK (monthly_cost_usd >= 0),
      metadata JSONB NOT NULL DEFAULT '{}'::jsonb,
      created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
      updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
    )
    """,
    """
    CREATE TABLE IF NOT EXISTS gc_workers (
      worker_id TEXT PRIMARY KEY,
      tenant_id TEXT NOT NULL,
      resource_id TEXT REFERENCES gc_resources(resource_id) ON DELETE RESTRICT,
      display_name TEXT NOT NULL,
      role TEXT NOT NULL,
      capabilities JSONB NOT NULL DEFAULT '[]'::jsonb,
      status TEXT NOT NULL DEFAULT 'registered'
        CHECK (status IN ('registered','active','busy','degraded','paused','retired')),
      executor_enabled BOOLEAN NOT NULL DEFAULT FALSE,
      max_concurrency INTEGER NOT NULL DEFAULT 1 CHECK (max_concurrency BETWEEN 1 AND 32),
      active_tasks INTEGER NOT NULL DEFAULT 0 CHECK (active_tasks >= 0),
      heartbeat_at TIMESTAMPTZ,
      created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
      updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
    )
    """,
    "ALTER TABLE gc_workers ADD COLUMN IF NOT EXISTS executor_enabled BOOLEAN NOT NULL DEFAULT FALSE",
    "ALTER TABLE gc_workers ALTER COLUMN status SET DEFAULT 'registered'",
    "ALTER TABLE gc_workers DROP CONSTRAINT IF EXISTS gc_workers_status_check",
    "ALTER TABLE gc_workers ADD CONSTRAINT gc_workers_status_check CHECK (status IN ('registered','active','busy','degraded','paused','retired'))",
    "CREATE INDEX IF NOT EXISTS gc_workers_tenant_status_idx ON gc_workers (tenant_id, status)",
    """
    CREATE TABLE IF NOT EXISTS gc_tasks (
      task_id TEXT PRIMARY KEY,
      project_id TEXT NOT NULL,
      tenant_id TEXT NOT NULL,
      title TEXT NOT NULL,
      description TEXT NOT NULL DEFAULT '',
      required_capabilities JSONB NOT NULL DEFAULT '[]'::jsonb,
      priority SMALLINT NOT NULL DEFAULT 5 CHECK (priority BETWEEN 1 AND 10),
      status TEXT NOT NULL DEFAULT 'queued'
        CHECK (status IN ('queued','assigned','running','blocked','completed','failed','cancelled')),
      assigned_worker_id TEXT REFERENCES gc_workers(worker_id) ON DELETE RESTRICT,
      payload JSONB NOT NULL DEFAULT '{}'::jsonb,
      result JSONB,
      attempts INTEGER NOT NULL DEFAULT 0 CHECK (attempts >= 0),
      max_attempts INTEGER NOT NULL DEFAULT 3 CHECK (max_attempts BETWEEN 1 AND 10),
      lease_expires_at TIMESTAMPTZ,
      created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
      updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
    )
    """,
    "CREATE INDEX IF NOT EXISTS gc_tasks_queue_idx ON gc_tasks (tenant_id, status, priority DESC, created_at)",
    "CREATE INDEX IF NOT EXISTS gc_tasks_worker_idx ON gc_tasks (assigned_worker_id, status)",
    """
    CREATE TABLE IF NOT EXISTS gc_task_events (
      event_id BIGSERIAL PRIMARY KEY,
      task_id TEXT NOT NULL REFERENCES gc_tasks(task_id) ON DELETE RESTRICT,
      tenant_id TEXT NOT NULL,
      event_type TEXT NOT NULL,
      actor TEXT NOT NULL,
      details JSONB NOT NULL DEFAULT '{}'::jsonb,
      created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
    )
    """,
    "CREATE INDEX IF NOT EXISTS gc_task_events_task_idx ON gc_task_events (task_id, created_at)",
    """
    CREATE TABLE IF NOT EXISTS gc_runtime_heartbeats (
      component_id TEXT PRIMARY KEY,
      tenant_id TEXT NOT NULL,
      component_type TEXT NOT NULL,
      status TEXT NOT NULL,
      details JSONB NOT NULL DEFAULT '{}'::jsonb,
      heartbeat_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
    )
    """,
)


class OrchestrationError(ValueError):
    pass


@dataclass(frozen=True)
class WorkerCandidate:
    worker_id: str
    tenant_id: str
    capabilities: tuple
    status: str
    active_tasks: int
    max_concurrency: int
    executor_enabled: bool = True


def validate_capabilities(values: Iterable[str]) -> list[str]:
    if isinstance(values, (str, bytes)) or not isinstance(values, (list, tuple, set)):
        raise OrchestrationError("Capabilities must be a list of names.")
    cleaned = []
    for value in values:
        if not isinstance(value, str):
            raise OrchestrationError("Each capability must be text.")
        item = value.strip().lower()
        if not item or len(item) > 64 or not all(c.isalnum() or c in "-_." for c in item):
            raise OrchestrationError("Capability names may contain letters, numbers, dots, underscores and hyphens.")
        if item not in cleaned:
            cleaned.append(item)
    if len(cleaned) > 32:
        raise OrchestrationError("A maximum of 32 capabilities is allowed.")
    return sorted(cleaned)


def choose_worker(candidates: Iterable[WorkerCandidate], tenant_id: str,
                  required_capabilities: Iterable[str]) -> WorkerCandidate | None:
    """Deterministic least-loaded selection; never crosses tenant boundaries."""
    required = set(validate_capabilities(required_capabilities))
    eligible = []
    for worker in candidates:
        if worker.tenant_id != tenant_id or worker.status != "active":
            continue
        if not worker.executor_enabled:
            continue
        if worker.max_concurrency < 1 or worker.active_tasks >= worker.max_concurrency:
            continue
        if not required.issubset(set(worker.capabilities)):
            continue
        eligible.append(worker)
    if not eligible:
        return None
    return min(
        eligible,
        key=lambda w: (
            w.active_tasks / w.max_concurrency,
            w.active_tasks,
            w.worker_id,
        ),
    )


def initialize():
    global _SCHEMA_READY
    if _SCHEMA_READY:
        return
    with _SCHEMA_LOCK:
        if _SCHEMA_READY:
            return
        with database.connection() as conn:
            for statement in SCHEMA:
                conn.execute(statement)
        _SCHEMA_READY = True


def register_resource(tenant_id, resource_kind, purpose, capacity=1,
                      isolated=True, provider="internal", monthly_cost_usd=0):
    if not tenant_id or not resource_kind or not purpose:
        raise OrchestrationError("Tenant, resource kind and purpose are required.")
    if not isinstance(capacity, int) or capacity < 1 or capacity > 10000:
        raise OrchestrationError("Resource capacity must be an integer from 1 to 10000.")
    if provider != "internal" or float(monthly_cost_usd) != 0:
        raise OrchestrationError("External or paid resources require a separate owner-approved provisioning workflow.")
    if isolated is not True:
        raise OrchestrationError("New tenant resources must be isolated.")
    resource_id = "gcr-" + uuid.uuid4().hex[:20]
    with database.connection() as conn:
        row = conn.execute(
            """
            INSERT INTO gc_resources
              (resource_id, tenant_id, resource_kind, purpose, provider, capacity, isolated, monthly_cost_usd)
            VALUES (%s,%s,%s,%s,%s,%s,%s,%s)
            RETURNING resource_id, tenant_id, resource_kind, purpose, status, capacity, used_capacity, isolated
            """,
            (resource_id, tenant_id, resource_kind, purpose, provider, capacity, isolated, monthly_cost_usd),
        ).fetchone()
        return row


def register_worker(tenant_id, display_name, role, capabilities,
                    resource_id=None, max_concurrency=1):
    caps = validate_capabilities(capabilities)
    if not tenant_id or not display_name.strip() or not role.strip():
        raise OrchestrationError("Tenant, worker name and role are required.")
    if not isinstance(max_concurrency, int) or not 1 <= max_concurrency <= 32:
        raise OrchestrationError("Worker concurrency must be between 1 and 32.")
    worker_id = "gcw-" + uuid.uuid4().hex[:20]
    with database.connection() as conn:
        if resource_id:
            resource = conn.execute(
                "SELECT tenant_id, status, isolated FROM gc_resources WHERE resource_id=%s FOR UPDATE",
                (resource_id,),
            ).fetchone()
            if not resource or resource["tenant_id"] != tenant_id or resource["status"] != "active" or not resource["isolated"]:
                raise OrchestrationError("Worker resource is unavailable or outside this tenant.")
            capacity_row = conn.execute(
                "UPDATE gc_resources SET used_capacity=used_capacity+1, updated_at=NOW() WHERE resource_id=%s AND used_capacity < capacity RETURNING resource_id",
                (resource_id,),
            ).fetchone()
            if not capacity_row:
                raise OrchestrationError("Worker resource has no unused capacity.")
        else:
            resource_id = "gcr-" + uuid.uuid4().hex[:20]
            conn.execute(
                """
                INSERT INTO gc_resources
                  (resource_id, tenant_id, resource_kind, purpose, provider, capacity,
                   used_capacity, isolated, monthly_cost_usd)
                VALUES (%s,%s,'worker_workspace',%s,'internal',1,1,TRUE,0)
                """,
                (resource_id, tenant_id, "Isolated logical workspace for " + display_name.strip()[:100]),
            )
        row = conn.execute(
            """
            INSERT INTO gc_workers
              (worker_id, tenant_id, resource_id, display_name, role, capabilities, status, executor_enabled, max_concurrency, heartbeat_at)
            VALUES (%s,%s,%s,%s,%s,%s::jsonb,'registered',FALSE,%s,NULL)
            RETURNING worker_id, tenant_id, resource_id, display_name, role, capabilities,
                      status, executor_enabled, max_concurrency, active_tasks, heartbeat_at
            """,
            (worker_id, tenant_id, resource_id, display_name.strip()[:100], role.strip()[:80],
             json.dumps(caps), max_concurrency),
        ).fetchone()
        return row


def create_task(tenant_id, project_id, title, description, required_capabilities,
                priority=5, payload=None, max_attempts=3):
    caps = validate_capabilities(required_capabilities)
    if not tenant_id or not project_id or not title.strip():
        raise OrchestrationError("Tenant, project and task title are required.")
    if not isinstance(priority, int) or not 1 <= priority <= 10:
        raise OrchestrationError("Priority must be between 1 and 10.")
    if not isinstance(max_attempts, int) or not 1 <= max_attempts <= 10:
        raise OrchestrationError("Maximum attempts must be between 1 and 10.")
    task_id = "gct-" + uuid.uuid4().hex[:20]
    with database.connection() as conn:
        row = conn.execute(
            """
            INSERT INTO gc_tasks
              (task_id, project_id, tenant_id, title, description, required_capabilities,
               priority, payload, max_attempts)
            VALUES (%s,%s,%s,%s,%s,%s::jsonb,%s,%s::jsonb,%s)
            RETURNING task_id, project_id, tenant_id, title, status, priority, created_at
            """,
            (task_id, project_id, tenant_id, title.strip()[:180], (description or "")[:4000],
             json.dumps(caps), priority, json.dumps(payload or {}), max_attempts),
        ).fetchone()
        conn.execute(
            "INSERT INTO gc_task_events (task_id, tenant_id, event_type, actor, details) VALUES (%s,%s,'created','owner',%s::jsonb)",
            (task_id, tenant_id, json.dumps({"required_capabilities": caps})),
        )
        return row


def dispatch_queued_tasks(tenant_id, limit=25, lease_seconds=300):
    """Assign queued tasks atomically; does not execute the task payload."""
    if not isinstance(limit, int) or not 1 <= limit <= 100:
        raise OrchestrationError("Dispatch limit must be between 1 and 100.")
    assigned = []
    with database.connection() as conn:
        tasks = conn.execute(
            """
            SELECT task_id, tenant_id, required_capabilities
            FROM gc_tasks
            WHERE tenant_id=%s AND status='queued'
            ORDER BY priority DESC, created_at ASC
            LIMIT %s FOR UPDATE SKIP LOCKED
            """,
            (tenant_id, limit),
        ).fetchall()
        for task in tasks:
            workers = conn.execute(
                """
                SELECT worker_id, tenant_id, capabilities, status, active_tasks, max_concurrency
                FROM gc_workers
                WHERE tenant_id=%s AND status='active' AND executor_enabled=TRUE AND active_tasks < max_concurrency
                ORDER BY active_tasks::numeric / max_concurrency, active_tasks, worker_id
                FOR UPDATE SKIP LOCKED
                """,
                (tenant_id,),
            ).fetchall()
            required = set(task["required_capabilities"] or [])
            chosen = None
            for worker in workers:
                if required.issubset(set(worker["capabilities"] or [])):
                    chosen = worker
                    break
            if chosen is None:
                continue
            changed = conn.execute(
                """
                UPDATE gc_tasks
                SET status='assigned', assigned_worker_id=%s,
                    lease_expires_at=NOW() + (%s * INTERVAL '1 second'), updated_at=NOW()
                WHERE task_id=%s AND status='queued'
                RETURNING task_id, assigned_worker_id, status
                """,
                (chosen["worker_id"], lease_seconds, task["task_id"]),
            ).fetchone()
            if changed:
                conn.execute(
                    "UPDATE gc_workers SET active_tasks=active_tasks+1, status=CASE WHEN active_tasks+1 >= max_concurrency THEN 'busy' ELSE status END, updated_at=NOW() WHERE worker_id=%s",
                    (chosen["worker_id"],),
                )
                conn.execute(
                    "INSERT INTO gc_task_events (task_id, tenant_id, event_type, actor, details) VALUES (%s,%s,'assigned','coordinator',%s::jsonb)",
                    (task["task_id"], tenant_id, json.dumps({"worker_id": chosen["worker_id"]})),
                )
                assigned.append(changed)
    return assigned


def claim_task(worker_id, task_id, lease_seconds=300):
    with database.connection() as conn:
        row = conn.execute(
            """
            UPDATE gc_tasks
            SET status='running', lease_expires_at=NOW() + (%s * INTERVAL '1 second'), updated_at=NOW()
            WHERE task_id = (
              SELECT task_id FROM gc_tasks
              WHERE assigned_worker_id=%s AND status='assigned'
                AND task_id=%s
              ORDER BY priority DESC, created_at
              LIMIT 1 FOR UPDATE SKIP LOCKED
            )
            RETURNING task_id, tenant_id, project_id, title, description, payload
            """,
            (lease_seconds, worker_id, task_id),
        ).fetchone()
        if row:
            conn.execute(
                "INSERT INTO gc_task_events (task_id, tenant_id, event_type, actor) VALUES (%s,%s,'started',%s)",
                (row["task_id"], row["tenant_id"], worker_id),
            )
        return row


def finish_task(task_id, worker_id, result=None, failed=False, error_code=None):
    status = "failed" if failed else "completed"
    with database.connection() as conn:
        row = conn.execute(
            """
            UPDATE gc_tasks SET status=%s, result=%s::jsonb, lease_expires_at=NULL, updated_at=NOW()
            WHERE task_id=%s AND assigned_worker_id=%s AND status IN ('assigned','running')
            RETURNING task_id, tenant_id
            """,
            (status, json.dumps(result or {}), task_id, worker_id),
        ).fetchone()
        if not row:
            raise OrchestrationError("Task is not owned by this worker or is no longer active.")
        conn.execute(
            "UPDATE gc_workers SET active_tasks=GREATEST(active_tasks-1,0), status=CASE WHEN status='busy' THEN 'active' ELSE status END, updated_at=NOW() WHERE worker_id=%s",
            (worker_id,),
        )
        conn.execute(
            "INSERT INTO gc_task_events (task_id, tenant_id, event_type, actor, details) VALUES (%s,%s,%s,%s,%s::jsonb)",
            (task_id, row["tenant_id"], status, worker_id,
             json.dumps({"error_code": error_code} if failed else {"result_recorded": True})),
        )
        return {"task_id": task_id, "status": status}


def heartbeat(component_id, tenant_id, component_type, status="healthy", details=None):
    if status not in {"healthy", "degraded", "paused"}:
        raise OrchestrationError("Unsupported heartbeat status.")
    with database.connection() as conn:
        conn.execute(
            """
            INSERT INTO gc_runtime_heartbeats (component_id, tenant_id, component_type, status, details, heartbeat_at)
            VALUES (%s,%s,%s,%s,%s::jsonb,NOW())
            ON CONFLICT (component_id) DO UPDATE SET
              status=EXCLUDED.status, details=EXCLUDED.details, heartbeat_at=NOW()
            WHERE gc_runtime_heartbeats.tenant_id=EXCLUDED.tenant_id
            """,
            (component_id, tenant_id, component_type, status, json.dumps(details or {})),
        )
        if component_type == "worker":
            conn.execute(
                """
                UPDATE gc_workers
                SET heartbeat_at=NOW(),
                    status=CASE
                        WHEN %s='paused' THEN 'paused'
                        WHEN %s='degraded' THEN 'degraded'
                        WHEN executor_enabled AND active_tasks >= max_concurrency THEN 'busy'
                        WHEN executor_enabled THEN 'active'
                        ELSE 'registered'
                    END,
                    updated_at=NOW()
                WHERE worker_id=%s AND tenant_id=%s
                """,
                (status, status, component_id, tenant_id),
            )
            if status == "healthy":
                conn.execute(
                    """
                    UPDATE gc_tasks
                    SET lease_expires_at=NOW() + (300 * INTERVAL '1 second'), updated_at=NOW()
                    WHERE assigned_worker_id=%s AND tenant_id=%s AND status IN ('assigned','running')
                    """,
                    (component_id, tenant_id),
                )


def monitor_stale_workers(tenant_id, stale_after_seconds=90):
    """Mark workers degraded when their heartbeat expires; never reassign silently."""
    with database.connection() as conn:
        rows = conn.execute(
            """
            UPDATE gc_workers
            SET status='degraded', updated_at=NOW()
            WHERE tenant_id=%s AND status IN ('active','busy')
              AND (heartbeat_at IS NULL OR heartbeat_at < NOW() - (%s * INTERVAL '1 second'))
            RETURNING worker_id
            """,
            (tenant_id, stale_after_seconds),
        ).fetchall()
        for row in rows:
            conn.execute(
                "INSERT INTO gc_runtime_heartbeats (component_id, tenant_id, component_type, status, details, heartbeat_at) VALUES (%s,%s,'worker','degraded',%s::jsonb,NOW()) ON CONFLICT (component_id) DO UPDATE SET status='degraded', details=EXCLUDED.details, heartbeat_at=NOW()",
                (row["worker_id"], tenant_id, json.dumps({"reason": "heartbeat_timeout"})),
            )
        return [row["worker_id"] for row in rows]


def recovery_target_status(attempts, max_attempts):
    return "failed" if attempts + 1 >= max_attempts else "queued"


def recover_expired_tasks(tenant_id, limit=100):
    """Requeue expired leases with bounded retries; fail exhausted tasks."""
    recovered = []
    with database.connection() as conn:
        rows = conn.execute(
            """
            SELECT task_id, assigned_worker_id, attempts, max_attempts
            FROM gc_tasks
            WHERE tenant_id=%s AND status IN ('assigned','running')
              AND lease_expires_at < NOW()
            ORDER BY lease_expires_at
            LIMIT %s FOR UPDATE SKIP LOCKED
            """,
            (tenant_id, limit),
        ).fetchall()
        for row in rows:
            next_status = recovery_target_status(row["attempts"], row["max_attempts"])
            conn.execute(
                """
                UPDATE gc_tasks SET status=%s, assigned_worker_id=NULL, attempts=attempts+1,
                    lease_expires_at=NULL, updated_at=NOW() WHERE task_id=%s
                """,
                (next_status, row["task_id"]),
            )
            if row["assigned_worker_id"]:
                conn.execute(
                    "UPDATE gc_workers SET active_tasks=GREATEST(active_tasks-1,0), status=CASE WHEN status='busy' THEN 'active' ELSE status END, updated_at=NOW() WHERE worker_id=%s",
                    (row["assigned_worker_id"],),
                )
            conn.execute(
                "INSERT INTO gc_task_events (task_id, tenant_id, event_type, actor, details) VALUES (%s,%s,'lease_expired','recovery',%s::jsonb)",
                (row["task_id"], tenant_id, json.dumps({"next_status": next_status})),
            )
            recovered.append({"task_id": row["task_id"], "status": next_status})
    return recovered


def list_overview(tenant_id, limit=100):
    with database.connection() as conn:
        resources = conn.execute(
            "SELECT resource_id, resource_kind, purpose, status, capacity, used_capacity, isolated, created_at FROM gc_resources WHERE tenant_id=%s ORDER BY created_at DESC LIMIT %s",
            (tenant_id, limit),
        ).fetchall()
        workers = conn.execute(
            "SELECT worker_id, resource_id, display_name, role, capabilities, status, executor_enabled, max_concurrency, active_tasks, heartbeat_at FROM gc_workers WHERE tenant_id=%s ORDER BY created_at DESC LIMIT %s",
            (tenant_id, limit),
        ).fetchall()
        tasks = conn.execute(
            "SELECT task_id, project_id, title, priority, status, assigned_worker_id, attempts, created_at, updated_at FROM gc_tasks WHERE tenant_id=%s ORDER BY priority DESC, created_at DESC LIMIT %s",
            (tenant_id, limit),
        ).fetchall()
        heartbeats = conn.execute(
            "SELECT component_id, component_type, status, heartbeat_at, details FROM gc_runtime_heartbeats WHERE tenant_id=%s ORDER BY heartbeat_at DESC LIMIT %s",
            (tenant_id, limit),
        ).fetchall()
        return {"resources": resources, "workers": workers, "tasks": tasks, "heartbeats": heartbeats}


def task_events(task_id, tenant_id, limit=200):
    with database.connection() as conn:
        return conn.execute(
            "SELECT event_type, actor, details, created_at FROM gc_task_events WHERE task_id=%s AND tenant_id=%s ORDER BY created_at, event_id LIMIT %s",
            (task_id, tenant_id, limit),
        ).fetchall()
