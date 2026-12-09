# Distributed Systems and Cloud Architecture
**Volume:** K-016 · **Version:** 1.0 · **Language:** English · **Provenance:** Original GreenCo-authored curriculum

## Distributed-systems realities
Networks fail, messages duplicate or reorder, clocks differ, nodes restart, and dependencies become unavailable. Design for partial failure rather than assuming one reliable global process.

## Core concepts
Understand DNS, TLS, load balancing, service discovery, API gateways, queues, pub/sub, caches, object storage, relational databases, replicas, partitions, consensus, leader election, and distributed tracing.

## Consistency and coordination
Distinguish strong consistency, eventual consistency, read-your-writes, and causal ordering. Define the consistency needed by each business invariant. Use transactions where supported; use sagas and compensating actions for multi-service workflows.

## Reliability patterns
Use timeouts, bounded retries with jitter, circuit breakers, bulkheads, backpressure, idempotency keys, leases, heartbeats, dead-letter queues, graceful shutdown and health checks. Do not confuse liveness with readiness or readiness with correctness.

## Cloud architecture
Separate compute, storage, identity, networking, secrets, observability and deployment. Prefer private service-to-service communication for internal systems. Scope network access narrowly. Record provider-specific assumptions and verify current platform documentation.

## Multi-agent coordination
Treat the durable queue as the source of truth for assignment state. Each task needs a unique ID, accountable lead, capability contract, dependencies, lease, retry policy, notes, evidence and terminal status. A helper is not complete until its result is persisted and checked by the lead.

## Capacity and cost
Estimate concurrency, throughput, queue depth, storage, egress, compute and provider charges. Apply quotas and admission control. Do not provision paid resources or change plans without owner approval.

## Failure and recovery
Model dependency outages, stale heartbeats, split-brain attempts, queue poison messages, database failover, schema mismatch and restore scenarios. Run controlled recovery tests in isolated environments.

## Design checklist
- Define trust boundaries and failure domains
- Make ownership and service scope explicit
- Specify consistency and idempotency
- Bound resource use and retry storms
- Instrument state transitions and correlation IDs
- Test restart, failover and rollback
- Preserve evidence without leaking secrets
