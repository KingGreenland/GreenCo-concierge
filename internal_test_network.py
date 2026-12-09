"""Explicit-target, private-address-only network diagnostics for the GreenCo clone.

No scanning, subnet discovery, public-IP connections, payload transmission, or
background probing is supported. The caller must be owner-authorized and the
target/port must be explicitly allowlisted in service configuration.
"""
from __future__ import annotations

import ipaddress
import socket

import greenco_runtime_identity

MAX_TIMEOUT_SECONDS = 2.0
CLONE_SERVICE_ID = greenco_runtime_identity.logical_service_id()


def probe_explicit_target(host: str, port: int, *,
                          owner_approved: bool = False,
                          environment_verified: bool = False,
                          allowed_targets=(),
                          allowed_ports=(),
                          timeout: float = 1.0,
                          resolver=None,
                          connector=None) -> dict:
    """Perform at most one TCP connect to one allowlisted private target."""
    if not owner_approved or not environment_verified:
        return {"status": "blocked", "reason": "owner_and_clone_gates_required",
                "network_probe_performed": False}
    if not isinstance(host, str) or not host.strip() or host.strip() != host:
        return {"status": "blocked", "reason": "invalid_explicit_host",
                "network_probe_performed": False}
    if host not in set(allowed_targets or ()):
        return {"status": "blocked", "reason": "host_not_allowlisted",
                "network_probe_performed": False}
    if isinstance(port, bool) or not isinstance(port, int) or not 1 <= port <= 65535:
        return {"status": "blocked", "reason": "invalid_port",
                "network_probe_performed": False}
    if port not in set(allowed_ports or ()):
        return {"status": "blocked", "reason": "port_not_allowlisted",
                "network_probe_performed": False}
    if isinstance(timeout, bool) or not isinstance(timeout, (int, float)) or not 0.1 <= timeout <= MAX_TIMEOUT_SECONDS:
        return {"status": "blocked", "reason": "timeout_out_of_bounds",
                "network_probe_performed": False}

    resolver = resolver or socket.getaddrinfo
    connector = connector or socket.create_connection
    try:
        addresses = resolver(host, port, type=socket.SOCK_STREAM)
    except OSError as exc:
        return {"status": "failed", "reason": "target_resolution_failed",
                "error_type": type(exc).__name__, "network_probe_performed": True}
    if not addresses:
        return {"status": "failed", "reason": "target_resolution_empty",
                "network_probe_performed": True}

    # Inspect all returned records but connect to only the first approved private IP.
    private_targets = []
    for record in addresses:
        try:
            ip = ipaddress.ip_address(record[4][0])
        except (ValueError, TypeError, IndexError):
            continue
        if ip.is_private and not (ip.is_loopback or ip.is_link_local or ip.is_multicast or ip.is_reserved):
            private_targets.append(str(ip))
    if not private_targets:
        return {"status": "blocked", "reason": "target_did_not_resolve_to_private_address",
                "network_probe_performed": True, "connections_attempted": 0}

    target_ip = private_targets[0]
    try:
        connection = connector((target_ip, port), timeout=float(timeout))
        try:
            return {
                "status": "passed", "reason": "tcp_connection_established",
                "host": host, "port": port, "resolved_private_ip": target_ip,
                "connections_attempted": 1, "payload_sent": False,
                "network_probe_performed": True,
            }
        finally:
            close = getattr(connection, "close", None)
            if callable(close):
                close()
    except OSError as exc:
        return {
            "status": "failed", "reason": "tcp_connection_failed",
            "host": host, "port": port, "resolved_private_ip": target_ip,
            "connections_attempted": 1, "payload_sent": False,
            "network_probe_performed": True, "error_type": type(exc).__name__,
        }
