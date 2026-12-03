# Connectivity Boost and Concierge Relay

## Timed Connectivity Boost
The policy controller supports a user-started performance session from 15 seconds
to 30 minutes. A platform adapter captures the current OS state, applies supported
performance preferences, and restores the original state on manual stop, expiry,
or an adapter error. Suggested supported settings include temporarily disabling
OS power-saving for the active network interface and preferring low-latency
available links. The normal multi-link scheduler still enforces user and network
owner bandwidth caps.

**Radio power boundary:** this feature does not override firmware, certified
antenna gain, regulatory EIRP/transmit-power limits, carrier policy, or OS
permissions. It does not promise a stronger physical signal. Any platform
implementation must use documented APIs and only request settings the device
and jurisdiction permit.

## Concierge-to-Concierge relay
The relay scheduler accepts only peers that are authenticated, explicitly opted
in, enabled, within their offer expiry, and within volunteered upload limits.
Metered peers require a separate opt-in. It assigns chunk IDs, offsets and sizes;
it does not transfer payloads.

A production transport must add:
- mutually authenticated peer/device sessions and TLS;
- end-to-end encrypted chunks, integrity hashes and replay protection;
- per-member and per-peer quotas, rate limits and abuse controls;
- acknowledgements, retries, duplicate suppression and verified reassembly;
- peer discovery through a GreenCo-controlled rendezvous service;
- explicit user controls to offer bandwidth, set caps, pause, and revoke access;
- cancellation and cleanup when a peer disconnects or withdraws consent.

Relay participation must never be used to evade an ISP, carrier, workplace,
network-owner restriction, traffic detection, or throttling policy. No password
cracking, hidden access, or unconsented bandwidth sharing is supported.

## Status
The Python boost controller and relay scheduler are policy-layer components with
unit tests. They are not yet wired to a mobile/desktop radio API or a live
encrypted peer transport. Browser-only code and a Render server cannot directly
control a user's antenna or enumerate arbitrary device interfaces. A signed
native client (or platform-specific app) and a GreenCo authenticated relay service
are required before real-world operation.
