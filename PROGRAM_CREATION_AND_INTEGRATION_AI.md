# GreenCo Program Creation and Integration AI

Status: approved product direction; safe planning scaffold added. A connected model-backed coding agent, isolated execution environment, customer workspaces, and deployment pipeline are not yet active.

## Purpose

Provide a specialist capability coordinated by the GreenCo Concierge that turns ordinary-language requests into scoped software projects; creates new applications; repairs, modernizes, and adapts existing software; and connects systems across programming languages, platforms, and vendors.

## Supported request families

- Business applications: accounting, invoicing, bookkeeping, budgeting, reporting, inventory, procurement, warehouse and order control.
- Operations: workflow automation, scheduling, task and project management, customer relationship management, staffing and resource planning.
- Integration: API connectors, import/export, event messaging, data transformation, synchronization, interoperability and migration.
- Engineering: new applications, bug diagnosis, repair, refactoring, modernization, documentation, test creation and platform adaptation.
- Research and technical tools: data analysis, scientific calculations, simulations, experiment planning and visualization.
- Other legitimate user-described software needs, subject to safety, legal, privacy, licensing and technical review.

## Cross-program communication medium

Prefer open, documented interfaces over forcing every application into one language:
- Versioned API contracts (OpenAPI where appropriate), event/message schemas and documented webhooks.
- Standard serialization formats such as JSON and CSV; support other formats through reviewed adapters.
- Explicit identity, authentication, authorization, tenant context and scoped service credentials.
- Schema validation, input/output validation, idempotency, retries, timeouts, rate limits and audit events.
- Version compatibility, deprecation policy, observability and dead-letter/error handling.
- Data minimization and explicit customer authorization for each connector.

The communication layer must not become a universal credential bridge. Each connector receives only the permissions required for its task.

## Safe development lifecycle

1. Convert the user's description into requirements, assumptions, constraints, user stories and acceptance tests.
2. Classify data sensitivity, intended users, platform/language, external dependencies and potential safety impact.
3. Search for existing approved tools and reusable components before creating new code.
4. Present scope, architecture, dependencies, expected resource use, risks and deliverables for customer approval.
5. Generate or modify code in a disposable, isolated, resource-limited sandbox with no production secrets and restricted network egress.
6. Run tests, static analysis, dependency/license checks, secret scanning, vulnerability scanning and software composition review.
7. Require human review for security-sensitive code, external integrations, sensitive data, financial workflows, and high-impact use cases.
8. Produce source, tests, build instructions, dependency manifest/SBOM where feasible, documentation, limitations and rollback instructions.
9. Obtain explicit approval before any production deployment, external account change, data migration or irreversible action.

## Prohibited and restricted requests

Refuse malware, ransomware, destructive payloads, credential theft, unauthorized access, stealth/persistence for compromise, evasion, botnets, exfiltration, or tools intended to damage or compromise systems. Do not provide operational steps that enable these outcomes.

Legitimate defensive security work may be supported only when authorization and scope are clear, such as secure configuration, patching, code review, defensive monitoring, incident response preparation, and controlled testing of systems the customer owns or is authorized to assess. Ambiguous requests require clarification and review rather than assuming authorization.

A simple keyword screen is not sufficient to establish safety. The connected AI runtime must apply policy checks throughout planning, generation, tool use, testing and delivery, with auditability and human escalation.

## Permission and financial boundaries

- Tier 1 users may create and manage only their own permitted project workspaces and files.
- Tier 2 business/secrets access remains separate and requires approved privileged identity, strong MFA, step-up authentication and server-side authorization.
- The coding agent must not read Tier 2 secrets or financial records merely because a customer asks it to.
- Agents may prepare purchase requests, quotes, deployment plans or transaction drafts; they cannot grant themselves authority, change their own limits, or execute purchases, payouts, trades, contracts or other value-bearing actions without the relevant human approval.
- Financial, investment, legal, medical, safety-critical and regulated systems require domain-specific review and must not be marketed as certified or professional advice by default.
- The existing 5% marketplace commission and IP release policies remain separate commercial gates; this program feature does not change them.

## Implementation boundaries

The initial program_creation_ai.py module validates briefs, performs a conservative first-pass malicious-intent screen, categorizes common needs and creates a reviewable plan. It intentionally does not call a model, execute generated code, connect to repositories or customer accounts, persist customer data, access secrets, or deploy applications.

Activation requires:
- Approved model provider, API credentials, usage quotas, spend caps and cost monitoring.
- Disposable sandbox with CPU, memory, disk, time, process and network-egress limits.
- Tenant-isolated project storage, audit history, retention/deletion controls and secure artifact delivery.
- Connector registry with per-customer authorization, least privilege and revocation.
- Comprehensive safety evaluation, adversarial tests, code-quality/security tests and human review process.
- Explicit owner approval before paid model use, public customer activation or production deployment.

No paid provider, external commitment, public signup, code execution or deployment is activated by this specification or scaffold.
