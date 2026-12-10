"""Durable central federation delivery and reply-polling worker.

The worker is intentionally separate from the public web process. It uses a
PostgreSQL queue, bounded retries, lease recovery, idempotent message IDs and
an environment-backed secret-provider interface. It only exchanges allow-listed
company Concierge messages; replies are stored as untrusted data and never run.
"""
from __future__ import annotations

import ipaddress
import json
import os
import time
import uuid
from typing import Any

import database
import business_concierge_federation
from central_concierge_connector import (
    CentralConciergeConnector,
    ConnectorError,
    MESSAGE_TYPES,
    validate_peer_url,
)

WORKER_ENABLED_ENV = "GREENCO_FEDERATION_WORKER_ENABLED"
SUPPORTED_MESSAGE_TYPES = business_concierge_federation.ALLOWED_HANDOFFS | {
    "capability_response", "quote_response", "production_response"
}

DEFAULT_BATCH_SIZE = 20
DEFAULT_POLL_SECONDS = 15
DEFAULT_MAX_ATTEMPTS = 8
DEFAULT_LEASE_SECONDS = 120
MAX_RETRY_SECONDS = 3600


class FederationWorkerError(ValueError):
    """Invalid worker configuration or queue data."""


def clone_federation_egress_enabled() -> bool:
    """Require a separate owner-approved switch before Clone sends peer messages."""
    if os.environ.get("RENDER_SERVICE_ID", "").strip() != database.CLONE_SERVICE_ID:
        return True
    return (
        os.environ.get("GREENCO_CLONE_FEDERATION_EGRESS_ENABLED", "").strip().lower() == "true"
        and os.environ.get("GREENCO_CLONE_INTERNAL_TEST_OWNER_APPROVED", "").strip().lower() == "true"
    )


class SecretProvider:
    """Interface for resolving secrets at runtime without persisting them."""

    def get_secret(self, name: str) -> str:
        raise NotImplementedError


class EnvironmentSecretProvider(SecretProvider):
    """Resolve secrets injected through the hosting platform's secret settings."""

    def get_secret(self, name: str) -> str:
        if not isinstance(name, str) or not name.startswith("GREENCO_FEDERATION_TOKEN_"):
            raise FederationWorkerError("Unsupported federation secret reference.")
        value = os.environ.get(name, "")
        if not value:
            raise FederationWorkerError("A configured federation credential is unavailable.")
        return value


def validate_peer_registration(company_id: str, base_url: str, allowed_hosts) -> dict:
    """Normalize an owner-approved public HTTPS peer origin and exact host allow-list."""
    try:
        company_id = str(uuid.UUID(str(company_id)))
    except (ValueError, TypeError, AttributeError):
        raise FederationWorkerError("Federation peer company ID must be a UUID.") from None
    if not isinstance(allowed_hosts, list) or not allowed_hosts or len(allowed_hosts) > 10:
        raise FederationWorkerError("Provide between one and ten exact approved hostnames.")
    hosts = []
    for item in allowed_hosts:
        if not isinstance(item, str) or not item.strip():
            raise FederationWorkerError("Approved hostnames must be non-empty text.")
        host = item.strip().lower().rstrip(".")
        try:
            ipaddress.ip_address(host)
        except ValueError:
            pass
        else:
            raise FederationWorkerError("Peer hostnames must be DNS names, not IP literals.")
        if host == "localhost" or host.endswith((".localhost", ".local", ".internal")):
            raise FederationWorkerError("Local and internal hostnames are not allowed.")
        if len(host) > 253 or not all(
            part and len(part) <= 63 and part[0].isalnum() and part[-1].isalnum()
            and all(ch.isalnum() or ch == "-" for ch in part)
            for part in host.split(".")
        ):
            raise FederationWorkerError("An approved hostname is invalid.")
        if host not in hosts:
            hosts.append(host)
    try:
        origin = validate_peer_url(base_url, hosts)
    except ConnectorError as exc:
        raise FederationWorkerError(str(exc)) from None
    return {
        "company_id": company_id,
        "base_url": origin,
        "allowed_hosts": hosts,
        "concierge_id": "bizconcierge-" + company_id,
        "secret_name": "GREENCO_FEDERATION_TOKEN_" + company_id.replace("-", "").upper(),
    }


class DatabasePeerConfigProvider:
    """Resolve active peer endpoints from the owner-managed registry."""

    def list_peers(self) -> dict[str, dict[str, Any]]:
        with database.connection() as conn:
            rows = conn.execute("""
                SELECT company_id::text AS company_id, base_url, allowed_hosts
                FROM central_federation_peers
                WHERE status = 'active'
                ORDER BY created_at ASC
            """).fetchall()
        peers = {}
        for row in rows:
            company_id = str(uuid.UUID(str(row["company_id"])))
            peers[company_id] = {
                "base_url": row["base_url"],
                "allowed_hosts": list(row["allowed_hosts"] or []),
                "concierge_id": "bizconcierge-" + company_id,
                "secret_name": "GREENCO_FEDERATION_TOKEN_" + company_id.replace("-", "").upper(),
            }
        return peers


def initialize():
    """Create peer registry, durable delivery and reply tables; safe to call repeatedly."""
    with database.connection() as conn:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS central_federation_peers (
                company_id UUID PRIMARY KEY,
                base_url VARCHAR(512) NOT NULL,
                allowed_hosts TEXT[] NOT NULL,
                status VARCHAR(16) NOT NULL DEFAULT 'active'
                    CHECK (status IN ('active','revoked')),
                registered_by VARCHAR(254) NOT NULL,
                created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
                updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
            )
        """)
        conn.execute("""
            CREATE TABLE IF NOT EXISTS central_federation_delivery_queue (
                queue_id BIGSERIAL PRIMARY KEY,
                company_id UUID NOT NULL REFERENCES central_federation_peers(company_id) ON DELETE CASCADE,
                message_id UUID NOT NULL,
                payload JSONB NOT NULL,
                status VARCHAR(16) NOT NULL DEFAULT 'queued'
                    CHECK (status IN ('queued','processing','delivered','dead_letter')),
                attempts INTEGER NOT NULL DEFAULT 0 CHECK (attempts >= 0),
                max_attempts INTEGER NOT NULL DEFAULT 8 CHECK (max_attempts BETWEEN 1 AND 20),
                next_attempt_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
                locked_at TIMESTAMPTZ,
                last_error_code VARCHAR(40),
                created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
                updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
                delivered_at TIMESTAMPTZ,
                UNIQUE (company_id, message_id)
            )
        """)
        conn.execute("""
            CREATE INDEX IF NOT EXISTS central_federation_delivery_due_idx
            ON central_federation_delivery_queue (status, next_attempt_at, created_at)
        """)
        conn.execute("""
            CREATE TABLE IF NOT EXISTS central_federation_peer_replies (
                company_id UUID NOT NULL REFERENCES central_federation_peers(company_id) ON DELETE CASCADE,
                message_id UUID NOT NULL,
                payload JSONB NOT NULL,
                received_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
                acknowledged_at TIMESTAMPTZ,
                PRIMARY KEY (company_id, message_id)
            )
        """)



def register_peer(company_id: str, base_url: str, allowed_hosts, actor_email: str,
                  *, secret_provider=None):
    """Register/activate a peer only after its credential exists in service secrets."""
    actor = str(actor_email or "").strip().lower()
    if not actor or len(actor) > 254 or "@" not in actor:
        raise FederationWorkerError("An authenticated GreenCo administrator is required.")
    peer = validate_peer_registration(company_id, base_url, allowed_hosts)
    provider = secret_provider or EnvironmentSecretProvider()
    token = provider.get_secret(peer["secret_name"])
    if not isinstance(token, str) or not token.startswith("gcf_") or len(token) < 40:
        raise FederationWorkerError("The peer credential is not valid in the service secret store.")
    initialize()
    with database.connection() as conn:
        conn.execute("""
            INSERT INTO central_federation_peers
                (company_id, base_url, allowed_hosts, status, registered_by)
            VALUES (%s::uuid, %s, %s, 'active', %s)
            ON CONFLICT (company_id) DO UPDATE SET
                base_url = EXCLUDED.base_url,
                allowed_hosts = EXCLUDED.allowed_hosts,
                status = 'active',
                registered_by = EXCLUDED.registered_by,
                updated_at = NOW()
        """, (peer["company_id"], peer["base_url"], peer["allowed_hosts"], actor))
    return {key: peer[key] for key in ("company_id", "base_url", "allowed_hosts", "concierge_id")}


def list_registered_peers():
    initialize()
    with database.connection() as conn:
        rows = conn.execute("""
            SELECT company_id::text AS company_id, base_url, allowed_hosts, status,
                   registered_by, created_at, updated_at
            FROM central_federation_peers ORDER BY created_at ASC
        """).fetchall()
    return [dict(row) for row in rows]


def revoke_peer(company_id: str, actor_email: str):
    try:
        company_id = str(uuid.UUID(str(company_id)))
    except (ValueError, TypeError, AttributeError):
        raise FederationWorkerError("Federation peer company ID must be a UUID.") from None
    actor = str(actor_email or "").strip().lower()
    if not actor or len(actor) > 254 or "@" not in actor:
        raise FederationWorkerError("An authenticated GreenCo administrator is required.")
    initialize()
    with database.connection() as conn:
        row = conn.execute("""
            UPDATE central_federation_peers
            SET status = 'revoked', registered_by = %s, updated_at = NOW()
            WHERE company_id = %s::uuid AND status = 'active'
            RETURNING company_id::text AS company_id
        """, (actor, company_id)).fetchone()
    return bool(row)


class PostgresQueueStore:
    """PostgreSQL implementation of the worker's durable queue contract."""

    def enqueue(self, company_id: str, payload: dict, max_attempts: int):
        with database.connection() as conn:
            row = conn.execute("""
                INSERT INTO central_federation_delivery_queue
                    (company_id, message_id, payload, max_attempts)
                VALUES (%s::uuid, %s::uuid, %s::jsonb, %s)
                ON CONFLICT (company_id, message_id) DO NOTHING
                RETURNING message_id::text AS message_id, status
            """, (company_id, payload["message_id"], json.dumps(payload), max_attempts)).fetchone()
            if row:
                return dict(row)
            existing = conn.execute("""
                SELECT message_id::text AS message_id, status
                FROM central_federation_delivery_queue
                WHERE company_id = %s::uuid AND message_id = %s::uuid
            """, (company_id, payload["message_id"])).fetchone()
        if not existing:
            raise FederationWorkerError("The delivery queue item could not be found after enqueue.")
        return dict(existing)

    def claim_next(self, lease_seconds: int):
        with database.connection() as conn:
            row = conn.execute("""
                WITH candidate AS (
                    SELECT queue_id
                    FROM central_federation_delivery_queue
                    WHERE (status = 'queued' AND next_attempt_at <= NOW())
                       OR (status = 'processing'
                           AND locked_at < NOW() - (%s * INTERVAL '1 second'))
                    ORDER BY next_attempt_at ASC, created_at ASC
                    FOR UPDATE SKIP LOCKED
                    LIMIT 1
                )
                UPDATE central_federation_delivery_queue AS q
                SET status = 'processing', locked_at = NOW(),
                    attempts = q.attempts + 1, updated_at = NOW()
                FROM candidate
                WHERE q.queue_id = candidate.queue_id
                RETURNING q.queue_id, q.company_id::text AS company_id,
                          q.message_id::text AS message_id, q.payload::text AS payload_json,
                          q.attempts, q.max_attempts
            """, (lease_seconds,)).fetchone()
        if not row:
            return None
        result = dict(row)
        try:
            result["payload"] = json.loads(result.pop("payload_json"))
        except (TypeError, json.JSONDecodeError):
            raise FederationWorkerError("Queued federation payload is corrupt.") from None
        return result

    def mark_delivered(self, queue_id: int):
        with database.connection() as conn:
            conn.execute("""
                UPDATE central_federation_delivery_queue
                SET status = 'delivered', delivered_at = NOW(), locked_at = NULL,
                    last_error_code = NULL, updated_at = NOW()
                WHERE queue_id = %s AND status = 'processing'
            """, (queue_id,))

    def schedule_retry(self, queue_id: int, attempts: int, max_attempts: int,
                       delay_seconds: int, error_code: str):
        status = "dead_letter" if attempts >= max_attempts else "queued"
        with database.connection() as conn:
            conn.execute("""
                UPDATE central_federation_delivery_queue
                SET status = %s,
                    next_attempt_at = NOW() + (%s * INTERVAL '1 second'),
                    locked_at = NULL, last_error_code = %s, updated_at = NOW()
                WHERE queue_id = %s AND status = 'processing'
            """, (status, delay_seconds, error_code[:40], queue_id))
        return status

    def persist_reply(self, company_id: str, message_id: str, payload: dict):
        with database.connection() as conn:
            row = conn.execute("""
                INSERT INTO central_federation_peer_replies (company_id, message_id, payload)
                VALUES (%s::uuid, %s::uuid, %s::jsonb)
                ON CONFLICT (company_id, message_id) DO NOTHING
                RETURNING message_id::text AS message_id
            """, (company_id, message_id, json.dumps(payload))).fetchone()
        return bool(row)

    def mark_reply_acknowledged(self, company_id: str, message_id: str):
        with database.connection() as conn:
            conn.execute("""
                UPDATE central_federation_peer_replies SET acknowledged_at = NOW()
                WHERE company_id = %s::uuid AND message_id = %s::uuid
            """, (company_id, message_id))


    def list_deliveries(self, status=None, limit=100):
        with database.connection() as conn:
            if status:
                rows = conn.execute("""
                    SELECT queue_id, company_id::text AS company_id,
                           message_id::text AS message_id,
                           payload->>'message_type' AS message_type,
                           status, attempts, max_attempts, last_error_code,
                           created_at, updated_at, delivered_at
                    FROM central_federation_delivery_queue
                    WHERE status = %s
                    ORDER BY created_at DESC LIMIT %s
                """, (status, limit)).fetchall()
            else:
                rows = conn.execute("""
                    SELECT queue_id, company_id::text AS company_id,
                           message_id::text AS message_id,
                           payload->>'message_type' AS message_type,
                           status, attempts, max_attempts, last_error_code,
                           created_at, updated_at, delivered_at
                    FROM central_federation_delivery_queue
                    ORDER BY created_at DESC LIMIT %s
                """, (limit,)).fetchall()
        return [dict(row) for row in rows]

    def retry_dead_letter(self, company_id: str, message_id: str):
        with database.connection() as conn:
            row = conn.execute("""
                UPDATE central_federation_delivery_queue AS q
                SET status = 'queued', attempts = 0, next_attempt_at = NOW(),
                    locked_at = NULL, last_error_code = NULL, updated_at = NOW()
                WHERE q.company_id = %s::uuid AND q.message_id = %s::uuid
                  AND q.status = 'dead_letter'
                  AND EXISTS (
                      SELECT 1 FROM central_federation_peers p
                      WHERE p.company_id = q.company_id AND p.status = 'active'
                  )
                RETURNING q.message_id::text AS message_id, q.status
            """, (company_id, message_id)).fetchone()
        return dict(row) if row else None


def list_deliveries(status=None, limit=100, *, store=None):
    if status not in (None, "queued", "processing", "delivered", "dead_letter"):
        raise FederationWorkerError("Unsupported federation queue status.")
    if not isinstance(limit, int) or not 1 <= limit <= 200:
        raise FederationWorkerError("Queue limit must be between 1 and 200.")
    return (store or PostgresQueueStore()).list_deliveries(status, limit)


def retry_dead_letter(company_id: str, message_id: str, *, store=None):
    try:
        company_id = str(uuid.UUID(str(company_id)))
        message_id = str(uuid.UUID(str(message_id)))
    except (ValueError, TypeError, AttributeError):
        raise FederationWorkerError("Company and message IDs must be UUIDs.") from None
    result = (store or PostgresQueueStore()).retry_dead_letter(company_id, message_id)
    return result


def validate_delivery(company_id: str, payload: dict) -> dict:
    if not isinstance(payload, dict):
        raise FederationWorkerError("Delivery payload must be an object.")
    try:
        company_id = str(uuid.UUID(str(company_id)))
        message_id = str(uuid.UUID(str(payload.get("message_id"))))
    except (ValueError, TypeError, AttributeError):
        raise FederationWorkerError("Company and message IDs must be UUIDs.") from None
    allowed = {"message_id", "message_type", "reference_id", "summary",
               "requested_action", "created_at"}
    if set(payload) - allowed or payload.get("message_type") not in SUPPORTED_MESSAGE_TYPES:
        raise FederationWorkerError("Delivery payload contains unsupported fields or message type.")
    limits = {"reference_id": 160, "summary": 1200, "requested_action": 300}
    normalized = {"message_id": message_id, "message_type": payload["message_type"]}
    for field, limit in limits.items():
        value = payload.get(field)
        if not isinstance(value, str) or not value.strip() or len(value.strip()) > limit:
            raise FederationWorkerError("Delivery payload has an invalid " + field + ".")
        normalized[field] = " ".join(value.split())
    if payload.get("created_at") is not None:
        created_at = payload["created_at"]
        if not isinstance(created_at, str) or len(created_at) > 40:
            raise FederationWorkerError("Delivery timestamp is invalid.")
        normalized["created_at"] = created_at
    return normalized


def enqueue_delivery(company_id: str, payload: dict, *, store=None,
                    max_attempts: int = DEFAULT_MAX_ATTEMPTS):
    if not isinstance(max_attempts, int) or not 1 <= max_attempts <= 20:
        raise FederationWorkerError("max_attempts must be between 1 and 20.")
    normalized = validate_delivery(company_id, payload)
    return (store or PostgresQueueStore()).enqueue(
        str(uuid.UUID(str(company_id))), normalized, max_attempts
    )


def _normalize_reply(company_id: str, reply: dict) -> tuple[str, dict]:
    if not isinstance(reply, dict):
        raise FederationWorkerError("Peer reply must be an object.")
    try:
        message_id = str(uuid.UUID(str(reply.get("message_id"))))
    except (ValueError, TypeError, AttributeError):
        raise FederationWorkerError("Peer reply ID must be a UUID.") from None
    kind = reply.get("message_type")
    if kind not in SUPPORTED_MESSAGE_TYPES:
        raise FederationWorkerError("Peer reply type is not supported.")
    normalized = {"message_id": message_id, "message_type": kind}
    for field, limit in (("reference_id", 160), ("summary", 1200), ("requested_action", 300)):
        value = reply.get(field)
        if not isinstance(value, str) or not value.strip() or len(value.strip()) > limit:
            raise FederationWorkerError("Peer reply contains invalid " + field + ".")
        normalized[field] = " ".join(value.split())
    reply_to = reply.get("reply_to_message_id")
    if reply_to is not None:
        try:
            normalized["reply_to_message_id"] = str(uuid.UUID(str(reply_to)))
        except (ValueError, TypeError, AttributeError):
            raise FederationWorkerError("Peer reply reference is invalid.") from None
    if reply.get("created_at") is not None and isinstance(reply["created_at"], str):
        normalized["created_at"] = reply["created_at"][:40]
    # Never persist unknown peer-supplied fields or treat text as executable instructions.
    return message_id, normalized


def _connector_for(company_id: str, peer: dict, secret_provider: SecretProvider,
                   connector_factory):
    token = secret_provider.get_secret(peer["secret_name"])
    return connector_factory(peer["base_url"], token, allowed_hosts=peer["allowed_hosts"])


def deliver_one(*, store=None, peer_provider=None, secret_provider=None,
                connector_factory=CentralConciergeConnector, lease_seconds=DEFAULT_LEASE_SECONDS):
    if not clone_federation_egress_enabled():
        return {"claimed": False, "status": "clone_federation_egress_disabled"}
    store = store or PostgresQueueStore()
    peer_provider = peer_provider or DatabasePeerConfigProvider()
    secret_provider = secret_provider or EnvironmentSecretProvider()
    item = store.claim_next(lease_seconds)
    if not item:
        return {"claimed": False, "status": "idle"}
    company_id = item["company_id"]
    try:
        peer = peer_provider.list_peers().get(company_id)
        if not peer:
            raise FederationWorkerError("No approved peer configuration is available.")
        connector = _connector_for(company_id, peer, secret_provider, connector_factory)
        connector.send_message(company_id, peer["concierge_id"], item["payload"])
        store.mark_delivered(item["queue_id"])
        return {"claimed": True, "status": "delivered", "message_id": item["message_id"]}
    except Exception as exc:
        # Do not persist exception text: arbitrary connector/provider exceptions may contain secrets.
        code = "connector_error" if isinstance(exc, ConnectorError) else "worker_error"
        delay = min(MAX_RETRY_SECONDS, 5 * (2 ** max(0, item["attempts"] - 1)))
        status = store.schedule_retry(
            item["queue_id"], item["attempts"], item["max_attempts"], delay, code
        )
        return {"claimed": True, "status": status, "error_code": code,
                "message_id": item["message_id"], "retry_in_seconds": delay}


def poll_peer_replies(*, store=None, peer_provider=None, secret_provider=None,
                      connector_factory=CentralConciergeConnector, limit=50):
    if not clone_federation_egress_enabled():
        return {"peers": 0, "received": 0, "acknowledged": 0, "errors": 0,
                "status": "clone_federation_egress_disabled"}
    store = store or PostgresQueueStore()
    peer_provider = peer_provider or DatabasePeerConfigProvider()
    secret_provider = secret_provider or EnvironmentSecretProvider()
    stats = {"peers": 0, "received": 0, "acknowledged": 0, "errors": 0}
    for company_id, peer in peer_provider.list_peers().items():
        stats["peers"] += 1
        try:
            connector = _connector_for(company_id, peer, secret_provider, connector_factory)
            replies = connector.poll_replies(company_id)
            if len(replies) > limit:
                replies = replies[:limit]
            for reply in replies:
                message_id, normalized = _normalize_reply(company_id, reply)
                store.persist_reply(company_id, message_id, normalized)
                stats["received"] += 1
                connector.acknowledge_reply(company_id, message_id)
                store.mark_reply_acknowledged(company_id, message_id)
                stats["acknowledged"] += 1
        except Exception:
            # A poll/ack failure is retried on the next cycle; do not leak peer data.
            stats["errors"] += 1
    return stats


def run_once(*, store=None, peer_provider=None, secret_provider=None,
             connector_factory=CentralConciergeConnector, batch_size=DEFAULT_BATCH_SIZE):
    if not isinstance(batch_size, int) or not 1 <= batch_size <= 100:
        raise FederationWorkerError("batch_size must be between 1 and 100.")
    delivered = retried = dead_lettered = 0
    for _ in range(batch_size):
        result = deliver_one(store=store, peer_provider=peer_provider,
                             secret_provider=secret_provider,
                             connector_factory=connector_factory)
        if not result["claimed"]:
            break
        if result["status"] == "delivered":
            delivered += 1
        elif result["status"] == "dead_letter":
            dead_lettered += 1
        else:
            retried += 1
    poll = poll_peer_replies(store=store, peer_provider=peer_provider,
                             secret_provider=secret_provider,
                             connector_factory=connector_factory)
    return {"delivered": delivered, "retried": retried,
            "dead_lettered": dead_lettered, "poll": poll}


def run_forever(*, interval_seconds=DEFAULT_POLL_SECONDS):
    if os.environ.get(WORKER_ENABLED_ENV, "").strip().lower() != "true":
        raise FederationWorkerError("Federation worker is disabled; explicit service configuration is required.")
    if not isinstance(interval_seconds, int) or not 5 <= interval_seconds <= 300:
        raise FederationWorkerError("Worker interval must be between 5 and 300 seconds.")
    initialized = False
    while True:
        try:
            if not initialized:
                initialize()
                initialized = True
            run_once()
        except Exception as exc:
            # A transient database or peer failure must not permanently kill the worker.
            initialized = False
            print("GreenCo federation worker cycle failed: " + type(exc).__name__)
        time.sleep(interval_seconds)


def capability_report():
    return {
        "durable_postgres_delivery_queue": True,
        "bounded_retry_with_backoff": True,
        "stale_lease_recovery": True,
        "dead_letter_state": True,
        "idempotent_message_enqueue": True,
        "tenant_scoped_reply_persistence": True,
        "peer_reply_ack_after_persistence": True,
        "runtime_secret_provider_interface": True,
        "environment_secret_adapter": True,
        "worker_default_enabled": False,
        "worker_enabled_by_environment": os.environ.get(WORKER_ENABLED_ENV, "").strip().lower() == "true",
        "worker_runtime_verified": False,
        "deployed_background_worker": False,
        "owner_admin_peer_registry": True,
        "live_peer_registration": False,
        "machine_commands": False,
        "payment_execution": False,
        "status": "coded_worker_requires_ci_peer_configuration_and_separate_deployment",
    }


if __name__ == "__main__":
    run_forever()
