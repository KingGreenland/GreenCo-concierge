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
