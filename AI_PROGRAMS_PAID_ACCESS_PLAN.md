# GreenCo AI Programs & Paid Access Plan

Status: Proposed product plan; no customer access, billing, or AI API integration is live yet.

## Objective

Build customer-facing GreenCo programs that use an authorized AI API behind GreenCo's own application. Customers pay GreenCo for useful program access or defined deliverables; they do not receive or share GreenCo's provider credentials.

## Product line

### 1. GreenCo Business Assistant
- Helps a small business organize workflows, draft standard operating procedures, prepare customer-response drafts, and identify process improvements.
- Output: editable drafts, checklists, workflow maps, and a human-reviewed action plan.
- Initial commercial test: fixed-price workflow review or limited monthly pilot. Prices must be validated with customers before publication.

### 2. GreenCo Research Assistant
- Helps users frame research questions, organize source-linked findings, compare claims, and prepare experiment plans.
- Must distinguish sourced facts, model-generated interpretations, assumptions, and untested hypotheses.
- Output: research brief, evidence table, experiment outline, and open questions.

### 3. GreenCo Scientific Pattern Trainer
- Teaches the Pattern -> Recognition -> Interpretation -> Experiment -> Discovery method.
- Lets learners submit observations, record experimental conditions, compare patterns, and generate reproducible example reports.
- Must not present visual similarity as proof of a physical mechanism.

## Access and revenue model

- Free public demonstrations with synthetic/example data and strict usage limits.
- Paid individual access for bounded program features and usage quotas.
- Business pilot packages for defined deliverables and human review.
- Institutional or educational licensing only after product, privacy, support, and legal terms are ready.
- No automatic recurring charges until billing, cancellation, refunds, and customer support are implemented and tested.

## Technical architecture

Customer browser -> GreenCo application server -> authentication and authorization -> usage/quota checks -> AI provider API -> output validation and logging -> customer result.

Requirements:
- Keep API keys server-side in Render secret environment variables; never expose keys in browser code, repository, logs, or public pages.
- Use a dedicated API project/account with spend limits and usage alerts where available.
- Meter requests and token usage per customer/program.
- Apply per-user quotas, request-size limits, rate limits, timeouts, and safe error handling.
- Separate customer data by account; collect the minimum necessary data.
- Provide privacy notice, terms, consent, retention/deletion process, and human escalation.
- Record audit events without logging secrets or unnecessary sensitive content.
- Require human approval for consequential actions, external messages, purchases, financial activity, or contractual commitments.

## Rollout gates

### Gate 0 - Product definition
Confirm target users, tasks, success measures, and what each program will not do.

### Gate 1 - Safe demo
Build a non-sensitive demonstration using synthetic data and no paid model calls. Clearly label it as a prototype.

### Gate 2 - Secure foundation
Implement authentication, roles, customer data isolation, audit trail, usage metering, and tests before storing customer information or enabling paid access.

### Gate 3 - API integration
Requires a provider API account/key and explicit approval of any spend. Test with a small approved budget and hard usage limits. No API key is stored in GitHub.

### Gate 4 - Paid pilot
Only after security, cost-per-task, output quality, support, and customer terms are reviewed. Start with a small number of invited pilot customers.

### Gate 5 - Scale and evolve
Measure customer outcomes, support burden, model cost, gross margin, retention, and repeat usage. Improve programs from observed evidence, not assumed demand.

## Economics

API usage is a variable operating cost, separate from any ChatGPT subscription. Calculate contribution margin per task:

Customer revenue - model/API cost - hosting/payment fees - human delivery cost - support/refund allowance = contribution margin.

Do not publish prices or promise profitability until real task costs and customer willingness to pay are measured.

## Current platform constraints

The existing GreenCo Concierge public dashboard is unauthenticated and read-only. It is not currently a secure customer workspace, payment system, AI agent, or task-management platform. Do not collect confidential customer data through it.

The Render free PostgreSQL instance is temporary and has an expiry date; do not rely on it for production customer records. Confirm secure persistence and migration before onboarding paid users.

## Initial success measures

- Number of qualified prospects and pilot requests
- Conversion to paid pilot
- Completion time and human review time per deliverable
- API and hosting cost per task
- Rework/error rate and customer satisfaction
- Gross contribution margin
- Repeat usage and referrals
- Security incidents and support requests

## Immediate next steps

1. Create static public program descriptions and synthetic demonstrations.
2. Design authentication, customer isolation, metering, and audit architecture.
3. Validate one paid pilot offer with prospective customers.
4. Obtain explicit approval before enabling paid API usage or any paid infrastructure.
5. Launch only after the relevant rollout gates pass.
