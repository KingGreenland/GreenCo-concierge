# Adaptive Local Extension Manager

**Implementation branch:** `feature/runtime-artifact-release-validation`  
**Status:** Coded; exact-head CI and browser tests pending; not deployed.

## Purpose

The Extension Manager at `/extensions` lets each device enable bundled local feature modules according to the resource profile exposed by its browser. Phones remain lightweight. More capable tablets and computers can enable richer local tools. Heavy AI reasoning, movie rendering and large creation workloads remain with the Master Concierge, an approved cloud worker or an enrolled desktop worker; the mobile browser is not expected to run the entire master program.

## Capability detection

- `navigator.deviceMemory` is used only when the browser exposes its approximate device-memory class.
- `navigator.hardwareConcurrency` is displayed as logical processor threads and is used as a conservative secondary gate.
- `navigator.storage.estimate()` is displayed as browser storage quota; it is not confused with RAM.
- Network type/effective type is shown only when exposed.
- Capability assessment and feature preferences stay in the browser. No device fingerprint, telemetry or capability upload is added.
- Browsers that hide memory information (including some mobile Safari versions) receive the conservative lightweight profile. The screen explains the limitation rather than guessing.
- Device memory is an approximate capacity class, not a measure of currently free RAM. Operating-system pressure and concurrent apps can still limit performance.

## Bundled feature tiers

| Feature | Minimum reported memory class | Local behavior |
|---|---:|---|
| Quick Notes | Conservative / unknown | Saves a note in browser local storage |
| File Integrity Check | Conservative / unknown | Calculates SHA-256 for a selected file (25 MB cap) |
| Text & Code Preview | 2 GB | Reads selected text/source files locally (2 MB cap) |
| Image Preview | 4 GB | Previews one selected image locally (12 MB cap) |
| Batch Image Preview | 8 GB | Creates up to eight local thumbnails (5 MB each) |

Each feature can be switched off and the choice is stored in local storage. Features above the detected tier are locked. The page does not download or execute third-party extension packages or arbitrary scripts.

## Security and privacy boundaries

- Files and notes are processed locally by the browser; this page does not upload them.
- Local storage is not encrypted storage and can be cleared by the browser or operating system. Do not store passwords, API keys or confidential customer files here.
- Object URLs for image previews are revoked when replaced.
- File preview limits bound memory use; SHA-256 processing is capped.
- No remote control, device pairing, privileged OS access or arbitrary native extension installation is granted.
- Local feature activation is not a claim that server-side or cloud integrations are configured.

## Next stages

1. Verify exact-head Python regression, browser smoke and CodeQL workflows.
2. Test on real iOS Safari, Android Chrome, Windows/macOS browsers and low-memory hardware.
3. Add installable signed extension packages only after a trusted manifest, publisher signature verification, permission review, sandboxing, update/rollback and revocation design are implemented.
4. Connect resource-aware job placement to the Master Concierge only after device enrollment, secure task envelopes, user-visible sessions and per-task authorization are complete.
5. Add user-selected resource caps and battery/thermal-aware throttling where supported by public platform APIs.

No native application, service worker, signed extension package, local AI model, movie renderer or remote device agent is included in this increment.
