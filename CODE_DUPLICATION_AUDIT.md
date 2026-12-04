# Code duplication audit

**Audit date:** 2026-12-04  
**Scope:** Repository tree on `feature/creator-studio-preview-v1`, with a read-only comparison against `main`.  
**Status:** Targeted safe refactor completed; wider cleanup findings recorded. No production deployment performed.

## Findings and actions

### 1. Shared attachment/artifact scan loop — consolidated

Before this change, `project_file_scanner.py` implemented two near-identical scan loops:
- `scan_pending_files()` called `project_files`
- `scan_pending_artifacts()` called `project_artifacts`

The loops repeated scanner readiness checks, result handling, error handling, deferred queue release and summary counters. They differed in their record identifier and the fail-closed deferred state. The loops now share `_scan_store()` with explicit parameters for the store, identifier field and deferred status.

The separate storage modules and their lifecycle rules remain separate:
- Attachment scan failures remain `quarantined`.
- Artifact scan failures remain `unscanned`.
- Both continue to use the same private-only ClamAV client and fail closed.
- Once the scanner fails, remaining claimed items are deferred without further scanner calls.

The worker file decreased from 97 to 73 lines (24 lines removed). Four artifact-worker regression tests were added for disabled scanner, clean result, malware rejection and scanner failure. Existing attachment-worker tests remain in place.

### 2. Exact duplicate files

The recursive tree contained 230 files and no duplicate Git blob hashes. No exact duplicate file was found, so no source file was deleted on filename or appearance alone.

### 3. Similar modules reviewed and retained

| Modules | Decision | Reason |
|---|---|---|
| `file_scanner.py` / `project_file_scanner.py` | Retain | Scanner client vs background worker are different responsibilities |
| `project_files.py` / `project_artifacts.py` | Retain | Attachments and immutable/versioned artifacts have different records, states and access rules; their scan loop is now shared |
| `connectivity_suggestions.py` / `piggyback_connectivity.py` | Retain | Recommendation policy imports the common link-quality engine; it is not a duplicate implementation |
| `connectivity_boost.py` / `piggyback_connectivity.py` | Retain | Device performance adapter lifecycle vs multi-link allocation policy |
| `creator_agent.py` / `program_creation_ai.py` / `automation_capabilities.py` | Retain | Creator orchestration, program planning and capability catalog are separate layers |
| `business_operations.py` / `business_tenants.py` / `business_concierge_federation.py` | Retain | Project/workflow service, tenant isolation and inter-company handoff are separate trust boundaries |
| `health_context.py`, `health_evaluation.py`, `health_monitor.py`, `health_program.py`, `health_safety.py` | Retain | Separate health data, evaluation, monitoring, program and safety responsibilities |

Shared function names such as `initialize`, `claim_scan_batch`, `record_scan_result` and `capability_status` across storage modules are not proof of duplication; they operate on different tables and state models.

### 4. Legacy root test file — preserved, not silently deleted

The repository contains both `test_app.py` at the root and `tests/test_app.py`. CI runs `python -m unittest discover -s tests -v`, so the root file is not part of the active suite. The files contain different test sets (56 root tests and 80 nested tests, with one identically named test). The root file also imports `ip_guard_service`, which is not present in the audited tree.

This is a stale/uncollected test artifact, not a safe duplicate deletion: it contains unique historical assertions. It has been left untouched pending a dedicated test migration/reconciliation. The active nested test suite remains the CI source of truth.

### 5. Documentation overlap — no destructive consolidation

The status and planning documents have overlapping project vocabulary and repeated status summaries. The highest word-set overlap observed was approximately 31% between `CURRENT_RELEASE_STATUS.md` and `DEVELOPMENT_LOG.md`; other pairs were lower. They also contain unique dated decisions and historical details. No document was deleted. A later documentation-only pass should establish one canonical current status page and move superseded snapshots into an archive without losing decision history.

## Verification

- GitHub Actions regression suite: **533 tests passed**.
- Python compile step: passed.
- Real PostgreSQL integration workflow: passed.
- CodeQL security analysis: passed.
- Creator Studio JavaScript syntax check remains part of the regression workflow.
- Main branch was restored to its pre-audit commit after an attempted test-file update was observed to land on the default branch; the branch pointer now matches the prior main SHA. No corresponding Render deployment event was observed. The active cleanup is committed only to the development branch.

## Production boundary

No production merge, Render setting change, database write, scanner activation, paid provider activation, payment activation, or machine/plant control was performed.
