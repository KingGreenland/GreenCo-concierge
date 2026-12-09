# Testing, Build, Release, and Reliability Engineering
**Volume:** K-013 / K-019 / K-035 · **Version:** 1.0 · **Language:** English · **Provenance:** Original GreenCo-authored curriculum

## Test layers
- Unit tests: deterministic behavior of small functions and modules.
- Component tests: one service or module with controlled dependencies.
- Contract tests: compatibility of API, event and data schemas.
- Integration tests: real interactions among selected components.
- End-to-end tests: a complete user-visible workflow.
- Security tests: authorization, input handling, dependency and configuration controls.
- Performance tests: latency, throughput, resource use and saturation.
- Recovery tests: restart, retry, lease expiry, restore and rollback.

## Test design
Every requirement needs observable acceptance criteria. Include normal, boundary, invalid, adversarial, timeout, partial failure and retry cases. Prefer deterministic fixtures. Separate mocked tests from real integration tests; label each clearly.

## Build reproducibility
Record runtime and compiler versions, dependency lockfiles, build commands, environment requirements and artifact hashes. Build from a clean checkout. Never assume a successful local build proves the deployed artifact is current.

## Continuous integration
Run formatting, linting, type checks, unit tests, integration tests and security checks. Gate protected branches on required checks. Tie every result to an exact commit SHA. A queued or pending workflow is not a pass.

## Deployment discipline
Use isolated environments, explicit release approval, health checks, staged rollout and rollback. Verify service identity and deployed commit. Keep public testing separate from internal synthetic tests. Do not deploy automatically when owner approval is required.

## Observability
Use structured logs, metrics and traces with correlation IDs. Record task IDs, worker IDs, durations, status transitions, evidence references and bounded error categories. Avoid secrets and unnecessary personal data. A heartbeat proves process liveness, not task correctness.

## Reliability
Use bounded timeouts, retries with exponential backoff and jitter, idempotency keys, leases, dead-letter queues, backpressure, graceful shutdown and circuit breakers. Make failure visible to the user or coordinating agent.

## Completion standard
A task is complete only when implementation, tests, runtime verification and evidence agree. If a live service or external dependency cannot be tested, record the exact blocker and leave the task open.
