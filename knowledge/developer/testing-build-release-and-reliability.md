# Testing, Build, Release, and Reliability

**Volume:** K-013 / K-019 / K-035  
**Type:** Original GreenCo-authored engineering curriculum  
**Version:** 1.0  
**Audience:** Testers, Coding, Evolver, Integration, and all agents

## Testing layers
- **Unit tests:** verify a small function or rule in isolation.
- **Component tests:** verify a module and its immediate collaborators.
- **Contract tests:** verify that interfaces agree on inputs, outputs, and errors.
- **Integration tests:** verify real interactions between subsystems.
- **End-to-end tests:** verify a user-visible workflow across the system.
- **Security tests:** verify authorization, isolation, input handling, and abuse resistance.
- **Operational tests:** verify restart, recovery, monitoring, and rollback behavior.

Use the lowest-cost test that provides convincing evidence, then add higher-level tests for critical workflows. Tests should be deterministic, bounded, isolated, and safe to repeat.

## Test design
Start with acceptance criteria. Cover normal behavior, boundary values, invalid input, missing dependencies, timeouts, concurrency, retries, duplicate requests, and permission denial. Use synthetic data. Avoid production accounts, real customer data, and irreversible actions. A test must assert the expected result; merely running code is not a pass.

## Build reproducibility
Pin or constrain dependencies, record the runtime version, use a clean environment, and build from a known commit. Keep generated artifacts separate from source. Exclude credentials, private data, caches, and local databases from release bundles. Verify hashes and manifests before packaging.

## Continuous integration
A CI run must identify the exact commit, execute the intended checks, preserve logs and artifacts, and report failures. A queued or cancelled workflow is not a pass. A green check on another commit does not validate the candidate commit. Investigate the first failing stage before retrying.

## Release gates
Require code review, tests, security checks, dependency review, migration plan, configuration review, backup/rollback plan, and explicit release authority. Verify the target environment and commit before deployment. A successful deploy trigger is not a successful release: wait for a live state and verify workload behavior.

## Reliability
Design for bounded retries, timeouts, circuit breakers, idempotency, graceful shutdown, health checks, and recovery. Monitor latency, throughput, error rates, queue depth, resource saturation, and dependency health. Define service-level objectives only when measurements exist.

## Incident learning
Record timeline, impact, detection, contributing factors, root cause, mitigation, recovery evidence, and follow-up work. Preserve failed attempts. Do not mark a task complete based on intention or a self-reported status alone.

## Required exercises
- Write unit, integration, and negative authorization tests for one API.
- Create a clean-install acceptance checklist.
- Distinguish queued, running, failed, and passed CI states.
- Plan a safe rollback when a database migration is involved.
- Design a low-load recovery test for a worker.

## Integrity
Report exact commit SHA, environment, commands, test totals, failures, and evidence. Never invent test output or imply a test ran when it did not.
