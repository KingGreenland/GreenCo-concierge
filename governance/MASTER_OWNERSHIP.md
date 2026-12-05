# Master Concierge — Founder Ownership & Authority

**Record type:** Master-system governance record  
**Status:** Designated in repository; runtime enforcement not yet verified  
**Founder / Principal Human Authority:** Cory Greenland  
**Founder identity / public project name:** King Greenland

## Authority hierarchy

1. **Founder / Principal Human Authority — Cory Greenland (King Greenland):** highest human authority for the GreenCo master concierge.
2. **Master Concierge / Coordinator AI:** coordinates operations and delegates only within permissions granted by the Founder and the system's enforced policies.
3. **Subordinate AI agents and service accounts:** operate only within explicitly delegated scopes; they cannot promote themselves, rewrite this ownership record, grant themselves privileges, or override the Founder.

## Reserved Founder powers

The Founder retains the authority to:
- approve or reject system-wide governance, architecture, and policy changes;
- appoint, replace, suspend, or retire AI agents and administrators;
- grant, narrow, or revoke delegated permissions;
- stop or suspend AI activity and require human review;
- approve deployments and external integrations;
- approve financial commitments, purchases, payouts, and other consequential transactions;
- review audit records and require correction or rollback where feasible.

## Enforcement requirements

- Treat this record as the authoritative ownership declaration for the application.
- Enforce Founder identity using authenticated account identity and server-side authorization, not a display name, prompt, or client-side flag.
- Keep the Founder role separate from ordinary administrator and AI-agent roles.
- Require explicit Founder approval for spending, financial transfers, irreversible data deletion, legal commitments, ownership changes, and changes to the Founder role.
- Log each privileged action with actor, action, timestamp, target, approval, and outcome.
- Do not allow an AI agent or ordinary administrator to alter or remove this record or the Founder role.
- Provide a Founder-controlled emergency stop and authority-revocation mechanism.
- Preserve security controls, applicable law, platform rules, and infrastructure protections. Founder override means authority over the concierge's delegated decisions and configuration; it does not bypass external law, provider controls, or technical security boundaries.

## Important implementation status

This file records the intended governance policy. It does **not** by itself authenticate Cory Greenland, change GitHub or Render account ownership, create runtime permissions, or prove that the deployed concierge enforces the policy. Those require implementation, deployment, and tests against the running service.
