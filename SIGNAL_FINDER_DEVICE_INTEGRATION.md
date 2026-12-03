# GreenCo Signal Finder and Device Interaction Layer

## Goal
Allow the concierge to understand natural-language requests involving household and connected devices, translate them into bounded intents, and eventually communicate through approved device/service adapters.

## Intended domains
- Television and media playback
- Alarms, reminders, and timers
- Appliance status and limited safe controls
- Home-condition monitoring: air quality, temperature, humidity, water leaks, smoke, and carbon monoxide
- Security-system event notifications
- Other user-authorized devices such as lights, thermostats, and garage systems

## Conversion architecture
1. **Conversation intake:** capture the user's plain-language request and relevant context.
2. **Signal finder:** classify device/system, requested outcome, target room/device, time/recurrence, and urgency.
3. **Capability registry:** verify that the target device exists, is owned/authorized, online, and supports the requested operation.
4. **Policy and safety gate:** reject unsupported or unsafe actions; enforce per-device allowlists and confirmation requirements.
5. **Adapter:** translate the approved intent into the vendor/device protocol (for example, a supported local home-automation bridge or official vendor API).
6. **Execution receipt:** return device-reported outcome, timestamp, and any failure; never claim success from intent recognition alone.
7. **Monitoring and alerts:** use authenticated event subscriptions, freshness checks, notification preferences, and delivery acknowledgements.

The language-conversion module must never be allowed to bypass the capability registry, policy gate, authentication, or confirmation layer. The code AI can help write and test adapters, but generated code must run in an isolated test environment and pass security, permission, and safety reviews before connection to real devices.

## Safety and privacy boundaries
- No device discovery or network scanning is implemented by this module.
- No live device adapter, sensor feed, monitoring, notification, or actuation is connected.
- Remote stove/oven ignition or turn-on is prohibited. Any future appliance controls require manufacturer-supported safety interlocks; no bypassing safety mechanisms.
- Security-system disarm, disable, or bypass is not offered through this general-purpose layer. Event alerting must not weaken the security system.
- Smoke and carbon-monoxide monitoring must never replace certified local alarms or emergency services.
- Home-health data is sensitive household information: minimize collection, encrypt it, restrict access, set retention periods, and let the resident control sharing.
- High-impact actions require explicit confirmation, verified device identity, and a final server-side authorization check.
- Critical alerts should be delivered through redundant, user-configured channels when a supported integration exists. Do not claim emergency-grade reliability without independent testing and service agreements.

## Current implementation
The code currently detects common device requests and translates them into typed intent proposals with plain-language explanations. It routes these requests through the concierge API. It does not connect to devices, execute commands, set alarms, play media, monitor homes, or send alerts. Unsupported or unsafe requests are blocked or described as unavailable.

## Next integration stages
1. Define member-owned device registry, device capabilities, and per-device permissions.
2. Select an official, documented integration bridge only after the user approves the provider and any cost/account requirement.
3. Build read-only device status and event ingestion first.
4. Add TV playback and alarm scheduling through approved vendor adapters, with confirmations and execution receipts.
5. Add home-condition and security event alerting with freshness, offline detection, notification acknowledgement, and failure escalation.
6. Review appliance control separately; keep remote ignition disabled.
7. Add isolated adapter tests, threat modeling, audit logs, rollback, and explicit owner activation before any live device control.


## Structured command conversion now included
The concierge API now attaches a versioned `greenco.device-command.v1` proposal to recognized device requests. The proposal identifies device class, operation, optional target/time hints, authorization and capability-check state, confirmation requirement, policy disposition, execution state, and result-receipt placeholder. All proposals explicitly remain non-executing; authorization and device identity are not treated as verified. This gives future AI-written adapters a stable contract to implement and test against without allowing generated language conversion code to issue device commands directly.
