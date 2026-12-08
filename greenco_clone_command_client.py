"""Strict standard-library client for the Clone-only Concierge command API.

This client is intentionally not a natural-language relay. It exposes only the
six allowlisted Clone commands, pins the exact HTTPS host and service identity,
rejects redirects, and never falls back to Master. Work-order submission remains
approval-gated. The get_operating_logs command returns AI-registry events, not
the separate hash-chained operational-log stream.
"""
from __future__ import annotations

import json
import os
from urllib.error import HTTPError, URLError
from urllib.parse import urlparse
from urllib.request import HTTPRedirectHandler, Request, build_opener

DEFAULT_BASE_URL = "https://greenco-concierge-evolution-test.onrender.com"
EXPECTED_SERVICE_ID = "srv-dc9j8jou01pc73a9sa10"
EXPECTED_SERVICE_NAME = "greenco-concierge-evolution-test"
EXPECTED_INTERFACE_VERSION = "clone-command-interface/1.0"
MAX_RESPONSE_BYTES = 2_000_000
ALLOWED_COMMANDS = frozenset({
    "get_status", "get_roster", "get_agent_report",
    "get_operating_logs", "get_runtime", "submit_work_order",
})


class CloneCommandClientError(RuntimeError):
    """The Clone API did not return a valid, correctly identified response."""


class CloneCommandClientNotReady(CloneCommandClientError):
    """The Clone API is temporarily unavailable."""


class _NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        raise CloneCommandClientError("Redirect rejected; Clone identity must not change.")


class CloneCommandClient:
    def __init__(self, base_url: str | None = None, token: str | None = None, timeout: int = 20):
        self.base_url = (base_url or os.environ.get("GREENCO_CLONE_CONCIERGE_URL") or DEFAULT_BASE_URL).rstrip("/")
        self.token = token or os.environ.get("GREENCO_CLONE_INTERFACE_TOKEN", "").strip()
        self.timeout = max(5, min(int(timeout), 60))
        parsed = urlparse(self.base_url)
        if (parsed.scheme != "https"
                or (parsed.hostname or "").lower() != "greenco-concierge-evolution-test.onrender.com"
                or parsed.username or parsed.password or parsed.port not in (None, 443)
                or parsed.path not in ("", "/") or parsed.query or parsed.fragment):
            raise ValueError("Clone client requires the exact HTTPS Clone host; Master fallback is disabled.")
        if len(self.token) < 32:
            raise ValueError("GREENCO_CLONE_INTERFACE_TOKEN must contain at least 32 characters.")

    def _request(self, method: str, path: str, payload: dict | None = None) -> dict:
        body = None if payload is None else json.dumps(payload, ensure_ascii=False).encode("utf-8")
        headers = {
            "Accept": "application/json",
            "Authorization": "Bearer " + self.token,
            "User-Agent": "GreenCo-Clone-Command-Client/1.0",
            "X-GreenCo-Client": "greenco-clone-command-client",
        }
        if body is not None:
            headers["Content-Type"] = "application/json"
        request = Request(self.base_url + path, data=body, headers=headers, method=method)
        try:
            with build_opener(_NoRedirect).open(request, timeout=self.timeout) as response:
                raw = response.read(MAX_RESPONSE_BYTES + 1)
                if len(raw) > MAX_RESPONSE_BYTES:
                    raise CloneCommandClientError("Clone response exceeded the client size limit.")
                data = json.loads(raw.decode("utf-8"))
        except HTTPError as exc:
            if exc.code in (502, 503, 504):
                raise CloneCommandClientNotReady("Clone service is temporarily unavailable (HTTP %s)." % exc.code) from exc
            raise CloneCommandClientError("Clone request was rejected (HTTP %s)." % exc.code) from exc
        except URLError as exc:
            raise CloneCommandClientNotReady("Clone service could not be reached.") from exc
        except (UnicodeDecodeError, json.JSONDecodeError) as exc:
            raise CloneCommandClientError("Clone returned invalid JSON.") from exc
        if not isinstance(data, dict):
            raise CloneCommandClientError("Clone returned an unexpected response shape.")
        return data

    def status(self) -> dict:
        data = self._request("GET", "/api/clone-interface/status")
        identity = data.get("identity")
        if not isinstance(identity, dict):
            raise CloneCommandClientError("Clone status omitted its runtime identity.")
        if (data.get("status") != "responding"
                or identity.get("service_id") != EXPECTED_SERVICE_ID
                or identity.get("service_name") != EXPECTED_SERVICE_NAME
                or identity.get("is_clone") is not True
                or identity.get("interface_version") != EXPECTED_INTERFACE_VERSION
                or identity.get("master_target_configured") is not False
                or identity.get("fallback_target_configured") is not False
                or data.get("command_scope") != "clone_only"):
            raise CloneCommandClientError("Response did not prove the expected isolated Clone identity.")
        return data

    def command(self, command: str, payload: dict | None = None) -> dict:
        if command not in ALLOWED_COMMANDS:
            raise ValueError("Command is not in the Clone client allowlist.")
        if payload is not None and not isinstance(payload, dict):
            raise ValueError("Command payload must be an object.")
        self.status()
        response = self._request("POST", "/api/clone-interface/commands", {
            "command": command,
            "payload": payload or {},
        })
        if response.get("ok") is not True or not isinstance(response.get("result"), dict):
            raise CloneCommandClientError("Clone did not confirm successful command handling.")
        return response["result"]

    def roster(self) -> dict:
        return self.command("get_roster")

    def agent_report(self, agent_id: str) -> dict:
        return self.command("get_agent_report", {"agent_id": agent_id})

    def agent_registry_events(self, agent_id: str, limit: int = 50) -> dict:
        """Read agent-keyed registry events; not the hash-chained operational log."""
        return self.command("get_operating_logs", {"agent_id": agent_id, "limit": limit})

    def runtime(self) -> dict:
        return self.command("get_runtime")

    def submit_work_order(self, *, domain: str, objective: str,
                          priority: int = 50, payload: dict | None = None,
                          request_id: str | None = None) -> dict:
        details = self.command("submit_work_order", {
            "domain": domain,
            "objective": objective,
            "priority": priority,
            "payload": payload or {},
            **({"request_id": request_id} if request_id else {}),
        })
        if (details.get("approval_required") is not True
                or details.get("execution_authorized") is not False
                or details.get("deployment_authorized") is not False):
            raise CloneCommandClientError("Work-order response did not preserve the required approval boundary.")
        return details


def create_client() -> CloneCommandClient:
    """Create a client using only the Clone URL and token from this process environment."""
    return CloneCommandClient()
