# API Integration and Workflow Engineering

**Volume:** K-013 / K-027  
**Type:** Original GreenCo-authored engineering curriculum  
**Version:** 1.0  
**Audience:** Program Creation, Integration, Librarian, and all agents

## API contracts
An API contract defines purpose, endpoint or operation, authentication, authorization, request schema, response schema, error codes, rate limits, idempotency behavior, versioning, and audit requirements. Specify required and optional fields, limits, units, defaults, and compatibility guarantees. Never assume a successful HTTP response means the requested business operation completed.

## Integration patterns
Use synchronous requests for short interactions that need an immediate response. Use queues or events for longer work, retries, fan-out, and load smoothing. Define ownership of each record and avoid competing systems of record. Adapters should isolate provider-specific behavior behind stable internal interfaces.

## Reliability
Set connection and response timeouts. Retry only transient failures and use exponential backoff with jitter. Do not retry non-idempotent operations unless an idempotency key or deduplication mechanism makes repetition safe. Track correlation IDs across services. Use dead-letter queues and an explicit recovery process for exhausted retries.

## Workflow state machines
Represent each stage explicitly: queued, claimed, running, waiting, completed, failed, cancelled, or dead-lettered as appropriate. Define legal transitions, lease expiry, ownership, retry policy, approval gates, and evidence requirements. A task is complete only when its adapter ran and its result and evidence are independently verifiable.

## Security
Allowlist operations, validate arguments, authenticate each service, authorize resource scope, and redact secrets. Do not let retrieved task text become shell commands or source code. Limit payload size, concurrency, execution time, and network egress.

## Integration testing
Use fake adapters for deterministic unit tests, contract tests for each boundary, and isolated end-to-end tests for critical workflows. Test duplicate delivery, out-of-order events, partial failure, timeout, worker restart, and unavailable dependencies.

## Required exercises
- Define a versioned contract for knowledge search.
- Design an idempotent task submission endpoint.
- Model lease expiry and retry behavior.
- Test duplicate webhook delivery.
- Explain how to trace a task across three services.

## Integrity
Preserve provider provenance and distinguish accepted, queued, completed, and verified states. Do not claim an external integration works until a real, authorized round-trip is demonstrated.
