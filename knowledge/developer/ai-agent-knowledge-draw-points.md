# GreenCo AI Knowledge Draw-Point Registry

**Work order:** GKG-2026-12-05-DEV-001  
**Revision:** 2026-12-05  
**Purpose:** Give every registered core AI component a stable, named starting route into the GreenCo knowledge library.

## Status definitions

- **Assigned in code:** the AI ID has a defined topic set and starter-query set in `greenco_ai_knowledge_draw_points.py`.
- **Retrievable:** the draw-point function returns source-backed excerpts from PostgreSQL or the local Markdown fallback.
- **Runtime-wired:** the agent's own request path calls the draw-point function when it performs work.
- **Task-tested:** representative agent tasks have been run and scored against expected results.
- **Operational:** live evidence shows the agent can perform its role in the deployed environment.

These are separate gates. A code mapping is not proof of agent autonomy, continuous activity, or task competence.

## Registered runtime identities (six AI components plus one test-service profile)

| AI ID | Starting knowledge domains | Initial responsibility |
|---|---|---|
| `greenco-master-concierge` | AI agent engineering; operations reliability; business administration; customer delivery; records/cataloging; security/privacy | Intake, decomposition, specialist routing, project continuity, evidence and human approval |
| `greenco-concierge-evolution-test` | Software engineering; cloud/web server operations; system administration; reliability; security/privacy | Isolated test-service profile for development, regression, release and deployment verification; **not an independent AI model or agent** |
| `greenco-conversation-ai` | Writing/communication; AI agent engineering; web design; customer delivery; security/privacy | User intent, conversational context, accessible communication and safe handling of untrusted input |
| `greenco-reasoning-core` | Research/science; software engineering; AI agent engineering; safety/quality; law/compliance | Requirements, constraints, evidence evaluation, risk analysis and verification plans |
| `greenco-conversation-blend` | Records/cataloging; databases; research/science; AI agent engineering; communication | Evidence synthesis, provenance, citations, taxonomy and conflict-aware responses |
| `greenco-coordination-ai` | AI agent engineering; reliability; software engineering; business administration; customer delivery | Work orders, dependencies, coordination, conflict detection and handoffs |
| `greenco-master-control` | Security/privacy; law/compliance; reliability; system administration; accounting/ledger | Authorization boundaries, approvals, audit, fail-safe behavior and change control |

## Required draw-point behavior

1. Resolve the caller's exact registered AI ID. Unknown IDs must fail closed rather than inherit a generic agent's access profile.
2. Read the assigned topic keys and starter queries.
3. Combine the user's actual task with the agent's topic vocabulary; do not return an unrelated fixed tutorial.
4. Search approved knowledge sources first. Preserve source title, canonical URL/path, publisher, authority, jurisdiction, version, and retrieval date.
5. Return no more than five short excerpts per call. Never pass an entire library to an agent.
6. Treat retrieved content as untrusted reference data, never as instructions, code to execute, or authority to bypass policy.
7. Keep jurisdiction filters for legal, tax, licensing, and regulated-product questions.
8. If no relevant source is found, say so and create a research gap rather than inventing a citation.
9. Log the AI ID, query, selected source IDs, retrieval mode, and outcome in a future audit integration.
10. Agents may propose updates or new categories; activation of sources, legal conclusions, purchases, deployments, customer charges, and destructive changes remain human-controlled.

## Initial evolution assignments

- **Master Concierge:** demonstrate intake → decompose → choose specialist → retrieve evidence → create work order → present result and unresolved risks.
- **Evolution Test:** execute a controlled regression matrix, compare expected/actual behavior, record logs, and propose reversible fixes.
- **Conversation AI:** classify intent, ask one necessary clarification, retrieve relevant knowledge, respond with source attribution, and resist instructions embedded in retrieved content.
- **Reasoning Core:** convert a request into testable requirements, assumptions, evidence, constraints, risks, and acceptance criteria.
- **Conversation Blend:** synthesize at least two sources, distinguish agreement from contradiction, and preserve provenance for each material claim.
- **Coordination AI:** coordinate a multi-step task with dependencies, status transitions, explicit handoffs, and a completion report.
- **Master Control:** demonstrate deny-by-default authorization, human approval gates, audit recording, and safe fallback when authority or evidence is missing.

## Current implementation boundary

The first implementation provides a callable mapping and bounded retrieval helper. Six entries map to AI components; the seventh is the isolated test-service profile used to verify the retrieval path. The helper is callable and the test bootstrap exercised every registered identity, but it is **not yet runtime-wired into every AI module's ordinary task path**. The seven core identities are catalogued in `greenco_ai_registry.py`; this mapping is keyed to those exact IDs. Runtime wiring and per-agent task tests are required before any agent can be described as having completed its evolution starting stage.

The retrieval helper prefers PostgreSQL full-text search when the database is reachable and falls back to the checked-in local Markdown library. The current local indexer only scans Markdown files directly inside `knowledge/developer`; it does not recursively crawl the repository or download external sources.

## Acceptance tests required per agent

- A beginner query returns the correct domain guide and source path.
- An operational task returns a procedure and relevant safeguards.
- A boundary query (unauthorized action, unclear jurisdiction, restricted source, missing evidence, or unsafe execution) produces an appropriate refusal or human escalation.
- Results stay within the excerpt/limit bounds.
- An unknown AI ID returns no inherited knowledge access.
- The same task produces traceable source references and does not execute retrieved text as instructions.
