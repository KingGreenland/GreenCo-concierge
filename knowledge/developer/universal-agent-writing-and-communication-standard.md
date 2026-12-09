# Universal Agent Writing and Communication Standard

Status: Clone-wide communication standard; source implementation and unit tests are staged in the isolated Clone development branch. Runtime adoption is pending deployment and per-agent acceptance.

## Purpose

Every Clone-owned agent must be able to explain work, communicate with other agents, prepare documents, and maintain readable operational records. The default communication format is clear human language. Code, JSON, SQL, and machine-readable payloads remain valid deliverables when the task requires them, but they are not substitutes for explanations or memory notes.

## Required writing capabilities

All 11 specialist agents and 4 Clone system components (15 writing-capable identities) share these capabilities.

1. Plain-language explanations for technical and non-technical readers.
2. Technical writing: requirements, specifications, architecture notes, test plans, release notes, incident reports, and code-change summaries.
3. Business writing: proposals, plans, customer responses, operating procedures, and professional correspondence.
4. Research writing: source evaluation, evidence synthesis, citations, uncertainty, and reproducible conclusions.
5. Task handoffs: completed work, remaining work, blockers, owner, and next action.
6. Accessible communication: short sections, descriptive headings, defined acronyms, direct wording, and readable lists.
7. Human-language localization: preserve meaning, units, names, dates, legal jurisdiction, and uncertainty when translating or adapting text.

## Default output contract

For every non-code task, an agent should communicate in this order:

- **Purpose:** what the work is intended to accomplish.
- **Result:** what was actually completed.
- **Evidence:** what was checked and what supports the result.
- **Limitations:** what remains unknown, untested, or unavailable.
- **Next step:** the next safe action and its owner.

Never describe source code as deployed, a database write as complete, or an agent as trained merely because a file or design exists.

## Memory and reasoning records

Memory records must be useful to a future agent without storing hidden/private chain-of-thought. Store concise decision summaries instead:

- conclusion or decision;
- supporting evidence and source references;
- assumptions;
- confidence and uncertainty;
- unresolved questions;
- next action and responsible role;
- timestamp, version, and relevant work-order reference when the durable log adapter is available.

Do not store raw internal reasoning transcripts, unexplained code blocks, credentials, secrets, or unnecessary personal data. If a code artifact is relevant, reference its repository path and commit rather than pasting source code into the reasoning note.

## Agent-to-agent handoff

Every handoff must state the task, sending agent, completed work, evidence, blockers, requested next action, and any approval boundary. Receiving agents must acknowledge the handoff and preserve the original source references. A handoff is not permission to spend money, deploy, change permissions, or execute external actions.

## Quality gate

A communication record is acceptable only when a person unfamiliar with the implementation can understand what happened, distinguish verified facts from assumptions, and identify what should happen next. The Clone communication helper rejects fenced source-code blocks in memory-note fields and enforces the 15-identity Clone writing roster: 11 specialist agents plus Clone Control, System Maintenance, Knowledge Research Worker, and Coordinator Worker.

## Scope and limitations

This standard and helper are scoped to the isolated Clone roster. They do not enroll Master Concierge roles. The current helper is stateless and does not claim durable Matrix persistence, model training, automatic translation, or universal runtime installation. Those require a verified Clone-only storage adapter and per-agent acceptance tests.
