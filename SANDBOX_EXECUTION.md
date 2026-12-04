# Isolated Code Execution — Stage 5 Foundation

## Purpose

Generated or customer-supplied Python must never execute inside the public Concierge web process. This module provides a disabled-by-default adapter for disposable Render Sandboxes.

## Provider contract

- Render Python SDK dependency: `render>=1.10.0,<2`; Python 3.11 or later is required by current SDK releases.
- Credentials are read only by the host process from `RENDER_API_KEY` and `RENDER_WORKSPACE_ID`.
- The guest receives no environment variables or provider credentials.
- Every sandbox is created with explicit `NetworkPolicy(type="deny-all")`, the minimum documented sandbox plan `1c-2g`, a 180-second continuous runtime timeout and a 300-second idle timeout.
- Initial execution is Python standard-library only (`python -I -S`); package installation and network access are not available.
- The command applies guest process limits for CPU time, virtual memory, file size and process count, plus a 50-second command timeout.
- Source is limited to 48 KiB; captured stdout/stderr is limited to 12,000 characters per stream.
- The sandbox is terminated in a `finally` path. An unconfirmed termination is returned as `cleanup_unconfirmed` with the resource ID; it is never reported as a successful completed job.
- No local execution fallback exists.

## Explicit enablement gates

All of the following must be separately owner-approved before the adapter will make a provider request:

- `CODE_EXECUTION_ENABLED=true`
- `CODE_EXECUTION_PROVIDER_APPROVED=true`
- `CODE_EXECUTION_BILLING_APPROVED=true`
- `RENDER_API_KEY` and `RENDER_WORKSPACE_ID` configured in the host environment

These flags are intentionally absent from the production configuration. The current work does not create a sandbox, incur usage, alter Render services, or activate a paid resource. Do not add the API key to the sandbox environment, a prompt, source control or client-side code.

## Member API and durable job metadata

- POST `/api/member/projects/{project_id}/files/{file_id}/execute` starts a bounded Python run only after same-origin validation, member authentication, explicit `confirm_execution=true`, project status approval (`approved`, `building` or `testing`), a tenant-owned `.py` source file, and a completed clean malware scan.
- GET `/api/member/projects/{project_id}/sandbox-jobs` lists the member's job metadata; append `/{job_id}` for one job. Both routes are member/project scoped.
- PostgreSQL stores the source file ID and SHA-256, language, lifecycle status, sandbox resource ID, exit code, cleanup confirmation and timestamps. It does not persist source code or stdout/stderr.
- The current HTTP execution request is synchronous and rate-limited. It is not yet a background queue and has no cancellation, idempotency key or automatic stale-job recovery.

## Current limits

- This stage now includes a synchronous, authenticated execution API and durable tenant-scoped job metadata, but it is not a complete background job queue.
- No persistent execution-job history, artifact upload/download, artifact malware scan, downloadable build bundle, dependency resolver, multi-language runtime, browser preview or CAD build integration is implemented yet.
- Code execution is not yet exposed as a customer-facing run button or API operation. A member project must not be treated as authorized for execution merely because it exists.
- No output file is delivered. The current adapter captures bounded stdout/stderr and exit status only.
- A sandbox provider beta has no credential brokering at beta launch. No third-party API credentials may be passed to guest code.
- Sandboxes cannot use Render private networking to reach the Concierge database or other Render services, and do not provide a public preview URL. Do not work around these limits by opening private services to the public internet.

## Verification

Automated tests use fake SDK objects only; they verify the disabled default, explicit approval gates, deny-all policy, bounded command construction, nonzero exit handling, missing exit events and cleanup failure reporting. They do not create real Render Sandboxes. A live provider test requires explicit owner approval of any usage costs and credentials configured directly in Render.

## Required follow-on work

1. Add durable tenant-scoped execution job records, idempotency, cancellation and recovery.
2. Add an owner/member-approved run API tied to an approved project state and explicit per-run confirmation.
3. Add explicit input-file selection, safe upload validation and no-secret filtering.
4. Add bounded artifact manifest/download staging, safe archive extraction and ClamAV scanning; quarantine outputs if scanning is unavailable.
5. Add dependency/image preparation without granting guest egress or credential access.
6. Add exact-head regression, PostgreSQL integration, CodeQL, tenant-isolation, timeout and cleanup acceptance tests.
7. Obtain owner approval before any live sandbox run or billing activation.
