# GreenCo member identity and passkeys

## Identity model
- The existing immutable `member_accounts.member_id` UUID is the canonical private GreenCo User ID. It is not a username and should not be exposed in public URLs or customer-facing content.
- Each member receives a separate `concierge_id` in `member_identity_registry`. The mapping is one-to-one and tenant scoped.
- Existing member-owned business, project, profile and artifact records continue to use the authenticated member UUID. Never accept a member ID supplied by the browser as authority; resolve it from the signed HttpOnly member session.
- Public creator/business identities must remain separate from the private User ID.

## Audit and licensing associations
`member_identity_events` is a per-member event ledger designed for server-side append-oriented auditing for signup, login, profile updates, license assignment/change/revocation, authorized/denied activities, passkey lifecycle, creations and business transaction associations. Call `member_identity.record_event(member_id, ...)` from trusted server-side workflows. Never accept license or transaction events directly from an unauthenticated browser. Event details are bounded JSON and must not contain passwords, tokens, payment secrets, biometric material or unnecessary personal data.

## Passwordless sign-in
The implementation uses WebAuthn passkeys. A phone/computer's operating system may ask for Face ID, Touch ID, fingerprint, device PIN or another supported local user-verification method. The biometric comparison happens locally in the authenticator. GreenCo stores only the public credential, counter, transport metadata and a one-way credential fingerprint; it does not receive or store facial images, fingerprints or biometric templates.

Required Render environment settings:
- `WEBAUTHN_ORIGIN`: exact HTTPS site origin, e.g. `https://your-approved-domain.example` (no path).
- `WEBAUTHN_RP_ID`: hostname for that origin, e.g. `your-approved-domain.example`.

Do not configure these to a guessed hostname. The origin and RP ID must match the actual deployed site and HTTPS certificate. Passkey sign-in remains unavailable until configured. Existing password login and recovery remain available.

## API
- `GET /api/member/identity`: signed-in member identity and enrolled passkeys.
- `GET /api/member/devices`: signed-in member's passkey devices.
- `GET /api/member/audit`: recent identity audit events.
- `POST /api/member/passkeys/register/options` and `.../register/verify`: authenticated enrollment.
- `POST /api/member/passkeys/login/options` and `.../login/verify`: passwordless sign-in.
- `DELETE /api/member/passkeys/{credential_fingerprint}`: revoke one enrolled passkey.

## Security and release boundaries
- A passkey proves control of an enrolled device authenticator and performs optional biometric/PIN verification locally. It does not verify ownership of a phone number. SMS/voice one-time-code phone verification is not implemented and must be added only with an approved provider and anti-abuse controls.
- WebAuthn challenges are random, single-use and expire after five minutes.
- User verification is required for both enrollment and authentication.
- Passkeys are scoped to the signed-in member. A browser-supplied user ID is never trusted.
- Device records are revocable; loss of a phone does not transfer account ownership.
- Passkeys do not replace step-up checks for payouts, ownership transfers, licensing changes or other high-impact actions.
- No passkey credentials or biometric samples are copied between users.
- Do not enable passwordless sign-in until production HTTPS origin settings are confirmed and tests pass on the actual supported browsers.
- This change does not enable payment processing, remote device control or automatic sharing of device resources.
