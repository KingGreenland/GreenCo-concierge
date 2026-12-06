# GreenCo Adaptive Resource Provisioning

Status: **Implemented as a planning policy prototype; not connected to live provisioning.**

## Objective

GreenCo must not treat one shared development workspace as a fixed capacity ceiling. The Coordinator may identify and propose additional isolated workspaces, workers, task queues, databases, services, and temporary test environments as project demand grows. Existing tasks and services must remain isolated from expansion work.

## Operating sequence

1. Detect a capacity or capability gap and create a unique request ID.
2. Search the resource inventory for an active, compatible resource with sufficient unused capacity.
3. Reuse a compatible resource before proposing another one.
4. If none fits, classify the request by resource type, tenant, data sensitivity, provider, cost, isolation, exposure, production impact, and reversibility.
5. Produce a plan and explicit approval gates.
6. Build only after the relevant authorization is present.
7. Validate health, isolation, connectivity, capacity, and failure recovery.
8. Register the resource, owner, purpose, dependencies, location, cost, lifecycle, and health in the master inventory.
9. Connect it to the Coordinator using typed task contracts and least-privilege permissions.
10. Monitor utilization, errors, queue depth, cost, and duplication; propose expansion or retirement when justified.

## Authority and safety boundaries

- Master Concierge retains overall coordination authority; the Coordinator manages task/resource orchestration.
- The system may automatically reuse compatible resources.
- A zero-cost, non-production logical workspace/task queue/test environment may be proposed for automatic creation when it is isolated and uses an approved internal provider.
- Any paid resource requires explicit owner approval. The $300 initial capital ceiling remains in force; it is not an automatic spending allowance.
- New external providers, public exposure, production changes, destructive actions, permission changes, and confidential/restricted data handling require review and the applicable explicit approval.
- No agent may approve its own request, silently raise its budget, alter authorization policy, or deploy a production change.
- Customer data must remain tenant-isolated. Confidential/restricted data must not be placed in a shared or unisolated resource.
- Resource requests are idempotent: repeated request IDs must not create duplicate resources.
- Failed provisioning attempts must be logged with the request, stage, error, and recovery status; they must not be reported as completed.
- Retirement is a proposal only until data retention, dependency, backup, and owner-approval requirements are satisfied.

## Prototype implementation

- `resource_provisioner.py` implements inventory matching, capacity-aware reuse, duplicate-request detection, and approval-gated plans.
- `test_resource_provisioner.py` covers reuse, logical creation, spending/provider gates, production/exposure gates, tenant isolation, duplicate requests, serialization, and input validation.
- All plans explicitly report `execution_authorized: false`. This module does not call Render, GitHub, databases, or cloud provisioning APIs.

## Not yet implemented

- Persistent resource inventory and audit event store.
- Coordinator/Concierge integration and authenticated admin review UI.
- Live health/capacity telemetry and dependency graph.
- Provisioning adapters for Render or other providers.
- Provisioning executor, rollback/cleanup, quotas, and failure-recovery workers.
- End-to-end staging tests and verified deployment.

## Release gates

1. Run the new unit tests and the complete existing regression suite.
2. Review code and policy behavior.
3. Connect the module to a persistent inventory only after authentication and tenant controls are ready.
4. Add an approval workflow with immutable actor/action/time records.
5. Add provider adapters in dry-run mode first; verify exact cost and configuration.
6. Obtain explicit approval before any paid, external, or production provisioning.
7. Test isolated provisioning, interruption recovery, duplicate prevention, and rollback in staging.
8. Deploy only after owner approval and a verified passing test run.
