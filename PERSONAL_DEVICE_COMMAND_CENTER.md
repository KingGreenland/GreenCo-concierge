# GreenCo Personal Device Command Center

## Product direction

The GreenCo phone experience is the user's portable command center, not a requirement to run the full AI stack locally. On installation it performs a privacy-preserving capability assessment, requests only the operating-system permissions the user chooses, and registers the phone as one authorized endpoint in the user's personal device fleet.

The phone can coordinate work across the user's enrolled Concierge installations on laptops, desktops and tablets. Heavy AI inference, code builds, research, rendering and long-running jobs remain on approved cloud or desktop workers. The phone handles conversation, approvals, status, notifications, device selection and remote-session control.

The user's example use case is to leave a laptop in a hotel room, take the phone to the beach, and continue directing work through the phone while the laptop performs approved tasks.

## Core architecture

1. **Mobile Command Center** — native iOS/Android shell, accessible conversation UI, device fleet view, task board, approvals, notifications and remote-session controls.
2. **Capability Profiler** — asks the OS for supported, non-sensitive capability metadata and user-granted permission state. It records device model class, OS version, available memory/storage bands, CPU/architecture class, battery/power state, network quality and supported features where the OS exposes them. It must not scrape private data or infer permission from mere technical possibility.
3. **Local Concierge Agent** — small background-capable companion where the OS permits it; handles device identity, encrypted connection, task receipt, health heartbeat, local task execution under policy, and reconnect/recovery. Respect iOS background execution limits and Android foreground-service/notification rules.
4. **Personal Device Registry** — tenant-scoped inventory of enrolled devices, capabilities, last-seen state, approved roles, policy version and revocation state. A device is not trusted merely because it shares an account name or network.
5. **Task Orchestrator** — assigns each job to the best authorized endpoint based on required capability, available resources, battery/power preference, network, latency, privacy setting and user priority. Supports pause, resume, retry, cancellation and task handoff.
6. **Secure Relay / Pairing Service** — mutually authenticated, encrypted device-to-device sessions through an outbound-only relay or a separately reviewed direct connection. No open inbound laptop port, generic remote shell or unrestricted LAN discovery.
7. **Desktop Companion** — explicit laptop/desktop installation, device-specific identity, least-privilege agent, isolated task workspaces and a remote desktop adapter. It reports available applications and task capabilities without granting the phone arbitrary operating-system access.
8. **Audit and Recovery** — append-only session/action records, visible active-session indicator, per-device revocation, key rotation, lost-device procedure, remote-session timeout and safe disconnect.

## Resource-aware installation and task placement

- Use native OS APIs and user-visible permission prompts; never root, jailbreak, exploit, bypass sandboxing or silently elevate privileges.
- Inspect only OS-exposed resource metadata. Store coarse capability bands unless exact values are essential and the user consents.
- Offer a local-only mode, cloud-only mode, and hybrid mode where supported.
- Keep the phone app small: UI, device identity, secure transport, capability profile and approvals. Do not bundle model weights or desktop automation runtimes in the phone installer.
- Route memory-heavy builds, CAD, large file transforms and AI inference to a suitable desktop or approved cloud worker.
- Route short, offline-capable tasks to the phone only when battery, thermal, storage and user policy permit.
- Respect low-power mode, thermal throttling, metered data, roaming, background limits and user-defined quiet hours.
- Provide an explicit "prefer laptop while plugged in" policy and "do not use mobile data" option.
- Do not claim that the phone can control every hardware feature. Availability differs by OS, model, vendor and permission scope.

## Remote laptop operation

The laptop companion may offer separately authorized capabilities:
- task execution in an isolated workspace;
- opening a named application and loading an approved project;
- file retrieval or delivery within user-selected directories;
- screen viewing and remote input through a supported OS remote-control framework;
- start, pause, resume and cancel of GreenCo-managed jobs;
- status, resource and error reporting.

The user must enroll the laptop locally, verify a pairing code, approve requested permission scopes, and be able to revoke access from either device. Remote input or screen viewing requires an active, visible session indicator on the laptop and a clear disconnect control. Sensitive actions such as sending messages, deleting files, installing software, changing security settings, purchases, payments, financial trades, production deployment or machine control require their own separate confirmation and policy gate.

The system can be discreet in ordinary use (for example, the user need not remain physically at the laptop or announce their work to bystanders), but it must not provide covert access, hidden surveillance, invisible remote-control sessions, credential capture, persistence against owner removal, or evasion of OS security notices. Every enrolled device owner must be able to see, limit and revoke access.

## Security requirements

- Per-device cryptographic identity and mutual authentication; no shared fleet-wide bearer token.
- Short-lived session credentials, rotation, replay protection, rate limits and revocation propagation.
- End-to-end encryption for remote-control traffic and file transfer.
- Explicit device owner enrollment and per-capability grants; least privilege by default.
- No general-purpose shell or arbitrary command execution in the mobile control API.
- Signed task envelopes with task ID, issuer, target device, permitted operations, expiry, resource budget and cancellation token.
- Server-side authorization on every command; never trust a mobile UI check alone.
- Isolated desktop task workspaces; no production credentials by default.
- User-visible remote session state, action log, and emergency disconnect.
- File transfer allowlists, malware scanning, size limits, content validation and user-selected destinations.
- Device loss: revoke device, invalidate sessions, rotate credentials and retain audit history.
- Offline laptop: queue only safe, bounded tasks; expire stale commands; never replay a consequential action without fresh approval.
- Remote access must not bypass corporate device-management policies, endpoint security, local safety systems or another person's account permissions.

## Platform constraints to validate

### iOS
- Capability inspection and background operation are limited by Apple's public APIs and app lifecycle rules.
- Arbitrary remote desktop control of the iPhone itself is not assumed.
- The phone may control an enrolled desktop through GreenCo's own authorized desktop companion and supported remote-session framework.
- Background tasks and notifications are best-effort subject to OS scheduling and user settings.

### Android
- Capability inspection and background work depend on API level, manufacturer and user-granted permissions.
- Accessibility services are not a general-purpose shortcut; request them only for a clearly described, user-facing accessibility feature and never to bypass consent.
- Persistent work may require a foreground service with a visible notification.
- Device-owner / enterprise-management privileges are not assumed.

### Desktop
- Separate Windows, macOS and Linux adapters are required.
- Screen capture, input control, accessibility, file access and application automation each require OS-specific permission and testing.
- No silent installation, hidden persistence or bypass of endpoint protections.

## Implementation stages and acceptance criteria

### Stage 1 — capability and fleet contracts
- Define device, capability, permission, pairing, task, session, revocation and audit schemas.
- Add validation tests for invalid identity, expired pairing, revoked device, stale task, unauthorized capability and tenant-crossing attempts.
- Keep all execution disabled.

### Stage 2 — mobile shell and capability assessment
- Build minimal iOS and Android shells with an accessible command dashboard.
- Display detected capability bands and permission state before asking for optional permissions.
- Test install size, startup time, memory, battery behavior, accessibility and phone-size layouts on a physical-device matrix.
- User can skip every optional permission and still use cloud-only Concierge.

### Stage 3 — secure device enrollment
- Add QR / short-code pairing, mutual authentication, device registry, heartbeat, key rotation and revoke.
- Test two synthetic accounts and ensure neither can enumerate or control the other's devices.
- No remote input or arbitrary task execution yet.

### Stage 4 — laptop task worker
- Add Windows/macOS/Linux desktop companions with limited task types, isolated workspaces and signed task envelopes.
- Begin with read-only status and safe, reversible GreenCo-managed tasks.
- Verify offline behavior, duplicate delivery, cancellation, retry, stale task expiry and audit receipts.

### Stage 5 — remote viewing and approved input
- Integrate a supported remote desktop framework.
- Require local enrollment, active visible session indicator, user approval and immediate disconnect.
- Test hotel Wi-Fi, phone cellular, captive portals, NAT, weak connections and lost-phone revocation.

### Stage 6 — orchestration and intelligent placement
- Route tasks using resource fit, privacy, battery, network and user policy.
- Add user-selectable preferences for laptop/cloud/phone, plugged-in-only work, Wi-Fi-only transfer and quiet hours.
- Demonstrate handoff and recovery without duplicate consequential actions.

### Stage 7 — security and production pilot
- Independent threat model, penetration test, privacy review, platform policy review and accessibility review.
- Physical-device testing across supported iPhone/Android versions and desktop OS versions.
- No production rollout until all critical findings are resolved and owner explicitly approves.

## Current implementation status

This document records the requested architecture and staged acceptance criteria only. Existing GreenCo source contains browser automation planning, company Concierge federation contracts, central message-queue foundations and device-intent proposals. Those do not constitute a personal device fleet, native mobile app, device enrollment, secure remote desktop, or live remote operation.

No phone permissions have been requested, no device has been enrolled, no laptop has been remotely controlled, and no new background agent or relay has been deployed. The current browser smoke tests are not physical-device tests.

## Release boundary and budget

- Prefer free development tooling and use the existing $300 initial capital ceiling.
- Do not provision paid relay, push-notification, remote-desktop or mobile developer services without explicit owner approval.
- Do not enable remote access on production devices before independent security review and owner approval.
- Keep financial trading, payments, software installation, destructive file actions, security-setting changes and industrial controls outside the default remote-control scope.
