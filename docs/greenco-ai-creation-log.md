# GreenCo Global AI creation log

**Log entry date:** 2026-12-05  
**Scope:** GreenCo Concierge repository and deployments known from the current development record.  
**Rule:** A code component, a deployed application, and a separate runtime instance are distinguished. Availability is not inferred from creation or a successful build.

## Recorded creations

| Log ID | Created AI / component | Type | Evidence / reference | Availability |
| --- | --- | --- | --- | --- |
| GC-AI-001 | GreenCo Master Concierge | Primary Concierge application | `app.py`, `greenco_conversation_ai.py`; primary Render service previously identified as `greenco-concierge` | Unknown; live runtime not verified by this log |
| GC-AI-002 | GreenCo Concierge Evolution Test | Isolated test deployment/instance of the Concierge, not a separate model | Render service `greenco-concierge-evolution-test`; feature branch `feature/concierge-evolution-coordinator` | Unknown; latest runtime verification pending |
| GC-AI-003 | GreenCo Conversation AI | Conversation/intent engine | `greenco_conversation_ai.py`, version `greenco-conversation-ai/0.2.0` | Unknown |
| GC-AI-004 | GreenCo Reasoning Core | Planning, constraints, risks, and verification component | `greenco_reasoning_core.py`, version `greenco-reasoning-core/0.3.0` | Unknown |
| GC-AI-005 | GreenCo Conversation Blend | Additive conversation/knowledge/reasoning composition | `greenco_conversation_blend.py`, version `greenco-conversation-blend/0.1.0` | Unknown |
| GC-AI-006 | GreenCo Coordination AI | Advisory coordination and evidence-staging component | `concierge_coordination_ai.py` | Unknown |
| GC-AI-007 | GreenCo Master Control | Master coordination packet and authority-boundary component | `greenco_master_control.py`, version `greenco-master-control/0.1.0` | Unknown |

**Date qualification:** 2026-12-05 is the date these entries were consolidated into
this log. It is not asserted to be the original creation date of each component;
original creation timestamps were not consistently recorded in the available
development history.

## Not counted as created AI agents

The following were discussed or prototyped, but the available record does not
establish a separately implemented AI agent for each, so they are not falsely
listed as creations:

- Proposed investment roles: Market AI, Quant AI, Mining AI, Risk AI,
  Challenger AI, and an investment Coordinator.
- Proposed industrial roles: Engineering, Production, Materials, Robotics,
  Logistics, and building/equipment specialists.
- AI Programs prototypes: Business Workflow Planner, Research Question Builder,
  and Scientific Pattern Explorer. These are program tools, not independently
  verified AI agents.
- The Render job named “investments and market funding”; a job name alone does
  not prove that an AI agent was implemented.
- A “cloned master concierge” mentioned during testing; no distinct module or
  deployment identifier is established in the current record, so it is not
  double-counted pending identification.

## Audit and availability rules

- Every additional AI creation gets a unique log ID and stable registry ID.
- The creation date and source/module or deployment reference are recorded.
- Availability starts as `unknown` until an actual runtime check.
- A test deployment is tracked separately from its parent application, but is
  not misrepresented as a new model.
- Proposed agents are added only when implementation evidence exists.
- No log entry activates an agent, grants permissions, or authorizes spending.

The matching machine-readable seed inventory is maintained in
`greenco_ai_registry.py`; its persistent database events are written when
`register_core_components()` is executed by the application.
