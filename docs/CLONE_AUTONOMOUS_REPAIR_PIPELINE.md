# Clone autonomous repair pipeline — current contract

Scope: isolated Clone feature branch only. This document describes the first connected repair-workflow capability; it does not authorize deployment, Master changes, production access, or physical control.

## Connected Coordinator operation

The software-domain Coordinator adapter accepts:

- `operation: stage_source_repair_proposal`
- `ai_id: greenco-fix-coding-ai` (optional; defaults to Fix Coding AI)
- `changes: [{path, content, expected_sha256?}]`

The work order must be assigned to domain `software` and request the `code_repair_proposal` capability. Existing files require the exact current SHA-256. New files omit `expected_sha256`.

The operation delegates to `greenco_program_workbench.propose_changes`, which enforces Clone repository-root scope, path normalization, sensitive-file exclusion, embedded-credential screening, bounded file counts/sizes, and stale-source rejection. The returned diff is SHA-256 bound and is stored in the normal PostgreSQL work-order result/evidence record.

## What this operation does

- Produces a complete-file, hash-pinned unified diff.
- Returns a proposal ID, changed-file inventory, patch digest, and explicit acceptance requirements.
- Leaves the source tree unchanged.
- Leaves execution, commit, and deployment disabled.

## What it does not do

- It does not generate replacement code by itself; the complete replacement contents must already be supplied by an authorized specialist.
- It does not apply the diff to the repository.
- It does not execute source or run regression tests.
- It does not create a Git commit or pull request.
- It does not deploy or modify Render configuration.

## Required next engineering stages

1. Add a durable proposal record and owner-review endpoint bound to proposal ID and base hashes.
2. Add a disposable, network-denied multi-file test workspace with bounded dependencies and cancellation.
3. Add a Clone-only apply mechanism that writes only to a dedicated feature branch after owner authorization, verifies base SHA and records rollback commit.
4. Run targeted and full CI; reject the patch if any required test fails.
5. Record independent verification and never label a proposal as a completed repair until apply, tests, review, and rollback evidence exist.

## Safety boundary

Never permit this adapter to receive shell commands, arbitrary executable payloads, credentials, production database writes, Master scope, deployment instructions, or physical actuator commands. Owner approval for applying code is separate from approval to stage a proposal.
