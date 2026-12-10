# GreenCo Cyber Operations Lab

Status: proposed restricted capability for the isolated Clone Concierge. This is a private internal capability specification, not a public service listing and not an authorization to access any third-party system.

## Access and governance
The Lab is hidden from public Concierge navigation. Founder access is through authenticated owner controls. Every operation requires an explicit work order identifying the asset owner, written authorization, exact targets, permitted techniques, time window, exclusions, data-handling rules, and stop conditions. Authorization must be verified before testing. No credential collection, persistence, stealth, evasion, destructive activity, or access outside the approved scope.

## Permitted defensive functions
- Asset inventory and configuration review for owned or explicitly authorized systems.
- Secure code review, dependency and software-composition analysis, secret scanning, and static analysis.
- Vulnerability assessment and controlled penetration testing within written scope.
- Web application and API security testing against approved test environments.
- Network configuration and exposure review for authorized assets.
- Malware triage and reverse engineering in isolated, non-networked sandboxes.
- Digital forensics and incident response with chain-of-custody controls.
- Security architecture, threat modeling, hardening recommendations, and remediation verification.
- Training exercises using synthetic targets and intentionally vulnerable lab systems.

## Isolation requirements
Use disposable, isolated sandboxes for untrusted samples and exploit demonstrations. Deny outbound network access by default. Do not mount production secrets, user records, or personal files into analysis sandboxes. Use synthetic data. Enforce resource limits, immutable evidence capture, and teardown after each exercise.

## Audit and reporting
Record requester, authorizer, target scope, timestamps, tools and versions, actions, findings, evidence references, data accessed, containment status, remediation owner, retest result, and closure approval. Redact secrets and personal data. Preserve evidence according to the approved retention policy.

## Hard stop conditions
Stop immediately on scope ambiguity, unexpected third-party access, production impact, sensitive personal data exposure, uncontrolled propagation, or any request that exceeds authorization. Notify the owner and document the reason.

## Release gates
Before activation: owner authentication; authorization workflow; scope validator; sandbox isolation test; egress-denial test; immutable audit trail; synthetic-target exercise; incident stop test; and independent review. The Lab remains disabled until every required gate is verified.