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

## Current status and location log

These are implementation classifications based on code and deployment evidence inspected on 2026-12-05. Runtime values refresh through self-report hooks after the updated feature branch is deployed. A module in the same web process is not an independent AI process.

| Log ID | Operational state now | Evolution state | Implementation state | Current location | Current activity / limitation |
| --- | --- | --- | --- | --- | --- |
| GC-AI-001 Master Concierge | Production deployment is live and not suspended; current health/chat not freshly verified | evolving | partially_functional | app.py + greenco_conversation_ai.py; production Render service greenco-concierge on main; test copy on greenco-concierge-evolution-test | Parent web application. Production main branch does not yet contain this self-report update. A service being deployed does not prove the chat widget works. |
| GC-AI-002 Concierge Evolution Test | Last observed health response was HTTP 200 at 2026-12-05T19:27:07Z on the previous deployed commit; new self-report code is not deployed yet | new | partially_functional | Render test service greenco-concierge-evolution-test; feature branch feature/concierge-evolution-coordinator | Isolated test web instance, not a separate model. Chat round-trip not verified by the health request. |
| GC-AI-003 Conversation AI | Not an independent process; current runtime invocation unverified until updated test branch deploys | evolving | partially_functional | greenco_conversation_ai.py | Local Naive Bayes intent classifier and authored response policies; not a general-purpose LLM. Called by the parent Concierge when its chat path runs. |
| GC-AI-004 Reasoning Core | Not an independent process; current runtime invocation unverified until updated test branch deploys | evolving | partially_functional | greenco_reasoning_core.py | Deterministic symbolic decomposition, constraints, risk flags and verification planning; no external actions. |
| GC-AI-005 Conversation Blend | Not an independent process; current runtime invocation unverified until updated test branch deploys | evolving | partially_functional | greenco_conversation_blend.py | Optional additive composition of conversation, local knowledge and symbolic reasoning; preserves baseline response. |
| GC-AI-006 Coordination AI | Not an independent process; current runtime invocation unverified until updated test branch deploys | evolving | partially_functional | concierge_coordination_ai.py | Builds advisory evidence packages and suggested specialist routes; no verified independent minion dispatch or result collection. |
| GC-AI-007 Master Control | Not an independent process; current runtime invocation unverified until updated test branch deploys | evolving | partially_functional | greenco_master_control.py | Produces advisory coordination metadata and retains master authority; specialist execution and child activation are disabled. |

Runtime evidence observed before this update: the isolated test Render service had a live deployment for commit 64a419d9b6b96f90d2f657950769a59461a57af8. Render logs showed GET /health returning 200 at 2026-12-05T19:27:07Z. That is a historical health observation, not verification of the new self-report code or a live chat session. The production Render service's latest live deployment observed was commit adf890145e3d02b17b464e57754a200738d15957 on 2026-12-03. Production was not modified by this work.

Current status API: owner-authenticated GET /api/admin/ai-status on the updated feature-branch test deployment. It returns current status records and append-only event history. It becomes available only after the feature branch is deployed and the database is reachable. The self-report implementation and protected status endpoint are now deployed to the isolated Render test service. Deployment dep-dca6hv7lk1mc739809j0 is LIVE on commit 4ce3f094cb937becc3bdbe1d968f448c56230916 (2026-12-05 19:42:40 UTC). The previous regression mismatch was corrected; the full regression workflow and Conversation AI workflow both passed on this commit, and the member acceptance workflow's PostgreSQL and browser/member acceptance steps passed on the immediately preceding application commit. Render reported the deploy succeeded and no post-deploy error logs were observed. The status rows are written by application startup and /health self-report hooks; the database rows have not yet been independently inspected because the Render database's external IP allowlist blocks the hosted read-only query connection. Production remains untouched.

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
