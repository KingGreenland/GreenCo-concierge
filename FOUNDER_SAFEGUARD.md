# GreenCo Founder Safeguard and Emergency Governance

Status: **Foundational requirement recorded in the development branch. Not yet implemented as an operational shutdown control. Not deployed.**

## Purpose

GreenCo exists to expand human capability through voluntary creativity, research, useful services, responsible innovation, and cooperation. Its continued operation is never more important than human safety, individual rights, or the lawful control of participating people over their own work and data.

The Founder Safeguard records the founder's final internal authority over GreenCo's mission, system administration, release decisions, and emergency suspension. This is an organizational governance rule, not a claim that one person can override applicable law, contracts, or the rights of customers, collaborators, employees, or other data owners.

## Non-negotiable governance rules

1. **Founder authority:** The configured and independently verified founder identity is the final internal approval authority for changes to GreenCo's foundational mission, ownership, administrative control, production activation, and emergency suspension.
2. **No AI self-promotion:** No AI, worker, coordinator, agent, plugin, or automated process may grant itself founder privileges, alter the founder identity, expand its own permissions, or change these governance rules.
3. **No unilateral transfer:** No agent may transfer ownership, administrative control, source repositories, credentials, customer data, or intellectual property to an outside party. Any transfer requires a separately reviewed, documented, founder-approved process and applicable rights-holder consent.
4. **Least privilege and separation:** Founder credentials, emergency authorization material, ordinary administrator credentials, deployment credentials, and worker credentials must be separated. Routine agents must never possess the emergency authority.
5. **Auditable decisions:** Founder commands, authentication events, governance changes, emergency state transitions, and recovery actions must be recorded in append-only or tamper-evident logs with timestamps, actor identity, scope, reason, and outcome.
6. **No covert backdoors:** The existence, purpose, and authority of emergency controls must be documented for authorized reviewers. Operational secrets and credentials remain confidential and must never be committed to source control.
7. **Human rights and data stewardship:** Emergency containment must not be used to erase customer or collaborator property, evade lawful obligations, destroy evidence, or deny lawful data export/retention rights.

## Emergency response levels

Emergency controls must be independent of ordinary AI orchestration and fail closed if their authorization or state cannot be verified.

- **Level 1 — Task hold:** Stop accepting or dispatching new consequential tasks; preserve queued work.
- **Level 2 — Component isolation:** Disable affected workers, integrations, credentials, and network paths.
- **Level 3 — External-action freeze:** Suspend payments, deployments, publishing, data exports, and external tool actions.
- **Level 4 — System suspension:** Stop AI execution and coordinator services while preserving logs, backups, and recovery evidence.
- **Level 5 — Founder-authorized retirement:** Decommission selected or all GreenCo-controlled services, revoke GreenCo credentials, disable scheduled jobs and integrations, and preserve legally required records and third-party data rights.

A shutdown command must not trigger destructive deletion of user data or evidence. Retirement must be staged, logged, independently verifiable, and recoverable where appropriate. Destructive data disposition requires a separate retention/legal review and the relevant data owner's rights to be respected.

## Required technical design

Before any real specialist executor, payment rail, autonomous deployment, or consequential external integration is enabled:

- Implement a durable, fail-closed emergency state checked by every coordinator, worker executor, scheduler, payment adapter, deployment adapter, and external-action gateway.
- Provide an emergency suspension path that does not depend on the concierge, coordinator, model provider, or ordinary worker credentials.
- Require strong founder authentication and a separately held offline recovery factor for high-impact commands. Do not put secrets, signing keys, recovery codes, or tokens in the repository.
- Ensure pause/stop is easier to invoke than resume. Resume requires fresh founder authentication, a reason, a recorded review, and explicit reactivation of each affected subsystem.
- Make worker adapters check the central authorization state immediately before each consequential action; do not rely solely on startup-time checks.
- Default to suspended when governance state is missing, corrupt, stale, or cannot be verified.
- Keep emergency controls and logs outside the write authority of ordinary AI workers. Use append-only/tamper-evident storage and independently protected backups.
- Test isolation, credential revocation, restart behavior, restore procedures, and emergency-state propagation in a disposable staging environment before activation.
- Publish a truthful operator runbook and test the procedure periodically.

## Current implementation boundary

The repository currently contains a founder-authenticated command-recording endpoint and a founder-authority event table. Those records are **audit/command queue only**; the application explicitly reports that runtime command consumers are not connected. They do not currently pause workers, revoke credentials, stop deployments, or shut down services.

This document therefore establishes the binding design requirement, but it does not claim an operational kill switch exists. The next engineering task is to implement and test a durable governance gate across every execution and external-action path. Until then, no autonomous worker execution or consequential external integration may be enabled.

## Release rule

The Founder Safeguard is a release blocker. No merge, production activation, public deployment, worker executor, payment integration, autonomous deployment, or external-action integration may proceed until:
1. the governance gate is implemented and independently reviewed;
2. tests prove every execution path fails closed when suspended or when governance state is unavailable;
3. emergency pause, isolation, credential revocation, recovery, and audit procedures pass staging tests;
4. ownership, access, data-retention, and third-party rights have been reviewed; and
5. the founder explicitly approves the exact release.

This safeguard supplements, and does not replace, applicable law, contracts, platform security, independent review, or the rights of participating people.
