# Deployment and Operations Playbook

## Before deployment
- Confirm target service, branch, commit, runtime, build command, start command, and environment.
- Check environment variables by name and presence; never print secret values.
- Confirm database migrations are compatible and backups/rollback are available.
- Run tests and inspect the exact commit diff.
- Verify development and production resources are not crossed.
- Confirm whether deployment is automatic or manual; do not trigger duplicate deployments.

## Runtime health
- Provide a lightweight health endpoint that does not disclose secrets.
- Distinguish process liveness from dependency readiness.
- Use structured logs, correlation IDs, and bounded retention.
- Monitor error rates, latency, memory, CPU, queue depth, and database connections.
- Alert on sustained failure rather than single transient events.

## Failure response
1. Stop risky changes and preserve logs.
2. Identify the last known good commit/deployment.
3. Determine whether rollback is safer than forward repair.
4. Roll back only the intended service and verify the rollback.
5. Preserve failed-deployment evidence for root-cause analysis.
6. Communicate what is known, unknown, and verified.

## Configuration
- Keep environment-specific values out of code.
- Validate required variables at startup and fail with a safe, specific message.
- Use separate credentials and databases per environment.
- Apply least privilege and rotate secrets when exposed.
- Do not treat a successful deploy status as proof that the application behavior is correct.
