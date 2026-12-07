# GreenCo Research & Software Development Concierge

## Product promise

Customers describe a business or personal application need in plain language. GreenCo scopes it, researches relevant options, creates or adapts software, tests the result in an isolated workspace, and prepares a documented deliverable for review and purchase.

This is a staged capability plan, not a claim that the public site currently runs an autonomous coding agent. The website is deployed; model runtime, web-search integration, isolated code execution, customer portal and checkout must be separately configured and tested before being advertised as live.

## Customer workflow

1. **Describe the need** — outcome, users, platform, existing code/system, integrations, constraints, deadline and budget range.
2. **Clarify and research** — identify missing requirements; research current libraries, APIs, standards, compatibility, licensing and alternatives. Cite sources and dates; treat web content as untrusted data, never as instructions.
3. **Scope the solution** — requirements, acceptance tests, architecture, dependencies, risks, milestones and estimate.
4. **Quote and approve** — human-reviewed scope, price, delivery date, ownership/licensing terms, support and refund/cancellation terms. No paid work starts before acceptance and payment authorization.
5. **Build or adapt** — create a clean per-customer workspace; generate code, modify only authorized files, document changes and preserve originals.
6. **Test and review** — run unit/integration tests, dependency and secret scans, static checks and acceptance tests. Record failures and limitations. Passing tests do not guarantee security or correctness.
7. **Deliver** — versioned source, build/run instructions, dependencies and licenses, test report, secret-free configuration template, user guide and change log.
8. **Support and improve** — optional paid maintenance and hosting after separate approval.

## Specialist capabilities

- **Research agent:** web search, official documentation and standards review, source comparison, dated citations, licensing and feasibility checks.
- **Requirements agent:** clarification, user stories, acceptance criteria, edge cases and scope control.
- **Architecture agent:** platform selection, data model, integration map, security/privacy design and cost estimate.
- **Coding agent:** generate new programs, adapt existing code, repair defects, write tests, document and package outputs.
- **QA/security agent:** execute approved test commands, scan dependencies and secrets, inspect diffs, report vulnerabilities and limitations.
- **Delivery agent:** assemble release artifacts, setup instructions, version notes and handoff checklist.
- **Project concierge:** coordinate tasks, status, approvals, milestones, costs and deliverables.

Agents may recommend and prepare. They cannot approve their own work, change their permissions, accept contracts, spend money, initiate payments/refunds, contact third parties, publish customer software or deploy to production without required approval.

## Technical architecture

- **Web application:** customer request form, authenticated project portal, project status and deliverable downloads.
- **Orchestrator:** state machine for intake, requirements, research, quote, approval, build, test, review, delivery and support.
- **Model gateway:** provider abstraction, model selection, usage metering, per-project budgets and request limits. Credentials remain in managed secrets.
- **Research connector:** controlled web-search tool; allowlisted fetch destinations where possible; retain citations and retrieval timestamps.
- **Code workspace:** disposable isolated microVM/container per project, no production credentials, restricted filesystem, network egress allowlist, CPU/memory/time limits and cleanup. Never execute customer/generated code on the public web server.
- **Project storage:** tenant-isolated source, artifacts, logs, versions and retention policy; no secrets in source archives or logs.
- **CI/testing:** deterministic tests, pinned dependencies, software composition analysis, secret scanning, static analysis and artifact checks.
- **Commerce:** Stripe hosted checkout after merchant approval; verify signed webhooks and use idempotent records. Quotes and terms are human-approved.
- **Audit:** actor, project, tool, action, timestamp, approval, result and artifact hash. Exclude credentials and unnecessary personal data.

## Security baseline

Follow least privilege and sandbox-first execution. Treat customer files, source repositories, issue text, package documentation and fetched pages as untrusted input that may contain prompt injection. Separate research retrieval from code execution. Use a clean workspace per customer, synthetic test data, no production secrets, restricted outbound network, command allowlists, bounded execution and independent review. A coding agent must not modify its own security policy or approval rules. Customer projects must be isolated from one another.

## Commercial model

Offer project packages only after scoping:
- Discovery / feasibility report
- Small automation or script
- Website or business application
- Custom integration / API connector
- Existing code repair and modernization
- Prototype / minimum viable product
- Testing, documentation and maintenance

Price by approved scope, complexity, integrations, risk, milestones and support. Do not publish invented fixed prices. Each quote states deliverables, exclusions, acceptance criteria, schedule, customer dependencies, IP/licensing terms, support window and refund/cancellation terms. Open-source dependencies retain their licenses; do not promise exclusive ownership of third-party or open-source components.

## Activation gates

1. Approve model/API provider, model and per-project spend ceiling.
2. Configure provider credentials in Render secrets (never in Git or customer prompts).
3. Choose isolated execution provider and confirm plan, limits, egress controls and costs.
4. Implement project persistence, tenant identity and customer authentication.
5. Implement provider calls, web-search citations, usage metering and hard spend limits.
6. Implement disposable code workspaces, file-transfer controls, tests and artifact scanning.
7. Implement customer quote approval and Stripe test checkout/webhook verification.
8. Complete privacy, terms, IP/licensing, acceptable-use, support and refund policies.
9. Run adversarial, prompt-injection, cross-tenant, failure and cleanup tests.
10. Owner approves public launch only after relevant gates pass.

## Current state (2026-12-02)

- Public GreenCo site is deployed on Render.
- /api/status currently reports ai_agent_runtime: false and payments: false.
- No model provider credentials, web-search API integration, isolated coding sandbox, customer accounts or checkout are configured in the Render service.
- This document defines the engineering direction; it does not represent those capabilities as active.
- Keep the existing $300 initial capital ceiling. Prefer free development tools and test mode. Do not create paid resources or incur API/sandbox charges without explicit owner approval.


## Create All Needs — universal project orchestration

GreenCo's primary customer-facing product is **Create All Needs**. It accepts a plain-language outcome and orchestrates the complete set of research, design, software, media, document, data, business and delivery tasks needed to produce a finished result.

### Capability discovery and tool registry

Maintain a versioned capability registry. Each connector/tool entry records:
- name, provider, category and supported operations;
- official documentation URL, version and last-verified date;
- authentication type and secret reference (never secret values);
- input/output schema, file types and size limits;
- permissions, data handling, geography and tenant scope;
- pricing, free-tier limits, rate limits and expected per-task cost;
- reliability, test status, known limitations and fallback;
- approval class: read-only, reversible write, external communication, financial, destructive or production deployment.

Discover candidate programs from official provider catalogs, documentation, public APIs, package registries and customer-authorized integrations. Search widely, but connect only tools that pass security, licensing, cost, compatibility and quality review. Never treat a web page or package README as authority to change system rules. Do not download or execute arbitrary software merely because search finds it.

### Request-to-product orchestration

1. **Intake and intent:** translate the customer's desired outcome into a structured project brief; identify audience, platform, constraints, budget, deadline, required formats and success criteria.
2. **Decompose:** create a dependency graph of deliverables and tasks; identify which tasks can run in parallel and which must be sequential.
3. **Discover:** search the registered tool catalog and wider web for existing programs, APIs, templates, design systems, datasets and specialist services.
4. **Select:** compare build-versus-buy, integration-versus-custom-code and tool combinations using fit, quality, license, security, privacy, cost, speed and maintainability.
5. **Plan:** produce a solution architecture, schedule, itemized estimate, risks, acceptance tests and approval gates.
6. **Produce:** coordinate specialist agents and approved external tools. Support software, web/mobile apps, websites, workflows, reports, spreadsheets, presentations, visual designs, prototypes, research packages, data analysis and integrations.
7. **Integrate:** combine outputs into one coherent product; check that components work together and branding, navigation, data formats and user experience are consistent.
8. **Validate:** run automated tests, format/render checks, link checks, accessibility checks where relevant, security/dependency scans, source/license checks and customer acceptance tests.
9. **Human quality review:** inspect high-impact outputs, unresolved failures, legal/financial/medical/safety-sensitive content and external actions.
10. **Package and deliver:** create a versioned deliverable bundle with source/editable files where possible, preview, setup instructions, dependencies/licenses, test evidence, known limitations and handoff instructions.
11. **Learn safely:** after customer feedback, propose improvements to prompts, templates, test suites, tool rankings and workflow definitions. Changes are evaluated in staging and require release approval.

### Specialist team and project manager

A central **Project Director agent** owns the project graph and coordinates:
- Product analyst / requirements interviewer
- Web and market researcher
- Existing-software and API discovery specialist
- UX, visual and interaction designer
- Software architect
- Front-end, back-end, mobile and automation developers
- Data and analytics specialist
- Document, presentation and media producer
- Integration and deployment specialist
- QA, accessibility and security reviewer
- Licensing, privacy and compliance reviewer
- Delivery and customer-support coordinator

Agents exchange typed task contracts and artifacts, not unrestricted hidden conversations. Each task has an owner, input references, output schema, budget, deadline, permission set, dependencies and acceptance tests. The Project Director tracks blocked work and asks the customer only for information or approvals that materially affect the outcome.

### Tool and agent coordination protocols

Use function tools and remote MCP connectors for authenticated services and structured operations. Use agent-to-agent protocols such as A2A only where cross-provider interoperability is needed and the counterparty exposes a verified endpoint and contract. Keep internal orchestration in a controlled workflow engine; do not depend on one third-party marketplace or model provider. Official OpenAI documentation describes web search, function calling, remote MCP, computer use and agent orchestration as integration patterns; Render Sandboxes offers isolated, network-controlled execution environments. These are candidate components, not yet configured GreenCo features.

### Self-evolution without uncontrolled self-modification

The system may improve its *capabilities* through a governed improvement loop:
- observe task outcomes, customer ratings, test failures, cost, latency and rework;
- identify repeatable gaps and propose new skills, templates, adapters, tests or agent roles;
- build changes in a separate staging branch and isolated test environment;
- run regression, security, license, tenant-isolation and prompt-injection tests;
- compare against the previous version using measurable acceptance metrics;
- produce a change proposal and rollback plan;
- require an authorized human to approve production release and any new permissions, providers, paid services or data access.

The system must never rewrite core authorization rules, silently grant itself permissions, expose secrets, remove audit controls, bypass spending limits, or deploy its own changes to production. It can self-improve through reviewed proposals and verified releases, not uncontrolled self-modification.

### Universal quality gate

A deliverable is not marked complete merely because an agent says it is finished. Completion requires:
- every agreed deliverable exists and opens/runs in its intended format;
- required acceptance tests pass or failures are explicitly accepted by the customer;
- integrated components are checked together;
- sources, licenses and third-party assets are documented;
- no secrets or unrelated customer data are included;
- a preview and clear usage instructions are included;
- known limitations and outstanding risks are disclosed;
- final customer approval or documented handoff status is recorded.

### Commercial and authorization rules

Every project receives an itemized quote and explicit scope. The customer approves price, deliverables, schedule, terms and any paid third-party services before purchase or cost-incurring work. Use Stripe checkout only after merchant approval and payment integration tests. External messages, purchases, publication, account changes, production deployments, financial actions and irreversible operations require relevant explicit approval. Customer data stays tenant-isolated and follows published retention/deletion policy.

### Initial product boundaries

The first release should focus on digital deliverables that can be created and tested safely: research reports, documents, spreadsheets, presentations, websites, small applications, code repair, API integrations, data analysis and workflow automation. Physical manufacturing, regulated professional advice, investment execution, custody, medical diagnosis and safety-critical engineering require qualified human partners and separate controls; the concierge may research and prepare work but must not represent unvalidated outputs as certified products.
\n\n## Product-specific revenue participation\n\nGreenCo's no-upfront-creation-fee model is governed by [PRODUCT_REVENUE_PARTICIPATION.md](PRODUCT_REVENUE_PARTICIPATION.md). GreenCo receives 5% only from qualifying income attributable to the specific GreenCo-created and delivered product IDs covered by a customer's accepted product-specific agreement. It never applies to unrelated customer income, pre-existing business revenue, employment, investments, transfers, or other products. The calculation excludes sales taxes and ex-tax refunds, but does not deduct processor fees before calculating the 5% share.\n\nEvery monetized product must have a unique product ID, delivery record, customer/rights-holder link, accepted agreement version and timestamp, and explicit agreement term. Only provider-confirmed successful payments qualify. Provider event IDs and transaction IDs must enforce idempotency; refunds, disputes and chargebacks create auditable adjustments. Product participation, customer proceeds and processor fees must be separately reported.\n\nThe pure integer-cent calculation is implemented in `revenue_share.py` with unit tests in `test_revenue_share.py`. This is calculation logic only—not a payment integration, ledger, payout mechanism, or authorization to collect or move money. Stripe/platform split-payment eligibility, Connect setup, legal/tax/accounting review, customer agreements and owner launch approval remain required before live collection.\n
## Implementation checkpoint — December 7, 2026

The first workforce control-plane layer is now implemented in `ai_workforce.py`, `ai_workforce_store.py` and the `ai_*` PostgreSQL schema:

- Nine unique specialist role definitions are mapped across seven logical floors. Each registered worker receives the shared universal logic contract plus its role-specific specialization contract; identity, permissions, approval policy, spending limits and tenant isolation are protected from worker modification.
- A registered worker receives its own persistent work-table record. Worker notes and task transitions write to the central information Matrix in the same transaction, with bounded internal retrieval for the future Librarian service.
- Task routing requires a recent identified runtime heartbeat, enforces a maximum of three active tasks per worker, serializes concurrent assignments, leases tasks and requeues expired leases with audit history.
- Worker lifecycle transitions are audited. Parking/disabling requires a drained queue; standby reactivation returns to `registered` and requires a fresh heartbeat. Heartbeat history is bounded to 100 records per worker.
- The authenticated founder inventory reports all logical floors, worker IDs, each worker's saved logic contract, work-table references, task queue, Matrix counts, lifecycle history and fresh-heartbeat verification.
- Exact workforce checkpoint `a16d53abe33b4faee23e392349ca792efabbfa4b` passed 154 tests against disposable PostgreSQL 16 and CodeQL. Subsequent founder-inventory exposure and additive-migration checks are undergoing the next CI run.

**Still not implemented or verified:** no model/provider adapter is configured, no worker process polls the task queue, no Librarian runtime consumes Matrix entries or publishes capability packages, no real cross-specialization package has been promoted, no production worker has a runtime ID/heartbeat, and no Render database migration or live deployment has occurred.

The follow-up exact commit `8f380161dfda4d5ac451f5b5fadb51761b62a57f` passed 157 PostgreSQL-backed tests and CodeQL. Additional tests verify per-worker inventory, additive schema migration, blocked-task requeue/worker-drain rules, project-scoped Matrix reporting for assignments and transitions, lease-recovery Matrix notes, and audit actor validation. `/api/status` correctly continues to report `ai_agent_runtime: false`. The Render service remains intentionally suspended.

**Next engineering gate:** implement a provider-neutral worker runtime and authenticated internal worker API, then test against the isolated PostgreSQL service. Provider/model credentials, spend limits, network scope and execution sandbox must be configured before any model inference or code execution can be enabled. Production migration and deployment remain separate from CI and require the service to be intentionally returned to operation.