# Clone external smoke-test window — 2026-12-09

Owner-authorized one-time trigger for the existing read-only GitHub Actions external smoke test against the isolated Clone service.

Scope: HTTP GET checks only. No authentication bypass, database writes, Matrix writes, source ingestion, production deployment, or Master service access. The workflow must report any missing gate prerequisites and fail closed.

The Render Clone service is configured with automatic deployment disabled; this documentation-only commit is not a deployment authorization.
