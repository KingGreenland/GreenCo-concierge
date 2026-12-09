"""Fail-closed malware scanning and artifact integrity checks for GreenCo.

This module is not an antivirus engine itself. It validates upload metadata and
streams bytes to a separately managed ClamAV daemon. If the scanner is missing,
unreachable, or returns an error, the upload is rejected. Scanner configuration
must remain outside source control; raw file bytes are never logged.
"""
from __future__ import annotations

import hashlib
import ipaddress
import os
import re
import socket
import struct
import unicodedata
from typing import Any

MAX_ARTIFACT_BYTES = 10 * 1024 * 1024
CLAMD_TIMEOUT_SECONDS = 5
CLAMD_MAX_REPLY_BYTES = 1024
CHUNK_BYTES = 64 * 1024
# Harmless EICAR test signature used only to verify that ClamAV detects a known test pattern.
EICAR_TEST_BYTES = b"X5O!P%@AP[4\\PZX54(P^)7CC)7}$EICAR-STANDARD-ANTIVIRUS-TEST-FILE!$H+H*"

ALLOWED_UPLOAD_TYPES = {
    "application/pdf", "image/jpeg", "image/png", "image/gif",
    "image/webp", "text/plain", "message/rfc822",
    "application/octet-stream",
}
DANGEROUS_EXTENSIONS = {
    ".apk", ".app", ".bat", ".cmd", ".com", ".dmg", ".dll", ".exe",
    ".hta", ".html", ".htm", ".iso", ".jar", ".js", ".lnk", ".mjs",
    ".msi", ".py", ".ps1", ".scr", ".sh", ".svg", ".url", ".vbs",
    ".wasm", ".xml",
}


class ArtifactSecurityError(ValueError):
    """Raised when an artifact fails validation or malware screening."""


class ScannerUnavailable(RuntimeError):
    """Raised when the required malware scanner is not available."""


class MalwareDetected(ArtifactSecurityError):
    """Raised when the malware scanner reports an infected artifact."""


def safe_filename(value: Any) -> str:
    if not isinstance(value, str):
        raise ArtifactSecurityError("Filename must be text.")
    name = unicodedata.normalize("NFKC", value).strip()
    if not name or len(name) > 180 or name in {".", ".."}:
        raise ArtifactSecurityError("Filename is invalid.")
    if any(ord(ch) < 32 or ord(ch) == 127 for ch in name):
        raise ArtifactSecurityError("Filename contains control characters.")
    if "/" in name or chr(92) in name or name.startswith("~"):
        raise ArtifactSecurityError("Filename must not contain a path.")
    suffix = os.path.splitext(name)[1].lower()
    if suffix in DANGEROUS_EXTENSIONS:
        raise ArtifactSecurityError("Executable or active-content files are not accepted.")
    return name


def _validate_declared_type(data: bytes, media_type: str) -> None:
    if media_type not in ALLOWED_UPLOAD_TYPES:
        raise ArtifactSecurityError("Evidence file type is not supported.")
    signatures = {
        "application/pdf": data.startswith(b"%PDF-"),
        "image/jpeg": data.startswith(bytes.fromhex("ffd8ff")),
        "image/png": data.startswith(bytes.fromhex("89504e470d0a1a0a")),
        "image/gif": data.startswith((b"GIF87a", b"GIF89a")),
        "image/webp": len(data) >= 12 and data[:4] == b"RIFF" and data[8:12] == b"WEBP",
    }
    if media_type in signatures and not signatures[media_type]:
        raise ArtifactSecurityError("File content does not match its declared media type.")
    if media_type == "text/plain":
        try:
            decoded = data.decode("utf-8")
        except UnicodeDecodeError:
            raise ArtifactSecurityError("Text evidence must be valid UTF-8.") from None
        if chr(0) in decoded:
            raise ArtifactSecurityError("Text evidence contains binary control data.")
    if media_type == "message/rfc822":
        head = data[:8192]
        if bytes([10, 10]) not in head and bytes([13, 10, 13, 10]) not in head:
            raise ArtifactSecurityError("Email evidence must contain message headers.")


def _resolve_private_scanner_ip(host: str, port: int) -> str:
    """Resolve the explicitly configured scanner host and pin it to a private IP."""
    try:
        rows = socket.getaddrinfo(host, port, type=socket.SOCK_STREAM)
    except OSError:
        raise ScannerUnavailable("Malware scanner host could not be resolved; upload remains blocked.") from None
    addresses = []
    for row in rows:
        try:
            address = ipaddress.ip_address(str(row[4][0]).split("%", 1)[0])
        except (ValueError, IndexError, TypeError):
            raise ScannerUnavailable("Malware scanner returned an invalid network address.") from None
        if (not (address.is_private or address.is_loopback)
                or address.is_link_local or address.is_multicast
                or address.is_reserved or address.is_unspecified):
            raise ScannerUnavailable("Malware scanner must resolve only to private or loopback addresses.")
        value = str(address)
        if value not in addresses:
            addresses.append(value)
    if not addresses:
        raise ScannerUnavailable("Malware scanner did not resolve to a usable private address.")
    return addresses[0]


def scan_with_clamd(data: bytes) -> str:
    """Send bytes using ClamAV's INSTREAM protocol; never silently bypass scanning."""
    host = os.environ.get("CLAMD_HOST", "").strip()
    port_raw = os.environ.get("CLAMD_PORT", "3310").strip()
    if not host:
        raise ScannerUnavailable("Malware scanner is not configured; upload remains blocked.")
    try:
        port = int(port_raw)
    except ValueError:
        raise ScannerUnavailable("Malware scanner port is invalid.") from None
    if not 1 <= port <= 65535:
        raise ScannerUnavailable("Malware scanner port is invalid.")
    scanner_ip = _resolve_private_scanner_ip(host, port)
    try:
        with socket.create_connection((scanner_ip, port), timeout=CLAMD_TIMEOUT_SECONDS) as conn:
            conn.settimeout(CLAMD_TIMEOUT_SECONDS)
            conn.sendall(b"zINSTREAM" + bytes([0]))
            for offset in range(0, len(data), CHUNK_BYTES):
                chunk = data[offset:offset + CHUNK_BYTES]
                conn.sendall(struct.pack("!I", len(chunk)) + chunk)
            conn.sendall(struct.pack("!I", 0))
            reply = bytearray()
            while len(reply) < CLAMD_MAX_REPLY_BYTES:
                part = conn.recv(min(256, CLAMD_MAX_REPLY_BYTES - len(reply)))
                if not part:
                    break
                reply.extend(part)
                # We deliberately use z-framing above, so clamd terminates its
                # response with NUL (not newline). Accept either terminator for
                # compatibility, but never wait for the socket to close.
                if b"\x00" in reply or b"\n" in reply:
                    break
    except OSError:
        raise ScannerUnavailable("Malware scanner is unreachable; upload remains blocked.") from None
    result = bytes(reply).split(b"\x00", 1)[0].split(b"\n", 1)[0].rstrip(b"\r").decode("ascii", "replace").strip()
    if result.endswith(": OK"):
        return "clean"
    if "FOUND" in result:
        raise MalwareDetected("Malware was detected; the artifact was rejected.")
    raise ScannerUnavailable("Malware scanner returned an invalid response; upload remains blocked.")


def inspect_upload(filename: Any, media_type: Any, data: Any) -> dict[str, Any]:
    """Validate, scan and fingerprint an upload before it can be persisted."""
    clean_name = safe_filename(filename)
    if not isinstance(media_type, str):
        raise ArtifactSecurityError("Media type must be text.")
    clean_type = media_type.strip().lower()
    if not isinstance(data, bytes) or not data:
        raise ArtifactSecurityError("Artifact must contain bytes.")
    if len(data) > MAX_ARTIFACT_BYTES:
        raise ArtifactSecurityError("Artifact exceeds the security scanner size limit.")
    _validate_declared_type(data, clean_type)
    scan_status = scan_with_clamd(data)
    if scan_status != "clean":
        raise ScannerUnavailable("Malware scanner did not confirm a clean result.")
    return {
        "filename": clean_name,
        "media_type": clean_type,
        "byte_length": len(data),
        "sha256": hashlib.sha256(data).hexdigest(),
        "scan_status": "clean",
    }


def scanner_status() -> dict[str, Any]:
    host = os.environ.get("CLAMD_HOST", "").strip()
    port_raw = os.environ.get("CLAMD_PORT", "3310").strip()
    if not host:
        return {
            "engine": "ClamAV daemon (INSTREAM)",
            "configured": False, "reachable": False, "status": "not_configured",
            "fail_closed": True, "uploads_allowed_without_scan": False,
        }
    try:
        port = int(port_raw)
        if not 1 <= port <= 65535:
            raise ValueError("invalid port")
        scanner_ip = _resolve_private_scanner_ip(host, port)
        with socket.create_connection((scanner_ip, port), timeout=1) as conn:
            conn.settimeout(1)
            conn.sendall(b"zPING" + bytes([0]))
            reply = conn.recv(128).decode("ascii", "replace").strip("\x00\r\n ")
        reachable = reply.endswith("PONG")
    except (OSError, ValueError, ScannerUnavailable):
        reachable = False
    return {
        "engine": "ClamAV daemon (INSTREAM)",
        "configured": True,
        "reachable": reachable,
        "status": "healthy" if reachable else "unreachable",
        "fail_closed": True,
        "uploads_allowed_without_scan": False,
    }



def scanner_self_test() -> dict[str, Any]:
    """Require a private, reachable ClamAV daemon that detects the harmless EICAR test pattern."""
    status = scanner_status()
    if status.get("status") != "healthy":
        return {"ready": False, "reason": "scanner_unavailable", "scanner": status}
    try:
        result = scan_with_clamd(EICAR_TEST_BYTES)
    except MalwareDetected:
        return {"ready": True, "reason": "eicar_signature_detected", "scanner": status}
    except ScannerUnavailable:
        return {"ready": False, "reason": "scanner_unavailable", "scanner": status}
    if result == "clean":
        return {"ready": False, "reason": "eicar_signature_not_detected", "scanner": status}
    return {"ready": False, "reason": "unexpected_scanner_result", "scanner": status}
