"""Per-member identity, audit, enrolled-device and WebAuthn passkey services.

Biometric matching stays on the user's device. GreenCo stores public passkey
credentials and receives WebAuthn assertions; it never receives face/fingerprint
templates. All operations are scoped to the authenticated member UUID.
"""
import base64
import hashlib
import json
import os
import secrets
import uuid
from datetime import datetime, timedelta, timezone

import database

CHALLENGE_TTL_SECONDS = 300
PASSKEY_LABEL_MAX = 80


class IdentityError(ValueError):
    pass


def _b64e(value):
    return base64.urlsafe_b64encode(value).rstrip(b"=").decode("ascii")


def _b64d(value):
    if not isinstance(value, str) or len(value) > 4096 or any(
        ch not in "ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789-_" for ch in value
    ):
        raise IdentityError("Invalid credential encoding.")
    try:
        decoded = base64.urlsafe_b64decode(value + "=" * (-len(value) % 4))
        if not decoded:
            raise ValueError("empty credential")
        return decoded
    except Exception as exc:
        raise IdentityError("Invalid credential encoding.") from exc


def _member_uuid(member_id):
    try:
        return str(uuid.UUID(str(member_id)))
    except (ValueError, TypeError, AttributeError) as exc:
        raise IdentityError("A valid signed-in member is required.") from exc


def _webauthn_config():
    origin = os.environ.get("WEBAUTHN_ORIGIN", "").strip().rstrip("/")
    rp_id = os.environ.get("WEBAUTHN_RP_ID", "").strip().lower()
    if not origin.startswith("https://") or not rp_id or any(c in origin + rp_id for c in "\r\n"):
        raise RuntimeError("Passwordless sign-in is not configured for this HTTPS site.")
    from urllib.parse import urlparse
    parsed = urlparse(origin)
    if parsed.hostname != rp_id and not (parsed.hostname or "").endswith("." + rp_id):
        raise RuntimeError("Passkey relying-party settings do not match the site origin.")
    return origin, rp_id


def initialize():
    with database.connection() as conn:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS member_identity_registry (
                member_id UUID PRIMARY KEY REFERENCES member_accounts(member_id) ON DELETE CASCADE,
                concierge_id UUID NOT NULL UNIQUE,
                identity_version INTEGER NOT NULL DEFAULT 1,
                created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
            )
        """)
        conn.execute("""
            CREATE TABLE IF NOT EXISTS member_identity_events (
                event_id UUID PRIMARY KEY,
                member_id UUID NOT NULL REFERENCES member_accounts(member_id) ON DELETE CASCADE,
                event_type VARCHAR(64) NOT NULL,
                resource_type VARCHAR(48) NOT NULL DEFAULT 'account',
                resource_ref VARCHAR(180),
                details JSONB NOT NULL DEFAULT '{}'::jsonb,
                created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
            )
        """)
        conn.execute("CREATE INDEX IF NOT EXISTS member_identity_events_member_idx ON member_identity_events(member_id, created_at DESC)")
        conn.execute("""
            CREATE TABLE IF NOT EXISTS member_passkeys (
                credential_id BYTEA PRIMARY KEY,
                credential_fingerprint CHAR(64) UNIQUE,
                member_id UUID NOT NULL REFERENCES member_accounts(member_id) ON DELETE CASCADE,
                public_key BYTEA NOT NULL,
                sign_count BIGINT NOT NULL DEFAULT 0,
                label VARCHAR(80) NOT NULL DEFAULT 'This device',
                transports JSONB NOT NULL DEFAULT '[]'::jsonb,
                created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
                last_used_at TIMESTAMPTZ,
                revoked_at TIMESTAMPTZ
            )
        """)
        conn.execute("ALTER TABLE member_passkeys ADD COLUMN IF NOT EXISTS credential_fingerprint CHAR(64)")
        conn.execute("CREATE UNIQUE INDEX IF NOT EXISTS member_passkeys_fingerprint_idx ON member_passkeys(credential_fingerprint) WHERE credential_fingerprint IS NOT NULL")
        conn.execute("CREATE INDEX IF NOT EXISTS member_passkeys_member_idx ON member_passkeys(member_id, created_at DESC)")
        conn.execute("""
            CREATE TABLE IF NOT EXISTS member_webauthn_challenges (
                challenge_hash CHAR(64) PRIMARY KEY,
                member_id UUID REFERENCES member_accounts(member_id) ON DELETE CASCADE,
                challenge_type VARCHAR(16) NOT NULL CHECK (challenge_type IN ('registration','authentication')),
                challenge BYTEA NOT NULL,
                expires_at TIMESTAMPTZ NOT NULL,
                created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
            )
        """)
        conn.execute("CREATE INDEX IF NOT EXISTS member_webauthn_challenges_expiry_idx ON member_webauthn_challenges(expires_at)")
        conn.execute("DELETE FROM member_webauthn_challenges WHERE expires_at <= NOW()")


def ensure_identity(member_id):
    member_id = _member_uuid(member_id)
    concierge_id = uuid.uuid4()
    with database.connection() as conn:
        row = conn.execute("""
            INSERT INTO member_identity_registry(member_id, concierge_id)
            VALUES (%s::uuid, %s::uuid)
            ON CONFLICT (member_id) DO UPDATE SET member_id=EXCLUDED.member_id
            RETURNING member_id::text AS user_id, concierge_id::text AS concierge_id,
                      identity_version, created_at
        """, (member_id, str(concierge_id))).fetchone()
    return row


def _prepare_identity_event(member_id, event_type, resource_type="account",
                            resource_ref=None, details=None):
    member_id = _member_uuid(member_id)
    allowed = {"signup", "login", "logout", "profile.updated", "license.assigned",
               "license.changed", "license.revoked", "activity.authorized",
               "activity.denied", "passkey.registered", "passkey.used",
               "passkey.revoked", "device.enrolled", "device.revoked",
               "creation.recorded", "business.transaction.associated", "communication.associated"}
    if event_type not in allowed:
        raise IdentityError("Unsupported identity event.")
    safe_details = details if isinstance(details, dict) else {}
    # Do not accept arbitrary secrets or biometric material in audit metadata.
    encoded = json.dumps(safe_details, separators=(",", ":"), ensure_ascii=True)
    if len(encoded) > 2000:
        raise IdentityError("Audit details are too large.")
    return (
        str(uuid.uuid4()), member_id, event_type, str(resource_type)[:48],
        str(resource_ref)[:180] if resource_ref else None, encoded,
    )


def _insert_prepared_identity_event(conn, prepared):
    event_id, member_id, event_type, resource_type, resource_ref, encoded = prepared
    conn.execute("""
        INSERT INTO member_identity_events(event_id, member_id, event_type,
            resource_type, resource_ref, details)
        VALUES (%s::uuid,%s::uuid,%s,%s,%s,%s::jsonb)
    """, (event_id, member_id, event_type, resource_type, resource_ref, encoded))
    return event_id


def record_event_in_connection(conn, member_id, event_type, resource_type="account",
                                resource_ref=None, details=None):
    """Append a validated identity event inside the caller's transaction."""
    prepared = _prepare_identity_event(
        member_id, event_type, resource_type, resource_ref, details,
    )
    return _insert_prepared_identity_event(conn, prepared)


def record_event(member_id, event_type, resource_type="account", resource_ref=None, details=None):
    # Validate before acquiring a database connection so rejected events have
    # no database side effects and retain their documented error behavior.
    prepared = _prepare_identity_event(
        member_id, event_type, resource_type, resource_ref, details,
    )
    with database.connection() as conn:
        return _insert_prepared_identity_event(conn, prepared)


def identity_summary(member_id):
    """Read an existing identity record without provisioning one as a GET side effect."""
    member_id = _member_uuid(member_id)
    with database.application_read_only_connection() as conn:
        identity = conn.execute("""
            SELECT member_id::text AS user_id, concierge_id::text AS concierge_id,
                   identity_version, created_at
            FROM member_identity_registry WHERE member_id=%s::uuid
        """, (member_id,)).fetchone()
        passkey_count = conn.execute("""
            SELECT COUNT(*) AS count FROM member_passkeys
            WHERE member_id=%s::uuid AND revoked_at IS NULL
        """, (member_id,)).fetchone()["count"]
    if not identity:
        return {
            "user_id": member_id, "concierge_id": None, "identity_version": None,
            "created_at": None, "active_passkeys": int(passkey_count),
            "identity_status": "not_provisioned",
            "biometric_data_stored_by_greenco": False,
        }
    return {
        "user_id": identity["user_id"],
        "concierge_id": identity["concierge_id"],
        "identity_version": identity["identity_version"],
        "created_at": identity["created_at"].isoformat() if identity["created_at"] else None,
        "active_passkeys": int(passkey_count),
        "identity_status": "provisioned",
        "biometric_data_stored_by_greenco": False,
    }


def list_passkeys(member_id):
    member_id = _member_uuid(member_id)
    with database.connection() as conn:
        rows = conn.execute("""
            SELECT credential_fingerprint,
                   label, transports, created_at, last_used_at
            FROM member_passkeys
            WHERE member_id=%s::uuid AND revoked_at IS NULL
            ORDER BY created_at DESC
        """, (member_id,)).fetchall()
    return [{
        "credential_fingerprint": row["credential_fingerprint"],
        "label": row["label"],
        "transports": row["transports"] or [],
        "created_at": row["created_at"].isoformat() if row["created_at"] else None,
        "last_used_at": row["last_used_at"].isoformat() if row["last_used_at"] else None,
    } for row in rows]


def _store_challenge(member_id, challenge_type, challenge):
    member_id = _member_uuid(member_id) if member_id else None
    token = secrets.token_urlsafe(32)
    token_hash = hashlib.sha256(token.encode("ascii")).hexdigest()
    with database.connection() as conn:
        conn.execute("DELETE FROM member_webauthn_challenges WHERE expires_at <= NOW()")
        conn.execute("""
            INSERT INTO member_webauthn_challenges(challenge_hash,member_id,challenge_type,challenge,expires_at)
            VALUES (%s,%s::uuid,%s,%s,NOW() + (%s * INTERVAL '1 second'))
        """, (token_hash, member_id, challenge_type, challenge, CHALLENGE_TTL_SECONDS))
    return token


def _consume_challenge(token, challenge_type, member_id=None):
    if not isinstance(token, str) or len(token) < 30 or len(token) > 200:
        raise IdentityError("The authentication challenge is invalid or expired.")
    digest = hashlib.sha256(token.encode("ascii")).hexdigest()
    with database.connection() as conn:
        row = conn.execute("""
            DELETE FROM member_webauthn_challenges
            WHERE challenge_hash=%s AND challenge_type=%s
              AND expires_at > NOW()
              AND ((member_id IS NULL AND %s IS NULL) OR member_id=%s::uuid)
            RETURNING challenge
        """, (digest, challenge_type, member_id, member_id)).fetchone()
    if not row:
        raise IdentityError("The authentication challenge is invalid or expired.")
    return bytes(row["challenge"])


def registration_options(member_id):
    member_id = _member_uuid(member_id)
    origin, rp_id = _webauthn_config()
    from webauthn import generate_registration_options
    from webauthn.helpers import options_to_json
    from webauthn.helpers.structs import (
        AuthenticatorSelectionCriteria, ResidentKeyRequirement,
        UserVerificationRequirement, PublicKeyCredentialDescriptor,
    )
    member = __import__("member_accounts").get_member(member_id)
    if not member:
        raise IdentityError("Member account not found.")
    with database.connection() as conn:
        existing = conn.execute(
            "SELECT credential_id FROM member_passkeys WHERE member_id=%s::uuid AND revoked_at IS NULL",
            (member_id,),
        ).fetchall()
    options = generate_registration_options(
        rp_id=rp_id,
        rp_name="GreenCo Concierge",
        user_id=uuid.UUID(member_id).bytes,
        user_name=member["email"],
        user_display_name=member["full_name"],
        exclude_credentials=[
            PublicKeyCredentialDescriptor(id=bytes(row["credential_id"])) for row in existing
        ],
        authenticator_selection=AuthenticatorSelectionCriteria(
            resident_key=ResidentKeyRequirement.PREFERRED,
            user_verification=UserVerificationRequirement.REQUIRED,
        ),
        timeout=60000,
    )
    challenge_token = _store_challenge(member_id, "registration", options.challenge)
    return {"public_key": json.loads(options_to_json(options)), "challenge_token": challenge_token}


def verify_registration(member_id, challenge_token, credential, label="This device"):
    member_id = _member_uuid(member_id)
    origin, rp_id = _webauthn_config()
    if not isinstance(credential, dict):
        raise IdentityError("A valid passkey credential is required.")
    label = label.strip() if isinstance(label, str) else ""
    if not label or len(label) > PASSKEY_LABEL_MAX:
        raise IdentityError("Enter a device label of up to 80 characters.")
    challenge = _consume_challenge(challenge_token, "registration", member_id)
    from webauthn import verify_registration_response
    verification = verify_registration_response(
        credential=credential,
        expected_challenge=challenge,
        expected_rp_id=rp_id,
        expected_origin=origin,
        require_user_verification=True,
    )
    transports = credential.get("response", {}).get("transports", [])
    if not isinstance(transports, list):
        transports = []
    transports = [str(x)[:24] for x in transports[:8] if isinstance(x, str)]
    with database.connection() as conn:
        conn.execute("""
            INSERT INTO member_passkeys(credential_id,credential_fingerprint,member_id,public_key,sign_count,label,transports)
            VALUES (%s,%s,%s::uuid,%s,%s,%s,%s::jsonb)
        """, (verification.credential_id, hashlib.sha256(verification.credential_id).hexdigest(),
              member_id, verification.credential_public_key, verification.sign_count, label, json.dumps(transports)))
    record_event(member_id, "passkey.registered", "device", hashlib.sha256(verification.credential_id).hexdigest())
    return {"registered": True, "label": label, "biometric_data_stored_by_greenco": False}


def authentication_options():
    origin, rp_id = _webauthn_config()
    from webauthn import generate_authentication_options
    from webauthn.helpers import options_to_json
    options = generate_authentication_options(rp_id=rp_id, timeout=60000)
    challenge_token = _store_challenge(None, "authentication", options.challenge)
    return {"public_key": json.loads(options_to_json(options)), "challenge_token": challenge_token}


def verify_authentication(challenge_token, credential):
    origin, rp_id = _webauthn_config()
    if not isinstance(credential, dict):
        raise IdentityError("A valid passkey assertion is required.")
    response = credential.get("response") or {}
    raw_id = credential.get("rawId") or credential.get("id")
    credential_id = _b64d(raw_id)
    challenge = _consume_challenge(challenge_token, "authentication", None)
    with database.connection() as conn:
        row = conn.execute("""
            SELECT member_id::text AS member_id, public_key, sign_count
            FROM member_passkeys WHERE credential_id=%s AND revoked_at IS NULL
        """, (credential_id,)).fetchone()
    if not row:
        raise IdentityError("This passkey is not enrolled.")
    from webauthn import verify_authentication_response
    verification = verify_authentication_response(
        credential=credential,
        expected_challenge=challenge,
        expected_rp_id=rp_id,
        expected_origin=origin,
        credential_public_key=bytes(row["public_key"]),
        credential_current_sign_count=int(row["sign_count"]),
        require_user_verification=True,
    )
    member_id = row["member_id"]
    with database.connection() as conn:
        conn.execute("""
            UPDATE member_passkeys SET sign_count=%s,last_used_at=NOW()
            WHERE credential_id=%s AND member_id=%s::uuid AND revoked_at IS NULL
        """, (verification.new_sign_count, credential_id, member_id))
    record_event(member_id, "passkey.used", "device", hashlib.sha256(credential_id).hexdigest())
    return member_id


def revoke_passkey(member_id, credential_fingerprint):
    member_id = _member_uuid(member_id)
    if not isinstance(credential_fingerprint, str) or not re_full_hash(credential_fingerprint):
        raise IdentityError("Invalid passkey reference.")
    with database.connection() as conn:
        row = conn.execute("""
            UPDATE member_passkeys SET revoked_at=NOW()
            WHERE member_id=%s::uuid AND revoked_at IS NULL
              AND credential_fingerprint=%s
            RETURNING credential_id
        """, (member_id, credential_fingerprint)).fetchone()
    if not row:
        return False
    record_event(member_id, "passkey.revoked", "device", credential_fingerprint)
    return True


def re_full_hash(value):
    return isinstance(value, str) and len(value) == 64 and all(c in "0123456789abcdef" for c in value)


def list_events(member_id, limit=50):
    member_id = _member_uuid(member_id)
    limit = max(1, min(int(limit), 100))
    with database.connection() as conn:
        rows = conn.execute("""
            SELECT event_id::text AS event_id,event_type,resource_type,resource_ref,details,created_at
            FROM member_identity_events WHERE member_id=%s::uuid
            ORDER BY created_at DESC LIMIT %s
        """, (member_id, limit)).fetchall()
    return [{
        "event_id": row["event_id"], "event_type": row["event_type"],
        "resource_type": row["resource_type"], "resource_ref": row["resource_ref"],
        "details": row["details"] or {},
        "created_at": row["created_at"].isoformat() if row["created_at"] else None,
    } for row in rows]
