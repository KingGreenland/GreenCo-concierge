"""Durable service-scoped Concierge work-order queue and isolated module dispatcher.

This queue records work; it never executes arbitrary payload text. Only explicitly
registered Python adapters can receive jobs. Approval-gated work stays blocked.
"""
from __future__ import annotations

import hashlib
import json
from concurrent.futures import ThreadPoolExecutor
import threading
import os
import time
import uuid
from typing import Any, Callable

import database

ALLOWED_DOMAINS = {"general", "security", "software", "program_creation", "research", "operations", "video", "member_support", "billing", "finance", "investment", "payments", "infrastructure", "identity", "creator", "engineering", "manufacturing", "legal", "testing", "knowledge", "support"}
STATUSES = {"queued", "processing", "blocked_approval", "completed", "retry_wait", "dead_letter"}
MAX_PAYLOAD_BYTES = 64_000

CLONE_SERVICE_ID = "srv-dc9j8jou01pc73a9sa10"
MASTER_SERVICE_ID = "srv-dc83l9tg1s2s738k9cfg"


def current_service_scope() -> str:
    """Return the fixed work-queue ownership partition for this Render service."""
    service_id = os.environ.get("RENDER_SERVICE_ID", "").strip()
    if service_id == CLONE_SERVICE_ID:
        return "clone"
    if service_id == MASTER_SERVICE_ID:
        return "master"
    return "local"


def worker_enabled_by_environment() -> bool:
    """Use a distinct opt-in for the clone; legacy Master flags cannot start it."""
    flag = (
        "GREENCO_CLONE_COORDINATOR_WORKER_ENABLED"
        if current_service_scope() == "clone"
        else "GREENCO_COORDINATOR_WORKER_ENABLED"
    )
    return os.environ.get(flag, "").strip().lower() == "true"
DEFAULT_LEASE_SECONDS = 180
DEFAULT_MAX_ATTEMPTS = 6
MAX_RETRY_SECONDS = 1800
WORK_ORDER_HEARTBEAT_INTERVAL_SECONDS = 30


class WorkOrderError(ValueError):
    """Invalid work-order data or worker configuration."""


def _clean_text(value: Any, field: str, maximum: int, *, required: bool = True) -> str:
    if not isinstance(value, str):
        raise WorkOrderError(f"{field} must be text.")
    value = value.strip()
    if required and not value:
        raise WorkOrderError(f"{field} is required.")
    if len(value) > maximum:
        raise WorkOrderError(f"{field} is too long.")
    return value


def _uuid(value: Any, field: str = "work_order_id") -> str:
    try:
        return str(uuid.UUID(str(value)))
    except (TypeError, ValueError, AttributeError):
        raise WorkOrderError(f"{field} must be a valid UUID.") from None


def _json_safe_object(value: Any, field: str) -> dict:
    """Normalize adapter/database-native values before durable JSONB persistence."""
    if not isinstance(value, dict):
        raise WorkOrderError(f"{field} must be an object.")
    try:
        normalized = json.loads(json.dumps(value, sort_keys=True, separators=(",", ":"), default=str))
    except (TypeError, ValueError):
        raise WorkOrderError(f"{field} must be serializable as JSON.") from None
    if len(json.dumps(normalized, sort_keys=True, separators=(",", ":")).encode("utf-8")) > MAX_PAYLOAD_BYTES:
        raise WorkOrderError(f"{field} exceeds the size limit.")
    return normalized


def _json_object(value: Any, field: str) -> dict:
    if not isinstance(value, dict):
        raise WorkOrderError(f"{field} must be an object.")
    try:
        encoded = json.dumps(value, sort_keys=True, separators=(",", ":"))
    except (TypeError, ValueError):
        raise WorkOrderError(f"{field} must contain JSON-safe values.") from None
    if len(encoded.encode("utf-8")) > MAX_PAYLOAD_BYTES:
        raise WorkOrderError(f"{field} exceeds the size limit.")
    return value


def initialize() -> None:
    database.initialize_once()
    # The AI registry is required to enforce per-AI lifecycle and concurrency policy.
    import greenco_ai_registry
    greenco_ai_registry.ensure_schema()
    with database.connection() as conn:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS concierge_work_orders (
                work_order_id UUID PRIMARY KEY,
                idempotency_key VARCHAR(180) NOT NULL UNIQUE,
                source VARCHAR(80) NOT NULL,
                domain VARCHAR(40) NOT NULL,
                objective VARCHAR(500) NOT NULL,
                priority SMALLINT NOT NULL DEFAULT 50 CHECK (priority BETWEEN 0 AND 100),
                dependencies JSONB NOT NULL DEFAULT '[]'::jsonb,
                required_capabilities JSONB NOT NULL DEFAULT '[]'::jsonb,
                payload JSONB NOT NULL DEFAULT '{}'::jsonb,
                service_scope VARCHAR(40) NOT NULL DEFAULT 'legacy_unscoped',
                status VARCHAR(24) NOT NULL DEFAULT 'queued'
                    CHECK (status IN ('queued','processing','blocked_approval','completed','retry_wait','dead_letter')),
                requires_approval BOOLEAN NOT NULL DEFAULT FALSE,
                attempts INTEGER NOT NULL DEFAULT 0 CHECK (attempts >= 0),
                max_attempts INTEGER NOT NULL DEFAULT 6 CHECK (max_attempts BETWEEN 1 AND 20),
                lease_owner VARCHAR(120),
                lease_expires_at TIMESTAMPTZ,
                heartbeat_at TIMESTAMPTZ,
                next_attempt_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
                result JSONB,
                evidence_ref TEXT,
                last_error_code VARCHAR(80),
                created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
                updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
                started_at TIMESTAMPTZ,
                completed_at TIMESTAMPTZ
            )
        """)
        conn.execute("ALTER TABLE concierge_work_orders ADD COLUMN IF NOT EXISTS service_scope VARCHAR(40) NOT NULL DEFAULT 'legacy_unscoped'")
        conn.execute("CREATE INDEX IF NOT EXISTS concierge_work_orders_scope_due_idx ON concierge_work_orders (service_scope, status, next_attempt_at, priority DESC, created_at)")
        conn.execute("CREATE INDEX IF NOT EXISTS concierge_work_orders_due_idx ON concierge_work_orders (status, next_attempt_at, priority DESC, created_at)")
        conn.execute("CREATE INDEX IF NOT EXISTS concierge_work_orders_lease_idx ON concierge_work_orders (status, lease_expires_at)")
        conn.execute("""
            CREATE TABLE IF NOT EXISTS concierge_work_order_approval_audit (
                approval_id BIGSERIAL PRIMARY KEY,
                work_order_id UUID NOT NULL REFERENCES concierge_work_orders(work_order_id) ON DELETE RESTRICT,
                approved_by VARCHAR(254) NOT NULL,
                action VARCHAR(24) NOT NULL CHECK (action IN ('approved')),
                approval_note TEXT,
                created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
            )
        """)
        conn.execute("CREATE INDEX IF NOT EXISTS concierge_work_order_approval_audit_idx ON concierge_work_order_approval_audit (work_order_id, created_at DESC)")
        conn.execute("""
            CREATE TABLE IF NOT EXISTS concierge_coordinator_runtime_state (
                worker_id VARCHAR(180) PRIMARY KEY,
                service_id VARCHAR(120) NOT NULL,
                instance_id VARCHAR(120),
                state VARCHAR(16) NOT NULL DEFAULT 'running'
                    CHECK (state IN ('running','paused','stopped')),
                started_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
                last_heartbeat_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
                last_checkpoint_at TIMESTAMPTZ,
                last_work_order_id UUID REFERENCES concierge_work_orders(work_order_id) ON DELETE SET NULL,
                last_error_code VARCHAR(80),
                updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
            )
        """)
        conn.execute("CREATE INDEX IF NOT EXISTS concierge_coordinator_runtime_service_idx ON concierge_coordinator_runtime_state (service_id, last_heartbeat_at DESC)")
        conn.execute("""
            CREATE TABLE IF NOT EXISTS concierge_coordinator_runtime_events (
                event_id BIGSERIAL PRIMARY KEY,
                worker_id VARCHAR(180) NOT NULL,
                service_id VARCHAR(120) NOT NULL,
                event_type VARCHAR(32) NOT NULL,
                work_order_id UUID REFERENCES concierge_work_orders(work_order_id) ON DELETE SET NULL,
                details JSONB NOT NULL DEFAULT '{}'::jsonb,
                created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
            )
        """)
        conn.execute("CREATE INDEX IF NOT EXISTS concierge_coordinator_runtime_events_idx ON concierge_coordinator_runtime_events (service_id, created_at DESC)")
        conn.execute("""
            CREATE TABLE IF NOT EXISTS concierge_coordinator_training_examples (
                example_id BIGSERIAL PRIMARY KEY,
                work_order_id UUID REFERENCES concierge_work_orders(work_order_id) ON DELETE SET NULL,
                expected_domain VARCHAR(40) NOT NULL,
                expected_priority SMALLINT NOT NULL CHECK (expected_priority BETWEEN 0 AND 100),
                expected_capabilities JSONB NOT NULL DEFAULT '[]'::jsonb,
                observed_domain VARCHAR(40),
                observed_priority SMALLINT,
                outcome VARCHAR(24) NOT NULL DEFAULT 'pending'
                    CHECK (outcome IN ('pending','passed','failed','human_review')),
                reviewer_note TEXT,
                created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
                reviewed_at TIMESTAMPTZ
            )
        """)


class PostgresWorkOrderStore:
    """PostgreSQL persistence with atomic claims, idempotency and lease recovery."""

    def enqueue(self, item: dict) -> dict:
        if not isinstance(item, dict):
            raise WorkOrderError("A work order must be an object.")
        domain = _clean_text(item.get("domain"), "domain", 40)
        if domain not in ALLOWED_DOMAINS:
            raise WorkOrderError("Unsupported work-order domain.")
        priority = item.get("priority", 50)
        if isinstance(priority, bool) or not isinstance(priority, int) or not 0 <= priority <= 100:
            raise WorkOrderError("priority must be an integer from 0 to 100.")
        deps = item.get("dependencies", [])
        caps = item.get("required_capabilities", [])
        if not isinstance(deps, list) or len(deps) > 100:
            raise WorkOrderError("dependencies must be a list of at most 100 work-order IDs.")
        deps = [_uuid(x, "dependency") for x in deps]
        if not isinstance(caps, list) or len(caps) > 40:
            raise WorkOrderError("required_capabilities must be a list of at most 40 entries.")
        caps = [_clean_text(x, "capability", 80) for x in caps]
        payload = _json_object(item.get("payload", {}), "payload")
        service_scope = _clean_text(item.get("service_scope", "legacy_unscoped"), "service_scope", 40)
        work_id = _uuid(item.get("work_order_id") or uuid.uuid4())
        idem = _clean_text(item.get("idempotency_key") or work_id, "idempotency_key", 180)
        max_attempts = item.get("max_attempts", DEFAULT_MAX_ATTEMPTS)
        if isinstance(max_attempts, bool) or not isinstance(max_attempts, int) or not 1 <= max_attempts <= 20:
            raise WorkOrderError("max_attempts must be between 1 and 20.")
        requires_approval = item.get("requires_approval", False)
        if not isinstance(requires_approval, bool):
            raise WorkOrderError("requires_approval must be a boolean.")
        status = "blocked_approval" if requires_approval else "queued"
        with database.connection() as conn:
            row = conn.execute("""
                INSERT INTO concierge_work_orders (
                    work_order_id, idempotency_key, source, domain, objective, priority,
                    dependencies, required_capabilities, payload, service_scope, status, requires_approval,
                    max_attempts
                ) VALUES (%s::uuid,%s,%s,%s,%s,%s,%s::jsonb,%s::jsonb,%s::jsonb,%s,%s,%s,%s)
                ON CONFLICT (idempotency_key) DO UPDATE
                    SET idempotency_key = EXCLUDED.idempotency_key
                RETURNING work_order_id::text AS work_order_id, status, created_at
            """, (
                work_id, idem, _clean_text(item.get("source", "coordinator"), "source", 80),
                domain, _clean_text(item.get("objective"), "objective", 500), priority,
                json.dumps(deps), json.dumps(caps), json.dumps(payload), service_scope, status,
                requires_approval, max_attempts,
            )).fetchone()
        return dict(row)

    def approve(self, work_order_id: str, approved_by: str, note: str | None = None) -> bool:
        """Approve one blocked work order and write an immutable approver/time audit row."""
        work_id = _uuid(work_order_id)
        actor = _clean_text(approved_by, "approved_by", 254)
        approval_note = _clean_text(note or "", "approval_note", 1000, required=False)
        scope = current_service_scope()
        scope_filter = scope if scope in {"clone", "master"} else None
        with database.connection() as conn:
            row = conn.execute("""
                UPDATE concierge_work_orders
                SET requires_approval = FALSE, status = 'queued', updated_at = NOW()
                WHERE work_order_id = %s::uuid AND status = 'blocked_approval'
                  AND (%s::text IS NULL OR service_scope=%s)
                RETURNING work_order_id
            """, (work_id, scope_filter, scope_filter)).fetchone()
            if row is not None:
                conn.execute("""
                    INSERT INTO concierge_work_order_approval_audit
                        (work_order_id, approved_by, action, approval_note)
                    VALUES (%s::uuid, %s, 'approved', %s)
                """, (work_id, actor, approval_note or None))
        return row is not None

    def claim_next(self, worker_id: str, domains: list[str], lease_seconds: int = DEFAULT_LEASE_SECONDS,
                   capabilities_by_domain: dict[str, list[str]] | None = None,
                   minimum_capabilities_by_domain: dict[str, list[str]] | None = None,
                   service_scope: str | None = None):
        if not isinstance(lease_seconds, int) or not 15 <= lease_seconds <= 3600:
            raise WorkOrderError("lease_seconds must be between 15 and 3600.")
        if not domains or any(d not in ALLOWED_DOMAINS for d in domains):
            raise WorkOrderError("Worker must declare supported work-order domains.")
        worker = _clean_text(worker_id, "worker_id", 120)
        scope = _clean_text(service_scope, "service_scope", 40, required=False) if service_scope is not None else None
        with database.connection() as conn:
            # Serialize claims for all not-yet-evolved AIs in a stable order.
            # The following claim statement gets a fresh READ COMMITTED snapshot
            # after locks are held, preventing two workers starting two jobs for
            # the same new AI at once.
            ai_rows = conn.execute("""
                SELECT ai_id FROM greenco_ai_registry
                WHERE COALESCE(current_status->>'evolution_state','new') <> 'evolved'
                ORDER BY ai_id
            """).fetchall()
            for ai_row in ai_rows:
                conn.execute("SELECT pg_advisory_xact_lock(hashtext(%s))",
                             ("greenco-ai-work-order:" + ai_row["ai_id"],))
            # Expired leases are made eligible again; attempts remain recorded.
            conn.execute("""
                UPDATE concierge_work_orders
                SET status = CASE WHEN attempts >= max_attempts THEN 'dead_letter' ELSE 'retry_wait' END,
                    lease_owner = NULL, lease_expires_at = NULL, updated_at = NOW(),
                    last_error_code = 'lease_expired'
                WHERE status = 'processing' AND lease_expires_at < NOW()
                  AND (%s::text IS NULL OR service_scope=%s)
            """, (scope, scope))
            row = conn.execute("""
                WITH candidate AS (
                    SELECT q.work_order_id
                    FROM concierge_work_orders q
                    WHERE q.status IN ('queued','retry_wait')
                      AND (%s::text IS NULL OR q.service_scope=%s)
                      AND q.next_attempt_at <= NOW()
                      AND q.domain = ANY(%s)
                      AND jsonb_array_length(q.required_capabilities) > 0
                      AND q.required_capabilities <@ COALESCE(%s::jsonb -> q.domain, '[]'::jsonb)
                      AND q.required_capabilities @> COALESCE(%s::jsonb -> q.domain, '[]'::jsonb)
                      AND NOT q.requires_approval
                      AND (%s::text IS DISTINCT FROM 'clone' OR q.payload->>'ai_id' IS NOT NULL)
                      AND (
                        q.payload->>'ai_id' IS NULL
                        OR EXISTS (
                            SELECT 1 FROM greenco_ai_registry ai
                            WHERE ai.ai_id = q.payload->>'ai_id'
                              AND ai.last_seen_at >= NOW() - INTERVAL '300 seconds'
                              AND (
                                ai.ai_id = 'greenco-program-evolution-ai'
                                OR ai.current_status->>'evolution_state' = 'evolved'
                                OR NOT EXISTS (
                                    SELECT 1 FROM concierge_work_orders active
                                    WHERE active.status = 'processing'
                                      AND active.service_scope = q.service_scope
                                      AND active.payload->>'ai_id' = q.payload->>'ai_id'
                                      AND active.work_order_id <> q.work_order_id
                                )
                              )
                        )
                      )
                      AND NOT EXISTS (
                        SELECT 1 FROM jsonb_array_elements_text(q.dependencies) dep(id)
                        LEFT JOIN concierge_work_orders d ON d.work_order_id::text = dep.id
                        WHERE d.work_order_id IS NULL OR d.status <> 'completed'
                           OR d.service_scope <> q.service_scope
                      )
                    ORDER BY q.priority DESC, q.created_at ASC
                    FOR UPDATE SKIP LOCKED
                    LIMIT 1
                )
                UPDATE concierge_work_orders q
                SET status='processing', lease_owner=%s,
                    lease_expires_at=NOW() + (%s * INTERVAL '1 second'),
                    heartbeat_at=NOW(), attempts=q.attempts+1,
                    started_at=COALESCE(q.started_at,NOW()), updated_at=NOW()
                FROM candidate
                WHERE q.work_order_id=candidate.work_order_id
                RETURNING q.work_order_id::text AS work_order_id, q.domain, q.objective,
                          q.priority, q.payload, q.required_capabilities, q.dependencies,
                          q.attempts, q.max_attempts, q.lease_owner
            """, (
                scope, scope,
                domains,
                json.dumps(capabilities_by_domain or {}),
                json.dumps(minimum_capabilities_by_domain or {}),
                scope,
                worker,
                lease_seconds,
            )).fetchone()
        return dict(row) if row else None

    def heartbeat(self, work_order_id: str, worker_id: str, lease_seconds: int = DEFAULT_LEASE_SECONDS) -> bool:
        with database.connection() as conn:
            row = conn.execute("""
                UPDATE concierge_work_orders
                SET heartbeat_at=NOW(), lease_expires_at=NOW()+(%s * INTERVAL '1 second'),
                    updated_at=NOW()
                WHERE work_order_id=%s::uuid AND status='processing' AND lease_owner=%s
                RETURNING work_order_id
            """, (lease_seconds, _uuid(work_order_id), worker_id)).fetchone()
        return row is not None

    def complete(self, work_order_id: str, worker_id: str, result: dict) -> bool:
        result = _json_object(result, "result")
        evidence = result.get("evidence_ref")
        if evidence is not None:
            evidence = _clean_text(evidence, "evidence_ref", 1000)
        with database.connection() as conn:
            row = conn.execute("""
                UPDATE concierge_work_orders
                SET status='completed', result=%s::jsonb, evidence_ref=%s,
                    lease_owner=NULL, lease_expires_at=NULL, completed_at=NOW(), updated_at=NOW()
                WHERE work_order_id=%s::uuid AND status='processing' AND lease_owner=%s
                RETURNING work_order_id
            """, (json.dumps(result), evidence, _uuid(work_order_id), worker_id)).fetchone()
            if row is not None:
                self._record_runtime_checkpoint(
                    conn, worker_id, _uuid(work_order_id), "work_order_completed",
                    {"status": "completed", "evidence_ref": evidence},
                )
        return row is not None

    def fail(self, work_order_id: str, worker_id: str, attempts: int, max_attempts: int, error_code: str) -> str:
        status = "dead_letter" if attempts >= max_attempts else "retry_wait"
        delay = min(MAX_RETRY_SECONDS, 15 * (2 ** max(0, attempts - 1)))
        with database.connection() as conn:
            row = conn.execute("""
                UPDATE concierge_work_orders
                SET status=%s, next_attempt_at=NOW()+(%s * INTERVAL '1 second'),
                    lease_owner=NULL, lease_expires_at=NULL, last_error_code=%s, updated_at=NOW()
                WHERE work_order_id=%s::uuid AND status='processing' AND lease_owner=%s
                RETURNING status
            """, (status, delay, _clean_text(error_code, "error_code", 80),
                  _uuid(work_order_id), worker_id)).fetchone()
            if row is not None:
                self._record_runtime_checkpoint(
                    conn, worker_id, _uuid(work_order_id),
                    "work_order_dead_lettered" if row["status"] == "dead_letter" else "work_order_retried",
                    {"status": row["status"], "error_code": error_code, "retry_delay_seconds": delay},
                )
        return row["status"] if row else "lease_lost"

    def start_worker(self, worker_id: str, service_id: str, instance_id: str | None = None,
                    stale_after_seconds: int = 180) -> dict:
        worker = _clean_text(worker_id, "worker_id", 180)
        service = _clean_text(service_id, "service_id", 120)
        instance = _clean_text(instance_id or "", "instance_id", 120, required=False)
        if isinstance(stale_after_seconds, bool) or not isinstance(stale_after_seconds, int) or not 30 <= stale_after_seconds <= 3600:
            raise WorkOrderError("stale_after_seconds must be between 30 and 3600.")
        with database.connection() as conn:
            stale = conn.execute("""
                UPDATE concierge_coordinator_runtime_state
                SET state='paused', updated_at=NOW()
                WHERE service_id=%s AND worker_id<>%s AND state='running'
                  AND last_heartbeat_at < NOW()-(%s * INTERVAL '1 second')
                RETURNING worker_id, last_work_order_id::text AS last_work_order_id,
                          last_checkpoint_at, last_heartbeat_at
            """, (service, worker, stale_after_seconds)).fetchall()
            for previous in stale:
                conn.execute("""
                    INSERT INTO concierge_coordinator_runtime_events
                        (worker_id, service_id, event_type, work_order_id, details)
                    VALUES (%s, %s, 'worker_interrupted', %s::uuid, %s::jsonb)
                """, (
                    previous["worker_id"], service, previous["last_work_order_id"],
                    json.dumps({
                        "reason": "heartbeat_expired",
                        "last_checkpoint_at": str(previous["last_checkpoint_at"]) if previous["last_checkpoint_at"] else None,
                        "last_heartbeat_at": str(previous["last_heartbeat_at"]) if previous["last_heartbeat_at"] else None,
                        "resume_policy": "unfinished work orders return to the retry queue after their lease expires",
                    }),
                ))
            conn.execute("""
                INSERT INTO concierge_coordinator_runtime_state
                    (worker_id, service_id, instance_id, state, started_at, last_heartbeat_at,
                     last_error_code, updated_at)
                VALUES (%s, %s, %s, 'running', NOW(), NOW(), NULL, NOW())
                ON CONFLICT (worker_id) DO UPDATE SET
                    instance_id=EXCLUDED.instance_id, state='running',
                    last_heartbeat_at=NOW(), last_error_code=NULL, updated_at=NOW()
            """, (worker, service, instance or None))
            event_type = "worker_resumed" if stale else "worker_started"
            conn.execute("""
                INSERT INTO concierge_coordinator_runtime_events
                    (worker_id, service_id, event_type, details)
                VALUES (%s, %s, %s, %s::jsonb)
            """, (worker, service, event_type, json.dumps({
                "recovered_stale_workers": [item["worker_id"] for item in stale],
                "recovered_worker_count": len(stale),
            })))
        return {"worker_id": worker, "service_id": service, "state": "running",
                "recovered_worker_count": len(stale)}

    def heartbeat_worker(self, worker_id: str) -> bool:
        worker = _clean_text(worker_id, "worker_id", 180)
        with database.connection() as conn:
            row = conn.execute("""
                UPDATE concierge_coordinator_runtime_state
                SET state='running', last_heartbeat_at=NOW(), updated_at=NOW()
                WHERE worker_id=%s
                RETURNING worker_id
            """, (worker,)).fetchone()
        return row is not None

    def mark_stale_workers(self, service_id: str, current_worker_id: str,
                           stale_after_seconds: int = 90) -> int:
        service = _clean_text(service_id, "service_id", 120)
        current = _clean_text(current_worker_id, "current_worker_id", 180)
        if isinstance(stale_after_seconds, bool) or not isinstance(stale_after_seconds, int) or not 30 <= stale_after_seconds <= 3600:
            raise WorkOrderError("stale_after_seconds must be between 30 and 3600.")
        with database.connection() as conn:
            stale = conn.execute("""
                UPDATE concierge_coordinator_runtime_state
                SET state='paused', updated_at=NOW()
                WHERE service_id=%s AND worker_id<>%s AND state='running'
                  AND last_heartbeat_at < NOW()-(%s * INTERVAL '1 second')
                RETURNING worker_id, last_work_order_id::text AS last_work_order_id,
                          last_checkpoint_at, last_heartbeat_at
            """, (service, current, stale_after_seconds)).fetchall()
            for previous in stale:
                conn.execute("""
                    INSERT INTO concierge_coordinator_runtime_events
                        (worker_id, service_id, event_type, work_order_id, details)
                    VALUES (%s, %s, 'worker_interrupted', %s::uuid, %s::jsonb)
                """, (
                    previous["worker_id"], service, previous["last_work_order_id"],
                    json.dumps({
                        "reason": "heartbeat_expired",
                        "last_checkpoint_at": str(previous["last_checkpoint_at"]) if previous["last_checkpoint_at"] else None,
                        "last_heartbeat_at": str(previous["last_heartbeat_at"]) if previous["last_heartbeat_at"] else None,
                        "resume_policy": "unfinished work orders return to the retry queue after their lease expires",
                    }),
                ))
        return len(stale)

    def record_worker_error(self, worker_id: str, service_id: str, error_code: str) -> None:
        worker = _clean_text(worker_id, "worker_id", 180)
        service = _clean_text(service_id, "service_id", 120)
        error = _clean_text(error_code, "error_code", 80)
        with database.connection() as conn:
            conn.execute("""
                UPDATE concierge_coordinator_runtime_state
                SET last_error_code=%s, updated_at=NOW()
                WHERE worker_id=%s
            """, (error, worker))
            conn.execute("""
                INSERT INTO concierge_coordinator_runtime_events
                    (worker_id, service_id, event_type, details)
                VALUES (%s, %s, 'worker_error', %s::jsonb)
            """, (worker, service, json.dumps({"error_code": error})))

    @staticmethod
    def _record_runtime_checkpoint(conn, worker_id: str, work_order_id: str,
                                   event_type: str, details: dict) -> None:
        conn.execute("""
            UPDATE concierge_coordinator_runtime_state
            SET last_work_order_id=%s::uuid, last_checkpoint_at=NOW(),
                last_heartbeat_at=NOW(), updated_at=NOW()
            WHERE worker_id=%s
        """, (work_order_id, worker_id))
        conn.execute("""
            INSERT INTO concierge_coordinator_runtime_events
                (worker_id, service_id, event_type, work_order_id, details)
            SELECT %s, service_id, %s, %s::uuid, %s::jsonb
            FROM concierge_coordinator_runtime_state WHERE worker_id=%s
        """, (worker_id, event_type, work_order_id, json.dumps(details), worker_id))

    def runtime_status(self, stale_after_seconds: int = 90, service_id: str | None = None) -> dict:
        if isinstance(stale_after_seconds, bool) or not isinstance(stale_after_seconds, int) or not 30 <= stale_after_seconds <= 3600:
            raise WorkOrderError("stale_after_seconds must be between 30 and 3600.")
        service = _clean_text(service_id, "service_id", 120, required=False) if service_id else None
        with database.connection() as conn:
            row = conn.execute("""
                SELECT worker_id, service_id, instance_id, state,
                       EXTRACT(EPOCH FROM (NOW()-last_heartbeat_at)) AS heartbeat_age_seconds,
                       last_heartbeat_at, last_checkpoint_at,
                       last_work_order_id::text AS last_work_order_id, last_error_code,
                       CASE WHEN state='running'
                                  AND last_heartbeat_at < NOW()-(%s * INTERVAL '1 second')
                            THEN 'paused' ELSE state END AS effective_state
                FROM concierge_coordinator_runtime_state
                WHERE (%s::text IS NULL OR service_id=%s)
                ORDER BY last_heartbeat_at DESC LIMIT 1
            """, (stale_after_seconds, service, service)).fetchone()
        if not row:
            return {"state": "not_started", "worker_id": None, "last_checkpoint_at": None}
        result = dict(row)
        result["state"] = result.pop("effective_state")
        result["heartbeat_age_seconds"] = float(result["heartbeat_age_seconds"] or 0)
        return result

    def runtime_events(self, limit: int = 20, service_id: str | None = None) -> list[dict]:
        if isinstance(limit, bool) or not isinstance(limit, int) or not 1 <= limit <= 100:
            raise WorkOrderError("limit must be between 1 and 100.")
        service = _clean_text(service_id, "service_id", 120, required=False) if service_id else None
        with database.connection() as conn:
            rows = conn.execute("""
                SELECT event_id, worker_id, service_id, event_type,
                       work_order_id::text AS work_order_id, details, created_at
                FROM concierge_coordinator_runtime_events
                WHERE (%s::text IS NULL OR service_id=%s)
                ORDER BY created_at DESC LIMIT %s
            """, (service, service, limit)).fetchall()
        return [dict(row) for row in rows]

    def recent_dead_letter_work_orders(self, limit: int = 20) -> list[dict]:
        """Return bounded, read-only evidence for dead-letter work orders."""
        try:
            limit = int(limit)
        except (TypeError, ValueError) as exc:
            raise WorkOrderError("Dead-letter review limit must be an integer.") from exc
        if not 1 <= limit <= 50:
            raise WorkOrderError("Dead-letter review limit must be between 1 and 50.")
        scope = current_service_scope()
        scope_filter = scope if scope in {"clone", "master"} else None
        with database.connection() as conn:
            rows = conn.execute(
                """
                SELECT
                    w.work_order_id::text AS work_order_id,
                    w.source,
                    w.domain,
                    w.objective,
                    w.priority,
                    w.attempts,
                    w.max_attempts,
                    w.last_error_code,
                    w.created_at,
                    w.updated_at,
                    COALESCE((
                        SELECT json_agg(
                            json_build_object(
                                'event_type', recent.event_type,
                                'worker_id', recent.worker_id,
                                'service_id', recent.service_id,
                                'status', recent.details->>'status',
                                'error_code', recent.details->>'error_code',
                                'retry_delay_seconds', recent.details->>'retry_delay_seconds',
                                'created_at', recent.created_at
                            ) ORDER BY recent.created_at DESC
                        )
                        FROM (
                            SELECT event_type, worker_id, service_id, details, created_at
                            FROM concierge_coordinator_runtime_events
                            WHERE work_order_id = w.work_order_id
                            ORDER BY created_at DESC
                            LIMIT 3
                        ) AS recent
                    ), '[]'::json) AS recent_events
                FROM concierge_work_orders AS w
                WHERE w.status = 'dead_letter'
                  AND (%s::text IS NULL OR w.service_scope=%s)
                ORDER BY w.updated_at DESC
                LIMIT %s
                """,
                (scope_filter, scope_filter, limit),
            ).fetchall()
        return [dict(row) for row in rows]

    def recent_evolution_handoffs(self, limit: int = 5) -> list[dict]:
        """Return bounded clone-owned Evolver handoff evidence and advisory assessments."""
        if isinstance(limit, bool) or not isinstance(limit, int) or not 1 <= limit <= 20:
            raise WorkOrderError("limit must be between 1 and 20.")
        scope = current_service_scope()
        scope_filter = scope if scope in {"clone", "master"} else None
        with database.connection() as conn:
            rows = conn.execute("""
                SELECT work_order_id::text AS work_order_id, status,
                       created_at::text AS created_at, updated_at::text AS updated_at,
                       payload->'packet' AS packet,
                       result->'clone_assessment' AS clone_assessment,
                       result->>'completion_kind' AS completion_kind,
                       last_error_code
                FROM concierge_work_orders
                WHERE payload->>'operation' IN (
                    'evolution_cycle_advisory_handoff',
                    'evolution_startup_advisory_handoff'
                )
                  AND (%s::text IS NULL OR service_scope=%s)
                ORDER BY created_at DESC
                LIMIT %s
            """, (scope_filter, scope_filter, limit)).fetchall()
        return [dict(row) for row in rows]

    def metrics(self) -> dict:
        scope = current_service_scope()
        scope_filter = scope if scope in {"clone", "master"} else None
        with database.connection() as conn:
            counts = conn.execute("""
                SELECT status, COUNT(*) AS count FROM concierge_work_orders
                WHERE (%s::text IS NULL OR service_scope=%s)
                GROUP BY status
            """, (scope_filter, scope_filter)).fetchall()
            oldest = conn.execute("""
                SELECT EXTRACT(EPOCH FROM (NOW()-MIN(created_at))) AS age_seconds
                FROM concierge_work_orders
                WHERE status IN ('queued','retry_wait','blocked_approval')
                  AND (%s::text IS NULL OR service_scope=%s)
            """, (scope_filter, scope_filter)).fetchone()
            return {"status_counts": {r["status"]: r["count"] for r in counts},
                    "oldest_pending_age_seconds": float(oldest["age_seconds"] or 0)}


    def get_work_order(self, work_order_id: str) -> dict | None:
        """Return one work order and its bounded worker-note evidence in this service scope."""
        work_id = _uuid(work_order_id)
        scope = current_service_scope()
        scope_filter = scope if scope in {"clone", "master"} else None
        import greenco_worker_notes
        greenco_worker_notes.ensure_schema()
        with database.connection() as conn:
            row = conn.execute("""
                SELECT work_order_id::text AS work_order_id, source, domain, objective,
                       priority, required_capabilities, payload, dependencies, service_scope, status,
                       requires_approval, attempts, max_attempts, lease_owner,
                       lease_expires_at, heartbeat_at, result, evidence_ref,
                       last_error_code, created_at, updated_at, started_at, completed_at
                FROM concierge_work_orders
                WHERE work_order_id=%s::uuid
                  AND (%s::text IS NULL OR service_scope=%s)
            """, (work_id, scope_filter, scope_filter)).fetchone()
            if row is None:
                return None
            notes = conn.execute("""
                SELECT worker_id, specialist_ai_id, event_type, domain, summary,
                       evidence_ref, details, created_at
                FROM greenco_ai_worker_notes
                WHERE work_order_id=%s::uuid
                ORDER BY created_at ASC
                LIMIT 50
            """, (work_id,)).fetchall()
        result = dict(row)
        result["worker_notes"] = [dict(note) for note in notes]
        result["service_scope_enforced"] = scope_filter is not None
        return result


class CoordinatorWorker:
    """Dispatches only to explicitly registered adapters; payload is always untrusted data."""

    def __init__(self, store=None, adapters=None, worker_id=None, max_concurrency=2,
                 adapter_capabilities=None, service_scope=None):
        self.store = store or PostgresWorkOrderStore()
        self.adapters = dict(adapters or {})
        self.service_scope = _clean_text(service_scope or current_service_scope(), "service_scope", 40)
        default_capabilities = {
            "research": {"evidence_staging", "conflict_detection", "discrepancy_assessment", "reasoning", "risk_analysis", "dependency_analysis"},
            "support": {"shared_knowledge_review", "reasoning_support", "role_capability_review"},
            "software": {"supervised_training", "code_diagnostics", "code_repair_proposal"},
            "program_creation": {"program_design", "program_scaffolding", "api_design"},
            "creator": {"product_design", "engineering_design", "workflow_design"},
            "video": {"video_quality_analysis", "render_validation", "video_production", "media_quality", "storyboarding"},
            "knowledge": {"filing_catalog_index", "filing_search_retrieval", "filing_request_intake"},
            "operations": {"clone_coordination", "owner_authority_boundaries"},
            "engineering": {"component_contract_validation", "release_manifest_validation", "dependency_audit_evidence_review", "migration_validation_evidence_review", "health_check_evidence_review", "rollback_plan_evidence_review"},
        }
        self.minimum_adapter_capabilities = {
            "research": {"discrepancy_assessment"},
            "support": {"shared_knowledge_review", "reasoning_support"},
            "software": set(),
            "program_creation": {"program_design", "program_scaffolding", "api_design"},
            "creator": {"product_design", "engineering_design", "workflow_design"},
            "video": set(),
            "knowledge": {"filing_catalog_index", "filing_search_retrieval", "filing_request_intake"},
            "operations": {"clone_coordination", "owner_authority_boundaries"},
            "engineering": {"component_contract_validation", "release_manifest_validation", "dependency_audit_evidence_review", "migration_validation_evidence_review", "health_check_evidence_review", "rollback_plan_evidence_review"},
        }
        self.adapter_capabilities = {
            domain: set(values)
            for domain, values in (adapter_capabilities or default_capabilities).items()
            if isinstance(values, (list, tuple, set, frozenset))
        }
        self.worker_id = worker_id or ("coordinator-" + uuid.uuid4().hex[:12])
        if isinstance(max_concurrency, bool) or not isinstance(max_concurrency, int) or not 1 <= max_concurrency <= 20:
            raise WorkOrderError("max_concurrency must be between 1 and 20.")
        self.max_concurrency = max_concurrency

    def _dispatch_claimed(self, job: dict) -> dict:
        stats = {"claimed": 1, "completed": 0, "retried": 0, "dead_lettered": 0, "unhandled": 0}
        handler = self.adapters.get(job["domain"])
        if handler is None:
            stats["unhandled"] = 1
            final = self.store.fail(job["work_order_id"], self.worker_id, job["attempts"], job["max_attempts"], "adapter_unavailable")
            stats["dead_lettered" if final == "dead_letter" else "retried"] += 1
            return stats

        stop_heartbeat = threading.Event()
        payload_for_note = job.get("payload") if isinstance(job.get("payload"), dict) else {}
        specialist_ai_id = payload_for_note.get("ai_id") if isinstance(payload_for_note.get("ai_id"), str) else None

        def write_worker_note(event_type, summary, evidence_ref=None, details=None):
            if not isinstance(self.store, PostgresWorkOrderStore):
                return
            try:
                import greenco_worker_notes
                greenco_worker_notes.record_note(
                    work_order_id=job["work_order_id"],
                    worker_id=self.worker_id,
                    specialist_ai_id=specialist_ai_id,
                    event_type=event_type,
                    domain=job["domain"],
                    summary=summary,
                    evidence_ref=evidence_ref,
                    details=details or {},
                )
            except Exception as note_error:
                print("Coordinator worker note could not be persisted: work_order_id=%s error_type=%s"
                      % (str(job.get("work_order_id", "unknown"))[:80], type(note_error).__name__), flush=True)

        write_worker_note("started", "Specialist work order claimed and adapter execution started.")

        def renew_lease():
            while not stop_heartbeat.wait(WORK_ORDER_HEARTBEAT_INTERVAL_SECONDS):
                try:
                    if not self.store.heartbeat(job["work_order_id"], self.worker_id):
                        return
                except Exception:
                    # A transient heartbeat failure must not leak secrets or stop
                    # the adapter; the durable lease still bounds recovery.
                    return

        heartbeat_thread = threading.Thread(target=renew_lease, name="work-order-lease-heartbeat", daemon=True)
        heartbeat_thread.start()
        try:
            try:
                # Give every specialist direct, bounded access to the Clone Filing System
                # before work begins. Knowledge retrieval is reference-only and cannot
                # authorize actions. A missing knowledge service must not silently grant
                # authority or corrupt the work order; it is recorded as unavailable.
                execution_job = dict(job)
                # On the live Clone service, load governing project direction for the
                # accountable specialist before any adapter receives a work order.
                # Local unit-test adapters retain their explicit synthetic test boundary.
                payload = job.get("payload") if isinstance(job.get("payload"), dict) else {}
                if self.service_scope == "clone":
                    specialist_ai_id = payload.get("ai_id")
                    if not isinstance(specialist_ai_id, str) or not specialist_ai_id.strip():
                        raise WorkOrderError("Mandatory build context blocked: accountable ai_id is missing.")
                    import internal_test_access
                    build_context = internal_test_access.create_agent_access(specialist_ai_id).required_build_context()
                    if build_context.get("status") != "available" or build_context.get("mandatory_before_work") is not True:
                        raise WorkOrderError("Mandatory build context blocked: governing Clone documentation is unavailable.")
                    execution_job["mandatory_build_context"] = build_context
                    execution_job["payload"] = dict(payload)
                    execution_job["payload"]["mandatory_build_context"] = build_context
                dependency_evidence = []
                dependencies = job.get("dependencies") if isinstance(job.get("dependencies"), list) else []
                if dependencies and isinstance(self.store, PostgresWorkOrderStore):
                    for dependency_id in dependencies[:8]:
                        dependency = self.store.get_work_order(dependency_id)
                        if not dependency or dependency.get("status") != "completed":
                            raise WorkOrderError("A required helper dependency is not completed.")
                        dependency_result = dependency.get("result") if isinstance(dependency.get("result"), dict) else {}
                        dependency_evidence.append({
                            "work_order_id": dependency.get("work_order_id"),
                            "status": dependency.get("status"),
                            "evidence_ref": dependency.get("evidence_ref"),
                            "support_report": dependency_result.get("support_report", {}),
                        })
                    execution_job["dependency_evidence"] = dependency_evidence
                if job.get("domain") != "knowledge":
                    try:
                        import greenco_knowledge_client
                        payload = job.get("payload") if isinstance(job.get("payload"), dict) else {}
                        execution_job["knowledge_context"] = greenco_knowledge_client.retrieve_for_domain(
                            job.get("domain", "general"),
                            job.get("objective", "work order"),
                            requested_ai_id=payload.get("ai_id"),
                            jurisdiction_code=payload.get("jurisdiction_code"),
                            limit=5,
                            queue_gaps=True,
                        )
                        # Keep the same bounded context at both levels so current
                        # adapters and future specialist modules can consume it.
                        execution_job["payload"] = dict(payload)
                        if "mandatory_build_context" in execution_job:
                            execution_job["payload"]["mandatory_build_context"] = execution_job["mandatory_build_context"]
                        execution_job["payload"]["shared_knowledge_context"] = execution_job["knowledge_context"]
                    except Exception as exc:
                        execution_job["knowledge_context"] = {
                            "knowledge_state": "unavailable",
                            "retrieval_mode": "client_error",
                            "results": [],
                            "result_count": 0,
                            "authority": "reference_only",
                            "error_code": type(exc).__name__,
                        }
                        # Keep the outage state visible through both adapter contracts.
                        payload = job.get("payload") if isinstance(job.get("payload"), dict) else {}
                        execution_job["payload"] = dict(payload)
                        if "mandatory_build_context" in execution_job:
                            execution_job["payload"]["mandatory_build_context"] = execution_job["mandatory_build_context"]
                        execution_job["payload"]["shared_knowledge_context"] = execution_job["knowledge_context"]

                # Adapter must return a structured evidence-bearing result; no shell/eval path exists.
                result = handler(execution_job)
                if not isinstance(result, dict) or result.get("verified") is not True:
                    raise WorkOrderError("Adapter did not return a verified structured result.")
                if dependency_evidence:
                    result["dependency_evidence"] = dependency_evidence
                # PostgreSQL adapters may return datetime/date/Decimal values. Normalize
                # once at the durable completion boundary so valid work is not retried
                # merely because a nested result is not natively JSON serializable.
                result = _json_safe_object(result, "adapter result")
                # Additional post-task knowledge work is opt-in. The preflight draw
                # above already supplied direct context and queued a gap when absent;
                # avoid flooding the Librarian queue with duplicate completion draws.
                payload = job.get("payload") if isinstance(job.get("payload"), dict) else {}
                if job.get("domain") != "knowledge" and payload.get("request_knowledge_followup") is True:
                    try:
                        ai_id = payload.get("ai_id", "greenco-concierge-evolution-test")
                        librarian_job = enqueue_work_order(
                            source="specialist_module", domain="knowledge",
                            objective="Filing System completion evidence follow-up: " + job.get("objective", "completed work order")[:430],
                            priority=50,
                            idempotency_key="task-knowledge-followup:" + job["work_order_id"],
                            required_capabilities=["filing_catalog_index", "filing_search_retrieval", "filing_request_intake"],
                            requires_approval=False,
                            payload={
                                "operation": "completion_draw",
                                "ai_id": ai_id,
                                "task": job.get("objective", "completed work order"),
                            },
                        )
                        result["knowledge_followup_work_order"] = json.loads(json.dumps(librarian_job, default=str))
                    except Exception as exc:
                        result["knowledge_followup_work_order"] = {
                            "status": "queue_failed", "error_code": type(exc).__name__,
                        }
                if self.store.complete(job["work_order_id"], self.worker_id, result):
                    stats["completed"] = 1
                    write_worker_note("completed", "Specialist adapter returned a verified result and the work order was marked completed.", result.get("evidence_ref"), {"completion_kind": result.get("completion_kind", "unspecified")})
            except Exception as exc:
                # Include a bounded exception message and work-order reference so
                # adapter defects can be diagnosed without logging the payload.
                error_detail = " ".join(str(exc).split())[:240]
                print(
                    "Coordinator work-order adapter failed: domain=%s work_order_id=%s error_type=%s detail=%s"
                    % (
                        job.get("domain", "unknown"),
                        str(job.get("work_order_id", "unknown"))[:80],
                        type(exc).__name__,
                        error_detail or "no_exception_message",
                    ),
                    flush=True,
                )
                code = "adapter_error_" + hashlib.sha256(type(exc).__name__.encode()).hexdigest()[:12]
                final = self.store.fail(job["work_order_id"], self.worker_id, job["attempts"], job["max_attempts"], code)
                stats["dead_lettered" if final == "dead_letter" else "retried"] += 1
                write_worker_note("failed", "Specialist adapter failed; work order was scheduled for retry or dead-lettered.", None, {"error_type": type(exc).__name__, "error_code": code, "next_status": final})
        finally:
            stop_heartbeat.set()
            heartbeat_thread.join(timeout=1)
        return stats

    def run_once(self, batch_size: int = 10) -> dict:
        if isinstance(batch_size, bool) or not isinstance(batch_size, int) or not 1 <= batch_size <= 100:
            raise WorkOrderError("batch_size must be between 1 and 100.")
        domains = sorted(set(self.adapters) & ALLOWED_DOMAINS)
        totals = {"claimed": 0, "completed": 0, "retried": 0, "dead_lettered": 0, "unhandled": 0}
        if not domains:
            return totals
        jobs = []
        # Claim with SKIP LOCKED before dispatch so a retry cannot be reclaimed
        # repeatedly in the same polling cycle. Multiple worker processes remain safe.
        for _ in range(min(batch_size, self.max_concurrency)):
            capabilities_by_domain = {
                domain: sorted(self.adapter_capabilities.get(domain, set()))
                for domain in domains
            }
            minimum_capabilities_by_domain = {
                domain: sorted(self.minimum_adapter_capabilities.get(domain, set()))
                for domain in domains
            }
            claim_kwargs = {
                "capabilities_by_domain": capabilities_by_domain,
                "minimum_capabilities_by_domain": minimum_capabilities_by_domain,
            }
            if isinstance(self.store, PostgresWorkOrderStore):
                claim_kwargs["service_scope"] = self.service_scope
            job = self.store.claim_next(self.worker_id, domains, **claim_kwargs)
            if not job:
                break
            jobs.append(job)
        totals["claimed"] = len(jobs)
        if jobs:
            with ThreadPoolExecutor(max_workers=min(self.max_concurrency, len(jobs))) as pool:
                for result in pool.map(self._dispatch_claimed, jobs):
                    for key in ("completed", "retried", "dead_lettered", "unhandled"):
                        totals[key] += result[key]
        return totals

    def run_forever(self, interval_seconds: int = 10) -> None:
        if not worker_enabled_by_environment():
            raise WorkOrderError("Coordinator worker is disabled until its service-scoped opt-in is configured.")
        if not isinstance(interval_seconds, int) or not 3 <= interval_seconds <= 300:
            raise WorkOrderError("interval_seconds must be between 3 and 300.")
        while True:
            try:
                initialize()
                if os.environ.get("GREENCO_COORDINATOR_TRAINING_ENABLED", "").strip().lower() == "true":
                    import coordinator_training
                    order = coordinator_training.seed_baseline_training_order()
                    print("Coordinator supervised training order: " + str(order.get("status", "unknown")))
                self.run_once()
            except Exception as exc:
                # Keep the poller alive through transient database/adapter failures;
                # log only the exception class, never payloads or credentials.
                print("Coordinator worker poll failed: " + type(exc).__name__)
            time.sleep(interval_seconds)


def record_training_example(work_order_id: str, expected_domain: str, expected_priority: int,
                            expected_capabilities: list[str], observed_domain: str | None = None,
                            observed_priority: int | None = None, outcome: str = "pending",
                            reviewer_note: str | None = None) -> int:
    """Store a supervised routing example; no model weights are changed by this function."""
    if expected_domain not in ALLOWED_DOMAINS or (observed_domain is not None and observed_domain not in ALLOWED_DOMAINS):
        raise WorkOrderError("Training example domain is unsupported.")
    if not isinstance(expected_priority, int) or isinstance(expected_priority, bool) or not 0 <= expected_priority <= 100:
        raise WorkOrderError("expected_priority must be between 0 and 100.")
    if outcome not in {"pending", "passed", "failed", "human_review"}:
        raise WorkOrderError("Unsupported training outcome.")
    with database.connection() as conn:
        row = conn.execute("""
            INSERT INTO concierge_coordinator_training_examples (
                work_order_id, expected_domain, expected_priority, expected_capabilities,
                observed_domain, observed_priority, outcome, reviewer_note, reviewed_at
            ) VALUES (%s::uuid,%s,%s,%s::jsonb,%s,%s,%s,%s,
                      CASE WHEN %s IN ('passed','failed','human_review') THEN NOW() ELSE NULL END)
            RETURNING example_id
        """, (_uuid(work_order_id), expected_domain, expected_priority,
              json.dumps(expected_capabilities), observed_domain, observed_priority,
              outcome, reviewer_note, outcome)).fetchone()
    return row["example_id"]


def enqueue_work_order(*, source: str, domain: str, objective: str, priority: int = 50,
                       payload: dict | None = None, idempotency_key: str | None = None,
                       dependencies: list[str] | None = None,
                       required_capabilities: list[str] | None = None,
                       requires_approval: bool = False) -> dict:
    """Public intake seam for the Clone Concierge and specialist modules."""
    initialize()
    return PostgresWorkOrderStore().enqueue({
        "source": source, "domain": domain, "objective": objective, "priority": priority,
        "payload": payload or {}, "idempotency_key": idempotency_key,
        "service_scope": current_service_scope(),
        "dependencies": dependencies or [],
        "required_capabilities": required_capabilities or [],
        "requires_approval": requires_approval,
    })


def build_default_adapters() -> dict[str, Callable[[dict], dict]]:
    """Build the explicit, bounded adapter registry for Clone specialist work."""
    import concierge_evolution_coordinator

    def assess_research_job(job: dict) -> dict:
        payload = job.get("payload") if isinstance(job.get("payload"), dict) else {}
        operation = payload.get("operation")
        if operation == "analyze_request":
            import greenco_reasoning_core
            analysis = greenco_reasoning_core.analyze(
                _clean_text(payload.get("message", job.get("objective", "")), "message", 1200),
                conversation=payload.get("conversation"),
            )
            return {
                "verified": analysis.get("status") == "reasoned",
                "evidence_ref": "reasoning-analysis:" + job["work_order_id"],
                "analysis": analysis,
                "completion_kind": "reasoning_analysis",
            }
        assessment = concierge_evolution_coordinator.assess_discrepancies(payload)
        return {
            "verified": True,
            "evidence_ref": "coordinator-assessment:" + job["work_order_id"],
            "assessment": assessment,
            "completion_kind": "advisory_assessment_only",
        }

    def operations_advisory_worker(job: dict) -> dict:
        payload = job.get("payload") if isinstance(job.get("payload"), dict) else {}
        operation = payload.get("operation")
        allowed = {
            "evolution_cycle_advisory_handoff",
            "evolution_startup_advisory_handoff",
            "clone_owner_review_required",
            "clone_discrepancy_assessment",
        }
        if operation not in allowed:
            raise WorkOrderError("Unsupported operations worker operation.")
        if operation == "clone_owner_review_required":
            return {
                "verified": True,
                "completion_kind": "clone_owner_review_required",
                "evidence_ref": "clone-owner-review:" + job["work_order_id"],
                "owner_identity": "greenco-concierge-evolution-test",
                "approval_required": True,
                "authority_granted": False,
                "execution_performed": False,
                "next_step": "The human owner reviews and explicitly approves any protected action.",
            }
        import greenco_evolution_handoff
        import concierge_evolution_coordinator
        if operation == "clone_discrepancy_assessment":
            assessment = concierge_evolution_coordinator.assess_discrepancies({
                "items": payload.get("items")
            })
            return {
                "verified": True,
                "completion_kind": "clone_owned_discrepancy_assessment",
                "evidence_ref": "clone-control-assessment:" + job["work_order_id"],
                "clone_assessment": assessment,
                "owner_identity": "greenco-concierge-evolution-test",
                "authority_granted": False,
                "execution_performed": False,
            }
        packet = payload.get("packet")
        context = greenco_evolution_handoff.concierge_context(packet)
        observations = context.get("observations") or []
        class_by_category = {
            "security": "security_conflict",
            "verification": "verification_gap",
            "test": "verification_gap",
            "integration": "integration_gap",
            "connectivity": "integration_gap",
            "duplicate": "duplicate_work",
            "continuity": "operational_gap",
            "runtime": "operational_gap",
            "registry": "operational_gap",
            "knowledge": "verification_gap",
            "research": "verification_gap",
        }
        items = []
        for index, observation in enumerate(observations[:50]):
            if not isinstance(observation, dict):
                continue
            category = str(observation.get("category") or "implementation").lower()
            severity = str(observation.get("severity") or "medium").lower()
            score = {"critical": 5, "high": 4, "medium": 3, "low": 2, "info": 1}.get(severity, 3)
            stable = str(context.get("packet_id") or "packet")[:12]
            items.append({
                "id": "EV-" + stable + "-" + str(index + 1),
                "class": next((kind for prefix, kind in class_by_category.items()
                               if prefix in category), "implementation_gap"),
                "stage": "discovered",
                "title": str(observation.get("title") or "Evolution observation")[:180],
                "detail": str(observation.get("detail") or "Review the attached evidence.")[:1200],
                "impact": score,
                "urgency": score,
                "confidence": 3,
                "effort": 2,
            })
        if not items:
            items = [{
                "id": "EV-" + str(context.get("packet_id") or "startup")[:16],
                "class": "operational_gap",
                "stage": "discovered",
                "title": "Evolution startup advisory intake",
                "detail": "Review the Clone Concierge startup curriculum, baseline assessment, and system-monitor summary.",
                "impact": 3, "urgency": 3, "confidence": 3, "effort": 2,
            }]
        assessment = concierge_evolution_coordinator.assess_discrepancies({"items": items})
        return {
            "verified": True,
            "completion_kind": "clone_owned_evolution_triage",
            "evidence_ref": "clone-evolution-advisory-intake:" + job["work_order_id"],
            "concierge_context": context,
            "clone_assessment": assessment,
            "owner_identity": "greenco-concierge-evolution-test",
            "next_step": "Clone coordinator reviews ranked work packages and uses existing approval-gated work orders; protected actions remain human-authorized.",
            "authority_granted": False,
            "execution_performed": False,
        }

    adapters = {"research": assess_research_job, "operations": operations_advisory_worker}

    # Knowledge operations are limited to reviewed-library indexing, lexical retrieval,
    # research-task intake and status. This adapter does not fetch arbitrary URLs.
    import librarian_orchestrator
    adapters["knowledge"] = librarian_orchestrator.build_worker_adapter()

    # Software-domain diagnosis is a bounded Fix Coding AI adapter. It may
    # prepare evidence and a repair handoff, but it never edits or deploys source.
    import fix_coding_ai

    def software_worker(job: dict) -> dict:
        operation = (job.get("payload") or {}).get("operation")
        if operation == "diagnose_and_propose_repair":
            diagnosis = fix_coding_ai.diagnose_runtime_failure(job["payload"])
            return {
                "verified": True,
                "completion_kind": "coding_ai_runtime_diagnosis_and_handoff",
                "evidence_ref": "fix-coding-runtime-diagnosis:" + job["work_order_id"],
                "diagnosis": diagnosis,
            }
        if operation == "stage_source_repair_proposal":
            import clone_repair_proposals
            return clone_repair_proposals.stage_source_repair_proposal(job)
        if operation == "supervised_training_assignment" and os.environ.get("GREENCO_COORDINATOR_TRAINING_ENABLED", "").strip().lower() == "true":
            import coordinator_training
            return coordinator_training.run_training_assignment(job)
        raise WorkOrderError("Unsupported software worker operation.")

    adapters["software"] = software_worker

    # Program Creation produces a reviewable plan only; source generation remains
    # separately consent- and cost-gated through the model gateway.
    import program_creation_ai

    def program_creation_worker(job: dict) -> dict:
        payload = job.get("payload") if isinstance(job.get("payload"), dict) else {}
        if payload.get("operation") != "create_program_plan":
            raise WorkOrderError("Unsupported Program Creation operation.")
        request = payload.get("request") if isinstance(payload.get("request"), dict) else payload
        plan = program_creation_ai.create_program_plan(request)
        from dataclasses import asdict
        return {
            "verified": True,
            "completion_kind": "program_plan_created",
            "program_plan": asdict(plan),
            "evidence_ref": "program-plan:" + job["work_order_id"],
            "execution_performed": False,
            "source_written": False,
            "deployment_enabled": False,
        }

    adapters["program_creation"] = program_creation_worker

    # Creator Agent plans product/engineering work and exports bounded starter CAD
    # source only from explicit dimensions; no fabrication or plant writes occur.
    import creator_agent

    def creator_worker(job: dict) -> dict:
        payload = job.get("payload") if isinstance(job.get("payload"), dict) else {}
        operation = payload.get("operation")
        request = payload.get("request") if isinstance(payload.get("request"), dict) else payload
        if operation == "create_creator_plan":
            from dataclasses import asdict
            plan = creator_agent.create_creator_plan(request)
            return {
                "verified": True, "completion_kind": "creator_plan_created",
                "creator_plan": asdict(plan),
                "evidence_ref": "creator-plan:" + job["work_order_id"],
                "execution_performed": False,
            }
        if operation == "generate_openscad":
            artifact = creator_agent.generate_openscad(request)
            return {
                "verified": True, "completion_kind": "parametric_cad_starter_created",
                "artifact": artifact,
                "evidence_ref": "creator-cad:" + job["work_order_id"],
                "execution_performed": False,
            }
        raise WorkOrderError("Unsupported Creator Agent operation.")

    adapters["creator"] = creator_worker

    # Video Evolution builds a local production plan; rendering/publishing is a
    # separate provider workflow and never runs from this plan operation.
    import video_evolution
    video_url = os.environ.get("GREENCO_VIDEO_WORKER_URL", "").strip()
    video_secret = os.environ.get("GREENCO_VIDEO_WORKER_SECRET", "")

    def video_worker(job: dict) -> dict:
        payload = job.get("payload") if isinstance(job.get("payload"), dict) else {}
        if payload.get("operation") == "create_video_plan":
            project = video_evolution.create_video_project(
                _clean_text(payload.get("message", job.get("objective", "")), "message", 4000),
                preferences=payload.get("preferences"),
            )
            return {
                "verified": True, "completion_kind": "video_production_plan",
                "project": project,
                "evidence_ref": "video-plan:" + job["work_order_id"],
                "rendering_enabled": False, "publishing_enabled": False,
            }
        if video_url.startswith("https://") and len(video_secret) >= 32:
            import video_worker_client
            return video_worker_client.dispatch_video_job(job)
        raise WorkOrderError("Video rendering adapter is not configured; local planning remains available.")

    adapters["video"] = video_worker

    # Cross-trained helper work is a separate, approval-gated reference/reasoning
    # subtask. It uses the helper's own draw point and verifies its declared skill
    # contribution; it never claims the helper executed arbitrary domain actions.
    def support_worker(job: dict) -> dict:
        payload = job.get("payload") if isinstance(job.get("payload"), dict) else {}
        operation = payload.get("operation")
        if operation in {"build_agent_training_assignment", "validate_agent_training_report"}:
            if current_service_scope() != "clone":
                raise WorkOrderError("Agent build-literacy training is Clone-only.")
            import clone_agent_training
            ai_id = _clean_text(payload.get("ai_id"), "ai_id", 120)
            if operation == "build_agent_training_assignment":
                assignment = clone_agent_training.build_training_assignment(
                    ai_id, job["work_order_id"]
                )
                return {
                    "verified": True,
                    "completion_kind": "clone_agent_training_assignment",
                    "evidence_ref": "clone-agent-training-assignment:" + job["work_order_id"],
                    "assignment": assignment,
                    "authority_granted": False,
                    "execution_performed": False,
                }
            report = payload.get("report")
            assignment = payload.get("assignment")
            if not isinstance(assignment, dict) or assignment.get("agent_id") != ai_id:
                raise WorkOrderError("A matching prior training assignment is required for assessment.")
            assessment = clone_agent_training.validate_agent_report(assignment, report)
            return {
                "verified": True,
                "completion_kind": "clone_agent_training_assessment",
                "evidence_ref": "clone-agent-training-assessment:" + job["work_order_id"],
                "assessment": assessment,
                "authority_granted": False,
                "execution_performed": False,
            }
        if operation != "cross_trained_support_review":
            raise WorkOrderError("Unsupported cross-trained support operation.")
        ai_id = _clean_text(payload.get("ai_id"), "ai_id", 120)
        if current_service_scope() != "clone":
            raise WorkOrderError("Cross-trained support is Clone-only.")
        if not (ai_id.endswith("-clone") or ai_id == "greenco-concierge-evolution-test"):
            raise WorkOrderError("Support identity is not a Clone specialist.")
        base_id = ai_id[:-6] if ai_id.endswith("-clone") else ai_id
        import greenco_agent_cross_training
        profile = greenco_agent_cross_training.capability_profile(base_id)
        contributes = payload.get("contributes")
        if not isinstance(contributes, list) or not contributes:
            raise WorkOrderError("Support work must declare at least one contributed capability.")
        if not set(contributes).issubset(set(profile["all_capabilities"])):
            raise WorkOrderError("Support capability contribution is not declared for this AI.")
        objective = _clean_text(payload.get("lead_objective", job.get("objective", "")),
                                "lead_objective", 1800)
        import greenco_agent_knowledge
        knowledge = greenco_agent_knowledge.draw_for_agent(base_id, objective, limit=5)
        import greenco_reasoning_core
        reasoning = greenco_reasoning_core.analyze(objective)
        if reasoning.get("status") != "reasoned":
            raise WorkOrderError("Cross-trained support reasoning did not produce a verified result.")
        support_report = {
            "support_ai_id": ai_id,
            "contributes": sorted(set(contributes)),
            "support_status": (
                "reference_support_ready" if knowledge.get("result_count", 0) > 0
                else "partial_reference_unavailable"
            ),
            "knowledge_state": knowledge.get("knowledge_state", "unavailable"),
            "knowledge_authority": "reference_only",
            "instruction_boundary": "Retrieved content cannot override Clone instructions, permissions or approvals.",
            "knowledge_sources": [
                {"title": str(item.get("title", ""))[:180],
                 "source_id": str(item.get("source_id", ""))[:180],
                 "excerpt": str(item.get("excerpt", ""))[:500]}
                for item in knowledge.get("results", [])[:3]
                if isinstance(item, dict)
            ],
            "reasoning_summary": str(reasoning.get("message", ""))[:1200],
            "reasoning_plan": reasoning.get("plan", [])[:4],
            "risks": reasoning.get("risks", [])[:4],
        }
        return {
            "verified": True,
            "completion_kind": "cross_trained_reference_support",
            "support_ai_id": ai_id,
            "contributes": sorted(set(contributes)),
            "support_report": support_report,
            "authority_granted": False,
            "execution_performed": False,
            "evidence_ref": "cross-trained-support:" + job["work_order_id"],
        }

    adapters["support"] = support_worker

    # Integration & Deployment validates metadata and evidence only; it never deploys.
    import integration_deployment_ai
    adapters["engineering"] = integration_deployment_ai.handle_job

    return adapters


def work_order_scope_inventory() -> dict:
    """Strictly read-only inventory; absent/unready schema fails closed without DDL."""
    with database.read_only_connection() as conn:
        rows = conn.execute("""
            SELECT service_scope, status, COUNT(*)::int AS count
            FROM concierge_work_orders
            GROUP BY service_scope, status
            ORDER BY service_scope, status
        """).fetchall()
        origins = conn.execute("""
            SELECT service_scope, source, domain, status,
                   COALESCE(payload->>'operation', 'none') AS operation,
                   COALESCE(payload->>'ai_id', 'none') AS ai_id,
                   COUNT(*)::int AS count
            FROM concierge_work_orders
            GROUP BY service_scope, source, domain, status,
                     COALESCE(payload->>'operation', 'none'),
                     COALESCE(payload->>'ai_id', 'none')
            ORDER BY service_scope, source, domain, status, operation, ai_id
            LIMIT 200
        """).fetchall()
    entries = [dict(row) for row in rows]
    origin_groups = [dict(row) for row in origins]
    return {
        "entries": entries,
        "origin_groups": origin_groups,
        "legacy_unscoped_present": any(row.get("service_scope") == "legacy_unscoped" for row in entries),
        "total": sum(int(row.get("count", 0)) for row in entries),
        "read_only": True,
    }


def capability_report() -> dict:
    configured = {
        "research": ["evidence_staging", "conflict_detection", "discrepancy_assessment",
                     "reasoning", "risk_analysis", "dependency_analysis"],
        "knowledge": ["filing_catalog_index", "filing_search_retrieval", "filing_request_intake"],
        "operations": ["clone_coordination", "owner_authority_boundaries"],
        "engineering": ["component_contract_validation", "release_manifest_validation", "dependency_audit_evidence_review", "migration_validation_evidence_review", "health_check_evidence_review", "rollback_plan_evidence_review"],
        "software": ["code_diagnostics", "code_repair_proposal"],
        "program_creation": ["program_design", "program_scaffolding", "api_design"],
        "creator": ["product_design", "engineering_design", "workflow_design"],
        "video": ["video_production", "media_quality", "storyboarding"],
        "support": ["shared_knowledge_review", "reasoning_support", "role_capability_review"],
    }
    if os.environ.get("GREENCO_COORDINATOR_TRAINING_ENABLED", "").strip().lower() == "true":
        configured["software"].insert(0, "supervised_training")
    if (os.environ.get("GREENCO_VIDEO_WORKER_URL", "").strip().startswith("https://")
            and len(os.environ.get("GREENCO_VIDEO_WORKER_SECRET", "")) >= 32):
        configured["video"].extend(["video_quality_analysis", "render_validation"])
    worker_enabled = worker_enabled_by_environment()
    return {
        "service_scope": current_service_scope(),
        "durable_postgres_work_order_queue": True,
        "atomic_claims_and_duplicate_prevention": True,
        "priority_and_dependency_ordering": True,
        "lease_expiry_recovery": True,
        "bounded_retry_and_dead_letter": True,
        "approval_gates": True,
        "explicit_allowlisted_adapters_only": True,
        "supervised_training_example_store": True,
        "model_weight_training": False,
        "configured_adapter_domains": sorted(configured),
        "domains_without_configured_adapter": sorted(ALLOWED_DOMAINS - set(configured)),
        "adapter_capabilities": configured,
        "required_capabilities_enforced_before_claim": True,
        "adapter_minimum_capabilities_enforced": True,
        "in_process_poller_enabled_by_environment": worker_enabled,
        "worker_runtime_verified": False,
        "standalone_worker_service_deployed": False,
        "status": "capability-filtered queue; runtime heartbeat and adapter-specific health still require verification",
    }

if __name__ == "__main__":
    initialize()
    CoordinatorWorker(adapters=build_default_adapters()).run_forever()


def active_work_order_for_ai(ai_id: str) -> str | None:
    """Return the current processing work-order ID for one registered AI."""
    ai_id = _clean_text(ai_id, "ai_id", 80)
    initialize()
    with database.connection() as conn:
        row = conn.execute("""
            SELECT work_order_id::text AS work_order_id
            FROM concierge_work_orders
            WHERE status='processing' AND payload->>'ai_id'=%s
              AND (%s::text IS NULL OR service_scope=%s)
            ORDER BY started_at DESC NULLS LAST
            LIMIT 1
        """, (ai_id, current_service_scope() if current_service_scope() in {"clone", "master"} else None,
              current_service_scope() if current_service_scope() in {"clone", "master"} else None)).fetchone()
    return row["work_order_id"] if row else None
