# Individual Concierge Evolution and Member Emergency Profiles

## 1. Personal evolution engine
`concierge_evolution.py` validates explicit member preferences for conversation style, interests, goals, work style, and accessibility. It turns member-confirmed feedback into a proposal, requires a second explicit approval before applying it, increments a profile version, and retains the previous preferences for rollback. It does not infer sensitive traits, change security permissions, or write shared training data.

The current module is a tested policy/logic layer. Durable profile storage, authenticated member sessions, and app UI wiring are separate integration steps because the current application has owner/admin authentication only.

## 2. Member-specific emergency profile
`member_emergency_profile.py` validates a verified member subject, explicit consent, saved identity/address/access details, and optional callback/emergency-contact information. It composes a dispatcher detail object scoped to the authenticated member. Saved address and fresh one-time device coordinates remain separate; coordinates are never labelled as a verified street address. It never places calls or claims dispatch.

The module deliberately accepts `member_subject` only as a server-authenticated identity argument. A client must never choose another member's subject. It is not yet connected to a general member authentication system, encrypted persistent profile store, or emergency page. Those must be added before production use.

## Security and deployment status
- Existing Google OIDC is owner/admin-only; it is not member login.
- No public endpoint is added that trusts a client-supplied member ID.
- No emergency profile data is persisted by these modules.
- No automatic background location, emergency calling, or dispatch is implemented.
- Both modules are deterministic application logic and require full repository tests, security review, member-auth integration, storage encryption/key management, tenant-isolation tests, and UI integration before production use.
