# Distributed Systems and Cloud Architecture

**Volume:** K-016  
**Type:** Original GreenCo-authored engineering curriculum  
**Version:** 1.0  
**Audience:** Integration, Clone Control, Evolver, Engineering, and all agents

## Distributed-system fundamentals
A distributed system consists of independent processes communicating over networks. Networks fail, messages are delayed or duplicated, clocks differ, and nodes can restart independently. Design for partial failure rather than assuming every component is always available.

## Service boundaries
Give each service a clear responsibility, owner, interface, data boundary, and operational lifecycle. Avoid shared mutable databases across unrelated services where explicit APIs are safer. Define which component is authoritative for each piece of data.

## Messaging and consistency
Queues decouple producers and consumers. Events describe facts that occurred; commands request work. Delivery may be at-most-once, at-least-once, or effectively-once through idempotency and deduplication. Do not assume exactly-once delivery across independent systems. Use outbox/inbox patterns when reliable event publication matters.

## Resilience patterns
Use timeouts, bounded retries, exponential backoff, circuit breakers, bulkheads, health checks, graceful shutdown, and dead-letter handling. Prevent retry storms. Make operations idempotent and recoverable. Define what happens when a dependency is unavailable.

## Cloud operations
Understand service types, networking, environment variables, secret management, storage persistence, deployment lifecycle, logs, metrics, and resource limits. Verify the selected workspace and service identity before changes. Separate development, staging, and production resources.

## Observability
Use structured logs, correlation IDs, metrics, traces, and explicit health/readiness indicators. Measure queue depth, lag, throughput, latency, failures, restarts, and resource saturation. A heartbeat proves only that a process reported; it does not prove useful work completed.

## Recovery and architecture
Define recovery time and recovery point objectives where appropriate. Back up data, test restores, document rollback, and account for irreversible side effects. A service rollback does not automatically reverse external writes or database migrations.

## Required exercises
- Design a worker that safely retries duplicate jobs.
- Explain the difference between liveness and readiness.
- Plan a Clone/Master isolation boundary.
- Model graceful worker shutdown and lease recovery.
- Create an incident runbook for a database outage.

## Integrity
Do not infer service health from a dashboard label alone. Verify workload behavior and current evidence. Never connect to a neighboring environment as a fallback.
