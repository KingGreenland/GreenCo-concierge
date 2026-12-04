# Member Accounts and Personal Concierge — Setup and Operational Boundaries

## What is now implemented
- Member registration and sign-in using Argon2id password hashes.
- Opaque random sessions stored as SHA-256 hashes in PostgreSQL; HttpOnly, Secure, SameSite=Strict cookies.
- Private member profiles keyed by server-resolved account UUID. Browser requests never choose a member ID.
- Personal preferences for conversation tone, detail, humor, format, interests, goals, planning, initiative, feedback style and accessibility.
- A member Settings menu provides a master personalization switch and independent switches for conversation settings, each conversation attribute, interests, goals, work-style settings and each accessibility preference. Switching a feature off preserves its saved value; the master switch pauses all personalization.
- Preference updates merge into the existing profile rather than replacing unrelated settings. The Concierge filters saved preferences through the member's switches before applying them to deterministic navigation replies.
- Personal evolution proposals are opt-in (off by default), require explicit member confirmation to prepare and a separate approval to apply. Evolution proposals cannot modify the member's consent/settings switches. Preference versions increment on updates; approval responses include the prior preference snapshot, but a persistent one-click rollback interface is not yet implemented.
- These switches currently govern deterministic Concierge navigation presentation and evolution-proposal eligibility. They do not activate a model-backed personality engine, shared model training, or continuous/background learning.
- Emergency identity/address/access/contact data is encrypted before database storage with Fernet. The emergency page reads only the current signed-in member's profile and pre-fills the name and saved address for human review.
- Saved profile address is not treated as current device location. Fresh GPS coordinates remain a one-time local browser reading and are not sent to GreenCo.
- A member can delete their saved emergency profile or permanently delete their account after re-entering their password. The member can edit preferences and emergency information from the personal portal.
- Each account has a private immutable GreenCo User ID and a separate Concierge ID. The authenticated server session, not a browser-supplied ID, scopes member data.
- A least-privilege free member license is assigned at registration. License permissions govern supported Creator, workspace, business-matrix and secure-reply operations. License grants and status changes are owner-only and require approval evidence; new non-baseline licenses require a versioned agreement and signed-document reference.
- The member portal shows the member's own licenses and attributable commercial activity. Registered member IDs are linked to supported project, business-matrix, Creator artifact/plan and secure Concierge reply records. The commercial ledger also supports idempotent external-sale attribution and 5% preview calculations on the approved eligible base.
- Optional WebAuthn passkeys are implemented. Face ID, Touch ID, fingerprint or device PIN verification occurs in the phone/computer authenticator; GreenCo stores public-key credentials, not biometric templates.

## Required Render configuration
1. Ensure the existing GreenCo PostgreSQL database is connected through `DATABASE_URL`.
2. Generate a Fernet key locally with Python:
   `python -c "from cryptography.fernet import Fernet; print(Fernet.generate_key().decode())"`
3. Add the resulting value as Render environment variable `MEMBER_DATA_ENCRYPTION_KEY`. Treat it as a secret. Do not commit it to GitHub or share it in chat. Back it up securely: losing it makes encrypted emergency profiles unreadable.
4. Deploy only after repository tests pass and the database migration is reviewed. Tables are created idempotently when the member service initializes.

## Current limitations — do not describe as production-complete
- Email ownership verification is not implemented. The email address is currently an account identifier, not proof of ownership. Password reset links depend on recovery-email delivery being configured; one-time backup recovery codes are available after sign-in.
- Passkeys require the exact production `WEBAUTHN_ORIGIN` and `WEBAUTHN_RP_ID` settings and real-browser verification before passwordless login is enabled. Data export and an automated retention schedule for member accounts are not implemented.
- No independent penetration test, privacy/legal review, or formal threat model sign-off.
- No AI model provider is connected to the Concierge command path. Preference adaptation currently changes the deterministic navigation response style only. Interests, goals, humor, feedback style and planning preferences are included in the member-specific personalization context returned with supported Concierge navigation responses. They do not yet drive a model-backed agent, broad recommendations or external tool behavior.
- Evolution proposals are structured preference changes, not autonomous code/model rewrites. All system-code changes remain governed by repository review and deployment controls.
- Emergency information is not monitored. No background sensing, automated 911 call, dispatch, or location transmission is implemented. The page prepares a statement for a human caller and opens the device dialer.
- Member emergency profile encryption requires the environment key. Without it, saving an emergency profile fails closed; account sign-in and preference settings can still work.
- Existing account sessions use a 14-day lifetime. Account recovery is available through configured reset email or one-time backup codes; delivery of reset email is not guaranteed until the provider is configured.
- The member commercial ledger is attribution and commission-preview infrastructure only. It does not charge cards, create invoices, collect GreenCo commission, process refunds/chargebacks or pay vendors. Payment rails and payouts remain disabled.
- Sale attribution helper functions are ready for trusted provider/marketplace integrations, but no live checkout or verified sale feed is connected. Do not treat a preview ledger entry as settled revenue or a debt owed.

## API
- `POST /api/member/register`
- `POST /api/member/login`
- `POST /api/member/logout`
- `GET /api/member/me` (includes private User ID, Concierge ID, own license permissions and commercial activity summary)
- `GET /api/admin/members/{user_id}/commercial` (owner-only)
- `POST /api/admin/members/{user_id}/licenses` (owner-only; requires approval and signed agreement references)
- `PUT /api/admin/members/{user_id}/licenses/{license_id}` (owner-only; status change requires approval reference)
- `GET /api/member/identity`, `GET /api/member/devices`, `GET /api/member/audit`
- WebAuthn passkey enrollment/authentication routes documented in `MEMBER_IDENTITY_AND_PASSKEYS.md`
- `PUT /api/member/preferences`
- `POST /api/member/evolution/proposals`
- `POST /api/member/evolution/approve`
- `PUT /api/member/emergency-profile`

- `DELETE /api/member/emergency-profile`
- `DELETE /api/member/account` (requires current password)

All member-owned data access is scoped using the authenticated server-side session. Do not add routes that trust a client-supplied member identifier.
