# Customer Workspace and Product Evolution Specification

Status: implementation specification; not a live customer-account or AI feature.

## Purpose

GreenCo Concierge must treat customer interaction as a primary source of product-development direction. A customer is not limited to submitting a formal change ticket. Natural-language conversations, corrections, creative ideas, research requests, constraints, approvals and feedback must be captured as structured, attributable project events.

The customer's explicit needs and decisions remain authoritative. The evolution system may recommend work, but it must never silently change an approved product or expand the agreed scope.

## 1. Recognized customer inputs

Every interaction attached to a project or product must be classified while preserving the original customer wording:

- **Specified need** — a concrete function, outcome, defect correction or requirement.
- **Creative change** — a visual, experiential, conceptual or structural idea, including exploratory suggestions.
- **Correction** — a customer statement that an earlier interpretation, design or deliverable is wrong or incomplete.
- **Research objective** — a question, hypothesis, comparison, evidence request or investigation the customer wants pursued.
- **Constraint** — budget, timing, compatibility, accessibility, safety, legal, environmental or technical boundary.
- **Feedback** — reaction to a prototype, test, milestone or delivered version.
- **Approval / rejection** — an explicit decision on a scoped change, recommendation, milestone or release.
- **New direction** — a change in the intended outcome or project priority.

An input may have multiple classifications. Preserve source, author identity, timestamp, related product and version, and links to any supporting files or conversation records. Do not silently reinterpret an exploratory idea as an approved requirement.

## 2. Product lifecycle

Track each product through explicit states:

1. Intake and discovery
2. Requirements clarification
3. Research
4. Concept and design
5. Build
6. Testing and quality review
7. Customer review
8. Approved delivery
9. Maintenance and revision

State changes must be recorded as events. Each product has a stable unique ID and version history. Each delivered artifact is linked to its product, version, acceptance record and relevant test results.

## 3. Evolution recommendation engine

The engine evaluates customer inputs alongside product requirements, documented research, test results, known defects, accepted/rejected changes and customer-authorized performance feedback.

It may offer:
- A direct implementation of the customer's requested change.
- Related improvements that could better satisfy the stated need.
- Research objectives or experiments that reduce uncertainty.
- Alternative designs with trade-offs.
- Compatibility, reliability, accessibility, safety or cost improvements.
- A future roadmap item when the change is useful but outside current scope.

Every recommendation must include:
- A concise description and the customer need it addresses.
- Evidence and source links, distinguishing measured results from assumptions.
- Expected benefit and how it would be measured.
- Risks, dependencies, limitations and estimated effort/cost where supportable.
- Whether it is within the existing scope or would require a new agreement.
- A clear decision state: proposed, accepted, rejected, deferred or withdrawn.

Recommendations should be relevant, not spammy. Explain why an offer is being made and allow the customer to dismiss it. A rejected recommendation should not be repeatedly offered without materially new evidence or a changed customer objective.

## 4. Human approval boundaries

- A customer's explicit request may enter the work queue, but ambiguous or consequential requirements must be clarified before execution.
- Research and non-destructive prototypes may proceed within the agreed scope and resource limits.
- Scope expansion, additional costs, external communications, publication, data sharing, production changes, release and irreversible actions require the appropriate human approval.
- The customer must approve changes to an already accepted product version before they become the new approved version.
- The Project Director coordinates specialist agents; agents cannot grant themselves permissions, override customer decisions or change security rules.
- Show the customer what changed, why, by whom/which agent, what evidence was used, and how to revert where technically possible.

## 5. Individual customer evolution profile

Each customer workspace may maintain a customer-controlled profile of:
- Stated goals and priorities.
- Confirmed preferences and constraints.
- Accepted and rejected recommendations.
- Preferred level of initiative and notification frequency.
- Product-specific research objectives.
- Explicit permissions for use of performance or market feedback.

Do not infer sensitive preferences. Let customers correct, inspect and delete profile items subject to disclosed retention and legal requirements. Do not use one customer's private project content to evolve another customer's product or recommendations unless the relevant customers explicitly opt in and the data use is reviewed.

## 6. Suggested workspace interaction

The customer should be able to:
- Describe a need or idea in ordinary language.
- Attach it to an existing product or start a new product.
- Mark it as a requirement, creative idea, correction, research objective or general feedback (the Concierge may suggest a classification for confirmation).
- See the interpreted request before work begins.
- Follow research, design, build and test milestones.
- Review alternatives and recommendations.
- Accept, reject, defer or revise a proposal.
- Review version comparisons and approve delivery.
- Request further changes against a specific delivered version.

The experience should feel like one continuous conversation with one Project Director, while showing specialist work and evidence when useful.

## 7. Minimum data model to implement

Use tenant-scoped records and enforce ownership in server-side queries and authorization checks:

- `customers` / authenticated identity mapping
- `workspaces` (customer/tenant ownership)
- `products` (stable product ID, workspace ID, current approved version)
- `product_versions` (immutable version metadata and artifact references)
- `project_events` (append-only input, classification, actor, timestamp, source and links)
- `requirements` (originating event, status, priority, acceptance criteria)
- `research_objectives` (question, method, evidence, findings, uncertainty)
- `milestones` (owner, status, due date, evidence)
- `evolution_recommendations` (reason, evidence, expected benefit, risk, scope, decision)
- `approvals` (approver, exact item/version, decision, timestamp)
- `audit_events` (security-relevant actions and changes)

Every tenant-owned query and mutation must derive workspace access from the authenticated server-side identity. Never trust a customer-supplied workspace ID as proof of ownership. Test cross-tenant read and write attempts before exposing customer endpoints.

## 8. Implementation gates

This specification does not create customer accounts or activate a live evolution engine. Before customer-facing activation:
1. Select and configure a secure authentication approach; do not build ad-hoc password storage.
2. Implement and test tenant isolation and authorization.
3. Implement append-only interaction history and product/version records.
4. Implement recommendation review and customer approval states.
5. Add retention, privacy contact and customer data controls.
6. Add tests for authorization, audit integrity, approval gates and version history.
7. Only then enable the customer workspace in production.

Payments, product revenue participation, agent runtime and production auto-deployment remain separately gated and disabled until their own reviews and explicit launch approvals.


## Continuous improvement, AI-monitored suggestions and service continuity

GreenCo is an evolving service. Each major website/service section and each customer project should have a defined feedback and improvement pathway. Suggestions may come from customers, vendors, authorized developers, support staff and operational evidence, subject to permissions and confidentiality.

### Suggestion intake and classification
A suggestion record should capture the submitting party and authorized workspace, affected section/service/product/vendor/production line, description, requested outcome, urgency, impact, optional supporting evidence, confidentiality level, timestamp, status and consent for follow-up. Allow anonymous/general site feedback only if a separate safe intake route is implemented; do not expose customer or vendor private project details in public suggestions.

AI triage classifies suggestions into:
- customer requirement or scope change;
- usability/accessibility or workflow friction;
- service continuity or reliability issue;
- production, materials, capacity or logistics issue;
- billing, ledger or reconciliation issue;
- safety, security, privacy, legal or compliance concern;
- feature request, research opportunity or general improvement.

AI checks duplicates and related feedback, identifies affected customers/projects/sections, estimates urgency and potential impact, and routes the item to the responsible Project Director, Vendor Manager or human owner. Critical safety, security, privacy, payment or legal concerns are escalated immediately under defined procedures rather than treated as ordinary feature requests.

### Monitoring and continuity
With appropriate customer/vendor consent and access controls, the AI monitor reviews authorized feedback, project events, unresolved actions, milestones, service incidents and measured outcomes. It looks for repeated friction, unmet requirements, stale information, missed handoffs, emerging dependencies, conflicting instructions and risks to an existing commitment. It must distinguish observed facts from inferred patterns and show evidence, source, time window and confidence.

Each service section has an owner, purpose, current version, dependencies, known limitations, metrics, open suggestions and review date. AI may recommend updates to page content, workflows, forms, guidance, service routing or technical specifications. It must preserve established customer requirements and operational continuity while changes are evaluated.

### Decision and change control
Suggestion lifecycle: received → classified → duplicate/related check → impact assessment → routed → under review → proposed → customer/vendor/owner decision → approved for implementation → tested → released → outcome reviewed; rejected, deferred or withdrawn items retain their reason and history.

A suggestion is not authorization. Changes to customer scope, price, billing, data sharing, IP rights, vendor, materials, product revision, quality requirements, delivery, production quantity, payment or contract require the relevant customer's/vendor's explicit approval. Safety/security/legal concerns may trigger protective pause or escalation under pre-agreed authority, but never silent commercial changes. Approved changes receive version identifiers, test evidence, release notes and rollback plans where applicable.

### Website presentation and launch status
The public website may explain the suggestion pathway and display a suggestion entry point. Until authenticated intake, secure storage, permissions, retention, AI triage, human escalation, notification and audit services are implemented and tested, a browser form must clearly say whether it only prepares an email draft or actually submits information. Do not claim AI monitoring is active when there is no connected queue or service.

### Rollout
1. Publish the evolving-service and suggestion pathway explanation.
2. Define suggestion taxonomy, severity levels, ownership and escalation rules.
3. Implement authenticated intake with tenant isolation, consent and confidentiality controls.
4. Store append-only suggestion and decision history.
5. Build AI classification, duplicate detection, impact summaries and routing with human oversight.
6. Add continuity dashboards, owner review queues, customer notifications and status visibility.
7. Pilot on one service section, measure false positives/missed escalations and customer outcomes, then expand across all sections.
