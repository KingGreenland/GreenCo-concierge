# Clone Cross-Training and Collaborative Assignment Contract

ID: CLONE-CROSS-TRAINING-001  
Scope: Isolated Clone only. Master and legacy identities are excluded.  
Status: Source implementation and unit tests added; CI and runtime integration remain unverified.

## Operating principle

Every specialist maintains a deep primary specialty while learning enough shared and adjacent skills to help with other work. Specialization determines who leads; cross-training determines who can help. No role is reduced to a single-task machine, and no role is represented as expert in every discipline.

## Capability layers

1. Primary capabilities: the agent's strongest, accountable specialty. Prefer a matching primary specialist as lead.
2. Cross-trained support capabilities: adjacent skills the agent may contribute under the lead's plan.
3. Shared foundations: requirements analysis, research synthesis, documentation, testing support, data quality, and handoffs. These enable broad participation without granting specialist authority.
4. Learning gaps: skills not yet demonstrated remain uncovered; the planner reports them rather than inventing competence.

## Work assignment rules

- One work order has exactly one accountable lead.
- Helpers are selected only when they contribute a capability not already covered.
- Prefer an available primary specialist as lead. A cross-trained agent may lead only when no available primary specialist matches.
- Idle/ready agents may fill in; busy, offline, or degraded agents are not selected.
- An active assignment is never interrupted or silently reassigned. Ownership changes require an explicit recorded handoff through the authoritative queue.
- Duplicate roster entries are ignored and reported.
- Master, legacy, and unknown identities are rejected.
- Uncovered skills remain visible and block a claim of full coverage.
- The planner is advisory. PostgreSQL work-order idempotency, atomic claims, leases, dependencies, approval gates, and adapter capability checks remain authoritative.
- Planning never executes a task, grants permissions, edits source, deploys, or bypasses owner approval.

## Idle-agent contribution cycle

1. Read the Clone queue and identify work not already claimed.
2. Compare task requirements with registered primary and support capabilities.
3. Select an accountable lead and only useful helpers.
4. Reserve work through the existing idempotent queue; do not rely on a local planner result as a lock.
5. Each helper records its contribution and evidence under the same work-order ID.
6. The lead integrates the work and requests independent verification where appropriate.
7. Release leases and record the result; if blocked, return the task to the queue with a precise blocker.

## Training and evolution

- Shared foundation volumes are available to every agent through the Clone Matrix.
- Specialist volumes deepen primary skills; cross-training curricula target adjacent support skills.
- Training examples are evidence-linked and reviewed. Passing a curriculum test can update a capability level; merely reading a document cannot.
- Capability declarations distinguish learned/reference knowledge from demonstrated execution.
- Each agent's operating log records training assignment, assessment, capability changes, work-order participation, handoff, and verification.

## Implementation boundaries

greenco_agent_cross_training.py provides the current static capability map and deterministic, non-preemptive collaboration planner. Tests cover specialist leadership, fallback participation, helper coverage, busy/active protection, duplicate roster entries, and Master/legacy rejection. The planner is exposed through the Clone Control entrypoint plan_specialist_collaboration and writes an operating-log event. It still does not read live heartbeats or dispatch to the queue. That integration remains blocked until exact-head CI passes and the Clone's live queue scope/worker health are verified.


## Live-roster Concierge queue integration — 2026-12-09

The Clone Control now has an approval-gated submission path that:
1. Requires the exact Clone service scope.
2. Reads the live Clone AI registry and rejects stale heartbeat signals.
3. Maps Clone-suffixed registry identities to the cross-training skill catalogue without changing the real registry IDs.
4. Checks active work orders so busy agents are not selected.
5. Selects one accountable lead and up to the requested number of support candidates only when all requested specialist capabilities are covered.
6. Requires a registered, allow-listed operation for the selected worker adapter; unsupported operations are rejected before queue insertion.
7. Stores the actual Clone lead identity in the work-order payload so existing per-AI concurrency checks and specialist worker-note attribution apply.
8. Stores helper candidates and the roster snapshot as planning metadata. This section described the initial planning-only phase. The later 'Separate helper subtasks and dependency evidence' section supersedes it: distinct helper support work orders are now created and the lead waits for their completion.
9. Queues the order with explicit owner approval required. Queueing is not execution, approval is not deployment permission, and the worker must still pass Clone-only readiness and adapter capability checks.

The authenticated Clone work-order intake endpoint routes requests containing `required_capabilities` through this path. A separate authenticated Clone-only status endpoint returns the durable work-order state, bounded result/evidence and worker notes.

### Remaining acceptance evidence
- Exact-head CI must pass.
- The live Clone registry must contain fresh find-me signals for the selected specialists.
- A synthetic supported software or knowledge operation must be queued, approved by the owner, claimed by the Clone worker, completed by the registered domain adapter, and read back with the correct lead identity and evidence.
- Helper participation remains advisory until distinct helper subtasks and their own evidence are implemented.


## Registered specialist adapters expanded — 2026-12-09

The Coordinator now has local, bounded adapters that match the accountable specialist identity for these domains:

| Work-order domain | Accountable specialist | Registered operation examples | Boundary |
|---|---|---|---|
| `software` | Fix Coding AI | `diagnose_and_propose_repair` | Diagnosis and repair handoff only; no source edits or deployment |
| `program_creation` | Program Creation AI | `create_program_plan` | Reviewable plan only; model source generation remains separately consent- and cost-gated |
| `creator` | Creator Agent | `create_creator_plan`, `generate_openscad` | Planning and bounded starter geometry; no fabrication or physical writes |
| `video` | Video Evolution AI | `create_video_plan` | Production plan only; rendering and publishing remain separate |
| `knowledge` | Librarian | `index_local_library`, `completion_draw`, `research_candidate` | Clone-scoped approved library operations; no arbitrary external ingestion |
| `research` | Reasoning Core | `analyze_request`, `assess_discrepancies` | Structured analysis and evidence triage |
| `engineering` | Integration & Deployment AI | `validate_component_contracts`, `prepare_reproducible_release` | Metadata/evidence validation; no deployment |
| `operations` | Clone Control | Existing approved advisory handoffs | Coordination evidence and owner review only |
| `support` | Any selected cross-trained helper | `cross_trained_support_review` | Separate approval-gated role-specific knowledge/reasoning review; no arbitrary action |

The live-roster planner refuses to queue a request when its selected lead does not match the specialist that owns the selected domain adapter. This prevents a coding worker from receiving a task attributed to Program Creation, or another mismatched specialist. The queue still records the actual Clone lead ID, applies per-AI concurrency protection and stores the bounded support-candidate plan.

Only allow-listed operations are accepted. A generic arbitrary operation string is rejected before enqueue. The queue still requires owner approval for coordinated submissions.


## Separate helper subtasks and dependency evidence — 2026-12-09

For every selected helper, Clone Control now creates a distinct approval-gated `support` work order carrying that helper's actual Clone AI ID and the capabilities it contributes. The accountable lead work order depends on those support orders, so the lead cannot be claimed until helper evidence is complete. The support adapter uses the helper's own knowledge draw point and a bounded Reasoning Core review, records the helper identity in worker notes, and returns a compact support report. A Matrix-unavailable draw is explicitly marked partial; it is not reported as a successful knowledge retrieval.

The queue rechecks a specialist's last-seen heartbeat at claim time, enforces per-AI active-work protection, and requires all dependency orders to be completed in the same Clone scope. The lead receives the completed helper evidence bundle before its domain adapter executes. Helper reference/reasoning subtasks are non-protected and may run without separate approval; the lead work order remains owner-approval-gated.
