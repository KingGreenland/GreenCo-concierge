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

## Personal connectivity suggestions
Members can opt in to connectivity recommendations in their own Concierge settings.
The authenticated `POST /api/member/connectivity/suggestions` endpoint accepts
bounded observations for one to four already-enabled, authorized links and
whether a large update is pending. It returns explainable recommendations and,
when a setting change is useful, stores a versioned member proposal using the
existing approval/rollback mechanism. The member must approve the proposal;
suggestion generation does not apply changes.

The member portal currently supports manual connection estimates. Automatic
telemetry requires the future native client. Suggestions can recommend a timed
boost, multi-link scheduling, or discovery of consenting relay peers. A
recommendation to discover relay peers does not grant permission for this
member's device to upload data for others; peer upload participation is a
separate explicit opt-in and per-session consent.

## Verbal and written activation
The stateless `POST /api/concierge/command` endpoint recognizes typed commands and
speech-to-text transcripts containing the phrase **Piggyback**:

- `Activate Piggyback` starts a requested five-minute session.
- `Activate Piggyback for 10 minutes` requests a ten-minute session.
- `Stop Piggyback` requests session shutdown and settings restoration.

Durations are bounded to 15 seconds through 30 minutes. The command parser
returns a structured client action; it does not itself control device radios.
The native device client must verify available authorized links and report
successful activation before the feature can be described as active. Voice
support here means the concierge accepts a speech-to-text transcript; live
microphone capture and native-device control are separate client integrations.