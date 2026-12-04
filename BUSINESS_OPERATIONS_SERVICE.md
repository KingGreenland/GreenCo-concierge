# GreenCo Business Operations Service

Status: approved product direction; public service description implemented. Customer delivery, AI coding runtime, subscription billing and production use are not yet active.

## Purpose

GreenCo Business Operations is a subscription-based, AI-assisted custom software and automation department for a business. It is not limited to selling prebuilt templates or asking a customer to adapt its processes to a fixed application. GreenCo should learn the company's authorized requirements and build software around the company's actual operations.

## Customer journey

1. **Discover the operation:** collect the company's goals, workflows, user roles, pain points, existing systems, constraints, data classes and success measures.
2. **Design the solution:** produce a requirements brief, workflow map, architecture proposal, integration plan, risks, acceptance criteria and staged estimate.
3. **Build to specification:** create or adapt applications, APIs, databases, dashboards, reports, automations and integrations using approved tools and isolated development environments.
4. **Validate:** run unit, integration, regression, security, privacy, accessibility and user-acceptance checks appropriate to the product.
5. **Deploy with authorization:** prepare a versioned release and rollback plan; production release requires the customer's authorized approval and applicable review.
6. **Evolve:** gather permitted feedback and operational signals, propose improvements, test them, document versions and preserve rollback capability.

## Example business capabilities

- Operations: production scheduling, work orders, quality checks, maintenance and performance reporting.
- Inventory: stock management, demand forecasts, purchasing workflows, supplier records and receiving.
- Administration: document workflows, management reporting, budgeting support and approved accounting integrations.
- Customer service: intake, support workflows, follow-up, CRM integration and knowledge bases.
- People and coordination: role-specific dashboards, onboarding, internal knowledge and team task handoffs.
- Research and growth: market research, product planning, technical feasibility and prototype coordination.

These are use cases, not claims that each connector or module is currently implemented.

## Subscription design principles

- One private business workspace and a business-specific Concierge.
- Authorized employees receive access according to assigned roles and permissions.
- The intended subscription includes ordinary internal program creation/customization without a separate development fee for every program.
- Subscription pricing should scale with user count and service capacity rather than the number of internal programs created.
- Define fair-use allowances for model compute, execution time, storage, hosting, third-party APIs and unusually intensive workloads. Do not promise unlimited resource consumption.
- Exact seat definition (all named employees versus active users), prices, included quotas, overages, support levels and enterprise capacity remain undecided and must be approved before publication or billing.
- No recurring billing until merchant integration, terms, cancellation, refunds, support and subscription lifecycle tests are complete.

## Internal-use vs commercial-release paths

**Internal business use:** a tool built only for the subscribing company's own operations does not automatically require GreenCo marketplace listing or the full commercial IP/legal readiness package. Basic ownership, third-party license compliance, privacy, security and authorized use still apply.

**Commercial sale or licensing:** if the customer chooses to list, sell or license a product through GreenCo, it enters a separate commercial release workflow. That workflow assesses creator/owner rights, third-party assets and licenses, applicable IP protection options, legal/release risks, customer agreement, listing terms and the agreed GreenCo commission. Patent work is considered only where a potentially patentable technical invention exists; it is not mandatory for every product. Required qualified legal review and owner approval remain human responsibilities.

No internal tool is automatically published, listed or charged a marketplace commission merely because GreenCo helped build it. Commercial distribution requires a separate explicit choice and agreement.

## Tenant, privacy and security boundaries

- Keep each business tenant's projects, source code, documents, credentials, preferences and learning signals isolated.
- Do not train or personalize another customer's Concierge using a business's private data by default. Cross-tenant learning requires a separate lawful basis and explicit opt-in.
- Use least-privilege employee roles, audited access, encryption and server-side secret management.
- Do not expose customer credentials or provider keys in generated code, browser bundles, logs or prompts to unrelated services.
- Build and test in isolated environments with restricted network egress, resource/time limits, dependency controls and artifact scanning.
- Separate read-only research, draft generation, staging and production permissions.
- Require explicit authorization for external messages, purchases, financial transactions, payroll, changes to live business records, production deployment and other consequential actions.
- Add specialized review for regulated, safety-critical, health, legal, investment and financial workflows.
- Provide data export, retention and deletion controls before onboarding real customer data.

## Activation gates

1. Define tenant identity, data isolation, employee roles, consent, retention, export and deletion.
2. Implement a secure business project/workspace data model and audit history.
3. Configure an approved model provider, server-side credentials, usage metering and hard cost limits only after explicit owner approval of any spend.
4. Build an isolated coding/testing sandbox with network and resource restrictions.
5. Add source-control branch/PR workflow, automated quality/security checks, artifact provenance and rollback.
6. Implement customer approvals and controlled deployment workflow.
7. Finalize subscription seat definition, pricing, included usage, overage policy, support, cancellation, refund and legal terms.
8. Complete independent security/privacy review and a limited pilot before paid launch.

## Current implementation status

- Public service page: /business-operations.
- Homepage navigation and Business & Ideas entry point added.
- Public service page: `/business-operations` includes an authenticated project intake form and a list of the signed-in customer's submitted projects.
- `business_operations.py` creates a private business workspace per member/business name, stores structured project briefs and appends a submission event.
- On submission, the existing Program Creation planning engine generates a deterministic, reviewable development plan and stores it with the project. The plan includes phases, approvals and explicit execution/deployment-disabled flags; it is not model-generated code.
- `POST /api/business/projects` requires a valid signed-in member session and same-origin request; `GET /api/business/projects` and `GET /api/business/projects/{project_id}` return only records owned by that member.
- Project intake validates field sizes and rejects common credential patterns. Project data is stored in PostgreSQL; the database and member account service must be configured.
- New project status begins at `submitted`. There is no customer-facing or admin stage-transition endpoint yet.
- No live model-backed software development, employee licensing/role management, persistent tenant-specific learning, subscription billing, coding sandbox or production deployment is activated.
