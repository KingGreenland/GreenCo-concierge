"""Member accounts, tenant-scoped preferences and encrypted emergency profiles.

Requires MEMBER_DATA_ENCRYPTION_KEY: URL-safe base64 encoding of 32 random bytes.
No member identifier is accepted from a browser; IDs come from signed DB sessions.
"""
import base64
import hashlib
import json
import os
import secrets
import uuid
from datetime import datetime, timedelta, timezone

import psycopg
from cryptography.fernet import Fernet, InvalidToken

import database
import concierge_evolution
import member_emergency_profile

SESSION_COOKIE = "greenco_member_session"
SESSION_TTL_SECONDS = 60 * 60 * 24 * 14


def _fernet():
    key = os.environ.get("MEMBER_DATA_ENCRYPTION_KEY", "").strip()
    if not key:
        raise RuntimeError("Member profile encryption is not configured")
    try:
        decoded = base64.urlsafe_b64decode(key.encode("ascii"))
        if len(decoded) != 32:
            raise ValueError()
        return Fernet(key.encode("ascii"))
    except Exception as exc:
        raise RuntimeError("Member profile encryption key is invalid") from exc


def initialize():
    with database.connection() as conn:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS member_accounts (
                member_id UUID PRIMARY KEY,
                email VARCHAR(254) NOT NULL UNIQUE,
                password_hash TEXT NOT NULL,
                full_name VARCHAR(120) NOT NULL,
                preferences JSONB NOT NULL DEFAULT '{}'::jsonb,
                emergency_profile_ciphertext BYTEA,
                emergency_profile_consent BOOLEAN NOT NULL DEFAULT FALSE,
                profile_version INTEGER NOT NULL DEFAULT 1,
                failed_login_attempts INTEGER NOT NULL DEFAULT 0,
                login_locked_until TIMESTAMPTZ,
                created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
                updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
            )
        """)
        conn.execute("""
            CREATE TABLE IF NOT EXISTS member_sessions (
                token_hash CHAR(64) PRIMARY KEY,
                member_id UUID NOT NULL REFERENCES member_accounts(member_id) ON DELETE CASCADE,
                expires_at TIMESTAMPTZ NOT NULL,
                created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
            )
        """)
        conn.execute("ALTER TABLE member_accounts ADD COLUMN IF NOT EXISTS profile_version INTEGER NOT NULL DEFAULT 1")
        conn.execute("ALTER TABLE member_accounts ADD COLUMN IF NOT EXISTS failed_login_attempts INTEGER NOT NULL DEFAULT 0")
        conn.execute("ALTER TABLE member_accounts ADD COLUMN IF NOT EXISTS login_locked_until TIMESTAMPTZ")
        conn.execute("CREATE INDEX IF NOT EXISTS member_sessions_member_idx ON member_sessions(member_id)")
        conn.execute("""
            CREATE TABLE IF NOT EXISTS member_evolution_proposals (
                proposal_id UUID PRIMARY KEY,
                member_id UUID NOT NULL REFERENCES member_accounts(member_id) ON DELETE CASCADE,
                proposal JSONB NOT NULL,
                status VARCHAR(32) NOT NULL DEFAULT 'awaiting_member_approval',
                created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
                decided_at TIMESTAMPTZ
            )
        """)
        conn.execute("CREATE INDEX IF NOT EXISTS member_proposals_idx ON member_evolution_proposals(member_id, created_at DESC)")
        conn.execute("DELETE FROM member_sessions WHERE expires_at < NOW()")


def _password_hasher():
    from argon2 import PasswordHasher
    from argon2.exceptions import VerifyMismatchError, VerificationError
    return PasswordHasher(), VerifyMismatchError, VerificationError


def _hash_password(password):
    if not isinstance(password, str) or len(password) < 12 or len(password) > 256:
        raise ValueError("Password must be 12 to 256 characters.")
    hasher, _, _ = _password_hasher()
    return hasher.hash(password)


def _verify_password(encoded, password):
    hasher, mismatch, failure = _password_hasher()
    try:
        return hasher.verify(encoded, password)
    except (mismatch, failure):
        return False


def _email(value):
    value = value.strip().lower() if isinstance(value, str) else ""
    if len(value) > 254 or "@" not in value or value.startswith("@") or value.endswith("@"):
        raise ValueError("Enter a valid email address.")
    return value


def _session_hash(token):
    return hashlib.sha256(token.encode("ascii")).hexdigest()


def register(email, password, full_name):
    email = _email(email)
    if not isinstance(full_name, str) or not full_name.strip() or len(full_name.strip()) > 120:
        raise ValueError("Enter your name (up to 120 characters).")
    password_hash = _hash_password(password)
    member_id = uuid.uuid4()
    with database.connection() as conn:
        try:
            conn.execute(
                "INSERT INTO member_accounts(member_id,email,password_hash,full_name) VALUES(%s,%s,%s,%s)",
                (member_id, email, password_hash, full_name.strip()),
            )
        except psycopg.errors.UniqueViolation as exc:
            raise ValueError("An account with that email already exists.") from exc
    return str(member_id)


def login(email, password):
    """Backward-compatible password check without lockout state."""
    email = _email(email)
    if not isinstance(password, str) or not password:
        return None
    with database.connection() as conn:
        row = conn.execute(
            "SELECT member_id, password_hash FROM member_accounts WHERE email=%s",
            (email,),
        ).fetchone()
    if not row or not _verify_password(row["password_hash"], password):
        return None
    return str(row["member_id"])


LOGIN_MAX_FAILURES = 3
LOGIN_COOLDOWN_SECONDS = 300


def login_with_lockout(email, password):
    """Authenticate with an atomic per-account lockout after three bad passwords.

    The account row lock serializes concurrent attempts for the same account.
    A successful login or an expired cooldown resets the failure counter.
    """
    email = _email(email)
    if not isinstance(password, str) or not password:
        return {"member_id": None, "locked": False, "retry_after_seconds": 0}

    with database.connection() as conn:
        row = conn.execute(
            """SELECT member_id, password_hash, failed_login_attempts,
                      login_locked_until,
                      CASE WHEN login_locked_until > NOW()
                           THEN CEIL(EXTRACT(EPOCH FROM (login_locked_until - NOW())))::integer
                           ELSE 0 END AS retry_after_seconds
               FROM member_accounts WHERE email=%s FOR UPDATE""",
            (email,),
        ).fetchone()
        if not row:
            return {"member_id": None, "locked": False, "retry_after_seconds": 0}

        retry_after = max(0, int(row.get("retry_after_seconds") or 0))
        if retry_after > 0:
            return {"member_id": None, "locked": True, "retry_after_seconds": retry_after}

        # A completed cooldown begins a fresh three-attempt window.
        if int(row.get("failed_login_attempts") or 0) >= LOGIN_MAX_FAILURES:
            conn.execute(
                """UPDATE member_accounts SET failed_login_attempts=0,
                   login_locked_until=NULL WHERE member_id=%s""",
                (row["member_id"],),
            )

        if not _verify_password(row["password_hash"], password):
            updated = conn.execute(
                """UPDATE member_accounts
                   SET failed_login_attempts=CASE
                           WHEN login_locked_until IS NOT NULL AND login_locked_until <= NOW()
                           THEN 1 ELSE failed_login_attempts + 1 END,
                       login_locked_until=CASE
                           WHEN (CASE
                               WHEN login_locked_until IS NOT NULL AND login_locked_until <= NOW()
                               THEN 1 ELSE failed_login_attempts + 1 END) >= %s
                           THEN NOW() + (%s * INTERVAL '1 second')
                           ELSE NULL END
                   WHERE member_id=%s
                   RETURNING failed_login_attempts,
                       CASE WHEN login_locked_until > NOW()
                            THEN CEIL(EXTRACT(EPOCH FROM (login_locked_until - NOW())))::integer
                            ELSE 0 END AS retry_after_seconds""",
                (LOGIN_MAX_FAILURES, LOGIN_COOLDOWN_SECONDS, row["member_id"]),
            ).fetchone()
            retry_after = max(0, int(updated.get("retry_after_seconds") or 0))
            return {
                "member_id": None,
                "locked": retry_after > 0,
                "retry_after_seconds": retry_after,
                "failed_attempts": int(updated["failed_login_attempts"]),
            }

        conn.execute(
            """UPDATE member_accounts SET failed_login_attempts=0,
               login_locked_until=NULL WHERE member_id=%s""",
            (row["member_id"],),
        )
        return {"member_id": str(row["member_id"]), "locked": False, "retry_after_seconds": 0}


def create_session(member_id):
    token = secrets.token_urlsafe(48)
    expires = datetime.now(timezone.utc) + timedelta(seconds=SESSION_TTL_SECONDS)
    with database.connection() as conn:
        conn.execute(
            "INSERT INTO member_sessions(token_hash,member_id,expires_at) VALUES(%s,%s::uuid,%s)",
            (_session_hash(token), member_id, expires),
        )
    return token


def resolve_session(token):
    if not isinstance(token, str) or len(token) < 40 or len(token) > 200:
        return None
    with database.connection() as conn:
        row = conn.execute(
            """SELECT a.member_id::text AS member_id
               FROM member_sessions s JOIN member_accounts a USING(member_id)
               WHERE s.token_hash=%s AND s.expires_at > NOW()""",
            (_session_hash(token),),
        ).fetchone()
    return row["member_id"] if row else None


def revoke_session(token):
    if not isinstance(token, str):
        return
    with database.connection() as conn:
        conn.execute("DELETE FROM member_sessions WHERE token_hash=%s", (_session_hash(token),))


def get_member(member_id):
    with database.connection() as conn:
        row = conn.execute(
            "SELECT member_id::text AS member_id,email,full_name,preferences,profile_version,emergency_profile_consent,created_at,updated_at FROM member_accounts WHERE member_id=%s::uuid",
            (member_id,),
        ).fetchone()
    if not row:
        return None
    row["preferences"] = row["preferences"] or {}
    row["emergency_profile_consent"] = bool(row["emergency_profile_consent"])
    return row


def update_preferences(member_id, preferences):
    """Merge one member's changed preference sections without erasing other settings."""
    clean = concierge_evolution.validate_preferences(preferences)
    with database.connection() as conn:
        current = conn.execute(
            "SELECT preferences FROM member_accounts WHERE member_id=%s::uuid FOR UPDATE",
            (member_id,),
        ).fetchone()
        if current is None:
            return None
        merged = current["preferences"] or {}
        for section, fields in clean.items():
            merged.setdefault(section, {}).update(fields)
        row = conn.execute(
            "UPDATE member_accounts SET preferences=%s::jsonb,profile_version=profile_version+1,updated_at=NOW() WHERE member_id=%s::uuid RETURNING preferences,profile_version",
            (json.dumps(merged), member_id),
        ).fetchone()
    if row is None:
        return None
    return row["preferences"]


def create_proposal(member_id, feedback, member_confirmed):
    member = get_member(member_id)
    if not member:
        return None
    settings = concierge_evolution.personalization_settings(member["preferences"])
    feedback_sections = set(feedback) if isinstance(feedback, dict) else set()
    if not settings["enabled"]:
        raise PermissionError("Enable personalization in Settings before creating a proposal.")
    if feedback_sections == {"connectivity"}:
        if not settings["connectivity_suggestions_enabled"]:
            raise PermissionError("Enable connectivity suggestions in Settings before creating a proposal.")
    elif not settings["evolution_suggestions_enabled"]:
        raise PermissionError("Enable personal evolution suggestions in Settings before creating a proposal.")
    proposal = concierge_evolution.create_evolution_proposal(
        member["preferences"], feedback, member_confirmed=member_confirmed
    )
    proposal_id = uuid.uuid4()
    with database.connection() as conn:
        conn.execute(
            "INSERT INTO member_evolution_proposals(proposal_id,member_id,proposal) VALUES(%s,%s::uuid,%s::jsonb)",
            (proposal_id, member_id, json.dumps(proposal)),
        )
    return {"proposal_id": str(proposal_id), **proposal}


def approve_proposal(member_id, proposal_id):
    try:
        proposal_id = str(uuid.UUID(str(proposal_id)))
    except (ValueError, TypeError, AttributeError):
        raise ValueError("Invalid evolution proposal reference.")
    with database.connection() as conn:
        row = conn.execute(
            """SELECT p.proposal, a.preferences, a.profile_version
               FROM member_evolution_proposals p
               JOIN member_accounts a USING(member_id)
               WHERE p.proposal_id=%s::uuid AND p.member_id=%s::uuid AND p.status='awaiting_member_approval'
               FOR UPDATE OF p, a""",
            (proposal_id, member_id),
        ).fetchone()
        if not row:
            return None
        result = concierge_evolution.approve_evolution(
            row["preferences"] or {}, row["proposal"], member_approved=True,
            current_version=row["profile_version"],
        )
        conn.execute(
            "UPDATE member_accounts SET preferences=%s::jsonb,profile_version=profile_version+1,updated_at=NOW() WHERE member_id=%s::uuid",
            (json.dumps(result["preferences"]), member_id),
        )
        conn.execute(
            "UPDATE member_evolution_proposals SET status='approved',decided_at=NOW() WHERE proposal_id=%s::uuid",
            (proposal_id,),
        )
        return result


def save_emergency_profile(member_id, profile, consented):
    if consented is not True:
        raise PermissionError("Explicit emergency profile consent is required.")
    clean = member_emergency_profile.validate_emergency_profile(
        profile, member_subject=member_id, consented=True
    )
    ciphertext = _fernet().encrypt(json.dumps(clean).encode("utf-8"))
    with database.connection() as conn:
        row = conn.execute(
            """UPDATE member_accounts SET emergency_profile_ciphertext=%s,
               emergency_profile_consent=TRUE,updated_at=NOW()
               WHERE member_id=%s::uuid RETURNING member_id""",
            (ciphertext, member_id),
        ).fetchone()
    return bool(row)


def get_emergency_profile(member_id):
    with database.connection() as conn:
        row = conn.execute(
            "SELECT emergency_profile_ciphertext,emergency_profile_consent FROM member_accounts WHERE member_id=%s::uuid",
            (member_id,),
        ).fetchone()
    if not row or not row["emergency_profile_ciphertext"] or not row["emergency_profile_consent"]:
        return None
    try:
        return json.loads(_fernet().decrypt(bytes(row["emergency_profile_ciphertext"])).decode("utf-8"))
    except (InvalidToken, ValueError, UnicodeDecodeError):
        raise RuntimeError("Stored emergency profile could not be decrypted")


def delete_emergency_profile(member_id):
    with database.connection() as conn:
        conn.execute(
            """UPDATE member_accounts SET emergency_profile_ciphertext=NULL,
               emergency_profile_consent=FALSE,updated_at=NOW() WHERE member_id=%s::uuid""",
            (member_id,),
        )


def delete_account(member_id):
    """Delete one member and cascade their sessions and pending evolution proposals."""
    with database.connection() as conn:
        row = conn.execute(
            "DELETE FROM member_accounts WHERE member_id=%s::uuid RETURNING member_id",
            (member_id,),
        ).fetchone()
    return bool(row)


def verify_member_password(member_id, password):
    if not isinstance(password, str) or not password:
        return False
    with database.connection() as conn:
        row = conn.execute(
            "SELECT password_hash FROM member_accounts WHERE member_id=%s::uuid",
            (member_id,),
        ).fetchone()
    return bool(row and _verify_password(row["password_hash"], password))
