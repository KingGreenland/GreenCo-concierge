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
    """Return peer assignments only; never include payloads or credentials."""
    available = eligible_relay_peers(peers, now)
    if max_total_mbps is not None and max_total_mbps <= 0:
        return []
    # Each eligible peer gets a fair share, bounded by its volunteered upload cap.
    assignments: list[dict[str, object]] = []
    used: dict[str, float] = {peer.peer_id: 0.0 for peer in available}
    budget = max_total_mbps if max_total_mbps is not None else sum(
        peer.upload_limit_mbps for peer in available
    )
    if not available or budget <= 0:
        return []
    for chunk in chunks:
        candidates = [
            peer for peer in available
            if used[peer.peer_id] < peer.upload_limit_mbps
        ]
        if not candidates:
            break
        peer = min(candidates, key=lambda item: (used[item.peer_id], item.peer_id))
        if sum(used.values()) >= budget:
            break
        # Scheduler records only a reservation marker. Transport chooses rate
        # and validates the peer's live quota before sending.
        used[peer.peer_id] += min(peer.upload_limit_mbps, 1.0)
        assignments.append({
            "chunk_id": chunk["chunk_id"],
            "peer_id": peer.peer_id,
            "offset": chunk["offset"],
            "size_bytes": chunk["size_bytes"],
        })
    return assignments
