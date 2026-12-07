"""Google OIDC sign-in and short-lived, signed owner sessions for GreenCo admin.

Only exact, verified email addresses in OWNER_EMAILS can receive a session.
No bearer-token fallback is provided for administrator routes.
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

SESSION_COOKIE = "greenco_owner_session"
STATE_COOKIE = "greenco_oauth_state"
SESSION_TTL_SECONDS = 8 * 60 * 60
STATE_TTL_SECONDS = 10 * 60
GOOGLE_AUTH_URL = "https://accounts.google.com/o/oauth2/v2/auth"
GOOGLE_TOKEN_URL = "https://oauth2.googleapis.com/token"
def allowed_emails():
    configured = os.environ.get("OWNER_EMAILS", "")
    return {item.strip().lower() for item in configured.split(",") if item.strip()}


def configured():
    return bool(
        os.environ.get("GOOGLE_CLIENT_ID")
        and os.environ.get("GOOGLE_CLIENT_SECRET")
        and os.environ.get("GOOGLE_REDIRECT_URI", "").startswith("https://")
        and len(os.environ.get("OWNER_SESSION_SECRET", "")) >= 32
        and allowed_emails()
    )


def _secret():
    value = os.environ.get("OWNER_SESSION_SECRET", "")
    if len(value) < 32:
        raise RuntimeError("Owner session signing secret is not configured")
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
    issued_at = int(now or time.time())
    payload = {"email": email, "iat": issued_at, "exp": issued_at + SESSION_TTL_SECONDS}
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



def session_issued_at(cookie_header, now=None):
    """Return the signed session issue time, rejecting legacy or invalid sessions."""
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
        issued_at = payload.get("iat")
        current = int(now or time.time())
        if not isinstance(issued_at, int) or issued_at > current:
            return None
        if payload.get("exp", 0) <= current or email not in allowed_emails():
            return None
        return issued_at
    except (KeyError, ValueError, TypeError, json.JSONDecodeError, UnicodeDecodeError, binascii.Error, CookieError):
        return None


def session_is_fresh(cookie_header, max_age_seconds=600, now=None):
    """Require a recently issued signed session for sensitive founder resume/retirement."""
    if not isinstance(max_age_seconds, int) or not 1 <= max_age_seconds <= 3600:
        return False
    issued_at = session_issued_at(cookie_header, now=now)
    if issued_at is None:
        return False
    current = int(now or time.time())
    return 0 <= current - issued_at <= max_age_seconds


def login_url(state, nonce):
    if not configured():
        raise RuntimeError("Google owner sign-in is not configured")
    params = {
        "client_id": os.environ["GOOGLE_CLIENT_ID"],
        "redirect_uri": os.environ["GOOGLE_REDIRECT_URI"],
        "response_type": "code",
        "scope": "openid email profile",
        "state": state,
        "nonce": nonce,
        "prompt": "select_account",
        "max_age": "300",
    }
    return GOOGLE_AUTH_URL + "?" + urlencode(params)


def exchange_and_verify(code, expected_nonce):
    if not configured():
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
    # login_url requests max_age=300; enforce the provider's signed auth_time
    # claim instead of assuming that a fresh local session means fresh login.
    auth_time = claims.get("auth_time")
    current_time = int(time.time())
    if type(auth_time) is not int or auth_time > current_time + 60 or current_time - auth_time > 300:
        raise ValueError("Google sign-in did not satisfy the recent-authentication requirement")
    email = str(claims.get("email", "")).strip().lower()
    if claims.get("email_verified") is not True or email not in allowed_emails():
        raise PermissionError("This Google account is not an authorized GreenCo owner")
    return email


def new_state():
    return secrets.token_urlsafe(32), secrets.token_urlsafe(32)
