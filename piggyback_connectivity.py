"""Policy engine for consent-based, adaptive multi-link Concierge connectivity.

This module does not scan for networks, obtain credentials, bypass access controls,
or evade an operator's traffic policy. Platform-specific adapters must supply
links that the device owner is authorized to use and have explicitly enabled.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Iterable


@dataclass(frozen=True)
class Link:
    link_id: str
    transport: str
    authorized: bool
    enabled: bool
    signal_dbm: float | None = None
    latency_ms: float | None = None
    packet_loss_pct: float = 0.0
    available_mbps: float | None = None
    owner_limit_mbps: float | None = None
    metered: bool = False


def _clamp(value: float, low: float, high: float) -> float:
    return max(low, min(high, value))


def link_quality(link: Link) -> float:
    """Return a 0..1 quality estimate from supplied, OS-reported telemetry."""
    signal = 0.65
    if link.signal_dbm is not None:
        # Wi-Fi/cellular RSSI approximation; -50 dBm is strong, -100 is weak.
        signal = _clamp((link.signal_dbm + 100.0) / 50.0, 0.0, 1.0)
    latency = 0.7 if link.latency_ms is None else _clamp(1.0 - link.latency_ms / 600.0, 0.0, 1.0)
    loss = _clamp(1.0 - max(0.0, link.packet_loss_pct) / 20.0, 0.0, 1.0)
    return round(0.40 * signal + 0.35 * latency + 0.25 * loss, 4)


def eligible_links(links: Iterable[Link]) -> list[Link]:
    """Exclude disabled, unauthorized, and unusable links before scheduling."""
    return [
        link for link in links
        if link.enabled and link.authorized
        and (link.available_mbps is None or link.available_mbps > 0)
        and link.packet_loss_pct < 100
    ]


def _capacity(link: Link) -> float:
    capacity = max(0.0, link.available_mbps if link.available_mbps is not None else 1.0)
    if link.owner_limit_mbps is not None:
        capacity = min(capacity, max(0.0, link.owner_limit_mbps))
    # Quality adaptation reduces load on weak/congested links instead of
    # repeatedly retrying at full speed and worsening congestion.
    return capacity * link_quality(link)


def allocate_bandwidth(
    links: Iterable[Link],
    *,
    requested_mbps: float,
    global_limit_mbps: float | None = None,
    allow_metered: bool = False,
) -> dict[str, float]:
    """Allocate requested throughput across eligible links within declared caps."""
    if requested_mbps <= 0:
        return {}
    candidates = [
        (link, _capacity(link)) for link in eligible_links(links)
        if allow_metered or not link.metered
    ]
    candidates = [(link, cap) for link, cap in candidates if cap > 0]
    budget = min(requested_mbps, sum(cap for _, cap in candidates))
    if global_limit_mbps is not None:
        budget = min(budget, max(0.0, global_limit_mbps))
    if budget <= 0:
        return {}

    # Weighted max-min allocation: good links receive a larger share, but
    # each link is always bounded by its reported capacity and owner limit.
    weights = {link.link_id: max(0.05, link_quality(link)) for link, _ in candidates}
    caps = {link.link_id: cap for link, cap in candidates}
    allocations = {link.link_id: 0.0 for link, _ in candidates}
    remaining = budget
    active = set(allocations)
    while remaining > 1e-9 and active:
        total_weight = sum(weights[key] for key in active)
        if total_weight <= 0:
            break
        progressed = 0.0
        for key in list(active):
            share = remaining * weights[key] / total_weight
            grant = min(share, caps[key] - allocations[key])
            allocations[key] += grant
            progressed += grant
            if allocations[key] >= caps[key] - 1e-9:
                active.remove(key)
        if progressed <= 1e-9:
            break
        remaining -= progressed
    return {key: round(value, 4) for key, value in allocations.items() if value > 0}


def plan_data_chunks(data_size_bytes: int, allocations: dict[str, float], *,
                     chunk_size_bytes: int = 256 * 1024) -> list[dict[str, object]]:
    """Plan integrity-verifiable application chunks across allocated links.

    Actual transport, encryption, acknowledgements, retries and reassembly belong
    to an authenticated endpoint protocol; this function only assigns chunk IDs.
    """
    if data_size_bytes < 0 or chunk_size_bytes <= 0:
        raise ValueError("Data size must be nonnegative and chunk size positive.")
    links = {key: value for key, value in allocations.items() if value > 0}
    if data_size_bytes == 0 or not links:
        return []
    total_weight = sum(links.values())
    current_weight = {key: 0.0 for key in links}
    remaining = data_size_bytes
    chunks = []
    index = 0
    while remaining:
        # Smooth weighted round-robin follows each link's allocated Mbps share.
        for key, weight in links.items():
            current_weight[key] += weight
        link_id = max(current_weight, key=lambda key: (current_weight[key], key))
        current_weight[link_id] -= total_weight
        size = min(chunk_size_bytes, remaining)
        chunks.append({"chunk_id": index, "link_id": link_id, "offset": data_size_bytes - remaining,
                       "size_bytes": size})
        remaining -= size
        index += 1
    return chunks


def connectivity_status(links: Iterable[Link]) -> dict[str, object]:
    """Summarize availability without probing or joining networks."""
    all_links = list(links)
    eligible = eligible_links(all_links)
    return {
        "available": bool(eligible),
        "eligible_link_count": len(eligible),
        "excluded_link_count": len(all_links) - len(eligible),
        "links": [
            {"link_id": link.link_id, "transport": link.transport,
             "quality": link_quality(link), "authorized": link.authorized,
             "enabled": link.enabled, "metered": link.metered}
            for link in all_links
        ],
    }
