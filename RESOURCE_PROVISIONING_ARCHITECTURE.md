# GreenCo Resource and Workspace Provisioning Architecture

**Status: required capability; design recorded, implementation not yet built or enabled.**

## Objective

GreenCo must not be limited to one shared workspace, one application, one database, or a fixed list of workers. The Concierge should be able to recognize when a task needs a new program, worker, isolated test environment, logical workspace, project, service, database, workflow, or other supported resource; delegate design and creation to the correct specialist; and return the finished task with evidence.

The system should first reuse an existing resource when it is suitable. It should create a separate resource when isolation, scale, reliability, data classification, incompatible dependencies, capacity, or task ownership justify one.

## Proposed specialist

Create a dedicated **GreenCo Infrastructure and Workspace Architect AI**. It works with:

- Master Concierge: owns the user request, priorities, and final reporting.
- Coordination AI: decomposes the task, assigns specialists, tracks work orders, prevents duplicates, and verifies handoffs.
- Program Creation AI: designs and generates application code.
- Fix Coding AI: reviews source, dependencies, security findings, and test results.
- Creator Agent: handles technical/product design artifacts.
- Librarian: gathers approved platform documentation and records source provenance.
- Program Evolution AI: monitors lifecycle evidence and proposes improvements.

The Infrastructure and Workspace Architect owns infrastructure discovery, capacity assessment, resource plans, dependency graphs, infrastructure templates, provisioning requests, health checks, and teardown proposals. It must not grant itself additional permissions.

## Provisioning lifecycle

1. **Intake:** identify the task, deliverable, owner, deadline, data sensitivity, reliability needs, and expected load.
2. **Capability match:** determine whether an existing agent, program, service, or environment can safely handle it.
3. **Capacity and isolation check:** inspect current services, queues, databases, quotas, network boundaries, and deployment state.
4. **Architecture:** design the smallest suitable resource set; document dependencies, region, availability, backup, monitoring, security, and rollback.
5. **Cost and risk review:** calculate known costs and identify unknown costs. Unknown pricing is not zero cost.
6. **Approval gate:** show the complete plan, resource changes, data movement, permissions, recurring charges, and rollback plan to the owner. No purchase, paid resource, external provider, public exposure, or production change without explicit authorization.
7. **Provision:** use supported provider APIs or reviewed infrastructure-as-code templates. Make operations idempotent and attach GreenCo owner, purpose, environment, cost-center, and lifecycle metadata.
8. **Validate:** test health, identity, permissions, network policy, data isolation, backups, monitoring, and required application behavior.
9. **Register:** record the resource ID, provider, region, purpose, owner, dependencies, configuration version, current status, health evidence, and last verification time in the GreenCo resource inventory.
10. **Operate:** monitor usage, failures, capacity, queue depth, cost, and security signals. Scale only within previously approved limits.
11. **Retire:** propose cleanup when no longer needed; preserve required records and backups. Destructive deletion requires explicit approval.

## Resource types

The architecture should support, where the provider and account permissions permit:

- Logical project/workspace and environment boundaries.
- Web services, private services, static sites, background workers, and scheduled jobs.
- Databases, caches/queues, object/file storage, and backups.
- Workflow definitions, versioned tasks, isolated test runners, and temporary sandboxes.
- Application repositories, generated programs, build/test pipelines, and documentation spaces.
- Monitoring, logs, metrics, alerts, and incident/recovery records.

A provider account or organization workspace is not assumed to be creatable through every API. If a provider does not expose a supported operation, the system must produce an owner-facing setup request instead of pretending the workspace was created.

## Required guardrails

- Default to development/test isolation; production is a separate environment and authority boundary.
- Deny network egress by default; permit only documented, approved destinations.
- Keep secrets in provider secret stores; never write credentials to source, logs, public sites, or generated recovery files.
- Enforce least privilege and per-resource identity. A worker receives only the permissions needed for its assigned task.
- Separate customer/tenant data and apply retention, deletion, encryption, and access-control requirements.
- Do not widen database IP allowlists, expose private services, create public endpoints, or move data without explicit approval.
- Track direct and transitive dependencies, source provenance, SBOM, license notices, and security findings.
- Apply hard resource quotas and cost caps only after the owner approves the caps. Before that, all paid provisioning remains approval-gated.
- Provide dry-run plans, idempotency keys, full audit logs, health checks, rollback, and safe cleanup.
- Detect duplicate resources and reuse suitable existing resources rather than creating unnecessary copies.
- Keep failure review separate from repair execution. Record each failure and propose a fix; do not automatically change the system until the owner enables that later stage.

## Current Render workspace findings (2026-12-06)

- Confirmed workspace: `My Workspace` (`tea-dc82m7mtlv9c73c8utug`).
- Current resources: `greenco-concierge-evolution-test` (free web service), `greenco-concierge` (free web service), `greenco-ghost-space` (static recovery site), and `greenco-concierge-db` (free PostgreSQL).
- No Render Workflows or registered Workflow Tasks were returned for this workspace.
- The test service is configured with auto-deploy off and is running commit `06d3fbf52e3c979577d532201c5a08b419d3683b`; this is behind the current development branch head. No deployment was performed during this inspection.
- The live test service reports 6 worker records and zero stale workers in its latest observed cycle, but those are runtime records, not six separately provisioned Render services.
- The latest observed queue snapshot was degraded: 22 queued, 2 processing, 2 retry-wait, 16 dead-letter, 7 blocked-approval, and 59 completed work orders; the Librarian queue had 235 queued items. These are observed counts at the time of the log, not a guarantee of current counts.
- The existing database has an empty IP allowlist. Hosted Render MCP read-only queries were blocked by that network policy. The allowlist was not changed.
- The Ghost Space is a public static recovery/continuity page, not an execution environment, database, worker host, or private workspace.
- The live test service has a successful Render `/health` check in its application logs, but external request logs and HTTP metrics were empty in this inspection. The chat experience and customer-facing workflows therefore remain unverified.

## Completion gates

This capability is not ready for automatic provisioning until:

- Its requirements, threat model, cost policy, and supported provider API matrix are approved.
- Resource inventory and duplicate detection are reliable.
- Dry-run planning and cost estimation are tested.
- Least-privilege identities, secret handling, network policy, and tenant isolation pass tests.
- Provisioning, validation, rollback, and teardown are idempotent and audited.
- Failure injection, quota exhaustion, partial failure, and recovery tests pass.
- Human approval and no-cost/paid-resource boundaries are enforced in integration tests.
- Owner explicitly authorizes any production activation and any pre-approved autonomous resource budget.

Until then, the AI may research, design, simulate, and prepare provisioning plans only. It must not create infrastructure or incur costs autonomously.
