# Concierge Recovery and Adaptive Runtime

## Purpose
Portable recovery archives for a member's assigned Concierge, plus resource-aware execution planning for replacement devices.

## Implemented in this add-on
- A snapshot becomes due after 90 days.
- The archive is a ZIP containing a manifest and sanitized state, encrypted as a whole with Fernet using a random salt and scrypt-derived key.
- The recovery secret is supplied by the member and is never stored by GreenCo. The member must store it separately from the archive. Losing both makes recovery impossible.
- Authenticated encryption and a state SHA-256 manifest detect tampering and corruption.
- Restore is bound to the expected member User ID and requires an affirmative device-confirmation result from the caller.
- Passwords, sessions, tokens, API keys, private keys, payment details, passkey credentials and biometric templates are excluded recursively.
- Device assessment uses available RAM, free storage, logical CPU cores and network availability. Workloads are assigned local, cloud or deferred execution.
- Restore is staged only. It does not overwrite a live profile, reactivate licenses, restore payment credentials, or activate a device.
- A cloud storage adapter contract is provided, but no provider is connected.

## Integration functions
- create_package(user_id, concierge_id, state, recovery_secret)
- quarterly_snapshot_due(last_snapshot_at)
- assess_device(device_profile)
- plan_execution(device_profile, workloads)
- restore_package(package, recovery_secret, expected_user_id, device_confirmed, device_profile, workloads)

## Release limitations
- The first integration can export only state explicitly supplied by its caller. It is not a database dump or a complete copy of a hosted AI model.
- Quarterly due detection is implemented; automatic scheduled delivery is not active until a customer cloud provider and scheduler are configured.
- A live device-confirmation adapter must be wired to an authenticated session plus step-up authentication/passkey verification before production recovery is enabled.
- Recovery of a deleted account needs a separately verified account-recreation and identity-rebinding flow. This module refuses to bind an archive to a different User ID.
- Cloud execution requires a provisioned, authorized runtime and cost controls. The planner does not provision paid resources or start jobs.
- No recovery archive contains payment credentials, payment tokens, passkey private keys or biometric samples.

## Tests
Run: python -m unittest tests.test_concierge_recovery -v

Tests do not deploy, connect cloud storage, start paid resources or restore live customer accounts.
