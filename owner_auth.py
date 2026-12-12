"""First-party founder password sign-in, optional Google OIDC, and signed sessions.

Only exact email addresses in OWNER_EMAILS can receive a session. Password login
does not depend on Google or a third-party identity provider. No bearer-token
fallback is provided for administrator routes.

The owner password is read only from a mounted secret file. Its contents are
never copied into process environment variables, logged, or returned by an API.
"""
import base64
import binascii
import hashlib
import hmac
import json
import os
import secrets
import time
from http.cookies import CookieError, SimpleCookie
from urllib.parse import urlencode
from urllib.request import Request as URLRequest, urlopen

from argon2 import PasswordHasher
from argon2.exceptions import InvalidHashError, VerificationError, VerifyMismatchError

SESSION_COOKIE = "greenco_owner_session"
STATE_COOKIE = "greenco_oauth_state"
SESSION_TTL_SECONDS = 8 * 60 * 60
STATE_TTL_SECONDS = 10 * 60
GOOGLE_AUTH_URL = "https://accounts.google.com/o/oauth2/v2/auth"
GOOGLE_TOKEN_URL = "https://oauth2.googleapis.com/token"
DEFAULT_OWNER_PASSWORD_FILE = "/etc/secrets/OWNER_PASSWORD"
MAX_OWNER_PASSWORD_FILE_BYTES = 4096
_PASSWORD_HASHER = PasswordHasher(time_cost=3, memory_cost=65536, parallelism=2, hash_len=32, salt_len=16)


def allowed_emails():
    configured = os.environ.get("OWNER_EMAILS", "")
    return {item.strip().lower() for item in configured.split(",") if item.strip()}


def _owner_password_hash():
    """Read only an Argon2id verifier from the mounted secret file."""
    path = os.environ.get("OWNER_PASSWORD_FILE", DEFAULT_OWNER_PASSWORD_FILE)
    try:
        with open(path, "r", encoding="utf-8") as secret_file:
            value = secret_file.read(MAX_OWNER_PASSWORD_FILE_BYTES + 1)
    except (OSError, UnicodeError):
        return ""
    if len(value.encode("utf-8")) > MAX_OWNER_PASSWORD_FILE_BYTES:
        return ""
    value = value.strip()
    if not value.startswith("$argon2id$"):
        return ""
    return value


def password_login_configured():
    return bool(
        allowed_emails()
        and _owner_password_hash()
        and len(os.environ.get("OWNER_SESSION_SECRET", "")) >= 32
    )


def google_login_configured():
    return bool(
        os.environ.get("GOOGLE_CLIENT_ID")
        and os.environ.get("GOOGLE_CLIENT_SECRET")
        and os.environ.get("GOOGLE_REDIRECT_URI", "").startswith("https://")
        and len(os.environ.get("OWNER_SESSION_SECRET", "")) >= 32
        and allowed_emails()
    )


def configured():
    return password_login_configured() or google_login_configured()


def verify_owner_password(email, password):
    email = str(email or "").strip().lower()
    candidate = password if isinstance(password, str) else ""
    expected_hash = _owner_password_hash()
    if not 16 <= len(candidate) <= 256:
        hmac.compare_digest(candidate.encode("utf-8"), b"invalid-owner-password")
        return False
    if not expected_hash or email not in allowed_emails():
        hmac.compare_digest(candidate.encode("utf-8"), b"invalid-owner-password")
        return False
    try:
        return _PASSWORD_HASHER.verify(expected_hash, candidate)
    except (VerifyMismatchError, VerificationError, InvalidHashError, TypeError, ValueError):
        return False


def _secret():
    """Use an independent high-entropy key and bind password sessions to the Argon2id verifier."""
    value = os.environ.get("OWNER_SESSION_SECRET", "")
    if len(value) < 32:
        raise RuntimeError("Independent owner session signing secret is not configured")
    password_hash = _owner_password_hash()
    if password_hash:
        return hmac.new(
            value.encode("utf-8"),
            b"GreenCo owner session signing v1:" + password_hash.encode("utf-8"),
            hashlib.sha256,
        ).digest()
    return value.encode("utf-8")


def _b64(data):
    return base64.urlsafe_b64encode(data).rstrip(b"=").decode("ascii")


def _unb64(value):
    return base64.urlsafe_b64decode(value + "=" * (-len(value) % 4))


def _sign(value):
    return _b64(hmac.new(_secret(), value.encode("ascii"), hashlib.sha256).digest())


def make_session(email, now=None):
    email = email.strip().lower()
    if email not in allowed_emails():
        raise ValueError("Email is not an authorized GreenCo owner")
    payload = {"email": email, "exp": int(now or time.time()) + SESSION_TTL_SECONDS}
    encoded = _b64(json.dumps(payload, separators=(",", ":")).encode("utf-8"))
    return encoded + "." + _sign(encoded)


def session_email(cookie_header, now=None):
    if not configured():
        return None
    try:
        cookies = SimpleCookie()
        cookies.load(cookie_header or "")
        token = cookies[SESSION_COOKIE].value
        encoded, signature = token.split(".", 1)
        if not hmac.compare_digest(_sign(encoded), signature):
            return None
        payload = json.loads(_unb64(encoded))
        email = payload.get("email", "").strip().lower()
        if payload.get("exp", 0) <= int(now or time.time()):
            return None
        if email not in allowed_emails():
            return None
        return email
    except (KeyError, ValueError, TypeError, json.JSONDecodeError, UnicodeDecodeError, binascii.Error, CookieError):
        return None


def login_url(state, nonce):
    if not google_login_configured():
        raise RuntimeError("Google owner sign-in is not configured")
    params = {
        "client_id": os.environ["GOOGLE_CLIENT_ID"],
        "redirect_uri": os.environ["GOOGLE_REDIRECT_URI"],
        "response_type": "code",
        "scope": "openid email profile",
        "state": state,
        "nonce": nonce,
        "prompt": "select_account",
    }
    return GOOGLE_AUTH_URL + "?" + urlencode(params)


def exchange_and_verify(code, expected_nonce):
    if not google_login_configured():
        raise RuntimeError("Google owner sign-in is not configured")
    body = urlencode({
        "code": code,
        "client_id": os.environ["GOOGLE_CLIENT_ID"],
        "client_secret": os.environ["GOOGLE_CLIENT_SECRET"],
        "redirect_uri": os.environ["GOOGLE_REDIRECT_URI"],
        "grant_type": "authorization_code",
    }).encode("utf-8")
    request = URLRequest(
        GOOGLE_TOKEN_URL,
        data=body,
        headers={"Content-Type": "application/x-www-form-urlencoded"},
        method="POST",
    )
    with urlopen(request, timeout=10) as response:
        token_data = json.loads(response.read(20000).decode("utf-8"))
    id_token = token_data.get("id_token")
    if not id_token:
        raise ValueError("Google did not return an identity token")
    from google.auth.transport.requests import Request
    from google.oauth2 import id_token as google_id_token
    claims = google_id_token.verify_oauth2_token(
        id_token, Request(), os.environ["GOOGLE_CLIENT_ID"]
    )
    if claims.get("nonce") != expected_nonce:
        raise ValueError("Google sign-in nonce did not match")
    email = str(claims.get("email", "")).strip().lower()
    if claims.get("email_verified") is not True or email not in allowed_emails():
        raise PermissionError("This Google account is not an authorized GreenCo owner")
    return email


def new_state():
    return secrets.token_urlsafe(32), secrets.token_urlsafe(32)
