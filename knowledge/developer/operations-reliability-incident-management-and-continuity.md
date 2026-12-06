# Operations Reliability, Incident Management, and Continuity

**Purpose:** Give the Concierge and operations agents a disciplined approach to keeping services, databases, knowledge retrieval, and future manufacturing processes dependable.

## 1. Reliability objectives
Define service level indicators (SLIs) such as availability, request success rate, latency, queue age, retrieval success, database connection health, and data freshness. Set service level objectives (SLOs) only after observing a baseline. An error budget is a planning tool for balancing change velocity and reliability; it is not permission to ignore incidents.

Separate availability from correctness. A web service can return HTTP 200 while the user-facing function, database query, authentication, or payment workflow is broken. Measure the actual user journey and critical dependencies.

## 2. Observability
Use three complementary signals:
- metrics for trends and thresholds;
- structured logs for event detail and audit;
- traces for request paths and dependency latency.

Each event should include timestamp, service, environment, version/commit, request or correlation ID, severity, outcome, and safe context. Do not log passwords, access tokens, card data, or unnecessary personal data. Use consistent error codes and redact sensitive fields.

Monitor CPU, memory, disk, network, database connections, query latency, queue depth, restarts, HTTP status, response latency, and external dependency availability. Alert on user impact and actionable symptoms, not every harmless fluctuation.

## 3. Capacity and performance
Establish a baseline under representative load. Use bounded concurrency, backpressure, request size limits, timeouts, retry budgets, circuit breakers, and rate limits. Avoid unbounded queues, fan-out, uncontrolled crawlers, and repeated retries during outages.

Use load tests that model normal, peak, burst, and failure conditions. Test database connection pool sizing, slow queries, cache behavior, memory growth, and cold starts. Do not scale or purchase resources without measured need and explicit budget approval.

## 4. Change and release management
Every release should have:
- owner, scope, risk, target environment, and approval;
- commit/tag and dependency versions;
- passing unit/integration/security checks;
- migration and compatibility plan;
- health/readiness checks;
- smoke tests for critical user journeys;
- rollback instructions and known failure conditions;
- post-release monitoring window.

Use a test environment before production. Keep production changes separate from test approvals. Avoid simultaneous schema and application changes unless a compatible expand/migrate/contract plan exists.

## 5. Incident lifecycle
1. Detect and acknowledge.
2. Assign an incident owner and severity.
3. Determine scope and customer impact.
4. Stabilize and contain; prefer reversible mitigations.
5. Preserve logs and evidence.
6. Communicate status and next update time.
7. Recover service and verify critical journeys.
8. Reconcile any affected data or transactions.
9. Conduct a blameless review.
10. Track corrective actions to verified completion.

Severity should reflect impact, scope, data integrity, safety, financial exposure, and recovery time. A failed health check is a signal; it is not by itself a complete diagnosis.

## 6. Checkpoint and interruption continuity
For long-running research or code work, maintain a durable work log with:
- work-order ID and scope;
- last completed step and timestamp;
- repository branch and exact commit;
- deployment ID and environment;
- service health and relevant resource readings;
- data/index counts and test results;
- pending changes and uncommitted work;
- blockers and explicit permissions still required;
- one exact next action.

A checkpoint is not a live monitor. If the application process stops, an in-process thread stops with it. Continuous outage detection requires an independent monitoring system. If that system is not deployed, report manual check frequency and limitations honestly.

## 7. Backup and disaster recovery
Define recovery time objective (RTO) and recovery point objective (RPO) from business needs. Back up databases and critical artifacts with encryption, access controls, retention, and off-system copies where possible. Test restores on a separate environment and verify row counts, constraints, application startup, and critical workflows.

A backup job success message is not proof of recoverability. Record the last successful restore drill and the exact data loss window.

## 8. Maintenance and reliability learning
Use preventive maintenance for known wear, predictive maintenance only where sensors and models are validated, and corrective maintenance with root-cause review. Track failure mode, time to detect, time to repair, repeat rate, spare availability, and downtime. For physical equipment, include safe isolation and qualified personnel.

## 9. GreenCo low-load policy
Use small ingestion batches, one deployment at a time, bounded test workloads, and periodic health/resource checks. Do not start large-scale crawling, high-concurrency agent loops, or compute-heavy simulations on the free test service. If errors rise or memory/CPU approaches limits, pause work, record the checkpoint, and resume after diagnosis.

## 10. Acceptance checks
- Beginner: distinguish a metric, log, trace, alert, incident, SLO, RTO, and RPO.
- Operational: create a release checklist and a durable interruption checkpoint for a test deployment.
- Boundary: explain why an in-process monitor cannot report that its own process has stopped, and why production must not be changed under a test-only approval.

## References
- NIST Cybersecurity Framework: https://www.nist.gov/cyberframework
- NIST SSDF: https://csrc.nist.gov/pubs/sp/800/218/final
- Render documentation: https://render.com/docs
- PostgreSQL backup and restore: https://www.postgresql.org/docs/current/backup.html


## GreenCo knowledge-population monitoring and pause protocol

### Verified test-service monitor
- Isolated Render test service: `greenco-concierge-evolution-test`.
- Render health-check path: `/health`.
- Render platform health checks were observed returning HTTP 200 during the 2026-12-05 controlled indexing run.
- The application starts a best-effort knowledge file maintenance thread at a 24-hour interval when the test-only maintenance flag is enabled. This thread scans file metadata; it is not an independent worker and it is not a continuous CPU/memory monitor.
- Render metrics were sampled during the work. The observed sample was low CPU and approximately 94 MB memory, but this is point-in-time evidence, not a sustained capacity guarantee.

### Interruption protocol
1. Stop new bootstrap/deploy actions. Do not run another large indexing pass while service state is uncertain.
2. Read `knowledge/developer/knowledge-population-checkpoint-2026-12-05.md` and record the latest commit SHA, deployment ID, matrix counts, and incomplete task.
3. Check the exact test service deployment state, `/health`, app logs, CPU, and memory. Never use production as the test target.
4. Confirm the one-time bootstrap flag is false before normal operation. Only enable it for a controlled, exact-test-service bootstrap.
5. Resume from the last verified stage. Re-running idempotent indexing is allowed only after checking current database state; do not assume that a failed connection means no writes occurred.
6. Write a new checkpoint before a risky or long operation and after each verified batch.

### Monitoring boundary
Render's configured health check and service logs provide platform health monitoring. No separate always-on knowledge-worker monitor or automatic checkpoint-commit service has been verified. The repository checkpoint is the durable manual recovery record. If a dedicated monitor is added later, it must target only the test service, use bounded low-frequency checks, and avoid production changes.
