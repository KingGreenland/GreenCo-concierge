"""Restricted, time-boxed break-glass recovery authorization.

This is not an unrestricted administrator bypass. Tokens authorize only read-only
recovery diagnostics and manifest export. Source-control/hosting recovery remains
available out-of-band through GitHub and the hosting provider control plane.
"""
from __future__ import annotations

import base64
import hashlib
import hmac
import json
import os
import re
import secrets
import time

VERSION = "break-glass-recovery/1.0.0"
ALLOWED_ACTIONS = frozenset({"diagnostics", "recovery_manifest"})
MAX_TTL_SECONDS = 900
MAX_TOKEN_LENGTH = 4096
_ID_RE = re.compile(r"^[A-Za-z0-9_-]{16,80}$")


class RecoveryAuthError(ValueError):
    pass


def _secret() -> bytes:
    value = os.environ.get("BREAK_GLASS_RECOVERY_SECRET", "")
    if len(value) < 48:
        raise RecoveryAuthError("Recovery credential is not configured.")
    return value.encode("utf-8")


def _b64(data: bytes) -> str:
    return base64.urlsafe_b64encode(data).rstrip(b"=").decode("ascii")


def _unb64(value: str) -> bytes:
    return base64.urlsafe_b64decode(value + "=" * (-len(value) % 4))


def issue_token(*, action: str, ttl_seconds: int = 300, now: int | None = None) -> str:
    """Offline operator helper; requires the secret in the caller's secure environment."""
    if not isinstance(action, str) or action not in ALLOWED_ACTIONS:
        raise RecoveryAuthError("Recovery action is not permitted.")
    if isinstance(ttl_seconds, bool) or not isinstance(ttl_seconds, int) or not 1 <= ttl_seconds <= MAX_TTL_SECONDS:
        raise RecoveryAuthError("Recovery token lifetime is outside policy.")
    issued = int(time.time() if now is None else now)
    payload = {"v": 1, "action": action, "iat": issued,
               "exp": issued + ttl_seconds, "jti": secrets.token_urlsafe(24)}
    encoded = _b64(json.dumps(payload, separators=(",", ":"), sort_keys=True).encode())
    signature = _b64(hmac.new(_secret(), encoded.encode("ascii"), hashlib.sha256).digest())
    return encoded + "." + signature


def verify_token(token: str, *, action: str, now: int | None = None) -> dict:
    if not isinstance(token, str) or len(token) > MAX_TOKEN_LENGTH or token.count(".") != 1:
        raise RecoveryAuthError("Recovery authorization is invalid.")
    if not isinstance(action, str) or action not in ALLOWED_ACTIONS:
        raise RecoveryAuthError("Recovery action is not permitted.")
    try:
        encoded, signature = token.split(".", 1)
        expected = _b64(hmac.new(_secret(), encoded.encode("ascii"), hashlib.sha256).digest())
        if not hmac.compare_digest(expected, signature):
            raise RecoveryAuthError("Recovery authorization is invalid.")
        payload = json.loads(_unb64(encoded))
        if not isinstance(payload, dict):
            raise RecoveryAuthError("Recovery authorization is invalid.")
        current = int(time.time() if now is None else now)
        if isinstance(payload.get("v"), bool) or payload.get("v") != 1 or payload.get("action") != action:
            raise RecoveryAuthError("Recovery authorization is invalid.")
        if (isinstance(payload.get("iat"), bool) or not isinstance(payload.get("iat"), int)
                or isinstance(payload.get("exp"), bool) or not isinstance(payload.get("exp"), int)):
            raise RecoveryAuthError("Recovery authorization is invalid.")
        if payload["iat"] > current or payload["exp"] <= current:
            raise RecoveryAuthError("Recovery authorization has expired or is not yet valid.")
        if payload["exp"] - payload["iat"] > MAX_TTL_SECONDS:
            raise RecoveryAuthError("Recovery authorization lifetime exceeds policy.")
        if not isinstance(payload.get("jti"), str) or not _ID_RE.fullmatch(payload["jti"]):
            raise RecoveryAuthError("Recovery authorization is invalid.")
        return {"action": action, "issued_at": payload["iat"],
                "expires_at": payload["exp"], "jti": payload["jti"]}
    except RecoveryAuthError:
        raise
    except (ValueError, TypeError, KeyError, UnicodeDecodeError, json.JSONDecodeError):
        raise RecoveryAuthError("Recovery authorization is invalid.") from None


def public_policy() -> dict:
    return {
        "version": VERSION,
        "enabled": bool(os.environ.get("BREAK_GLASS_RECOVERY_SECRET")),
        "allowed_actions": sorted(ALLOWED_ACTIONS),
        "max_token_lifetime_seconds": MAX_TTL_SECONDS,
        "deployment_actions": False,
        "database_restore": False,
        "shell_or_file_access": False,
        "secret_readback": False,
    }


def record_token_use(conn, claims: dict, action: str) -> bool:
    """Append one replay-prevention record using a pre-migrated table; never run DDL."""
    if action not in ALLOWED_ACTIONS or not isinstance(claims, dict):
        raise RecoveryAuthError("Recovery audit request is invalid.")
    token_id = claims.get("jti")
    if not isinstance(token_id, str) or not _ID_RE.fullmatch(token_id):
        raise RecoveryAuthError("Recovery audit request is invalid.")
    row = conn.execute(
        "SELECT to_regclass('public.break_glass_recovery_events') AS table_name"
    ).fetchone()
    table_name = row.get("table_name") if isinstance(row, dict) else (row[0] if row else None)
    if not table_name:
        raise RecoveryAuthError("Durable recovery audit storage is unavailable.")
    conn.execute(
        "INSERT INTO break_glass_recovery_events (token_jti, action, outcome) VALUES (%s, %s, %s)",
        (token_id, action, "authorized"),
    )
    return True
