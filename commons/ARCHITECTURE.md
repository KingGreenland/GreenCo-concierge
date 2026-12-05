# GreenCo Digital Commons — architecture baseline

## Mission

The Commons is the persistent coordination and identity layer. Compute servers
are replaceable workers. No individual application server is the authoritative
home of Commons identity, durable data, or public routing.

## Target topology

- **Control plane:** stateless, horizontally replicated API instances. It
  stores desired state and node/workload registry in an independently operated
  durable database.
- **Data plane:** portable container workloads on replaceable nodes across
  providers. Images are pinned by immutable SHA-256 digest.
- **Persistent data:** separately replicated database/object storage with
  tested point-in-time recovery. Application containers must be disposable.
- **Traffic plane:** independently hosted DNS/global traffic manager with
  health-based routing and controlled cutover.
- **Identity plane:** owner identity, service identities, per-node credentials,
  short-lived tokens, audit trail, and least-privilege roles. No trust based on
  source IP or phone number alone.
- **Recovery plane:** offline configuration exports, encrypted backups, and
  documented restore drills.

## Required invariants

1. A compute node can be drained, replaced, or lost without losing authoritative
   Commons state.
2. The control plane itself must run redundantly and must not rely on the node
   it manages.
3. A workload is portable only if its runtime, configuration, secrets, storage,
   network dependencies, and external integrations are portable too.
4. A migration is not complete until target health, data consistency, session
   continuity, queue continuity, traffic routing, and rollback are verified.
5. No source node is released until the target is healthy and the rollback
   window is closed.
6. Provider credentials and user data never enter public Git content or logs.
7. All provisioning, traffic changes, paid resources, and destructive actions
   require an explicit approval policy.

## Migration protocol

1. Resolve target capability and policy eligibility.
2. Verify image digest, runtime compatibility, secret availability, and
   network policy.
3. Verify database replication lag and recoverability.
4. Start a shadow target instance.
5. Run health, dependency, session, and queue checks.
6. Obtain owner authorization for cutover.
7. Shift traffic through the independent traffic plane.
8. Observe error rate and latency during a defined bake period.
9. Retain source for rollback; release only after approval.

## Current implementation status

The first code slice is an authenticated registry and migration-plan API.
It stores node and workload metadata in PostgreSQL and reports health. The
migration endpoint creates a **plan only**. It does not provision nodes,
copy data, route traffic, transfer sessions, or execute migrations.

The first version uses a single configured API token for its administrative
boundary. This is a development-only bootstrap, not production-grade node
identity. Before exposing it to node agents or production traffic, implement
per-node credentials or mutual TLS, token rotation, role separation, rate
limiting, audit records, and secret management.

## Production blockers

- Multi-instance control-plane deployment and failover tests.
- Independent database provider or verified cross-provider replication,
  backup, restore, and point-in-time recovery.
- Object storage abstraction and replication.
- Per-node cryptographic identity and signed, replay-resistant heartbeats.
- Provider adapters for at least two independent hosting providers.
- Independent DNS/traffic manager and verified health-based failover.
- Workload orchestrator and immutable image registry.
- Durable job queue and idempotent migration state machine.
- Observability, alerting, security review, and disaster-recovery exercises.
- Explicit owner approval for any spend or production cutover.

## Deployment note

Dockerfile.commons builds a portable container. DATABASE_URL and
COMMONS_API_TOKEN must be configured through a secret manager or private
provider environment. Never commit their values. The service must not be
deployed as a single instance and described as highly available. A single
Render instance is only a development pilot; Render is not the multi-provider
architecture itself.


## Static hosting service — first deployable workload

The repository now includes a separate read-only static hosting service in
`commons_static_host.py`, packaged by `Dockerfile.static-host`. It maps
explicit hostnames to isolated site directories under `commons/sites/`.
It has no upload or administration API and does not depend on the concierge
or the control-plane database. The sample site is served only for the
explicit `localhost` mapping until a real deployment hostname is selected
and added to the host map.

The static host rejects unknown hosts, hidden paths, traversal attempts,
and symlinks that resolve outside the selected site directory. It supports
GET/HEAD only, runs as a non-root container user, and exposes a simple
`/health` endpoint. Regression tests are in
`test_commons_static_host.py`.

This is a first static hosting workload, not yet a roaming hosting network.
Provider deployment, custom-domain/TLS setup, deployment automation,
persistent user storage, replicated object storage, DNS failover, and
cross-provider migration remain future work. Do not expose an administrative
control panel through this static service.
