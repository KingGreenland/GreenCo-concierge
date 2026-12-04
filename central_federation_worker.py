"""Durable central federation delivery and reply-polling worker.

The worker is intentionally separate from the public web process. It uses a
PostgreSQL queue, bounded retries, lease recovery, idempotent message IDs and
an environment-backed secret-provider interface. It only exchanges allow-listed
company Concierge messages; replies are stored as untrusted data and never run.
"""
from __future__ import annotations

import json
import os
import time
import uuid
from typing import Any

import database
import member_accounts
import business_tenants
from central_concierge_connector import (
    CentralConciergeConnector,
    ConnectorError,
    MESSAGE_TYPES,
)

PEERS_ENV = "GREENCO_FEDERATION_PEERS_JSON"
WORKER_ENABLED_ENV = "GREENCO_FEDERATION_WORKER_ENABLED"
DEFAULT_BATCH_SIZE = 20
DEFAULT_POLL_SECONDS = 15
DEFAULT_MAX_ATTEMPTS = 8
DEFAULT_LEASE_SECONDS = 120
MAX_RETRY_SECONDS = 3600


class FederationWorkerError(ValueError):
    """Invalid worker configuration or queue data."""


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


class EnvironmentPeerConfigProvider:
    """Load owner-managed peer origins and host allow-lists from service config.

    The JSON contains no credentials. Each peer token is resolved separately
    from a platform-managed environment secret named from its company UUID.
    """

    def __init__(self, environ=None):
        self.environ = os.environ if environ is None else environ

    def list_peers(self) -> dict[str, dict[str, Any]]:
        raw = self.environ.get(PEERS_ENV, "").strip()
        if not raw:
            return {}
        try:
            parsed = json.loads(raw)
        except (TypeError, json.JSONDecodeError):
            raise FederationWorkerError("Federation peer configuration is invalid JSON.") from None
        if not isinstance(parsed, dict):
            raise FederationWorkerError("Federation peer configuration must be an object.")
        peers = {}
        for raw_company_id, item in parsed.items():
            try:
                company_id = str(uuid.UUID(str(raw_company_id)))
            except (ValueError, TypeError, AttributeError):
                raise FederationWorkerError("Federation peer company ID must be a UUID.") from None
            if not isinstance(item, dict) or set(item) != {"base_url", "allowed_hosts"}:
                raise FederationWorkerError("Each peer must contain only base_url and allowed_hosts.")
            hosts = item.get("allowed_hosts")
            base_url = item.get("base_url")
            if (not isinstance(base_url, str) or not isinstance(hosts, list) or not hosts
                    or any(not isinstance(host, str) or not host.strip() for host in hosts)):
                raise FederationWorkerError("Peer URL and non-empty hostname allow-list are required.")
            peers[company_id] = {
                "base_url": base_url,
                "allowed_hosts": list(dict.fromkeys(hosts)),
                "concierge_id": "bizconcierge-" + company_id,
                "secret_name": "GREENCO_FEDERATION_TOKEN_" + company_id.replace("-", "").upper(),
            }
        return peers


def initialize():
    """Create durable delivery and reply tables; safe to call repeatedly."""
    with database.connection() as conn:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS central_federation_delivery_queue (
                queue_id BIGSERIAL PRIMARY KEY,
                company_id UUID NOT NULL REFERENCES business_matrices(company_id) ON DELETE CASCADE,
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
                company_id UUID NOT NULL REFERENCES business_matrices(company_id) ON DELETE CASCADE,
                message_id UUID NOT NULL,
                payload JSONB NOT NULL,
                received_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
                acknowledged_at TIMESTAMPTZ,
                PRIMARY KEY (company_id, message_id)
            )
        """)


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
            if not row:
                conn.execute("""
                    UPDATE central_federation_peer_replies SET acknowledged_at = NULL
                    WHERE company_id = %s::uuid AND message_id = %s::uuid
                      AND acknowledged_at IS NOT NULL
                """, (company_id, message_id))
        return bool(row)

    def mark_reply_acknowledged(self, company_id: str, message_id: str):
        with database.connection() as conn:
            conn.execute("""
                UPDATE central_federation_peer_replies SET acknowledged_at = NOW()
                WHERE company_id = %s::uuid AND message_id = %s::uuid
            """, (company_id, message_id))


def validate_delivery(company_id: str, payload: dict) -> dict:
    try:
        company_id = str(uuid.UUID(str(company_id)))
        message_id = str(uuid.UUID(str(payload.get("message_id"))))
    except (ValueError, TypeError, AttributeError):
        raise FederationWorkerError("Company and message IDs must be UUIDs.") from None
    if not isinstance(payload, dict):
        raise FederationWorkerError("Delivery payload must be an object.")
    allowed = {"message_id", "message_type", "reference_id", "summary",
               "requested_action", "created_at"}
    if set(payload) - allowed or payload.get("message_type") not in MESSAGE_TYPES:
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
    if kind not in MESSAGE_TYPES:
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
    store = store or PostgresQueueStore()
    peer_provider = peer_provider or EnvironmentPeerConfigProvider()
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
    store = store or PostgresQueueStore()
    peer_provider = peer_provider or EnvironmentPeerConfigProvider()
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
    database.initialize()
    member_accounts.initialize()
    business_tenants.initialize()
    initialize()
    while True:
        run_once()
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
        "deployed_background_worker": False,
        "live_peer_registration": False,
        "machine_commands": False,
        "payment_execution": False,
        "status": "coded_worker_requires_ci_peer_configuration_and_separate_deployment",
    }


if __name__ == "__main__":
    run_forever()
