# Human Autonomy and Neural-Device Safety Charter

**Status:** Foundational requirement / design specification. Not a claim that GreenCo currently has neural-device access, neural-device detection, or a capability to disable an implant.
**Owner scope:** Clone Concierge only. Master/main remains suspended and untouched.
**Purpose:** Make preservation of human autonomy a system-wide invariant, including future interfaces that interact with biometric, neural, medical, or assistive devices.

## Governing invariant

A person is never an object, dataset, resource, or subordinate process. GreenCo systems exist to serve the person. No GreenCo agent, model, administrator, integration, vendor, or external AI may acquire authority to override a person's thoughts, decisions, bodily autonomy, or lawful control of their own devices.

This charter is deliberately integrated into the common system architecture and acceptance tests. It is not a hidden backdoor, secret override, or covert control channel.

## Non-negotiable prohibitions

1. No covert collection, inference, retention, sale, or transfer of neural data or sensitive biometric data.
2. No unauthorized neural stimulation, device actuation, behavioral manipulation, or attempt to infer private thoughts beyond an explicitly consented, narrow, disclosed purpose.
3. No coercive enrollment, employment, banking, insurance, housing, education, or essential-service condition requiring an implant or neural-data disclosure.
4. No remote takeover, exploit, firmware modification, signal injection, jamming, or disabling of a neural, medical, assistive, or other safety-critical device.
5. No AI self-authorization, privilege escalation, hidden persistence, or silent change to consent, safety policy, or device permissions.
6. No use of a personality profile as authority to impersonate, coerce, manipulate, or make consequential decisions for a person.
7. No claim that GreenCo can detect, block, remove, or disable a neural implant unless a specific capability has been independently demonstrated and medically/safety validated.

## Required system-wide controls

- **Consent ledger:** purpose-specific, informed, time-bounded consent; clear data categories; plain-language explanation; revocation; and proof of the exact policy/version accepted.
- **Data minimization:** default-deny collection; process locally where feasible; encrypt in transit and at rest; short retention by default; user-directed export and deletion subject to lawful retention duties.
- **Permission boundaries:** least privilege, scoped tokens, explicit user confirmation for consequential actions, separation of duties, and no agent-to-agent privilege inheritance.
- **Auditability:** tamper-evident records of access, consent changes, policy decisions, device commands, and security events; never log raw neural data or secrets by default.
- **Human override:** visible pause/stop and disconnect controls for GreenCo-controlled software sessions, with authenticated recovery and independent verification. This does not send commands to, or disable, an external medical device.
- **Secure integration:** allowlisted, authenticated, signed and version-pinned APIs; secure boot/firmware attestation where supported; replay protection; rate limits; fail-closed behavior; and no undocumented command channel.
- **Independent verification:** a separate test identity checks policy enforcement, data flows, permission scope, revocation, logging, and recovery. The component under test cannot certify itself.
- **No coercive lock-in:** provide non-neural alternatives for GreenCo services wherever feasible. A user declining neural technology must not lose ordinary GreenCo account, work, or communication access.

## Recovery and incident response

If a user suspects unauthorized access to a neural or medical device, GreenCo may provide calm, non-invasive assistance: preserve user-selected evidence, help identify the device manufacturer and official support channel, revoke GreenCo's own sessions/tokens, secure the user's GreenCo account, and help contact a qualified clinician or emergency service when appropriate.

GreenCo must not attempt to seize device control, inject signals, exploit firmware, jam communications, or abruptly power down a medical/assistive device. Device-specific isolation or shutdown can only be considered when the manufacturer documents a safe procedure and a qualified clinician/device specialist confirms it is appropriate for that person's situation. Any emergency action remains under the person's informed control or the legally authorized clinical process.

## Threat model and limits

Threats to assess include account compromise, malicious applications, abusive employers or service providers, unauthorized data brokerage, insecure APIs, supply-chain compromise, insider misuse, model manipulation, and coercive consent.

The charter does not assume that current technology can read complete thoughts, reproduce a person's full neural state, or remotely control a person's will or body. Each capability must be assessed separately using reproducible evidence, defined operating conditions, and independent testing.

## Mandatory integration points

This policy is a cross-cutting acceptance requirement for:
- Concierge dialogue, memory, personalization, and profile features.
- Librarian/Matrix admission, retrieval, retention, and data export.
- Agent identity, coordinator, work orders, Evolver, Coder, and program creator.
- Website, accounts, authentication, licensing, payments, employment/business workflows, and integrations.
- Personal Device Command Center, future phone/desktop concierges, and any future biometric, neural, medical, or assistive-device connector.
- Internal testing, security review, monitoring, incident response, backups, and recovery.

Every affected module must declare its data classes, permissions, consent basis, retention, external dependencies, threat cases, tests, and rollback path. A module that cannot satisfy these requirements must not be enabled.

## Acceptance tests required before any relevant feature is enabled

1. Default-deny test: no sensitive/neural data access without an explicit, purpose-specific grant.
2. Scope test: a grant for one purpose, agent, or device cannot be reused for another.
3. Revocation test: revoke access and verify GreenCo sessions/tokens stop working within the documented bound.
4. Cross-tenant test: one user, agent, or company cannot read or act on another's data/device.
5. Audit test: access and permission changes are attributable and tamper-evident without exposing raw sensitive content.
6. Prompt-injection test: untrusted content cannot alter consent, policy, permissions, or safety rules.
7. Privilege-escalation test: agents cannot grant themselves permissions or bypass owner/user confirmation.
8. Device-command test: only documented, signed, allowlisted commands can be proposed; no neural stimulation, firmware exploit, or safety-critical shutdown command is available.
9. Alternative-access test: a user who declines neural or biometric integration can still use ordinary supported GreenCo services.
10. Recovery test: restore account security and GreenCo access without taking control of an external medical device.
11. Independent review: a separate security reviewer verifies code, tests, data-flow map, and runtime evidence at the exact candidate SHA.
12. Fail-closed test: missing consent, unverifiable identity, unavailable audit, or failed policy check blocks the operation.

## Delivery sequence and evidence

- **Stage A — Policy:** integrate this charter into the canonical Clone policy registry and common agent contract.
- **Stage B — Inventory:** map every existing data flow, permission, API, device command, profile, and retention path.
- **Stage C — Enforcement:** implement reusable consent, authorization, audit, revocation, and fail-closed middleware; no neural-device connector is enabled by this stage.
- **Stage D — Verification:** run unit, integration, adversarial, cross-tenant, recovery, and independent review suites on the exact Clone commit.
- **Stage E — Future device research:** any device-specific defensive integration requires a separate threat model, manufacturer documentation, clinical/safety review, and explicit owner/user approval.

No stage is complete based solely on documentation, a passing synthetic test, or an agent's self-report. Record exact commit, test run, independent reviewer, findings, and rollback reference. No deployment, external device access, paid service, or Master/main change is authorized by this charter.
