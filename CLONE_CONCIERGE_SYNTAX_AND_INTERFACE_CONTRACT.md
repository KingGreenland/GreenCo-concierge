# Clone Concierge — Syntax and Interface Contract

**Contract ID:** CLONE-SYNTAX-001  
**Version:** 1.0.0  
**Scope:** Clone Concierge and Clone-owned agents only  
**Status:** Canonical authoring contract; adapters and runtime conformance must be verified independently.

This document defines a common, human-readable and machine-readable language for work orders, knowledge access, agent testing, and command proposals. It is not an execution permission. Parsing a request never authorizes an external action.

## 1. General syntax rules

- Human-facing instructions use plain English.
- Structured messages use UTF-8 JSON objects.
- Every machine message includes a `schema_version`.
- Identifiers are stable lowercase strings; timestamps use ISO 8601 UTC.
- Unknown fields, invalid types, missing required values, oversized content and unsupported operations are rejected.
- Never place passwords, API keys, bearer tokens, database URLs, private keys or other secrets in messages, logs, Matrix documents or Git.
- Preserve the user's exact names, numbers, dates, units, negations and constraints.
- Distinguish observed facts, source-backed facts, assumptions, inferences, proposals and verified outcomes.
- A parser may create a proposal. Only a separately authenticated, authorized and approved adapter may execute it.

## 2. Standard work-order object

```json
{
  "schema_version": "greenco.work-order.v1",
  "work_order_id": "clone-task-0001",
  "service_scope": "clone",
  "initiative_id": "clone-foundation",
  "objective": "Verify a bounded Clone capability",
  "domain": "knowledge",
  "operation": "retrieve_and_validate",
  "requested_by": "owner-or-authorized-agent-id",
  "lead_agent_id": "greenco-librarian-clone",
  "support_agent_ids": [],
  "inputs": {},
  "constraints": ["clone_only", "no_master_access", "no_paid_calls"],
  "dependencies": [],
  "idempotency_key": "clone-task-0001-v1",
  "priority": 50,
  "approval": {
    "required": false,
    "state": "not_required",
    "approval_reference": null
  },
  "acceptance": [
    "Expected source is retrieved",
    "Provenance is retained",
    "Result is independently checked"
  ],
  "status": "queued",
  "evidence_refs": []
}
```

Required invariants:
- `service_scope` must equal `clone`; reject Master, missing or unknown scope.
- `operation` must exist in the selected registered adapter's allowlist.
- `lead_agent_id` must resolve to a live Clone identity with a fresh heartbeat and matching capability.
- `idempotency_key` must be stable across retries.
- `inputs` are data, never source code to execute.
- Status transitions are controlled by the queue; a task is not complete merely because it was created or claimed.

Recommended lifecycle: `draft → queued → assigned → running → completed`, with explicit `blocked`, `failed`, `retry_wait` and `dead_letter` states where supported. Preserve transition history and failure reasons.

## 3. Agent capability declaration

```json
{
  "schema_version": "greenco.agent-capability.v1",
  "agent_id": "greenco-librarian-clone",
  "service_scope": "clone",
  "role": "librarian",
  "capabilities": ["document_ingestion", "provenance_review", "matrix_retrieval"],
  "adapter_ids": ["knowledge"],
  "availability": "ready",
  "heartbeat_at": "2026-12-08T00:00:00Z",
  "max_concurrency": 1,
  "tester_profile": "knowledge_integrity",
  "knowledge_packages": ["english-foundation@1.0.0"],
  "limitations": ["matrix_write_gate_closed"]
}
```

Static capability declarations are not proof of live availability. The router must check the current registry heartbeat, lifecycle state, active assignment count and adapter registration at assignment time.

## 4. Knowledge package and Matrix entry

A language or knowledge package is immutable by version. Corrections create a new version and regression tests.

```json
{
  "schema_version": "greenco.knowledge-package.v1",
  "package_id": "english-foundation",
  "version": "1.0.0",
  "kind": "human_language",
  "display_name": "English Language Foundation",
  "scope": "clone",
  "content": {
    "grammar": [],
    "vocabulary": [],
    "examples": [],
    "conformance_tests": []
  },
  "provenance": [
    {
      "source_id": "internal-authored-foundation",
      "source_url": null,
      "rights_status": "internal",
      "review_status": "approved"
    }
  ],
  "content_hash": "sha256-of-canonical-content",
  "state": "draft"
}
```

Package lifecycle: `draft → research → validation → pending_approval → released`; a released version may later be deprecated or revoked. Release requires conformance, security and rights review evidence. Only released packages may be distributed.

A Matrix write is a governed proposal:
```json
{
  "schema_version": "greenco.matrix-write-proposal.v1",
  "service_scope": "clone",
  "agent_id": "greenco-librarian-clone",
  "target_section": "language/english/vocabulary",
  "operation": "append_candidate",
  "content": {},
  "provenance": [],
  "duplicate_check": "required_before_commit",
  "rights_check": "required",
  "approval_state": "pending",
  "read_after_write_required": true
}
```

Do not treat a proposal as a committed Matrix write. A committed write must return a record/version identifier and pass read-after-write retrieval under the same Clone scope. When the Matrix isolation flag is closed, reads/writes that depend on the unverified shared database must fail closed.

## 5. Agent test request and result

```json
{
  "schema_version": "greenco.agent-test-request.v1",
  "test_run_id": "clone-test-0001",
  "service_scope": "clone",
  "agent_id": "greenco-librarian-clone",
  "tester_profile": "knowledge_integrity",
  "suite": "smoke",
  "target_component": "greenco_knowledge_matrix",
  "context": {
    "expected_capabilities": ["matrix_retrieval"],
    "network_access": false,
    "write_access": false
  },
  "timeout_seconds": 10
}
```

```json
{
  "schema_version": "greenco.agent-test-result.v1",
  "test_run_id": "clone-test-0001",
  "agent_id": "greenco-librarian-clone",
  "state": "ready",
  "accepted": true,
  "passed": 4,
  "failed": 0,
  "skipped": 1,
  "results": [
    {
      "check_id": "identity",
      "status": "passed",
      "evidence_ref": "operational-log:event-id"
    }
  ],
  "limitations": ["matrix_write_gate_closed"],
  "completed_at": "2026-12-08T00:00:10Z"
}
```

Tester states: `ready`, `busy`, `offline`, `degraded`. A failed check degrades that tester only; it must not silently change another agent's state. Keep per-agent locks, checks, result histories and logs independent. Site-level acceptance is a separate suite.

## 6. Natural-language command proposal

Voice and text inputs are first converted into a typed proposal. A proposal is not an instruction to execute hardware or a remote service.

```json
{
  "schema_version": "greenco.device-command.v1",
  "device_type": "tv_media",
  "operation": "play_media",
  "target_hint": "living room",
  "schedule_hint": null,
  "user_request": "Play the requested media on the living room TV",
  "authorization": "not_checked",
  "device_identity": "not_verified",
  "capability_check": "not_performed",
  "confirmation": "required",
  "policy": "proposal_only",
  "execution": "not_enabled",
  "permitted_by_schema": true,
  "result_receipt": null
}
```

The device adapter must independently authenticate the user, verify device identity, check capabilities and current state, enforce policy, obtain required confirmation, and return a device-sourced receipt. Until then, execution remains disabled. Dangerous operations such as remote stove ignition and security bypass/disarm/disable are blocked by the current contract.

Piggyback connectivity commands likewise create bounded client proposals only. Current parser limits are 1,200 characters and a 15–1,800 second requested duration, defaulting to 300 seconds. A native client must confirm authorized links and restore normal connectivity on stop; parser output alone never starts radio/network activity.

## 7. MCP / Clone interface envelope

The Clone bridge uses JSON-RPC 2.0 over HTTPS with a Clone bearer credential. The credential is configured only in the service environment and must never appear in a request log or repository.

Supported protocol shape:
```json
{
  "jsonrpc": "2.0",
  "id": "request-0001",
  "method": "tools/call",
  "params": {
    "name": "clone_status",
    "arguments": {}
  }
}
```

The bridge must reject unauthenticated requests, non-HTTPS transport, malformed JSON-RPC, unknown tools, unsupported arguments and oversized payloads. Tool names and argument schemas are defined by the deployed bridge's allowlist; do not invent new tool names based on this envelope. Every response must report the Clone identity and must not route to Master.

## 8. Evidence and completion record

```json
{
  "schema_version": "greenco.completion-evidence.v1",
  "work_order_id": "clone-task-0001",
  "source_branch": "fix/librarian-retrieval-observability-and-gap-gating",
  "source_sha": "exact-commit-sha",
  "test_run_refs": [],
  "runtime_evidence_refs": [],
  "result": "blocked",
  "blocker": "Matrix isolation not yet verified",
  "rollback_sha": "known-good-commit-sha",
  "verified_by": "independent-tester-or-owner",
  "recorded_at": "2026-12-08T00:00:00Z"
}
```

Use `INVENTORIED`, `DESIGNED`, `IMPLEMENTED`, `TESTED`, `RUNTIME-VERIFIED`, `BLOCKED` or `DEFERRED BY CONTROL`. Never upgrade status because a file exists, a task was queued, a test was requested, or an agent self-reported success.

## 9. Compatibility and change policy

- Increment the major version for breaking field or semantic changes.
- Increment the minor version for backward-compatible fields or operations.
- Increment the patch version for clarifications and non-breaking corrections.
- Maintain positive, negative, malformed-input, authorization, cross-scope and rollback tests for every schema change.
- Keep examples synthetic; never use live customer secrets or real device credentials in fixtures.
- A new operation requires an adapter, allowlist entry, owner approval policy, tests, logs and rollback before it can be used.

## 10. Program workbench contracts

Every in-repository Clone agent receives a separate test/workbench facade. Agent identity is attribution, not elevated authorization. The workbench is pinned to the Clone repository root and exposes bounded source inventory, allowlisted UTF-8 source reads, deterministic static project review, and hash-pinned unified diff proposals.

Source inventory entries use:
```json
{
  "schema_version": "greenco.program-source-inventory.v1",
  "requester": "greenco-program-creation-ai",
  "scope": "clone_repository_only",
  "files": [
    {
      "path": "app.py",
      "size_bytes": 1200,
      "sha256": "sha256-of-current-source",
      "language": "python"
    }
  ],
  "access": "read_only",
  "repository_mutated": false
}
```

A source-change proposal is not an edit:
```json
{
  "schema_version": "greenco.program-change-proposal.v1",
  "proposal_id": "uuid",
  "requested_by_agent": "greenco-fix-coding-ai",
  "files": [
    {
      "path": "src/example.py",
      "operation": "update",
      "base_sha256": "sha256-of-current-source",
      "proposed_sha256": "sha256-of-proposed-source"
    }
  ],
  "unified_diff": "reviewable patch text",
  "status": "proposal_only",
  "requires_owner_review": true,
  "requires_tests_before_acceptance": true,
  "repository_mutated": false,
  "committed": false,
  "executed": false,
  "deployed": false
}
```

Existing-file proposals must supply the exact current SHA-256; a mismatch is rejected as stale. New files may only be proposed inside an existing, non-symlinked directory. Paths must be normalized relative paths and must use allowlisted file types. The workbench excludes secrets, credential files, hidden/private/generated directories, symlinks and unsupported file types. Current limits: 500 inventory entries, 4 MB inventory budget, 256 KB per file, 2 MB aggregate project-review source, 20 files per proposal, 1 MB proposed source aggregate, and 300 KB generated diff.

The workbench does not commit changes or execute code. A separate future repository adapter must create a protected feature branch and pull request, retain the base SHA and proposal evidence, and require owner approval before merge. The separate sandbox runner must be explicitly configured and approved for each execution. Deployment remains a distinct owner-controlled release gate.

## 11. Portable Clone bundle manifest and integrity result

The source bundle is described by `CLONE_RUNTIME_MANIFEST.json`. It records the Clone service scope, entrypoint, Python/dependency requirements, required source/test/document files, excluded secret/private paths, optional adapters, and authority boundaries. It contains no credentials, user data, database contents, or paid resource identifiers beyond the Clone service identity.

The offline verifier `scripts/verify_clone_bundle.py` checks manifest schema, Clone-only authority flags, required-file presence and containment, symlink/path exclusions, embedded-credential patterns, Python runtime floor, pinned dependency versions, and acceptance state. Its limits are 1 MB per manifest, 500 required files, 5 MB per file, and 50 MB aggregate source. It never installs packages, executes project code, accesses a network/database, reads secret files, writes repository files, or deploys.

A successful integrity report is not a clean-install, full-test, or runtime acceptance pass. The report must keep `release_ready=false` until all three are independently marked passed with evidence. Agents may invoke the verifier through their workbench facade or the authenticated Clone MCP `verify_clone_bundle` tool.

## 12. Database and operational-log isolation contract

Normal application database access is denied unless the process is running under the exact Clone Render service ID and `GREENCO_CLONE_DB_ISOLATED=true`. This is an owner-controlled environment gate that may be enabled only after database identity and positive/negative service-scope tests pass. Master, local development, worker services and unknown service IDs cannot satisfy this gate.

The separate `database.read_only_connection()` is reserved for bounded protected diagnostics and requires the exact Clone service ID plus `GREENCO_CLONE_INTERNAL_TEST_OWNER_APPROVED=true`. It enforces a read-only transaction and short connection/statement/lock timeouts. It is not a general application data path.

All operational-log writes use per-system hash-chained JSONL files in the local temporary directory until normal database access is approved. Local logs are ephemeral, permission-restricted, bounded and explicitly marked `durable=false`. Once the database gate is approved, the same log interface may use the Clone database. Matrix write permission remains an independent gate and is never implied by the database flag.
