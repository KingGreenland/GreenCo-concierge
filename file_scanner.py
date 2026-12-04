"""Fail-closed ClamAV scanner for private project attachments.

ClamD TCP has no built-in authentication. This client therefore resolves the
configured host and refuses every address that is not private, loopback or
link-local. Use a Render private-service hostname in the same region/workspace;
never expose the ClamD port publicly.
"""
from __future__ import annotations

import ipaddress
import os
import socket

MAX_SCAN_BYTES = 10 * 1024 * 1024
CHUNK_SIZE = 64 * 1024
DEFAULT_PORT = 3310
TIMEOUT_SECONDS = 8
MAX_RESPONSE_BYTES = 4096


class ScannerConfigurationError(ValueError):
    pass


def _private_scanner_address(host, port):
    if not host or len(host) > 253 or not 1 <= port <= 65535:
        raise ScannerConfigurationError("ClamAV host or port configuration is invalid.")
    try:
        addresses = socket.getaddrinfo(host, port, type=socket.SOCK_STREAM)
    except OSError as exc:
        raise ScannerConfigurationError("The configured ClamAV scanner could not be resolved.") from exc
    candidates = []
    for item in addresses:
        try:
            address = ipaddress.ip_address(item[4][0].split("%", 1)[0])
        except ValueError as exc:
            raise ScannerConfigurationError("ClamAV resolved to an invalid network address.") from exc
        if not (address.is_private or address.is_loopback or address.is_link_local):
            raise ScannerConfigurationError("The ClamAV scanner must use a private or loopback address.")
        candidates.append((item[0], item[1], item[2], item[4][0], port))
    if not candidates:
        raise ScannerConfigurationError("The configured ClamAV scanner has no usable address.")
    return candidates[0]


def scan_bytes(data):
    """Return clean/rejected/quarantined; scanner outages never fail open."""
    if not isinstance(data, (bytes, bytearray)) or not data or len(data) > MAX_SCAN_BYTES:
        return {"status": "quarantined", "engine": "none", "detail": "File size or content is not eligible for scanning."}
    host = os.environ.get("CLAMD_HOST", "").strip()
    if not host:
        return {"status": "quarantined", "engine": "none", "detail": "ClamAV is not configured."}
    try:
        port = int(os.environ.get("CLAMD_PORT", str(DEFAULT_PORT)))
        family, socktype, proto, address, port = _private_scanner_address(host, port)
        with socket.socket(family, socktype, proto) as client:
            client.settimeout(TIMEOUT_SECONDS)
            client.connect((address, port))
            client.sendall(b"zINSTREAM\x00")
            for offset in range(0, len(data), CHUNK_SIZE):
                chunk = bytes(data[offset:offset + CHUNK_SIZE])
                client.sendall(len(chunk).to_bytes(4, "big") + chunk)
            client.sendall((0).to_bytes(4, "big"))
            response = bytearray()
            while len(response) < MAX_RESPONSE_BYTES:
                block = client.recv(min(1024, MAX_RESPONSE_BYTES - len(response)))
                if not block:
                    break
                response.extend(block)
                if b"\x00" in response or b"\n" in response:
                    break
        message = bytes(response).strip(b"\x00\r\n").decode("utf-8", "replace")
        if message.endswith(": OK"):
            return {"status": "clean", "engine": "ClamAV", "detail": "No malware signature was detected."}
        if message.endswith(" FOUND"):
            return {"status": "rejected", "engine": "ClamAV", "detail": "ClamAV detected a malware signature."}
        return {"status": "quarantined", "engine": "ClamAV", "detail": "ClamAV returned an unrecognized scan result."}
    except (OSError, ValueError, ScannerConfigurationError):
        return {"status": "quarantined", "engine": "ClamAV", "detail": "ClamAV was unavailable or its configuration was invalid."}


def capability_status():
    configured = bool(os.environ.get("CLAMD_HOST", "").strip())
    return {
        "configured": configured,
        "engine": "ClamAV" if configured else None,
        "fail_closed": True,
        "private_network_only": True,
        "tcp_public_network_allowed": False,
        "timeout_seconds": TIMEOUT_SECONDS,
        "max_scan_bytes": MAX_SCAN_BYTES,
        "clean_scan_grants_ai_access": False,
    }
