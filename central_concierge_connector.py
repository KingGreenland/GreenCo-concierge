"""Central-side HTTPS client for secure company Concierge federation.

This module is a transport adapter, not a background worker. It never stores
credentials, discovers hosts, follows redirects, or executes returned actions.
Callers must resolve each company's credential from an approved secret manager
and supply an exact hostname allow-list before using the connector.
"""
from __future__ import annotations

import hashlib
import hmac
import http.client
import ipaddress
import json
import secrets
import socket
import ssl
import time
import uuid
from urllib.error import HTTPError, URLError
from urllib.parse import urlsplit
from urllib.request import HTTPSHandler, HTTPRedirectHandler, ProxyHandler, Request, build_opener

MAX_RESPONSE_BYTES = 64 * 1024
DEFAULT_TIMEOUT_SECONDS = 10
MESSAGE_TYPES = {
    "capability_query", "production_opportunity", "quote_request",
    "material_forecast", "production_status", "billing_statement",
    "capability_response", "quote_response", "production_response",
}


class ConnectorError(ValueError):
    """A peer configuration, protocol, or transport failure."""


class _RejectRedirects(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


def _resolve_public_addresses(host: str, port: int):
    """Resolve once per connection and reject every non-global address."""
    try:
        records = socket.getaddrinfo(host, port, type=socket.SOCK_STREAM)
    except OSError:
        raise ConnectorError("Peer hostname could not be resolved.") from None
    addresses = []
    for record in records:
        address = record[4][0]
        try:
            parsed = ipaddress.ip_address(address)
        except ValueError:
            raise ConnectorError("Peer DNS returned an invalid address.") from None
        if not parsed.is_global:
            raise ConnectorError("Peer DNS resolved to a non-public address.")
        if address not in addresses:
            addresses.append(address)
    if not addresses:
        raise ConnectorError("Peer hostname has no usable public address.")
    return addresses


class _PublicHTTPSConnection(http.client.HTTPSConnection):
    """Connect to a vetted resolved IP while retaining hostname TLS verification."""

    def connect(self):
        if self._tunnel_host:
            raise ConnectorError("Proxy tunnels are not supported for federated peers.")
        addresses = _resolve_public_addresses(self.host, self.port or 443)
        last_error = None
        for address in addresses:
            sock = None
            try:
                sock = socket.create_connection(
                    (address, self.port or 443), self.timeout, self.source_address
                )
                self.sock = self._context.wrap_socket(sock, server_hostname=self.host)
                return
            except OSError as exc:
                if sock is not None:
                    sock.close()
                last_error = exc
        raise ConnectorError("Could not connect to an approved public peer address.") from last_error


class _PublicHTTPSHandler(HTTPSHandler):
    def https_open(self, req):
        return self.do_open(
            _PublicHTTPSConnection,
            req,
            context=self._context,
            check_hostname=self._check_hostname,
        )


def validate_peer_url(base_url: str, allowed_hosts) -> str:
    """Require an HTTPS origin whose exact hostname is owner-allow-listed."""
    if not isinstance(base_url, str) or not base_url.strip():
        raise ConnectorError("A configured HTTPS peer URL is required.")
    try:
        parsed = urlsplit(base_url.strip())
        host = (parsed.hostname or "").encode("idna").decode("ascii").lower().rstrip(".")
        port = parsed.port
    except (ValueError, UnicodeError):
        raise ConnectorError("Peer URL is malformed.") from None
    if not isinstance(allowed_hosts, (list, tuple, set)) or not all(isinstance(item, str) for item in allowed_hosts):
        raise ConnectorError("An exact hostname allow-list is required.")
    try:
        allowed = {item.encode("idna").decode("ascii").lower().rstrip(".") for item in allowed_hosts}
    except UnicodeError:
        raise ConnectorError("Approved peer hostnames must be valid DNS names.") from None
    try:
        ipaddress.ip_address(host)
    except ValueError:
        pass
    else:
        raise ConnectorError("Peer URLs must use DNS hostnames, not IP literals.")
    if parsed.scheme.lower() != "https":
        raise ConnectorError("Federated Concierge peers must use HTTPS.")
    if not host or host not in allowed:
        raise ConnectorError("Peer hostname is not on the approved host allow-list.")
    if parsed.username or parsed.password or parsed.query or parsed.fragment:
        raise ConnectorError("Peer URL must not contain credentials, query parameters, or fragments.")
    if port not in (None, 443):
        raise ConnectorError("Only the standard HTTPS port is supported.")
    if parsed.path not in ("", "/"):
        raise ConnectorError("Configure the peer origin only; API paths are added by the connector.")
    return "https://" + host


def _validate_path(path: str) -> str:
    if not isinstance(path, str) or not path.startswith("/") or path.startswith("//"):
        raise ConnectorError("A relative API path is required.")
    if "?" in path or "#" in path or "\\" in path or any(part == ".." for part in path.split("/")):
        raise ConnectorError("API path contains unsupported components.")
    if not path.startswith("/api/federation/businesses/"):
        raise ConnectorError("Connector may call only the business federation API.")
    return path


def build_signature(token: str, timestamp: str, nonce: str,
                    method: str, path: str, body: bytes) -> str:
    if not isinstance(token, str) or not token.startswith("gcf_") or len(token) < 40:
        raise ConnectorError("A valid one-time-paired company credential is required.")
    canonical = (
        timestamp.encode("ascii") + b"\n" + nonce.encode("ascii") + b"\n" +
        method.upper().encode("ascii") + b"\n" + path.encode("utf-8") + b"\n" + body
    )
    return hmac.new(token.encode("utf-8"), canonical, hashlib.sha256).hexdigest()


class CentralConciergeConnector:
    """Signed client for one company peer; token must come from a secret manager."""

    def __init__(self, base_url: str, token: str, *, allowed_hosts,
                 timeout: int = DEFAULT_TIMEOUT_SECONDS, opener=None, clock=None,
                 nonce_factory=None):
        self.base_url = validate_peer_url(base_url, allowed_hosts)
        if not isinstance(token, str) or not token.startswith("gcf_") or len(token) < 40:
            raise ConnectorError("A valid company credential is required.")
        if not isinstance(timeout, int) or timeout < 1 or timeout > 30:
            raise ConnectorError("Timeout must be between 1 and 30 seconds.")
        self._token = token
        self.timeout = timeout
        self._clock = clock or time.time
        self._nonce_factory = nonce_factory or (lambda: secrets.token_urlsafe(24))
        self._opener = opener or build_opener(
            ProxyHandler({}),
            _PublicHTTPSHandler(context=ssl.create_default_context()),
            _RejectRedirects(),
        )

    def _request(self, company_id: str, method: str, path: str, payload=None):
        path = _validate_path(path)
        body = b"" if payload is None else json.dumps(
            payload, separators=(",", ":"), ensure_ascii=False
        ).encode("utf-8")
        timestamp = str(int(self._clock()))
        nonce = self._nonce_factory()
        signature = build_signature(self._token, timestamp, nonce, method, path, body)
        headers = {
            "Authorization": "Bearer " + self._token,
            "X-GreenCo-Timestamp": timestamp,
            "X-GreenCo-Nonce": nonce,
            "X-GreenCo-Signature": signature,
            "Accept": "application/json",
        }
        if method.upper() != "GET":
            headers["Content-Type"] = "application/json"
        request = Request(self.base_url + path, data=(body if method.upper() != "GET" else None),
                          headers=headers, method=method.upper())
        try:
            response = self._opener.open(request, timeout=self.timeout)
            with response:
                raw = response.read(MAX_RESPONSE_BYTES + 1)
                status = getattr(response, "status", 200)
        except HTTPError as exc:
            # Do not echo peer response bodies or request credentials into logs/errors.
            raise ConnectorError("Peer rejected the signed request (HTTP " + str(exc.code) + ").") from None
        except URLError:
            raise ConnectorError("Peer connection failed; no delivery is confirmed.") from None
        except TimeoutError:
            raise ConnectorError("Peer request timed out; delivery is not confirmed.") from None
        if status < 200 or status >= 300:
            raise ConnectorError("Peer returned HTTP " + str(status) + ".")
        if len(raw) > MAX_RESPONSE_BYTES:
            raise ConnectorError("Peer response exceeded the configured size limit.")
        try:
            decoded = json.loads(raw.decode("utf-8")) if raw else {}
        except (UnicodeDecodeError, json.JSONDecodeError):
            raise ConnectorError("Peer returned an invalid JSON response.") from None
        if not isinstance(decoded, dict):
            raise ConnectorError("Peer response must be a JSON object.")
        return decoded

    def send_message(self, company_id: str, concierge_id: str, message: dict):
        """Send one allow-listed handoff; callers must persist/retry with same UUID."""
        try:
            company_id = str(uuid.UUID(str(company_id)))
            message_id = str(uuid.UUID(str(message.get("message_id")))) if isinstance(message, dict) else ""
        except (ValueError, TypeError, AttributeError):
            raise ConnectorError("Company and message identifiers must be UUIDs.") from None
        expected_concierge = "bizconcierge-" + company_id
        if concierge_id != expected_concierge:
            raise ConnectorError("Concierge identifier does not match the company.")
        if not isinstance(message, dict):
            raise ConnectorError("Message must be an object.")
        allowed = {"message_id", "message_type", "reference_id", "summary",
                   "requested_action", "created_at"}
        message_type = message.get("message_type")
        if set(message) - allowed or not isinstance(message_type, str) or message_type not in MESSAGE_TYPES:
            raise ConnectorError("Message contains unsupported fields or message type.")
        payload = {
            "message_id": message_id,
            "sender_matrix_id": "greenco-central",
            "recipient_company_id": str(company_id),
            "recipient_concierge_id": str(concierge_id),
            "message_type": message.get("message_type"),
            "reference_id": message.get("reference_id"),
            "summary": message.get("summary"),
            "requested_action": message.get("requested_action"),
        }
        if message.get("created_at") is not None:
            payload["created_at"] = message["created_at"]
        path = "/api/federation/businesses/" + str(company_id) + "/messages"
        return self._request(company_id, "POST", path, payload)

    def poll_replies(self, company_id: str):
        """Retrieve queued company replies; returned data is untrusted and non-executable."""
        try:
            company_id = str(uuid.UUID(str(company_id)))
        except (ValueError, TypeError, AttributeError):
            raise ConnectorError("Company identifier must be a UUID.") from None
        path = "/api/federation/businesses/" + str(company_id) + "/messages"
        result = self._request(company_id, "GET", path)
        messages = result.get("messages", [])
        if not isinstance(messages, list):
            raise ConnectorError("Peer reply collection is invalid.")
        return messages

    def acknowledge_reply(self, company_id: str, message_id: str):
        """Acknowledge receipt only; this does not accept orders or authorize actions."""
        try:
            company_id = str(uuid.UUID(str(company_id)))
            message_id = str(uuid.UUID(str(message_id)))
        except (ValueError, TypeError, AttributeError):
            raise ConnectorError("Company and message identifiers must be UUIDs.") from None
        path = ("/api/federation/businesses/" + str(company_id) +
                "/messages/" + str(message_id) + "/ack")
        return self._request(company_id, "POST", path, {})
