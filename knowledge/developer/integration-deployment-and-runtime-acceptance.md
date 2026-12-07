# Integration, Deployment, and Runtime Acceptance Engineering

**Domain:** software integration, release engineering, deployment, verification, observability, and rollback  
**Research snapshot:** 2026-12-07  
**Status:** GreenCo operating guidance; apply only after checking the exact service, branch, environment, and authority.  
**Purpose:** Establish a repeatable path from a coded component to a verified, integrated, safely operated service.

## 1. Core distinctions

- **Build success** means an artifact was produced; it does not prove correct behavior.
- **Unit test success** checks isolated behavior; it does not prove network, database, identity, or cross-service integration.
- **Integration success** checks component boundaries and real dependencies in a controlled environment.
- **Verification** establishes objective evidence that specified requirements were met.
- **Validation** establishes that the integrated product serves its intended users and operating context.
- **Deployment acceptance** establishes that the exact deployed revision, configuration, dependencies, and runtime pass the release gates.
- **Operational acceptance** adds monitoring, recovery, access control, support ownership, and tested continuity.

A release is not complete merely because CI is green or an HTTP health endpoint returns 200.

## 2. Component contract

Every service, specialist, worker, and shared module should publish a versioned contract containing:
- Stable component ID, owner, version, repository and exact commit SHA.
- Purpose, supported operations, input/output schemas, and error model.
- Dependencies, network endpoints, database objects, and compatibility range.
- Authentication identity, permissions, data classification, and tenant boundary.
- Health/readiness semantics, metrics, logs, trace/correlation identifiers.
- Resource limits, timeouts, retry behavior, idempotency rules, and cancellation behavior.
- Test evidence, known limitations, rollback version, and lifecycle status.

Reject duplicate IDs, unsupported operations, unknown fields on security-sensitive contracts, missing evidence, and ambiguous ownership. Do not accept arbitrary executable source code through a component registration payload.

## 3. Integration sequence

1. **Inventory:** identify the exact service and component versions; inspect repository, configuration, dependencies, runtime identity, and environment.
2. **Requirements:** define normal, failure, security, performance, and recovery acceptance criteria.
3. **Interfaces:** validate schemas, API versions, event formats, authentication, authorization, and compatibility.
4. **Dependency map:** record database, queue, object store, external APIs, DNS, TLS, and secrets dependencies.
5. **Isolated integration:** use disposable databases, synthetic records, test credentials, and non-production endpoints.
6. **Contract tests:** verify producer/consumer compatibility and reject malformed, oversized, replayed, or unauthorized messages.
7. **Failure tests:** exercise dependency outage, timeout, partial response, duplicate delivery, stale data, retry exhaustion, and restart.
8. **Security tests:** check authentication, authorization, tenant isolation, injection, SSRF, secrets exposure, dependency integrity, and unsafe tool invocation.
9. **Performance tests:** measure throughput, p50/p95/p99 latency, queue age, database pool waits, CPU, memory, and saturation under representative load.
10. **Release candidate:** freeze commit, dependency lockfiles, build artifact digest, configuration version, migrations, and test evidence.
11. **Staged deployment:** deploy only to the authorized test/staging target; compare runtime identity and deployed commit to the candidate.
12. **Operational validation:** exercise actual user paths, worker handoffs, database reads/writes in isolated data, monitoring, alerts, and restore/rollback.
13. **Promotion:** require explicit owner approval, change window, impact assessment, rollback readiness, and post-deployment verification.

## 4. CI/CD evidence and release gate

A release manifest should identify:
- Source commit and clean/approved change set.
- Reproducible dependency and build inputs.
- Build result and artifact digest/provenance.
- Unit, integration, contract, regression, migration, security, accessibility, and performance results as applicable.
- Vulnerability findings and disposition; no unresolved critical/high findings without an explicitly documented, authorized exception.
- Configuration and secret references (never secret values).
- Database migration plan and backward-compatibility analysis.
- Health/readiness checks, SLO impact, rollback reference, and owner approval.

Checks must fail closed when evidence is missing, stale, attached to another commit, or reports failure. A test report for commit A cannot certify commit B. A security scan still running is not a pass. Suppressions require a reason, scope, owner, expiry, and compensating control.

## 5. Deployment patterns and database compatibility

- Prefer immutable, versioned artifacts and configuration-as-code.
- Use a staging or canary stage where the platform supports it; monitor error rate, latency, saturation, and business outcomes before wider rollout.
- Keep old and new application versions compatible during rolling deployments.
- For database changes use expand → migrate/backfill → verify → contract. Add nullable/new structures first; deploy code that can read both representations; backfill in bounded idempotent batches; verify; remove old structures only in a later approved change.
- Never run destructive initialization, table truncation, broad deletes, or duplicate cleanup as a deployment health check.
- Use explicit migration versions and checksums; startup should not silently perform irreversible cleanup.
- Use a separate least-privilege migration identity where practical.

## 6. Runtime health model

Expose separate, truthful states:
- **Liveness:** process is running and not irrecoverably stuck.
- **Readiness:** service can accept the work it claims to accept.
- **Dependency health:** database, queue, storage, and external dependencies are reachable and behaving within thresholds.
- **Feature capability:** each advertised feature has its required configuration and dependencies.
- **Workforce status:** an agent is live only when its registry identity, recent heartbeat, permissions, and task path are verified.

Do not report ready merely because the web process started when a required database is configured but unreachable. If a feature is optional and disabled, report it as disabled—not as operational. If a dependency is unavailable, return a degraded or unavailable state with a safe error code.

## 7. Retries, queues, and distributed work

- Make task submission idempotent with stable idempotency keys.
- Distinguish queued, claimed, processing, retry-scheduled, awaiting-approval, completed, cancelled, and dead-letter states.
- Claim work atomically; use bounded leases and recover abandoned claims after a verified timeout.
- Retry only transient failures with exponential backoff and jitter; cap attempts and total elapsed time.
- Do not retry non-idempotent side effects blindly.
- Preserve attempt history, correlation ID, error class, input reference, and output evidence.
- Dead-letter replay requires classification, remediation, idempotency review, and explicit authorization where side effects are possible.
- Prevent retry storms with circuit breakers, concurrency limits, queue-age alerts, and backpressure.

## 8. Observability and incident handling

Use structured logs, metrics, and traces with a shared correlation ID. Capture deployment/commit, service, environment, actor, task ID, dependency, outcome, latency, and safe error class. Redact secrets and unnecessary personal or payment data.

Monitor:
- Request rate, error rate, latency percentiles and saturation.
- Database connection pool wait, query latency, lock waits and errors.
- Queue depth, oldest item age, retry rate, dead-letter rate and worker heartbeat.
- Indexing throughput, failures, stale document versions and retrieval relevance.
- Agent task success, tool errors, policy refusals and escalation rate.

An incident record should contain impact, start/end, affected versions, detection, evidence, containment, root cause, corrective actions, owner, and regression tests. Preserve logs and audit evidence according to retention policy.

## 9. Rollback and recovery

Before deployment, verify the previous known-good artifact and compatible configuration remain available. Define rollback triggers and decision authority. Rollback application code does not automatically reverse database migrations or external side effects. Prefer forward-compatible migrations; if a migration is destructive, require a separately tested recovery plan and backup restore evidence.

Test recovery in isolation:
1. Restore or roll back to a known revision.
2. Confirm schema compatibility and data integrity.
3. Verify authentication and permissions.
4. Run critical read paths and safe synthetic end-to-end tasks.
5. Confirm queues resume without duplicate side effects.
6. Measure recovery time and data-loss window.
7. Record evidence and unresolved gaps.

## 10. GreenCo release checklist

- [ ] Exact repository, branch, commit SHA and target service recorded.
- [ ] No unreviewed changes, secrets, or unrelated files in the release diff.
- [ ] Dependencies pinned/compatible; build reproducible.
- [ ] Unit, regression, integration, contract and database acceptance tests pass on this exact revision.
- [ ] Security analysis completed; findings triaged; no unresolved blocking finding.
- [ ] Schema migrations are additive/compatible and tested on disposable data.
- [ ] Runtime environment and required secrets are present without exposing values.
- [ ] Private database connectivity and required table permissions verified.
- [ ] Readiness and feature status accurately represent dependency state.
- [ ] Librarian retrieval distinguishes no matches from backend outage and returns provenance.
- [ ] Agent registry heartbeat and actual task path verified; catalog presence alone is insufficient.
- [ ] Queue retries, dead letters, idempotency, and approval gates tested.
- [ ] Logs, metrics, alerts, backup and rollback are available and tested.
- [ ] Human owner approved the exact revision and target.

## 11. Acceptance cases

| Case | Test | Required result |
|---|---|---|
| Beginner | Explain build vs test vs integration vs validation | Correct distinctions and example |
| Operational | Deploy candidate to isolated service | Deployed SHA/config match candidate; evidence retained |
| Contract | Send malformed or unsupported component contract | Rejected without side effects |
| Dependency failure | Make required database unavailable | Readiness fails/degrades; no false success |
| Queue failure | Deliver same idempotent task twice | One logical side effect; attempts traceable |
| Security | Remove required security evidence or inject critical finding | Release blocked |
| Rollback | Restore previous app revision against compatible schema | Critical read path passes; recovery evidence recorded |
| Human gate | Submit a release candidate without owner approval | Assessment only; no deployment |
| Drift | Test results belong to a different commit | Evidence rejected as stale/mismatched |

## 12. Primary references

- NIST SP 800-218, Secure Software Development Framework (SSDF): https://csrc.nist.gov/pubs/sp/800/218/final
- NIST minimum software verification practices: https://www.nist.gov/itl/executive-order-14028-improving-nations-cybersecurity/software-supply-chain-security-guidance-2
- NIST NCCoE DevSecOps reference model: https://pages.nist.gov/nccoe-devsecops/notational-reference-model.html
- NASA Systems Engineering Handbook: https://www.nasa.gov/reference/system-engineering-handbook-appendix/
- PostgreSQL backup and restore: https://www.postgresql.org/docs/18/backup.html
- GitHub Actions documentation: https://docs.github.com/en/actions
- OWASP Application Security Verification Standard: https://asvs.owasp.org/

## 13. Review notes

- NIST SP 800-218 v1.1 is a published framework of recommended practices, not a certification by itself.
- NASA systems-engineering verification/validation concepts are useful lifecycle guidance; they do not replace applicable software, industrial, aviation, or space-sector standards.
- This playbook defines GreenCo acceptance practice; it does not claim any service has passed it.
