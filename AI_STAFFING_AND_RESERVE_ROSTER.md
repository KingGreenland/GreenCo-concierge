# AI Staffing and Reserve Roster

**Recorded:** 2026-12-06  
**Purpose:** Consolidate overlapping specialist responsibilities into nine accountable role definitions and preserve a controlled reserve pool for future reprogramming.

## Important runtime distinction

This is an architecture and staffing-control record, not proof that nine independent AI agents are deployed. The current release audit identifies the Concierge orchestrator and specialist-agent runtime as not yet implemented/verified. The verified Render account currently exposes the public Concierge web service, an evolution-test web service, and a static site; these are application services, not evidence of nine AI workers.

No running service, process, model instance, or database record has been stopped or deleted as part of this roster decision. Do not suspend a Render service to simulate moving an AI role into reserve.

## Nine retained operational role definitions

These are the nine roles to retain in the target active architecture. They are logical responsibilities, not claims of currently running agents.

| Position | Retained role | Accountable responsibility | Consolidation rule |
|---|---|---|---|
| 1 | Master Concierge / Project Director | Own intake, project graph, prioritization, customer-facing coordination, escalation and status | Merge duplicate concierge/director functions into one accountable lead |
| 2 | Master Control / Operations Coordinator | Route work, manage dependencies, workload limits, retries and health signals | One control plane; specialist agents do not create competing routing authorities |
| 3 | Research & Information | Search, source verification, citations, knowledge retrieval and evidence summaries | Merge overlapping research/information-gathering functions |
| 4 | Requirements & Planning | Clarify requests, define scope, acceptance criteria, milestones and task contracts | Keep requirements analysis separate from implementation |
| 5 | Software Architecture & API Discovery | Select architecture, integrations, data models, interfaces and technical constraints | Consolidate architecture and existing-software/API discovery |
| 6 | Programming & Product Creation | Build or adapt approved software, scripts, workflows and digital deliverables | One implementation owner; front-end/back-end/mobile skills can be task-level specializations |
| 7 | QA, Security & Compliance Review | Independent testing, dependency/secret checks, security review and release evidence | Reviewer must be independent of the agent that produced the work |
| 8 | Integration & Deployment | Assemble components, verify compatibility, prepare releases and deployment plans | Production deployment remains approval-gated |
| 9 | Delivery & Customer Support | Package artifacts, documentation, handoff, customer feedback and support coordination | Consolidate delivery and support coordination without granting approval authority |

## Ready for Action — reserve slots 1–9

Reserve labels are stable future assignment slots. They are intentionally unassigned until a real agent instance, its source/configuration, specialization, dependencies, and last-known-good version are identified.

| Reserve slot | Status | Assignment |
|---|---|---|
| Ready 1 | Awaiting inventory | Unassigned |
| Ready 2 | Awaiting inventory | Unassigned |
| Ready 3 | Awaiting inventory | Unassigned |
| Ready 4 | Awaiting inventory | Unassigned |
| Ready 5 | Awaiting inventory | Unassigned |
| Ready 6 | Awaiting inventory | Unassigned |
| Ready 7 | Awaiting inventory | Unassigned |
| Ready 8 | Awaiting inventory | Unassigned |
| Ready 9 | Awaiting inventory | Unassigned |

## Duplicate retirement and reprogramming policy

1. Compare actual agent IDs, runtime process IDs, model/provider configuration, task permissions, tool access, code version, memory/work-table ownership and dependency references.
2. A role is a duplicate only when its responsibilities and authority materially overlap another role and no distinct dependency requires it.
3. Keep the most capable tested implementation as the primary for that responsibility.
4. Move a redundant instance to reserve only after checking that no live task, scheduled job, customer session, database writer, queue consumer or service depends on it.
5. Preserve its code, configuration template, work history, test results and rollback reference. Never copy secrets into the reserve record.
6. Reprogram a reserve instance for a distinct unmet specialization; run isolated tests before it can be activated.
7. Reactivation requires health checks, permission review, regression tests and an authorized release.
8. Do not delete agent history or source merely to reduce clutter. Apply retention/cleanup only after backup, dependency verification and audit.

## Current disposition

- **Retained:** Nine target role definitions above.
- **Reserve:** Nine empty Ready for Action slots established for future assignment.
- **Confirmed duplicate agent instances:** None can currently be identified from the verified deployment inventory.
- **Instances actually moved out of service:** None. The current release audit does not verify a running specialist-agent runtime to reclassify or stop.
- **Next technical gate:** Implement or inspect a persistent agent registry and runtime inventory, then map real IDs to these roles and reserve slots before changing any live worker state.
