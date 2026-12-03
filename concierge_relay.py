"""Consent-based peer Concierge relay scheduling.

This module assigns opaque chunk IDs to authenticated, opted-in peers. It does
not discover peers, open sockets, exchange credentials, or transfer payloads.
A production transport must use end-to-end encryption, TLS, integrity hashes,
replay protection, quotas, and explicit revocation.
"""
from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from typing import Iterable


@dataclass(frozen=True)
class RelayPeer:
    peer_id: str
    authenticated: bool
    opted_in: bool
    enabled: bool
    upload_limit_mbps: float
    metered: bool = False
    allow_metered: bool = False
    expires_at: datetime | None = None


def eligible_relay_peers(peers: Iterable[RelayPeer], now: datetime) -> list[RelayPeer]:
    return [
        peer for peer in peers
        if peer.authenticated and peer.opted_in and peer.enabled
        and peer.upload_limit_mbps > 0
        and (not peer.metered or peer.allow_metered)
        and (peer.expires_at is None or peer.expires_at > now)
    ]


def assign_relay_chunks(
    chunks: list[dict[str, object]],
    peers: Iterable[RelayPeer],
    *,
    now: datetime,
    max_total_mbps: float | None = None,
) -> list[dict[str, object]]:
    """Assign every chunk by peer capacity; transport enforces returned rate caps."""
    available = eligible_relay_peers(peers, now)
    if not available or (max_total_mbps is not None and max_total_mbps <= 0):
        return []
    total_capacity = sum(peer.upload_limit_mbps for peer in available)
    budget = total_capacity if max_total_mbps is None else min(total_capacity, max_total_mbps)
    # Proportional rate allocation preserves relative volunteer capacity while
    # ensuring the combined reserved rate never exceeds the requested global cap.
    rate_caps = {
        peer.peer_id: peer.upload_limit_mbps * budget / total_capacity
        for peer in available
    }
    total_weight = sum(rate_caps.values())
    current = {peer.peer_id: 0.0 for peer in available}
    assignments: list[dict[str, object]] = []
    # Smooth weighted round-robin: faster peers receive proportionally more chunks.
    for chunk in chunks:
        for peer_id, weight in rate_caps.items():
            current[peer_id] += weight
        peer_id = max(current, key=lambda key: (current[key], key))
        current[peer_id] -= total_weight
        assignments.append({
            "chunk_id": chunk["chunk_id"],
            "peer_id": peer_id,
            "offset": chunk["offset"],
            "size_bytes": chunk["size_bytes"],
            "rate_limit_mbps": round(rate_caps[peer_id], 4),
        })
    return assignments
