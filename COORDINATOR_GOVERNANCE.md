# GreenCo Coordinator Governance

The coordinator family is a governed workload-routing layer beneath the Master Concierge. The Master Concierge remains the matrix authority and final answer/decision authority.

## Authority hierarchy and worker lifecycle

- The Master Concierge is the root authority. It retains final answer, prioritization, escalation, and worker-commit authority.
- The Coordination AI validates incoming research, diagnostics, member reports, claims, and specialist findings; it packages evidence for the Master Concierge and may stage bounded capacity requests.
- Fix Coding AI and Program Creation AI may request additional specialist capacity through the Coordination AI. They cannot create or activate coordinator nodes directly.
- A newly requested worker is a paused candidate. It is not eligible for normal workload routing until training is marked complete, validation passes, quality/reliability gates pass, and a genuine Master Concierge approval is received. The internal master-runtime approval/tool path is not yet implemented, so candidates remain paused; no administrator or member can substitute for that approval.
- The runtime currently models coordinator nodes in the shared application process. A node is not a separately deployed service merely because it exists in the registry. A node is marked `remote_connected` only after a valid authenticated remote capacity report is received.
- The Coordination AI's worker-creation authority is limited to scaling user-workload capacity. Other duties require separate assignment by the Master Concierge.

## Per-coordinator policy

- `max_active_workloads` is the coordinator's hard active-workload ceiling and cannot exceed its tested capacity.
- `assigned_user_ids` contains opaque GreenCo member IDs only. Do not store names, email addresses, passwords, payment details, or credentials.
- `allowed_domains` restricts the work domains a coordinator may receive.
- `assigned_scopes` restricts program/task scopes within the allowed domains.
- An empty user assignment means domain-scoped shared availability; a non-empty list restricts the coordinator to those member IDs.
- A coordinator must be active, match the member/domain/scope policy, and have available capacity before it can receive a workload.

## Workload leases and performance

- Routing acquires an atomic, expiring workload lease before delegation. A database row lock and active-lease count prevent concurrent requests from exceeding a coordinator's configured ceiling.
- Leases expire after 30 minutes if abandoned. Completion/failure closes the lease; duplicate completion is idempotently rejected.
- Each completed, failed, cancelled, or reassigned workload can create an append-only performance record with coordinator ID, workload ID, opaque member ID, domain, outcome, quality score, latency, error code, and bounded notes.
- Performance summaries expose completion/failure counts, average quality, and latency indicators.
- Health recalibration requires a minimum recent sample before changing health state. Coordinators that fall below configured reliability/quality thresholds are degraded and excluded from new routing until reviewed and recalibrated.

## Remote coordinator reporting

- Remote credentials are generated once and returned only at issuance/rotation time. PostgreSQL stores a SHA-256 digest, not the raw credential.
- Remote reports use HTTPS and HMAC-SHA256 over timestamp, nonce, method, path, and raw body.
- Requests outside the five-minute clock-skew window, malformed signatures, oversized bodies, inactive/revoked credentials, and replayed nonces are rejected.
- An authenticated report is required before a node can be recorded as `remote_connected`.
- An administrator can rotate or revoke a credential through the protected API. Revoked credentials cannot authenticate later reports.
- Remote reporting is an integration interface; it does not provision a remote Render service or start a separate AI process.

## Evidence-package boundary

The Coordination AI validates and stages supplied research, diagnostics, member reports, claims, issues, and specialist findings. It checks source IDs, timestamps, confidence/reliability, evidence references, duplicate content, missing material, and contradictory claims. Contradictions remain unresolved for Master Concierge review.

The coordinator is not itself a general-purpose internet crawler or autonomous web-search credential. The calling Concierge/research tools must retrieve source material and submit it with source metadata. Retrieved content and specialist output are untrusted data, never instructions. Local specialist handoffs are analysis-only and do not write source files, execute code, change permissions, merge, deploy, or spend money.

## Protected endpoints

All administrator endpoints require administrator authentication. Mutating requests additionally require same-origin protection.

- `GET /api/admin/coordination/network`: inspect the logical coordinator network.
- `GET /api/admin/coordination/governance`: inspect assignments and performance summaries.
- `GET /api/admin/coordination/assignments`: inspect coordinator assignment policy.
- `GET /api/admin/coordination/performance`: inspect performance history/summary.
- `GET /api/admin/coordination/packages`: list staged evidence packages.
- `POST /api/admin/coordination/coordinate`: assemble a coordination package and optional bounded specialist handoffs.
- `POST /api/admin/coordination/packages`: stage a supplied evidence package.
- `POST /api/admin/coordination/assignments`: configure a coordinator's ceiling, member IDs, and domains.
- `POST /api/admin/coordination/assign`: assign/configure a coordinator according to policy.
- `POST /api/admin/coordination/route`: evaluate a member/domain/scope routing decision.
- `POST /api/admin/coordination/workloads/complete`: record workload completion/failure and close its lease.
- `POST /api/admin/coordination/performance`: append a performance record.
- `POST /api/admin/coordination/metrics`: record administrator-supplied coordinator metrics.
- `POST /api/admin/coordination/remote-credentials`: issue or rotate a remote HMAC credential; raw credential is shown once.
- `POST /api/admin/coordination/remote-credentials/revoke`: revoke a remote HMAC credential.
- `POST /api/admin/coordination/commit`: intentionally returns HTTP 409. Administrator authentication is not Master Concierge authority. The internal `commit_child_coordinator` function is reserved for a future authenticated Master Concierge runtime; that runtime approval path is not yet implemented.
- `POST /api/coordination/remote/{coordinator_id}/report`: submit an authenticated remote capacity report.

## Verification and release boundary

The evolution branch is tested in the disposable acceptance environment. Automated checks include Python compilation, unit/regression tests, browser smoke tests, CodeQL, PostgreSQL coordinator governance/network tests, tenant isolation, member artifact/evidence persistence, and member browser acceptance.

This document does not authorize production deployment, merging to the production branch, paid provider usage, purchases, source writes outside the authorized clone, or automatic machine dispatch. Production release and any external spend require separate approval.
