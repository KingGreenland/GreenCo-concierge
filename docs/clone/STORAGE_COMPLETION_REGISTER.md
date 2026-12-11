# Clone Storage Completion Register

**Scope:** isolated Clone integration only. This register does not authorize changes to main/Master, production services, Render configuration, live databases, credentials, external providers, paid resources, or deployment.

**Working branch:** `feature/clone-storage-completion-2026-12-11`  
**Base:** `integration/clone-system-reconciliation-2026-12-10`

## Definition of green

A storage capability is GREEN only when all applicable gates pass on the same integrated Clone revision:

1. Implementation exists in the integrated branch and is reachable through the intended Clone runtime path.
2. Automated unit and API tests pass on the exact commit.
3. Disposable PostgreSQL or filesystem integration tests pass, including persistence across process restart where applicable.
4. Isolation tests prove one member/tenant/agent cannot read or mutate another's data.
5. Ownership tests prove concierge-owned portable data is separated from website/customer/payment records.
6. Security tests prove secrets are excluded or encrypted, untrusted files are scanned before use, and scanner/key failures fail closed.
7. Backup/restore tests verify integrity, recovery from corruption, and rollback without destroying source data.
8. Runtime acceptance is performed in the isolated Clone environment and evidence is recorded.
9. Documentation, limitations, rollback instructions and operational logs are updated.

A merged PR, passing unit suite, simulated test, or live deployment status alone is not sufficient for GREEN.

## Inventory and known evidence

| Area | Existing evidence | Current disposition |
|---|---|---|
| Recovery archives / adaptive runtime | PR #74 is closed/merged into a staging branch. Its own description says export is partial; cloud sync and scheduled delivery are not connected; device-bound confirmation and full project/message recovery are outstanding. | PARTIAL — exact integrated Clone runtime and full restore acceptance still required. |
| Private versioned project artifacts | PR #56 describes tenant-scoped PostgreSQL artifact storage, SHA-256, retained versions, quotas, authenticated APIs and PostgreSQL/HTTP/UI tests. It explicitly says files are unscanned and not yet integrated with malware scanning, sandbox output, previews or delivery packaging. | IMPLEMENTED IN A FEATURE PR; INTEGRATION / SECURITY GATES OPEN. |
| Secure file and media intake | Prior storage audit identified PR #49. Its exact current head and test evidence must be re-fetched before relying on it. | NOT VERIFIED IN THIS register. |
| Durable project workspaces | Prior storage audit identified PR #48. Its exact current head and test evidence must be re-fetched before relying on it. | NOT VERIFIED IN THIS register. |
| GreenCo Guard integrity / recovery | PR #67 describes ClamAV scan gating, quarantine, content-addressed snapshots, authenticated manifests, SHA-256 verification and atomic restore. It explicitly does not provision ClamAV, persistent recovery storage, secrets or automatic scanning/restoration. | CODE PROPOSAL / FEATURE PR; OPERATIONAL DEPENDENCIES OPEN. |
| Storage ownership / portability | The intended design requires concierge-owned identity, knowledge, workspaces and indexes to travel with the concierge while website/customer/payment data remains website-owned. | NOT YET PROVEN END TO END. |
| Recovery vault / backup isolation | Requires durable storage isolated from ordinary application write access, integrity verification, key custody and tested restore. | NOT YET PROVEN OPERATIONALLY. |

## Work sequence

### S1 — Source and branch reconciliation
- Re-fetch the current PRs, branch heads, changed files, exact-head Actions runs and review findings for #48, #49, #56, #67 and #74.
- Map dependencies and overlapping files before selecting code.
- Preserve source branches; integrate selectively into this Clone-only branch.
- Record conflicts and choose one authoritative implementation per capability.

### S2 — Durable storage core
- Define a storage interface and explicit data ownership classes.
- Implement tenant/member/project/agent scoped access with least privilege.
- Verify persistent PostgreSQL and managed file/object storage behavior under restart and failure.
- Keep credentials, payment data, customer records and website-owned data outside portable concierge packages.

### S3 — Secure intake and artifact lifecycle
- Enforce file size/type limits and safe filename/path handling.
- Scan before indexing, preview, execution or agent access.
- Fail closed on scanner timeout, unavailable scanner, malformed result or missing configuration.
- Preserve original bytes, hashes, scan result, version history and audit metadata.
- Keep artifacts non-executable unless separately approved through the isolated sandbox workflow.

### S4 — GreenCo Guard and recovery vault
- Verify content-addressed snapshots, signed/authenticated manifests and checksums.
- Store recovery material in a separately permissioned durable location.
- Test corruption detection, quarantine, atomic restore, rollback and recovery-key failure.
- Never automatically delete user data; preserve evidence and require explicit authorization for destructive actions.

### S5 — Portable concierge data package
- Inventory every database/table and file class.
- Define package manifest with owner, portability class, schema/version, dependencies, encryption, hashes and migration requirements.
- Export/import only concierge-owned data.
- Prove customer, website, payment and vendor records remain behind.
- Verify restore on a clean disposable environment.

### S6 — Integrated acceptance and closeout
- Run exact-head full regression, security analysis, PostgreSQL acceptance, file-system acceptance and browser/API tests.
- Test restart persistence, tenant isolation, quota boundaries, scanner outage, corrupt archive, missing recovery key, interrupted restore and rollback.
- Record exact commit SHAs, workflow run IDs, test totals and remaining limitations.
- Mark each sub-area GREEN only after its own evidence and the integrated Clone runtime acceptance pass.

## Current checkpoint

This commit creates the controlled work register only. It does **not** claim implementation, test completion, runtime activation, deployment, or GREEN status. Next action is S1: retrieve the exact current source PR/branch heads and workflow evidence, then reconcile dependencies before modifying storage code.
