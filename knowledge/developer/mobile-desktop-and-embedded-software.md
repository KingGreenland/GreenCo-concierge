# Mobile, Desktop, and Embedded Software

**Volume:** K-018  
**Type:** Original GreenCo-authored engineering curriculum  
**Version:** 1.0  
**Audience:** Program Creation, Creator, Engineering, and all agents

## Platform differences
Mobile, desktop, and embedded systems differ in input methods, lifecycle, permissions, hardware access, resource limits, distribution, and update mechanisms. Choose architecture based on the target platform and the user's actual workflow. Do not assume a desktop browser capability exists on a phone.

## Mobile applications
Account for app lifecycle transitions, background execution limits, offline behavior, battery use, screen sizes, accessibility, permission prompts, secure local storage, and platform review requirements. Request microphone, camera, location, or file access only when needed and explain the purpose.

## Desktop applications
Plan installation, updates, code signing, filesystem permissions, window management, accessibility, crash reporting, and uninstall behavior. Keep user data separate from application binaries. Make backups and data export understandable.

## Embedded and device software
Respect processor, memory, power, thermal, timing, and connectivity constraints. Use defensive input validation, watchdogs, safe startup states, signed updates, rollback protection, and hardware-in-the-loop testing where appropriate. Fail safely when sensors or communication links are unavailable.

## Human-machine interfaces
Physical controls and digital interfaces should communicate state clearly. Prevent accidental activation of hazardous actions. Use interlocks, confirmations, emergency-stop mechanisms, and independent safety systems where consequences could be physical.

## Testing
Test on supported devices and operating-system versions. Include offline, low-battery, interrupted-update, permission-denied, sensor-failure, and recovery cases. Simulators are useful but do not replace hardware validation for device-dependent behavior.

## Required exercises
- Design a consent-based mobile voice feature.
- Plan safe firmware update and rollback.
- Identify privacy risks in local device storage.
- Create a test matrix for multiple screen sizes.
- Explain why a simulator cannot prove hardware safety.

## Integrity
Do not claim device compatibility without tests on representative hardware. Do not control physical equipment from an unverified software agent.
