# Break-Glass Recovery — Development-only

Status: implemented as a restricted application authorization module; not activated or deployed.

## Purpose and boundary

This feature supplies a separate, short-lived recovery credential for a narrowly scoped recovery endpoint. It does **not** bypass application security, provide shell access, expose environment variables, restore databases, restart services, or deploy code. Normal owner Google OIDC remains the ordinary admin path.

If the application process or host is unavailable, an application endpoint cannot run. The independent recovery route is GitHub source control plus the hosting provider's control plane, accessed with the owner's separately authenticated account. This repository integration does not grant the assistant unrestricted access to those accounts.

## Authorized actions

- `diagnostics`: return a minimal, sanitized process/runtime status.
- `recovery_manifest`: return static recovery pointers and instructions.

No write, deploy, restart, database, secret-readback, arbitrary URL, shell, or filesystem actions are allowed.

## Credential lifecycle

Set `BREAK_GLASS_RECOVERY_SECRET` only in the development service's secret/environment settings after the owner has generated it locally with a password manager or secure random generator. Use at least 48 random characters. Never commit it, paste it into chat, put it in a URL, or print it in logs. It is not configured by this commit.

The offline helper `issue_token(action=..., ttl_seconds=...)` creates a signed, action-scoped token with a maximum 15-minute lifetime. Generate it only in a trusted local environment where the secret is already available. Rotate the secret after every emergency use and revoke it immediately by removing the environment variable. The endpoint stores each token identifier in PostgreSQL under a unique constraint before returning data, making each token single-use. The audit table is created only by the explicit versioned SQL migration after Clone/Master database isolation is independently verified; the HTTP request path performs a read-only `to_regclass` check and an INSERT only, never DDL. If the migration or audit database is unavailable, the endpoint fails closed. Rotate the secret after every emergency use.

## Audit and fail-closed behavior

The application route must record recovery access before returning diagnostic data. If durable audit storage is unavailable, the route must refuse the request. Never log bearer tokens, signatures, secret values, or full authorization headers. Log actor category, action, timestamp, outcome, and a non-secret token identifier.

## Independent recovery when the application is down

1. Open the GreenCo GitHub repository using the owner's authenticated GitHub account.
2. Inspect the development branch, commits, pull request checks, and last verified known-good commit.
3. Use the owner's authenticated hosting control plane to inspect service/deploy state.
4. Do not restart, deploy, roll back, change environment variables, or restore a database without explicit owner approval.
5. Record the recovery event and verify normal owner authentication after recovery.

The application token does not authenticate to GitHub or the hosting provider.

## Database migration

Apply `migrations/20261209_break_glass_recovery.sql` only to the verified isolated Clone database after the database identity/isolation gate passes. Never apply it from application startup or an HTTP request. The migration creates the unique replay-protection audit table and rejects update/delete operations. No migration has been applied by this source change.

## Development setup

1. Generate a high-entropy secret locally; do not send it to ChatGPT.
2. Add it only to the isolated development service's secret settings after deployment is separately approved.
3. Keep this feature disabled when no recovery exercise is in progress.
4. Issue a token for exactly one allowed action with a lifetime of 5 minutes or less.
5. Review the audit record and rotate/remove the secret after use.

## Acceptance tests

Run:

```sh
python -m unittest tests.test_break_glass_recovery -v
```

Also run the repository's full regression and security workflows. Unit tests do not prove live hosting, durable audit, secret configuration, or offline recovery.

## Removal during permanent-site migration

This feature is temporary. During migration:

1. Verify the permanent site's normal owner authentication, independent source-control recovery, backup/restore, deployment rollback, and audit logging.
2. Transfer recovery documentation and retained audit evidence to the permanent site's controlled records store.
3. Revoke all temporary tokens; remove `BREAK_GLASS_RECOVERY_SECRET` from the old service.
4. Disable the feature flag and remove recovery routes, token validation, helper module, tests, and this temporary runbook from the old site.
5. Remove any dedicated recovery database objects only after confirming no other system depends on them.
6. Deploy and test the removal on the old site; verify the old route returns 404/410 and all old credentials fail.
7. Verify the permanent site's recovery path independently.
8. Record the removal commit, migration date, test evidence, and retained audit archive.

Do not delete historical audit evidence when deleting the temporary access mechanism.
