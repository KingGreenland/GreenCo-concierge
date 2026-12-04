"""Explainable, consent-aware connectivity recommendation generation.

Inputs are device-reported observations from an authorized client or a member's
manual estimate. This module does not scan networks or change device settings.
Every recommendation is a proposal; the member must approve it separately.
"""
from __future__ import annotations

from typing import Any

from piggyback_connectivity import Link, link_quality


def _bounded_number(value: Any, name: str, low: float, high: float) -> float:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise ValueError(name + " must be numeric.")
    if not low <= float(value) <= high:
        raise ValueError(name + " is outside the permitted range.")
    return float(value)


def build_connectivity_recommendations(
    observations: dict[str, Any],
    *,
    suggestions_enabled: bool,
    current_connectivity: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Return a validated preference patch and human-readable reasons."""
    if suggestions_enabled is not True:
        raise PermissionError("Enable connectivity suggestions in your Concierge settings first.")
    if not isinstance(observations, dict):
        raise ValueError("Connectivity observations must be an object.")
    raw_links = observations.get("links", [])
    if not isinstance(raw_links, list) or not 1 <= len(raw_links) <= 4:
        raise ValueError("Provide between one and four authorized connection observations.")

    links = []
    for index, raw in enumerate(raw_links):
        if not isinstance(raw, dict):
            raise ValueError("Each connection observation must be an object.")
        if raw.get("authorized") is not True or raw.get("enabled") is not True:
            raise PermissionError("Only enabled, authorized connections can be evaluated.")
        transport = raw.get("transport")
        if transport not in {"wifi", "cellular", "ethernet"}:
            raise ValueError("Unsupported connection type.")
        signal = raw.get("signal_dbm")
        latency = raw.get("latency_ms")
        loss = raw.get("packet_loss_pct", 0)
        if signal is not None:
            signal = _bounded_number(signal, "signal_dbm", -120, -20)
        if latency is not None:
            latency = _bounded_number(latency, "latency_ms", 0, 10000)
        loss = _bounded_number(loss, "packet_loss_pct", 0, 100)
        links.append(Link(
            link_id="member-link-" + str(index),
            transport=transport,
            authorized=True,
            enabled=True,
            signal_dbm=signal,
            latency_ms=latency,
            packet_loss_pct=loss,
            available_mbps=raw.get("available_mbps"),
            owner_limit_mbps=raw.get("owner_limit_mbps"),
            metered=raw.get("metered") is True,
        ))

    scores = [link_quality(link) for link in links]
    weakest = min(scores)
    current = current_connectivity or {}
    patch: dict[str, Any] = {}
    suggestions: list[dict[str, str]] = []

    if weakest < 0.48 and not current.get("boost_enabled", False):
        patch.update({"boost_duration_seconds": 300})
        suggestions.append({
            "id": "timed-boost",
            "title": "Try a five-minute Connectivity Boost",
            "reason": "The reported connection quality is weak. A supported device performance profile may help stability, but cannot increase certified radio output.",
        })

    if len(links) > 1 and not current.get("multi_link_enabled", False):
        patch["multi_link_enabled"] = True
        suggestions.append({
            "id": "multi-link",
            "title": "Use multiple authorized connections",
            "reason": "More than one enabled, authorized connection is available for adaptive traffic allocation.",
        })

    if observations.get("large_update_pending") is True and not current.get("relay_discovery_enabled", False):
        patch["relay_discovery_enabled"] = True
        suggestions.append({
            "id": "peer-relay-discovery",
            "title": "Look for consenting Concierge relay peers",
            "reason": "A large update may benefit from chunked transfer if authenticated peers are available and have opted in.",
        })

    if not suggestions:
        suggestions.append({
            "id": "maintain-current",
            "title": "Keep current connectivity settings",
            "reason": "The supplied observations do not justify a settings change at this time.",
        })

    return {
        "observed_link_count": len(links),
        "quality_scores": scores,
        "weakest_quality": weakest,
        "suggestions": suggestions,
        "preference_patch": patch,
        "requires_member_approval": True,
        "enables_peer_upload_sharing": False,
    }
