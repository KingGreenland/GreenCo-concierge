"""Fail-closed ClamAV client for private project-file scanning.

TCP mode is accepted only when every resolved address is private, loopback or link-local.
ClamAV's TCP protocol is unauthenticated and must never be exposed publicly.
"""
from __future__ import annotations

import ipaddress
import os
import socket
import struct

MAX_SCAN_BYTES = 10 * 1024 * 1024
CHUNK_BYTES = 64 * 1024
MAX_RESPONSE_BYTES = 4096


class ScannerUnavailable(RuntimeError):
    pass


class MalwareDetected(RuntimeError):
    def __init__(self, signature):
        super().__init__("Malware was detected in the uploaded file.")
        self.signature = signature


def is_configured():
    return bool(os.environ.get("CLAMD_SOCKET_PATH", "").strip() or
                os.environ.get("CLAMD_HOSTPORT", "").strip())


def _timeout():
    try:
        value = float(os.environ.get("CLAMD_TIMEOUT_SECONDS", "5"))
    except ValueError:
        value = 5.0
    return max(1.0, min(value, 20.0))


def _private_addresses(host, port):
    try:
        records = socket.getaddrinfo(host, port, type=socket.SOCK_STREAM)
    except OSError as exc:
        raise ScannerUnavailable("The private malware scanner could not be resolved.") from exc
    if not records:
        raise ScannerUnavailable("The private malware scanner has no reachable address.")
    for family, socktype, proto, _canonname, sockaddr in records:
        try:
            address = ipaddress.ip_address(sockaddr[0])
        except ValueError as exc:
            raise ScannerUnavailable("The scanner resolved to an invalid address.") from exc
        if not (address.is_private or address.is_loopback or address.is_link_local):
            raise ScannerUnavailable("The scanner host is not on a private network.")
    return records


def _connect():
    socket_path = os.environ.get("CLAMD_SOCKET_PATH", "").strip()
    timeout = _timeout()
    if socket_path:
        if not socket_path.startswith("/") or len(socket_path) > 100 or "\x00" in socket_path:
            raise ScannerUnavailable("The local scanner socket path is invalid.")
        sock = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
        sock.settimeout(timeout)
        try:
            sock.connect(socket_path)
            return sock
        except OSError as exc:
            sock.close()
            raise ScannerUnavailable("The local malware scanner is unavailable.") from exc

    hostport = os.environ.get("CLAMD_HOSTPORT", "").strip()
    if not hostport or "://" in hostport or "/" in hostport or "@" in hostport:
        raise ScannerUnavailable("Configure a private ClamAV host and port.")
    host, separator, port_text = hostport.rpartition(":")
    if not separator or not host or not port_text.isdigit():
        raise ScannerUnavailable("The private ClamAV host must use host:port format.")
    port = int(port_text)
    if not 1 <= port <= 65535:
        raise ScannerUnavailable("The private ClamAV port is invalid.")
    records = _private_addresses(host, port)
    last_error = None
    for family, socktype, proto, _canonname, sockaddr in records:
        sock = socket.socket(family, socktype, proto)
        sock.settimeout(timeout)
        try:
            sock.connect(sockaddr)
            return sock
        except OSError as exc:
            last_error = exc
            sock.close()
    raise ScannerUnavailable("The private malware scanner could not be reached.") from last_error


def _interpret_response(response):
    text = response.decode("utf-8", "replace").strip("\x00\r\n ")
    if not text or "ERROR" in text.upper():
        raise ScannerUnavailable("The malware scanner returned an error.")
    if text.endswith(" OK") or text == "stream: OK":
        return {"status": "clean", "signature": None}
    if " FOUND" in text:
        signature = text.rsplit(":", 1)[-1].replace("FOUND", "").strip()
        raise MalwareDetected(signature[:200] or "Detected malware")
    raise ScannerUnavailable("The malware scanner returned an unrecognized result.")


def scan_bytes(data):
    """Scan bytes using ClamD INSTREAM; never treat timeout or scanner errors as clean."""
    if not isinstance(data, (bytes, bytearray)) or not data:
        raise ValueError("A non-empty file is required for scanning.")
    data = bytes(data)
    if len(data) > MAX_SCAN_BYTES:
        raise ValueError("The file exceeds the configured malware scanner size limit.")
    sock = _connect()
    response = bytearray()
    try:
        sock.sendall(b"zINSTREAM\x00")
        for offset in range(0, len(data), CHUNK_BYTES):
            chunk = data[offset:offset + CHUNK_BYTES]
            sock.sendall(struct.pack("!I", len(chunk)))
            sock.sendall(chunk)
        sock.sendall(b"\x00\x00\x00\x00")
        while len(response) < MAX_RESPONSE_BYTES:
            part = sock.recv(min(1024, MAX_RESPONSE_BYTES - len(response)))
            if not part:
                break
            response.extend(part)
    except OSError as exc:
        raise ScannerUnavailable("The malware scan did not complete.") from exc
    finally:
        sock.close()
    if len(response) >= MAX_RESPONSE_BYTES:
        raise ScannerUnavailable("The malware scanner response exceeded the safe limit.")
    return _interpret_response(bytes(response))


def capability_status():
    if os.environ.get("CLAMD_SOCKET_PATH", "").strip():
        mode = "unix_socket"
    elif os.environ.get("CLAMD_HOSTPORT", "").strip():
        mode = "private_tcp_only"
    else:
        mode = "not_configured"
    return {
        "scanner": "ClamAV",
        "configured": is_configured(),
        "connection_mode": mode,
        "tcp_public_network_allowed": False,
        "fail_closed": True,
        "max_scan_bytes": MAX_SCAN_BYTES,
    }
