# API Integration and Workflow Engineering
**Volume:** K-013 / K-027 · **Version:** 1.0 · **Language:** English · **Provenance:** Original GreenCo-authored curriculum

## Integration contract
For each integration define owner, purpose, endpoint or event, schema, authentication, authorization, rate limits, timeout, retry rules, idempotency, data classification, error mapping, observability and version policy.

## HTTP and API fundamentals
Understand methods, status codes, headers, content types, pagination, conditional requests, caching, webhooks and OAuth concepts. Validate TLS and hostnames. Use allowlisted destinations and bounded response sizes. Never assume an HTTP 200 response means the business operation succeeded.

## Events and queues
Use stable event IDs, schema versions, producer identity, timestamps and correlation IDs. Consumers must be idempotent. Define ordering, duplicate delivery, retry delay, poison-message handling, dead-letter review and replay controls.

## Workflow design
Represent work as explicit states and transitions. Each step needs preconditions, outputs, timeout, retry policy, compensation or recovery behavior and evidence. Keep long-running work asynchronous and expose progress to the caller.

## Connector security
Use scoped credentials, minimum permissions and explicit user consent. Do not pass credentials through prompts or logs. Verify connector identity and requested action. Require human approval for spending, external publication, destructive changes and production release.

## Failure handling
Distinguish transient, permanent, validation, authorization and dependency failures. Retry only safe operations. Use idempotency keys to avoid duplicate effects. Preserve partial results and identify the exact failed step.

## Testing
Test schemas, authentication, denied permissions, expired credentials, throttling, timeouts, duplicate events, out-of-order events and dependency outages. Use provider sandboxes where available and clearly label synthetic evidence.
