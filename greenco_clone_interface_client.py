"""Strict client for the isolated GreenCo evolution-test Concierge.

This client never falls back to the Master Concierge or another service.
Set GREENCO_CLONE_INTERFACE_TOKEN in the calling runtime's secret environment.
"""
from __future__ import annotations

import json
import os
from urllib.error import HTTPError, URLError
from urllib.parse import urlparse
from urllib.request import HTTPRedirectHandler, Request, build_opener

DEFAULT_BASE_URL = "https://greenco-concierge-evolution-test.onrender.com"
EXPECTED_CONCIERGE_ID = "greenco-concierge-evolution-test"
EXPECTED_INTERFACE_ID = "greenco-clone-interface.v1"
DEFAULT_RENDER_SERVICE_ID = "srv-dc9j8jou01pc73a9sa10"
MAX_MESSAGE_CHARS = 1200


def _configured_public_host() -> str:
    configured = os.environ.get("GREENCO_CLONE_PUBLIC_HOST", "").strip().lower()
    if configured:
        return configured
    public_url = (os.environ.get("GREENCO_CLONE_PUBLIC_URL")
                  or os.environ.get("GREENCO_CLONE_CONCIERGE_URL")
                  or os.environ.get("GREENCO_CLONE_BASE_URL")
                  or DEFAULT_BASE_URL).strip()
    return (urlparse(public_url).hostname or "").lower()


def _expected_service_identity() -> str:
    return (
        os.environ.get("RENDER_SERVICE_ID", "").strip()
        or os.environ.get("GREENCO_CLONE_SERVICE_ID", "").strip()
        or os.environ.get("GREENCO_CLONE_ID", "").strip()
        or DEFAULT_RENDER_SERVICE_ID
    )


class _NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        raise CloneInterfaceError("Redirects are blocked; clone identity must not change.")


class CloneInterfaceError(RuntimeError):
    """The clone interface returned an invalid or unsuccessful response."""


class CloneInterfaceNotReady(CloneInterfaceError):
    """The clone service is reachable but its application runtime is not ready."""


class CloneConciergeClient:
    def __init__(self, base_url: str | None = None, token: str | None = None, timeout: int = 20):
        self.base_url = (
            base_url
            or os.environ.get("GREENCO_CLONE_BASE_URL")
            or os.environ.get("GREENCO_CLONE_PUBLIC_URL")
            or os.environ.get("GREENCO_CLONE_CONCIERGE_URL")
            or DEFAULT_BASE_URL
        ).rstrip("/")
        self.token = token or os.environ.get("GREENCO_CLONE_INTERFACE_TOKEN", "").strip()
        self.timeout = max(5, min(int(timeout), 60))
        parsed_base = urlparse(self.base_url)
        host = (parsed_base.hostname or "").lower()
        expected_host = _configured_public_host()
        if (parsed_base.scheme != "https" or not host or host != expected_host
                or parsed_base.username or parsed_base.password or parsed_base.port):
            raise ValueError("Clone client requires HTTPS to the configured Clone host; Master Concierge fallback is disabled.")
        self.expected_host = expected_host
        self.expected_service_id = _expected_service_identity()
        if not self.expected_service_id:
            raise ValueError("GREENCO_CLONE_SERVICE_ID or an explicit Clone runtime identity is required.")
        if not self.token:
            raise ValueError("GREENCO_CLONE_INTERFACE_TOKEN is required for non-browser clients.")

    def _request(self, method: str, path: str, payload: dict | None = None) -> dict:
        body = None if payload is None else json.dumps(payload, ensure_ascii=False).encode("utf-8")
        headers = {
            "Accept": "application/json",
            "Authorization": "Bearer " + self.token,
            "User-Agent": "GreenCo-Clone-Interface-Client/1.0",
            "X-GreenCo-Client": "greenco-clone-interface-client",
        }
        if body is not None:
            headers["Content-Type"] = "application/json"
        request = Request(self.base_url + path, data=body, headers=headers, method=method)
        try:
            with build_opener(_NoRedirect).open(request, timeout=self.timeout) as response:
                raw = response.read(2_000_001)
                if len(raw) > 2_000_000:
                    raise CloneInterfaceError("Clone response exceeded the 2 MB client limit.")
                data = json.loads(raw.decode("utf-8"))
        except HTTPError as exc:
            detail = "HTTP %s" % exc.code
            try:
                error_payload = json.loads(exc.read(12000).decode("utf-8"))
                detail = str(error_payload.get("error") or detail)
            except Exception:
                pass
            if exc.code in (502, 503, 504):
                raise CloneInterfaceNotReady(detail) from exc
            raise CloneInterfaceError(detail) from exc
        except URLError as exc:
            raise CloneInterfaceNotReady("Clone Concierge could not be reached.") from exc
        except (UnicodeDecodeError, json.JSONDecodeError) as exc:
            raise CloneInterfaceError("Clone Concierge returned invalid JSON.") from exc
        if not isinstance(data, dict):
            raise CloneInterfaceError("Clone Concierge returned an unexpected response.")
        return data

    def status(self) -> dict:
        data = self._request("GET", "/api/clone-interface/status")
        if data.get("interface_id") != EXPECTED_INTERFACE_ID:
            if data.get("status") == "starting":
                raise CloneInterfaceNotReady("Clone runtime is still starting.")
            raise CloneInterfaceError("Response did not identify the expected clone interface.")
        if data.get("status") != "connected":
            raise CloneInterfaceNotReady("Clone runtime is not ready.")
        concierge = data.get("concierge") or {}
        if concierge.get("id") != EXPECTED_CONCIERGE_ID:
            raise CloneInterfaceError("Response identity does not match the isolated clone.")
        if concierge.get("service_id") != self.expected_service_id:
            raise CloneInterfaceError("Response service identity does not match the configured Clone.")
        response_url = urlparse(concierge.get("url", ""))
        if (response_url.scheme != "https" or (response_url.hostname or "").lower() != self.expected_host
                or response_url.username or response_url.password):
            raise CloneInterfaceError("Response URL does not match the configured Clone host.")
        if data.get("master_concierge_connected") is not False:
            raise CloneInterfaceError("Clone isolation check failed; request stopped.")
        return data

    def command(self, message: str, conversation: list | None = None, current_path: str = "/") -> dict:
        if not isinstance(message, str) or not message.strip() or len(message) > MAX_MESSAGE_CHARS:
            raise ValueError("Message must contain 1 to 1,200 characters.")
        self.status()
        safe_history = []
        if isinstance(conversation, list):
            for turn in conversation[-8:]:
                if not isinstance(turn, dict) or turn.get("role") not in {"user", "assistant"}:
                    continue
                content = turn.get("content")
                if isinstance(content, str) and content.strip():
                    safe_history.append({"role": turn["role"], "content": content.strip()[:500]})
        payload = {
            "message": message.strip(),
            "conversation": safe_history,
            "current_path": str(current_path or "/")[:300],
        }
        data = self._request("POST", "/api/clone-interface/command", payload)
        identity = data.get("concierge_interface") or {}
        if identity.get("interface_id") != EXPECTED_INTERFACE_ID:
            raise CloneInterfaceError("Command response did not identify the clone interface.")
        if identity.get("concierge_id") != EXPECTED_CONCIERGE_ID:
            raise CloneInterfaceError("Command response identity mismatch; no fallback was attempted.")
        if identity.get("service_id") != self.expected_service_id:
            raise CloneInterfaceError("Command response service identity mismatch.")
        if identity.get("master_concierge_connected") is not False:
            raise CloneInterfaceError("Master isolation check failed; response rejected.")
        return data


def create_client() -> CloneConciergeClient:
    """Convenience factory for GreenCo agents running with the clone secret configured."""
    return CloneConciergeClient()
