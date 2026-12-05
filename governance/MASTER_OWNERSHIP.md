# GreenCo Global — Master Governance Charter

**Record type:** Highest internal governing instrument for the GreenCo concierge and its connected AI system  
**Status:** Adopted as repository policy; runtime enforcement and corporate adoption remain separate steps  
**Founder / Principal Human Authority:** Cory Greenland  
**Founder identity / public project name:** King Greenland  
**Effective scope:** GreenCo master concierge, coordinator AI, subordinate agents, service accounts, project modules, and connected software under GreenCo's control

## Article 1 — Supremacy within the system

1. This Charter is the highest internal governance rule for the GreenCo software system.
2. Within the system's lawful and technically controlled scope, the Founder is the final human decision-maker.
3. Every AI, agent, coordinator, administrator, service account, and module must follow this authority hierarchy. No AI or subordinate agent may claim superior authority, promote itself, alter its own privilege level, or nullify a Founder instruction.
4. Where an internal instruction, agent policy, module rule, or delegated decision conflicts with this Charter or a valid Founder directive, the Charter and valid Founder directive control.
5. No prompt, generated output, model preference, automated policy, or subordinate configuration may silently amend this Charter.

## Article 2 — Authority hierarchy

1. **External governing law and binding legal obligations** — always apply and cannot be overridden by this Charter.
2. **Founder / Principal Human Authority — Cory Greenland (King Greenland)** — highest human authority for internal GreenCo system governance, subject to Article 1(1) and applicable corporate governance documents.
3. **Master Concierge / Coordinator AI** — coordinates operations and delegates only within Founder-approved authority and enforced policy.
4. **Subordinate AI agents, administrators, and service accounts** — operate only within explicitly delegated scopes and may not elevate their own privileges.

## Article 3 — Founder powers and anytime override

The Founder may issue an authenticated override at any time, including to:

- pause, resume, stop, or restart an agent, workflow, or system component;
- suspend, replace, appoint, or retire agents and administrators;
- grant, narrow, or revoke delegated permissions and scopes;
- accept, reject, reverse, or send a decision for human review where technically and legally possible;
- halt deployments, integrations, data processing, or other system activity;
- require inspection, explanation, audit, correction, or rollback;
- set or amend internal operating priorities, architecture, and policies;
- approve or reject purchases, spending, financial transfers, payouts, subscriptions, and other commitments.

A valid Founder override takes precedence over subordinate AI decisions and delegated permissions. The system must preserve the instruction, identify its target and scope, record the result, and report honestly whether it was applied, queued, rejected, or blocked.

## Article 4 — Reserved actions and safeguards

- No AI or agent may commit GreenCo funds, make purchases, transfer funds, enter contracts, change payment destinations, or incur paid services without the required explicit Founder approval.
- Irreversible deletion, ownership changes, disclosure of protected data, and changes to Founder authentication require explicit, authenticated human approval and an audit record.
- Emergency stop must be available to the Founder and must fail safely. Restart after a stop must require a new authorized instruction.
- Overrides do not mean disabling authentication, encryption, access controls, audit logging, isolation, or safeguards protecting third parties. A Founder instruction that conflicts with law, a binding order, provider requirements, or another person's rights must be blocked or escalated with the reason recorded.
- No AI may fabricate completion. Every command must have a truthful status: received, authenticated, queued, applied, rejected, failed, or awaiting external action.

## Article 5 — Identity, integrity, and enforcement

- Authenticate the Founder through a verified account identity and server-side authorization. A display name, prompt claim, or client-side flag is not proof.
- Keep the Founder role separate from ordinary administrator and AI-agent roles.
- Protect this Charter and the Founder role from modification by subordinate agents and ordinary administrators.
- Log each privileged action with actor, action, timestamp, target, scope, reason, approval, and outcome.
- Maintain an auditable change history and a tested recovery path.
- A change to this Charter's Founder identity or reserved powers requires authenticated Founder approval and any corporate approvals or filings required by law.

## Article 6 — Legal and corporate boundary

This Charter governs internal software behavior; it is not itself a statute, court order, amendment to GreenCo Global's articles or bylaws, proof of share ownership, or a change to GitHub, Render, banking, or other third-party account ownership. Corporate authority must also be consistent with the corporation's articles, bylaws, shareholder actions, board structure, and applicable law. Pennsylvania's Business Corporation Law generally places corporate powers under board authority unless a statute or shareholder-adopted bylaw provides otherwise (15 Pa.C.S. § 1721). The corporation's officers exercise authority as provided by or pursuant to its bylaws or board action (15 Pa.C.S. § 1732). This repository policy should be reviewed and formally adopted through the appropriate corporate process before being represented as binding corporate governance.

## Article 7 — Implementation status

This Charter is committed as the intended highest internal governance policy in the repository. A repository declaration alone does **not** prove that the deployed service enforces it. Founder authentication, runtime command consumers, agent-level permission checks, emergency-stop behavior, audit transitions, and production tests must each be implemented and verified before the corresponding power can be described as operational.

**Current known limitation:** the Founder override API previously added to the application records authenticated commands as pending runtime actions; it does not, by itself, control live agents until a runtime command consumer is implemented, deployed, and tested.
