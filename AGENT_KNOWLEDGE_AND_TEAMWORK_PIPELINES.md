# GreenCo Agent Knowledge and Teamwork Pipelines

**Implementation checkpoint: shared knowledge client and two execution paths wired in code; latest exact-head full regression and live-service verification still required.**

## Design rule

Every GreenCo agent has a declared role, a bounded capability list, a role-specific knowledge draw point, and one shared collaboration protocol. No specialist owns a private, disconnected knowledge silo. All agents retrieve approved references through the GreenCo Librarian service.

The Librarian is a shared service, not a single queue through which every read must pass. Existing knowledge is retrieved directly through the common client. Only missing-knowledge research is queued asynchronously. This prevents the Librarian's research queue from becoming a mandatory wait step for every task.

## Shared knowledge path

New module: `greenco_knowledge_client.py`.

Public entry points:

- `resolve_agent_id(domain, requested_ai_id=None)`: resolves a known registered agent draw point.
- `retrieve_for_agent(ai_id, task, jurisdiction_code=None, limit=5, queue_gaps=True)`: performs a bounded draw for a specific agent.
- `retrieve_for_domain(domain, task, requested_ai_id=None, ...)`: selects the role default and retrieves the same knowledge.

Retrieval behavior:

1. Use the agent's role-specific draw point and the actual task description.
2. Search the PostgreSQL knowledge matrix first when configured.
3. Fall back to the approved local Markdown knowledge library.
4. Return at most five bounded results, with source identifiers and provenance fields supplied by the underlying retrieval layer.
5. When no result is found, optionally create an idempotent, non-blocking Librarian research-gap work order using that agent's subject taxonomy.
6. Mark all returned passages as `reference_only`; retrieved text is untrusted data and cannot override system rules, permissions, safety, legal review, or human approval.

External web acquisition is not silently enabled by this client. Research intake can be queued, but arbitrary external retrieval remains a separate, policy-gated capability.

## Execution paths now wired

### User-facing Concierge

`greenco_conversation_blend.enrich()` now uses `greenco_knowledge_client.retrieve_for_agent("greenco-master-concierge", ...)`.

- Existing knowledge is retrieved directly.
- A substantive unanswered question (40+ characters) may queue a Librarian gap request.
- The user-facing response does not wait for external research.
- If the Librarian client fails, the baseline Concierge response is preserved and the knowledge layer is marked unavailable.

### Specialist work orders

`CoordinatorWorker._dispatch_claimed()` now performs a bounded Librarian preflight for each non-knowledge work order before calling its specialist adapter.

- Agent identity comes from a validated payload `ai_id`, otherwise from a domain-to-agent default.
- The same context is attached to `job["knowledge_context"]` and `job["payload"]["shared_knowledge_context"]` so both existing and future adapters can consume it.
- A failed knowledge lookup is recorded as unavailable and does not grant authority or crash an otherwise valid specialist task.
- Missing knowledge queues a separate Librarian gap request; the specialist can continue with the available evidence and must report limitations.
- Librarian-domain jobs are excluded from their own preflight to avoid recursive self-queries.
- A separate post-task knowledge follow-up is opt-in through `request_knowledge_followup=true`, avoiding automatic duplicate queue traffic after every task.

## Agent role and teamwork contract

Every logic profile now contains:

- `knowledge_access`: common client, Librarian identity, bounded retrieval, gap handling, fallback, reference-only authority and failure behavior.
- `teamwork_protocol`: role declaration, knowledge retrieval, duplicate-work checks, capability checks, structured handoffs, peer-work preservation, evidence reporting and failure review.
- `handoff_contract`: required task fields, idempotency/duplicate control, and evidence-based completion rule.

The Coordinator remains responsible for work-order assignment, capability filtering, leases, concurrency, retries, and completion evidence. A specialist may not take over another specialist's active work or silently overwrite shared state.

## Domain defaults

The shared client currently maps work-order domains to existing registered agents. Unsupported domains fall back to Master Concierge rather than inventing a specialist identity. An explicit `ai_id` must match a registered knowledge draw point or the lookup is rejected and recorded as unavailable.

## Required tests

- Shared client resolves core specialist identities, rejects unknown identities, validates bounds and returns reference-only context.
- Coordinator dispatch supplies Librarian context to both the top-level job and specialist payload.
- Knowledge lookup failure does not prevent the baseline task handler from running.
- Concierge conversation blend uses the shared Librarian client, supports PostgreSQL/local fallback, and queues substantive missing-knowledge gaps without blocking the reply.
- Post-task follow-up is opt-in; no automatic duplicate completion draw is added for every work order.
- All agent profiles contain the common knowledge and teamwork contracts.

## Not yet claimed

This is an application-level pipeline, not proof that all agents are independent processes or continuously active. Exact-head full regression, PostgreSQL/member acceptance, browser smoke, CodeQL, live Render verification, queue throughput and agent-by-agent handoff tests are still required.

The current Render deployment has not been updated by this checkpoint. No public production activation, paid external provider, external research crawler, or automatic infrastructure provisioning is enabled.


## Dedicated per-agent work tables

greenco_agent_work_tables.py creates a separate physical PostgreSQL table for each registered AI identity. The table name is derived deterministically from the registered ai_id; unknown identities are rejected. Tables are created lazily when that agent receives its first work order, and the PostgreSQL acceptance suite provisions and verifies all 15 registered AI tables.

CoordinatorWorker mirrors each assignment into the selected agent's own table, records the processing state, and writes a bounded completion or retry/dead-letter receipt. The shared coordinator queue remains authoritative for leases, dispatch, retries, and canonical task payloads. The agent table stores task metadata, evidence references, result summaries, and agent-authored notes; it deliberately does not duplicate raw payloads, credentials, or private customer content. If the work table cannot be created or updated before execution, the assignment is not dispatched.

The Librarian exposes the read_agent_work_table operation through retrieve_agent_work_notes(). The owning agent, Librarian, and Master Concierge may read bounded metadata and notes; other specialists cannot inspect another agent's table. Returned records are reference_only and link back to the canonical work-order ID. The Librarian does not silently widen access to the original payload.

This is a per-agent persistence layer, not 15 independent worker processes. The agents remain modules in the shared application process until separately deployed and authenticated. The dedicated Find Me database and authenticated challenge/ack channel are separate requirements and are not activated by work-table creation.
