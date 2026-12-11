"""Authenticated, replay-resistant business Concierge message transport.

This module stores only a SHA-256 verifier for each endpoint credential. The raw
credential is shown once at creation/rotation and must be stored by the operator
in a secret manager. Requests are HMAC-signed over timestamp, nonce, method,
path and exact body bytes. HTTPS is mandatory at the deployment edge.
"""
from __future__ import annotations

import hashlib
import hmac
import json
import re
import secrets
import time
import uuid
from datetime import datetime, timezone

import database

CLOCK_SKEW_SECONDS = 300
NONCE_RETENTION_SECONDS = 900
MAX_BODY_BYTES = 8192
MAX_SUMMARY = 1200
MAX_ACTION = 300
MESSAGE_TYPES = {
    "capability_query", "production_opportunity", "quote_request",
    "material_forecast", "production_status", "billing_statement",
    "capability_response", "quote_response", "production_response",
}
CONCIERGE_ROLES = {"owner", "admin"}


class SecureCommunicationError(ValueError):
    pass


class SecureCommunicationUnauthorized(PermissionError):
    pass


class SecureCommunicationConflict(SecureCommunicationError):
    pass


def initialize():
    with database.connection() as conn:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS secure_concierge_endpoints (
                company_id UUID PRIMARY KEY REFERENCES business_matrices(company_id) ON DELETE CASCADE,
                concierge_id VARCHAR(180) NOT NULL UNIQUE,
                token_sha256 CHAR(64) NOT NULL,
                status VARCHAR(16) NOT NULL DEFAULT 'active' CHECK (status IN ('active','revoked')),
                created_by UUID NOT NULL REFERENCES member_accounts(member_id) ON DELETE RESTRICT,
                created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
                updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
                last_authenticated_at TIMESTAMPTZ
            )
        """)
        conn.execute("""
            CREATE TABLE IF NOT EXISTS secure_concierge_messages (
                message_id UUID PRIMARY KEY,
                company_id UUID NOT NULL REFERENCES business_matrices(company_id) ON DELETE CASCADE,
                direction VARCHAR(8) NOT NULL CHECK (direction IN ('inbound','outbound')),
                message_type VARCHAR(40) NOT NULL,
                reference_id VARCHAR(160) NOT NULL,
                summary VARCHAR(1200) NOT NULL,
                requested_action VARCHAR(300) NOT NULL,
                reply_to_message_id UUID,
                status VARCHAR(16) NOT NULL CHECK (status IN ('received','queued','delivered','acknowledged')),
                created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
                delivered_at TIMESTAMPTZ,
                acknowledged_at TIMESTAMPTZ,
                UNIQUE (company_id, message_id)
            )
        """)
        conn.execute("""
            CREATE INDEX IF NOT EXISTS secure_concierge_messages_inbox_idx
            ON secure_concierge_messages (company_id, direction, created_at DESC)
        """)
        conn.execute("""
            CREATE TABLE IF NOT EXISTS secure_concierge_nonces (
                company_id UUID NOT NULL REFERENCES business_matrices(company_id) ON DELETE CASCADE,
                nonce VARCHAR(128) NOT NULL,
                created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
                PRIMARY KEY (company_id, nonce)
            )
        """)


def _company_id(value):
    try:
        return str(uuid.UUID(str(value)))
    except (ValueError, TypeError, AttributeError) as exc:
        raise SecureCommunicationError("A valid company matrix ID is required.") from exc


def concierge_id_for_company(company_id):
    return "bizconcierge-" + _company_id(company_id)


def _text(value, field, maximum):
    if not isinstance(value, str):
        raise SecureCommunicationError(field + " must be text.")
    if any(ord(ch) < 32 or ord(ch) == 127 for ch in value):
        raise SecureCommunicationError(field + " contains unsupported control characters.")
    value = " ".join(value.split())
    if not value or len(value) > maximum:
        raise SecureCommunicationError(field + " must contain 1 to " + str(maximum) + " characters.")
    return value


def _message_payload(payload, company_id, expected_concierge_id):
    if not isinstance(payload, dict):
        raise SecureCommunicationError("Message must be a JSON object.")
    allowed = {"message_id", "sender_matrix_id", "recipient_company_id",
               "recipient_concierge_id", "message_type", "reference_id",
               "summary", "requested_action", "created_at"}
    if set(payload) - allowed:
        raise SecureCommunicationError("Message contains unsupported fields.")
    try:
        message_id = str(uuid.UUID(str(payload.get("message_id"))))
    except (ValueError, TypeError, AttributeError) as exc:
        raise SecureCommunicationError("message_id must be a UUID.") from exc
    if payload.get("sender_matrix_id") != "greenco-central":
        raise SecureCommunicationUnauthorized("Only the authenticated GreenCo central matrix may send inbound handoffs.")
    if _company_id(payload.get("recipient_company_id")) != company_id:
        raise SecureCommunicationUnauthorized("Message is addressed to a different company.")
    if payload.get("recipient_concierge_id") != expected_concierge_id:
        raise SecureCommunicationUnauthorized("Message is addressed to a different business Concierge.")
    kind = payload.get("message_type")
    if not isinstance(kind, str) or kind not in MESSAGE_TYPES:
        raise SecureCommunicationError("Unsupported Concierge message type.")
    reference_id = _text(payload.get("reference_id"), "reference_id", 160)
    summary = _text(payload.get("summary"), "summary", MAX_SUMMARY)
    action = _text(payload.get("requested_action"), "requested_action", MAX_ACTION)
    return {
        "message_id": message_id, "message_type": kind, "reference_id": reference_id,
        "summary": summary, "requested_action": action,
    }


def _authorization(headers):
    value = headers.get("Authorization", "")
    if not value.startswith("Bearer gcf_"):
        raise SecureCommunicationUnauthorized("A valid business Concierge bearer credential is required.")
    token = value[7:]
    if len(token) < 40 or len(token) > 160:
        raise SecureCommunicationUnauthorized("Business Concierge credential is invalid.")
    return token


def _verify_and_record_nonce(company_id, headers, method, path, raw_body):
    token = _authorization(headers)
    timestamp = headers.get("X-GreenCo-Timestamp", "")
    nonce = headers.get("X-GreenCo-Nonce", "")
    signature = headers.get("X-GreenCo-Signature", "")
    if not re.fullmatch(r"\d{10}", timestamp):
        raise SecureCommunicationUnauthorized("Signed request timestamp is missing or invalid.")
    if abs(int(time.time()) - int(timestamp)) > CLOCK_SKEW_SECONDS:
        raise SecureCommunicationUnauthorized("Signed request has expired.")
    if not re.fullmatch(r"[A-Za-z0-9_-]{16,128}", nonce):
        raise SecureCommunicationUnauthorized("Signed request nonce is invalid.")
    if not re.fullmatch(r"[0-9a-f]{64}", signature):
        raise SecureCommunicationUnauthorized("Signed request signature is invalid.")
    with database.connection() as conn:
        endpoint = conn.execute("""
            SELECT token_sha256 FROM secure_concierge_endpoints
            WHERE company_id = %s::uuid AND status = 'active'
        """, (company_id,)).fetchone()
        if not endpoint or not hmac.compare_digest(
            endpoint["token_sha256"], hashlib.sha256(token.encode("utf-8")).hexdigest()
        ):
            raise SecureCommunicationUnauthorized("Business Concierge credential was not accepted.")
        canonical = timestamp.encode() + b"\n" + nonce.encode() + b"\n" + method.upper().encode() + b"\n" + path.encode() + b"\n" + raw_body
        expected = hmac.new(token.encode("utf-8"), canonical, hashlib.sha256).hexdigest()
        if not hmac.compare_digest(expected, signature):
            raise SecureCommunicationUnauthorized("Signed request integrity check failed.")
        conn.execute(
            "DELETE FROM secure_concierge_nonces WHERE company_id = %s::uuid AND created_at < NOW() - (%s * INTERVAL '1 second')",
            (company_id, NONCE_RETENTION_SECONDS),
        )
        inserted = conn.execute("""
            INSERT INTO secure_concierge_nonces (company_id, nonce)
            VALUES (%s::uuid, %s)
            ON CONFLICT DO NOTHING
            RETURNING nonce
        """, (company_id, nonce)).fetchone()
        if not inserted:
            raise SecureCommunicationUnauthorized("Signed request nonce has already been used.")
        conn.execute("""
            UPDATE secure_concierge_endpoints SET last_authenticated_at = NOW()
            WHERE company_id = %s::uuid
        """, (company_id,))
    return token


def sign_request(token, method, path, timestamp, nonce, raw_body=b""):
    """Reference helper for trusted connector clients and deterministic tests."""
    canonical = str(timestamp).encode() + b"\n" + nonce.encode() + b"\n" + method.upper().encode() + b"\n" + path.encode() + b"\n" + raw_body
    return hmac.new(token.encode("utf-8"), canonical, hashlib.sha256).hexdigest()


def create_or_rotate_endpoint(member_id, company_id, role):
    company_id = _company_id(company_id)
    if not isinstance(role, str) or role not in CONCIERGE_ROLES:
        raise SecureCommunicationUnauthorized("Only a company owner or administrator may create or rotate a Concierge credential.")
    token = "gcf_" + secrets.token_urlsafe(40)
    token_hash = hashlib.sha256(token.encode("utf-8")).hexdigest()
    concierge_id = concierge_id_for_company(company_id)
    with database.connection() as conn:
        conn.execute("""
            INSERT INTO secure_concierge_endpoints (company_id, concierge_id, token_sha256, created_by, status)
            VALUES (%s::uuid, %s, %s, %s::uuid, 'active')
            ON CONFLICT (company_id) DO UPDATE SET
                concierge_id = EXCLUDED.concierge_id,
                token_sha256 = EXCLUDED.token_sha256,
                created_by = EXCLUDED.created_by,
                status = 'active',
                updated_at = NOW()
        """, (company_id, concierge_id, token_hash, member_id))
    return {
        "company_id": company_id, "concierge_id": concierge_id,
        "credential": token, "credential_display": "shown_once",
        "status": "active", "transport": "https_hmac_sha256",
        "clock_skew_seconds": CLOCK_SKEW_SECONDS,
    }


def revoke_endpoint(member_id, company_id, role):
    company_id = _company_id(company_id)
    if not isinstance(role, str) or role not in CONCIERGE_ROLES:
        raise SecureCommunicationUnauthorized("Only a company owner or administrator may revoke a Concierge credential.")
    with database.connection() as conn:
        row = conn.execute("""
            UPDATE secure_concierge_endpoints SET status = 'revoked', updated_at = NOW()
            WHERE company_id = %s::uuid AND status = 'active'
            RETURNING company_id
        """, (company_id,)).fetchone()
    return bool(row)


def receive_inbound(company_id, headers, method, path, raw_body):
    company_id = _company_id(company_id)
    if len(raw_body) > MAX_BODY_BYTES:
        raise SecureCommunicationError("Signed message exceeds the maximum body size.")
    _verify_and_record_nonce(company_id, headers, method, path, raw_body)
    try:
        payload = json.loads(raw_body.decode("utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise SecureCommunicationError("Signed message must contain valid UTF-8 JSON.") from exc
    normalized = _message_payload(payload, company_id, concierge_id_for_company(company_id))
    with database.connection() as conn:
        existing = conn.execute("""
            SELECT message_id::text AS message_id, status FROM secure_concierge_messages
            WHERE company_id = %s::uuid AND message_id = %s::uuid
        """, (company_id, normalized["message_id"])).fetchone()
        if existing:
            return {"received": True, "duplicate": True, "message_id": existing["message_id"], "status": existing["status"]}
        conn.execute("""
            INSERT INTO secure_concierge_messages
                (message_id, company_id, direction, message_type, reference_id, summary, requested_action, status)
            VALUES (%s::uuid, %s::uuid, 'inbound', %s, %s, %s, %s, 'received')
        """, (normalized["message_id"], company_id, normalized["message_type"],
              normalized["reference_id"], normalized["summary"], normalized["requested_action"]))
    return {"received": True, "duplicate": False, "message_id": normalized["message_id"], "status": "received"}


def queue_reply(member_id, company_id, role, inbound_message_id, payload):
    company_id = _company_id(company_id)
    if not isinstance(role, str) or role not in CONCIERGE_ROLES:
        raise SecureCommunicationUnauthorized("Only a company owner or administrator may queue a formal Concierge reply.")
    try:
        inbound_message_id = str(uuid.UUID(str(inbound_message_id)))
    except (ValueError, TypeError, AttributeError) as exc:
        raise SecureCommunicationError("A valid inbound message ID is required.") from exc
    if not isinstance(payload, dict) or set(payload) - {"message_type", "reference_id", "summary", "requested_action"}:
        raise SecureCommunicationError("Reply contains unsupported fields.")
    kind = payload.get("message_type")
    if kind not in MESSAGE_TYPES:
        raise SecureCommunicationError("Unsupported Concierge reply type.")
    reference_id = _text(payload.get("reference_id"), "reference_id", 160)
    summary = _text(payload.get("summary"), "summary", MAX_SUMMARY)
    action = _text(payload.get("requested_action"), "requested_action", MAX_ACTION)
    message_id = str(uuid.uuid4())
    with database.connection() as conn:
        inbound = conn.execute("""
            SELECT message_id FROM secure_concierge_messages
            WHERE company_id = %s::uuid AND message_id = %s::uuid AND direction = 'inbound'
        """, (company_id, inbound_message_id)).fetchone()
        if not inbound:
            raise SecureCommunicationError("The referenced inbound Concierge message was not found.")
        conn.execute("""
            INSERT INTO secure_concierge_messages
                (message_id, company_id, direction, message_type, reference_id, summary,
                 requested_action, reply_to_message_id, status)
            VALUES (%s::uuid, %s::uuid, 'outbound', %s, %s, %s, %s, %s::uuid, 'queued')
        """, (message_id, company_id, kind, reference_id, summary, action, inbound_message_id))
    return {"message_id": message_id, "reply_to_message_id": inbound_message_id, "status": "queued"}


def list_company_messages(member_id, company_id, role, direction="inbound", limit=50):
    company_id = _company_id(company_id)
    if role not in CONCIERGE_ROLES and role != "operator":
        raise SecureCommunicationUnauthorized("Company membership is required to view Concierge messages.")
    if direction not in {"inbound", "outbound"}:
        raise SecureCommunicationError("Message direction must be inbound or outbound.")
    limit = max(1, min(int(limit), 100))
    with database.connection() as conn:
        rows = conn.execute("""
            SELECT message_id::text AS message_id, direction, message_type, reference_id,
                   summary, requested_action, reply_to_message_id::text AS reply_to_message_id,
                   status, created_at, delivered_at, acknowledged_at
            FROM secure_concierge_messages
            WHERE company_id = %s::uuid AND direction = %s
            ORDER BY created_at DESC LIMIT %s
        """, (company_id, direction, limit)).fetchall()
    return [dict(row) for row in rows]


def list_outbound(company_id, headers, method, path, raw_body=b"", limit=50):
    """Read queued outbound messages without changing their delivery state."""
    company_id = _company_id(company_id)
    _verify_and_record_nonce(company_id, headers, method, path, raw_body)
    limit = max(1, min(int(limit), 100))
    with database.application_read_only_connection() as conn:
        rows = conn.execute("""
            SELECT message_id::text AS message_id, message_type, reference_id,
                   summary, requested_action, reply_to_message_id::text AS reply_to_message_id,
                   status, created_at
            FROM secure_concierge_messages
            WHERE company_id = %s::uuid AND direction = 'outbound'
              AND status IN ('queued','delivered')
            ORDER BY created_at ASC LIMIT %s
        """, (company_id, limit)).fetchall()
    return [dict(row) for row in rows]


def poll_outbound(company_id, headers, method, path, raw_body=b"", limit=50):
    """State-changing delivery transition; GET is never permitted."""
    if method != "POST":
        raise SecureCommunicationError("Outbound delivery transitions require POST.")
    company_id = _company_id(company_id)
    _verify_and_record_nonce(company_id, headers, method, path, raw_body)
    limit = max(1, min(int(limit), 100))
    with database.connection() as conn:
        rows = conn.execute("""
            UPDATE secure_concierge_messages
            SET status = 'delivered', delivered_at = COALESCE(delivered_at, NOW())
            WHERE message_id IN (
                SELECT message_id FROM secure_concierge_messages
                WHERE company_id = %s::uuid AND direction = 'outbound'
                  AND status IN ('queued','delivered')
                ORDER BY created_at ASC LIMIT %s
            )
            RETURNING message_id::text AS message_id, message_type, reference_id,
                      summary, requested_action, reply_to_message_id::text AS reply_to_message_id,
                      status, created_at
        """, (company_id, limit)).fetchall()
    return [dict(row) for row in rows]


def acknowledge_outbound(company_id, message_id, headers, method, path, raw_body):
    company_id = _company_id(company_id)
    _verify_and_record_nonce(company_id, headers, method, path, raw_body)
    try:
        message_id = str(uuid.UUID(str(message_id)))
    except (ValueError, TypeError, AttributeError) as exc:
        raise SecureCommunicationError("A valid message ID is required.") from exc
    with database.connection() as conn:
        row = conn.execute("""
            UPDATE secure_concierge_messages SET status = 'acknowledged', acknowledged_at = NOW()
            WHERE company_id = %s::uuid AND message_id = %s::uuid
              AND direction = 'outbound' AND status IN ('queued','delivered','acknowledged')
            RETURNING message_id::text AS message_id, status
        """, (company_id, message_id)).fetchone()
    if not row:
        raise SecureCommunicationError("Outbound message was not found.")
    return dict(row)


def capability_report():
    return {
        "feature": "secure_federated_concierge_communications",
        "credential_storage": "sha256_verifier_only_raw_credential_shown_once",
        "request_authentication": "bearer_credential_plus_hmac_sha256",
        "request_integrity": "timestamp_nonce_method_path_and_exact_body",
        "replay_protection": True,
        "timestamp_window_seconds": CLOCK_SKEW_SECONDS,
        "durable_inbox_outbox": True,
        "company_scoping": True,
        "two_way_workflow": "inbound_handoff_and_outbound_reply_polling",
        "transport_requirement": "https_only_at_deployment_edge",
        "machine_commands": False,
        "payment_instructions": False,
        "automatic_purchasing": False,
        "status": "secure_transport_api_foundation_requires_deployment_secret_handling_and_remote_connector",
    }
