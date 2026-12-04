# Member Accounts and Personal Concierge — Setup and Operational Boundaries

## What is now implemented
- Member registration and sign-in using Argon2id password hashes.
- Opaque random sessions stored as SHA-256 hashes in PostgreSQL; HttpOnly, Secure, SameSite=Strict cookies.
- Private member profiles keyed by server-resolved account UUID. Browser requests never choose a member ID.
- Personal preferences for conversation tone, detail, humor, format, interests, goals, planning, initiative, feedback style and accessibility.
- A member Settings menu provides a master personalization switch and independent switches for conversation settings, each conversation attribute, interests, goals, work-style settings and each accessibility preference. Switching a feature off preserves its saved value; the master switch pauses all personalization.
- A separate Feature Access Controls panel provides account-level switches for project workspaces, Business Operations, project uploads, AI project assistance, research connectors, isolated code testing and emergency-profile access. The settings are stored in the member's existing preferences JSON and merged without erasing unrelated preferences.
- The API enforces those switches for project workspace access, business project workspaces, new uploads, AI-assistance requests, new research searches, new isolated code-test jobs and emergency-profile retrieval/storage. Turning off uploads preserves existing files; turning off emergency-profile access hides the encrypted profile from the member API without deleting it. Deletion remains available.
- Each feature control displays its associated license, price/billing basis and activation status. The member API returns the server-owned feature catalog; a browser cannot set prices or mark a paid feature as commercially ready.
- Personalization and connectivity preference switches display their current scope and price status. No charge is configured for saving connectivity preferences; future relay/network services would require separate published terms and approval. Carrier costs remain with the member’s provider.
- No standalone price is published for Personal Project Workspace; access follows the member account plan. Internal Business Operations program development has no separate development fee within agreed subscription limits; commercialization is separate. No per-upload charge or Emergency Profile price is configured or published. Re-enabling an available feature after opting out requires explicit acceptance of that feature’s license version. Existing records are preserved when features are disabled.
- AI Project Assistance, Research Connectors and Isolated Code Testing are locked OFF because their final licenses, prices, usage/compute schedules, provider configuration, customer billing and spending controls are not yet configured. Server-side entitlement checks fail closed even if a client submits an enable request.
- The proposed Create All Needs model has no upfront creation fee. A separate 5% participation applies per qualifying transaction to receipts from a specifically registered GreenCo-created product covered by its own accepted agreement. It is not a share of a member's general income and is not activated by a settings toggle. No collection, payment split or payout is live.
- Paid activation must not be opened until GreenCo publishes the license version, exact price or usage schedule, billing method, cancellation/refund terms, provider costs, spending limits and support contact, then validates payment confirmation and entitlements server-side.
- Connectivity settings also expose separate multi-link, relay-discovery, relay-upload-bandwidth and metered-network switches plus boost-duration and upload-limit preferences. All are OFF by default and are stored as consent preferences only; the current web client does not scan networks, join links, discover peers, route traffic or upload data.
- AI assistance still requires a separate provider-data consent and an enabled model gateway. Research and code testing still require their respective providers/runners. A member switch never activates an unavailable service.
- Payment processing, automatic payouts, autonomous live trading, physical plant control and automatic production deployment are displayed as locked OFF because they require separate platform-level configuration and release approvals. Plant Automation remains a separate company owner/admin setting and enables demand matching/planning only.
- Preference updates merge into the existing profile rather than replacing unrelated settings. The Concierge filters saved preferences through the member's switches before applying them to deterministic navigation replies.
- Personal evolution proposals are opt-in (off by default), require explicit member confirmation to prepare and a separate approval to apply. Evolution proposals cannot modify the member's consent/settings switches. Preference versions increment on updates; approval responses include the prior preference snapshot, but a persistent one-click rollback interface is not yet implemented.
- These switches currently govern deterministic Concierge navigation presentation and evolution-proposal eligibility. They do not activate a model-backed personality engine, shared model training, or continuous/background learning.
- Emergency identity/address/access/contact data is encrypted before database storage with Fernet. The emergency page reads only the current signed-in member's profile and pre-fills the name and saved address for human review.
- Saved profile address is not treated as current device location. Fresh GPS coordinates remain a one-time local browser reading and are not sent to GreenCo.
- A member can delete their saved emergency profile or permanently delete their account after re-entering their password. The member can edit preferences and emergency information from the personal portal.

## Required Render configuration
1. Ensure the existing GreenCo PostgreSQL database is connected through `DATABASE_URL`.
2. Generate a Fernet key locally with Python:
   `python -c "from cryptography.fernet import Fernet; print(Fernet.generate_key().decode())"`
3. Add the resulting value as Render environment variable `MEMBER_DATA_ENCRYPTION_KEY`. Treat it as a secret. Do not commit it to GitHub or share it in chat. Back it up securely: losing it makes encrypted emergency profiles unreadable.
4. Deploy only after repository tests pass and the database migration is reviewed. Tables are created idempotently when the member service initializes.

## Current limitations — do not describe as production-complete
- Email ownership verification and password reset/recovery are not implemented. The email address is currently an account identifier, not proof of ownership.
- No MFA/passkeys, data export, or automated retention schedule for member accounts yet.
- No independent penetration test, privacy/legal review, or formal threat model sign-off.
- No AI model provider is connected to the Concierge command path. Preference adaptation currently changes the deterministic navigation response style only. Interests, goals, humor, feedback style and planning preferences are included in the member-specific personalization context returned with supported Concierge navigation responses. They do not yet drive a model-backed agent, broad recommendations or external tool behavior.
- Evolution proposals are structured preference changes, not autonomous code/model rewrites. All system-code changes remain governed by repository review and deployment controls.
- Emergency information is not monitored. No background sensing, automated 911 call, dispatch, or location transmission is implemented. The page prepares a statement for a human caller and opens the device dialer.
- Member emergency profile encryption requires the environment key. Without it, saving an emergency profile fails closed; account sign-in and preference settings can still work.
- Existing account sessions use a 14-day lifetime. There is no self-service password reset; members who forget their password cannot currently recover the account through the website.

## API
- `POST /api/member/register`
- `POST /api/member/login`
- `POST /api/member/logout`
- `GET /api/member/me`
- `PUT /api/member/preferences`
- `POST /api/member/evolution/proposals`
- `POST /api/member/evolution/approve`
- `PUT /api/member/emergency-profile`

- `DELETE /api/member/emergency-profile`
- `DELETE /api/member/account` (requires current password)

All member-owned data access is scoped using the authenticated server-side session. Do not add routes that trust a client-supplied member identifier.
