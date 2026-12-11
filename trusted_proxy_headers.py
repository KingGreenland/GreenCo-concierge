"""Authenticated trust boundary between Render edge proxy and Clone child app.

The child accepts forwarded HTTPS context only when it is HMAC-signed by the
local parent proxy. The parent signs only requests from configured trusted
proxy CIDRs. Caller-supplied forwarding and signature headers are discarded.
"""
from __future__ import annotations

from ipaddress import ip_address, ip_network
import hashlib
import hmac
import secrets
import threading
import time


class ProxyTrustError(ValueError):
    pass


_HEADER_SCHEME = "X-Forwarded-Proto"
_HEADER_CLIENT_IP = "X-Forwarded-For"
_HEADER_TIME = "X-GreenCo-Proxy-Time"
_HEADER_NONCE = "X-GreenCo-Proxy-Nonce"
_HEADER_SIGNATURE = "X-GreenCo-Proxy-Auth"
_REPLAY_WINDOW_SECONDS = 30
_seen_nonces: dict[str, int] = {}
_seen_lock = threading.Lock()


def _get_header(headers, name: str) -> str:
    value = headers.get(name)
    if value is None and hasattr(headers, "items"):
        value = next((v for k, v in headers.items() if str(k).lower() == name.lower()), "")
    return str(value or "").strip()


def _secret_bytes(secret: str | bytes) -> bytes:
    value = secret.encode("utf-8") if isinstance(secret, str) else secret
    if not isinstance(value, bytes) or len(value) < 32:
        raise ProxyTrustError("proxy_shared_secret_missing_or_too_short")
    return value


def _canonical(method: str, path: str, client_ip: str, timestamp: str, nonce: str) -> bytes:
    return "\n".join((
        "greenco-proxy-v1", method.upper(), path, "https",
        client_ip, timestamp, nonce,
    )).encode("utf-8")


def _signature(secret: bytes, method: str, path: str, client_ip: str,
               timestamp: str, nonce: str) -> str:
    return hmac.new(
        secret, _canonical(method, path, client_ip, timestamp, nonce),
        hashlib.sha256,
    ).hexdigest()


def parse_trusted_proxy_networks(value: str) -> tuple:
    if not isinstance(value, str) or not value.strip():
        raise ProxyTrustError("trusted_proxy_cidrs_not_configured")
    networks = []
    try:
        for item in value.split(","):
            entry = item.strip()
            if entry:
                network = ip_network(entry, strict=False)
                minimum_prefix = 16 if network.version == 4 else 32
                if network.prefixlen < minimum_prefix:
                    raise ProxyTrustError("trusted_proxy_cidr_too_broad")
                networks.append(network)
    except ProxyTrustError:
        raise
    except ProxyTrustError:
        raise
    except ValueError as exc:
        raise ProxyTrustError("trusted_proxy_cidr_invalid") from exc
    if not networks:
        raise ProxyTrustError("trusted_proxy_cidrs_not_configured")
    return tuple(networks)


def configuration_status(*, trusted_proxy_cidrs: str, secret: str | bytes) -> dict:
    blockers = []
    try:
        networks = parse_trusted_proxy_networks(trusted_proxy_cidrs)
        network_count = len(networks)
    except ProxyTrustError as exc:
        network_count = 0
        blockers.append(str(exc))
    try:
        _secret_bytes(secret)
        secret_configured = True
    except ProxyTrustError as exc:
        secret_configured = False
        blockers.append(str(exc))
    blockers.append("single_ingress_runtime_attestation_required")
    return {"configured": network_count > 0 and secret_configured,
            "trusted_proxy_network_count": network_count,
            "shared_secret_configured": secret_configured,
            "runtime_attested": False, "ready": False, "blockers": blockers}


def build_trusted_forward_headers(*, inbound_headers, peer_ip: str,
                                  method: str, path: str,
                                  trusted_proxy_cidrs: str,
                                  secret: str | bytes,
                                  now: int | None = None) -> dict[str, str]:
    """Validate Render's edge peer and create signed context for the child."""
    try:
        peer = ip_address(peer_ip)
        peer = getattr(peer, "ipv4_mapped", None) or peer
    except ValueError as exc:
        raise ProxyTrustError("proxy_peer_ip_invalid") from exc
    networks = parse_trusted_proxy_networks(trusted_proxy_cidrs)
    if not any(peer in network for network in networks):
        raise ProxyTrustError("untrusted_proxy_peer")
    scheme = _get_header(inbound_headers, _HEADER_SCHEME).lower()
    if scheme != "https":
        raise ProxyTrustError("https_edge_transport_required")
    key = _secret_bytes(secret)
    timestamp = str(int(time.time() if now is None else now))
    nonce = secrets.token_urlsafe(24)
    client_ip = str(peer)
    signature = _signature(key, method, path, client_ip, timestamp, nonce)
    return {
        _HEADER_SCHEME: "https",
        _HEADER_CLIENT_IP: client_ip,
        _HEADER_TIME: timestamp,
        _HEADER_NONCE: nonce,
        _HEADER_SIGNATURE: signature,
    }


def verify_signed_proxy_request(*, headers, peer_ip: str, method: str,
                                path: str, secret: str | bytes,
                                now: int | None = None) -> dict:
    """Verify parent-proxy HMAC, loopback peer, freshness and replay protection."""
    try:
        peer = ip_address(peer_ip)
        peer = getattr(peer, "ipv4_mapped", None) or peer
    except ValueError as exc:
        raise ProxyTrustError("child_proxy_peer_invalid") from exc
    if not peer.is_loopback:
        raise ProxyTrustError("child_requires_local_proxy_peer")
    key = _secret_bytes(secret)
    scheme = _get_header(headers, _HEADER_SCHEME).lower()
    client_ip_raw = _get_header(headers, _HEADER_CLIENT_IP)
    timestamp = _get_header(headers, _HEADER_TIME)
    nonce = _get_header(headers, _HEADER_NONCE)
    supplied = _get_header(headers, _HEADER_SIGNATURE).lower()
    if scheme != "https":
        raise ProxyTrustError("https_edge_transport_required")
    try:
        client_ip = str(ip_address(client_ip_raw))
        issued = int(timestamp)
    except ValueError as exc:
        raise ProxyTrustError("proxy_context_invalid") from exc
    if not 16 <= len(nonce) <= 128:
        raise ProxyTrustError("proxy_nonce_invalid")
    current = int(time.time() if now is None else now)
    if abs(current - issued) > _REPLAY_WINDOW_SECONDS:
        raise ProxyTrustError("proxy_context_expired")
    expected = _signature(key, method, path, client_ip, timestamp, nonce)
    if not hmac.compare_digest(supplied, expected):
        raise ProxyTrustError("proxy_signature_invalid")
    with _seen_lock:
        expired = [value for value, seen_at in _seen_nonces.items()
                   if current - seen_at > _REPLAY_WINDOW_SECONDS]
        for value in expired:
            _seen_nonces.pop(value, None)
        if nonce in _seen_nonces:
            raise ProxyTrustError("proxy_request_replayed")
        _seen_nonces[nonce] = current
        if len(_seen_nonces) > 10000:
            oldest = sorted(_seen_nonces.items(), key=lambda item: item[1])[:2000]
            for value, _ in oldest:
                _seen_nonces.pop(value, None)
    return {"verified": True, "scheme": "https", "client_ip": client_ip,
            "timestamp": issued, "nonce": nonce}


def reset_replay_cache_for_tests() -> None:
    with _seen_lock:
        _seen_nonces.clear()
