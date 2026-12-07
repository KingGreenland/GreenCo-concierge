# Founder Authority Runtime Contract

Founder: Cory Greenland (King Greenland)

## Authentication
Set the Render secret `FOUNDER_EMAIL` to the exact verified Google account email belonging to the Founder. The email must also be present in `OWNER_EMAILS`. The existing Google OIDC flow verifies the identity; the Founder role is then checked server-side. Never authorize by display name, request body, browser storage, or AI prompt.

## Runtime endpoints
- `GET /api/founder/authority`: authenticated Founder-only status and recent audit commands.
- `POST /api/founder/override`: Founder-only command submission. Supported commands: `pause`, `resume`, `stop`, `restart`, `revoke_permissions`, `grant_scope`, `override_decision`. Required JSON fields: `command`, `target`, `reason`; optional `scope`.

## Safety and authority
Founder commands are authenticated and stored in PostgreSQL with an audit event. Commands require a durable audit database. AI agents cannot authorize or impersonate the Founder. This authority does not bypass authentication, provider controls, law, or platform safeguards.

## Deployment prerequisites and current limitation
Configure `FOUNDER_EMAIL` in Render to the Founder's exact verified Google email; ensure it is also in `OWNER_EMAILS`. Do not guess or derive this email from the public name. The API currently records commands as `pending_runtime`; no live agent registry/command consumer exists in this repository yet. Therefore it provides a protected Founder command queue and audit trail, not yet an operational ability to pause/resume/stop agents. Connect a runtime worker and test end-to-end before claiming execution.