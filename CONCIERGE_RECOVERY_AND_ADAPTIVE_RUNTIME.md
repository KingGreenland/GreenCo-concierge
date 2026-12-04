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
- Restore inspection is staged first. After a second explicit confirmation and password check, the apply endpoint can restore supported profile preferences only. It does not overwrite identity, reactivate licenses, restore commercial/payment records, or activate a device.
- The member portal provides a button to generate and download the encrypted archive, plus archive inspection and explicit profile-preference restore controls.
- A cloud storage adapter contract is provided, but no provider is connected; the member downloads the archive and then saves it to their chosen cloud drive manually.

## Integration functions
- create_package(user_id, concierge_id, state, recovery_secret)
- quarterly_snapshot_due(last_snapshot_at)
- assess_device(device_profile)
- plan_execution(device_profile, workloads)
- restore_package(package, recovery_secret, expected_user_id, device_confirmed, device_profile, workloads)
- POST /api/member/recovery/restore/apply — applies only supported profile preferences after explicit confirmation and password re-check

## Release limitations
- The current member export includes profile/preferences, identity summary, license records and the latest 100 commercial attribution events. It does not include every project file, generated artifact, secure message history, database dump or hosted AI model.
- Quarterly due detection is implemented; automatic scheduled delivery is not active until a customer cloud provider and scheduler are configured.
- The current inspection endpoint requires an authenticated member session and a current-password re-check. This is an initial step-up check, not yet a cryptographic device-bound passkey assertion; add that before production recovery is enabled.
- Browser RAM and storage measurements are estimates for planning only. They must not be treated as guaranteed available system resources.
- Recovery of a deleted account needs a separately verified account-recreation and identity-rebinding flow. This module refuses to bind an archive to a different User ID.
- Cloud execution requires a provisioned, authorized runtime and cost controls. The planner does not provision paid resources or start jobs.
- No recovery archive contains payment credentials, payment tokens, passkey private keys or biometric samples.

## Tests
Run: python -m unittest tests.test_concierge_recovery -v

Tests do not deploy, connect cloud storage, start paid resources or restore live customer accounts.


## Cloud-storage discovery design (approved direction, implementation pending)
- During setup, the Concierge should discover storage destinations exposed by the device's operating system and installed cloud-storage integrations, rather than requiring the member to select Google Drive, OneDrive, iCloud Drive or another provider in advance.
- Use the native document/file picker or provider authorization flow. A provider may be suggested when the operating system exposes it as an available signed-in location, but the member must explicitly select the destination and approve access before any archive is written.
- Do not enumerate or inspect photo libraries, unrelated files, account contents, contacts, location history or general phone activity to identify a provider. The picker should grant access only to the selected folder/file destination.
- Persist the provider type and an opaque provider/folder reference only after authorization; do not store cloud passwords or reuse the phone's unrelated app credentials. Let the member review, replace or revoke the destination at any time.
- If no authorized provider is exposed, offer a local download/export fallback and let the member connect a provider later. Never silently upload or assume that a signed-in phone account grants GreenCo permission.
- Platform support must be implemented separately for iOS, Android and desktop/web. Browser-only code cannot reliably enumerate every signed-in phone account; the operating system picker is the portable permission boundary.
- Quarterly archive delivery remains inactive until provider authorization, refresh-token handling (where applicable), scheduler configuration, retry/notification behavior and end-to-end tests are complete.


## First-time cloud authorization and rolling archive retention (approved requirements)
- When the first recovery ZIP is ready for delivery, prompt the member to sign in to the selected cloud provider through its official authorization flow (OAuth/system provider picker as supported). Do not ask the member to give GreenCo their cloud password.
- Request only the minimum permissions needed to create, list and delete GreenCo recovery archives in the selected app folder. Prefer provider app-folder scopes or a dedicated GreenCo Recovery folder; do not request broad drive access when a narrower scope is available.
- After the member grants access, retain the provider's revocable authorization securely (encrypt refresh tokens at rest; never place tokens in ZIP archives, browser storage, logs or client-visible responses). Reuse the authorization for subsequent scheduled uploads until it expires, is revoked, or the provider requires re-consent.
- If authorization expires, is revoked, or upload permission fails, pause automatic delivery and ask the member to reconnect. Never fall back to silently uploading elsewhere.
- Retain the two newest successfully uploaded and verified GreenCo recovery ZIP archives per member/device recovery stream. Upload the new archive, verify provider confirmation and file integrity/metadata, then delete only older GreenCo-generated recovery archives beyond the newest two.
- Never delete an older valid archive before the new upload has been confirmed successful. If upload or verification fails, preserve existing archives and report the failure.
- Deletion must be limited to files created and tracked by this Concierge in its dedicated recovery folder (using provider file IDs and ownership metadata); never delete user photos, documents, folders or unrelated cloud files. Where provider APIs offer trash rather than permanent deletion, use the provider's documented safe deletion behavior and disclose it in the UI.
- Show the member the destination, last successful upload, retained archive count, and any deletion/authorization failure. Provide a disconnect/revoke control and a manual download fallback.
- These are requirements only until provider adapters, encrypted token storage, scheduler, upload verification, retention cleanup and cross-provider tests are implemented. No automatic cloud access or deletion is active yet.
