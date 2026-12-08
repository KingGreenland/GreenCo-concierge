# Clone Internal Progress Ledger and Migration Checkpoint

**Scope:** Clone concierge and its Clone-owned agents only. Master remains suspended and is not a target.

## Why this exists
Provider dashboards, pull-request comments, and hosting-provider activity feeds are not the system of record for Clone work. The running program owns its progress record. The JSONL ledger is append-only, hash-verifiable, redacts common secret fields, and can be exported for migration.

## Runtime storage
- Set `GREENCO_INTERNAL_PROGRESS_LOG_PATH` to a directory mounted by the Clone host if records must survive container replacement.
- For a non-Render host, set both `GREENCO_CLONE_INTERNAL_MODE=true` and `GREENCO_CLONE_ID=greenco-concierge-evolution-test`. The known Master Render service ID explicitly overrides these flags; do not set Clone flags on Master.
- Without that setting, the default is `data/operations/internal_progress.jsonl` under the application directory. This is suitable for local development but may be ephemeral on a hosted container.
- Owner-only HTTPS API (Clone bearer token required): `GET /api/clone-interface/internal-progress` for summary, `?mode=events&component_id=<id>` for events, `?mode=verify` for integrity verification, and `?mode=export` for portable JSONL export. The route is Clone-only and does not include Master streams.
- Programmatic export is also available with `greenco_internal_progress.export_jsonl()`; verify with `greenco_internal_progress.verify_ledger()`.
- Do not place credentials, tokens, database URLs, or private keys in event metadata. Redaction is a safety net, not permission to log secrets.

## Recorded work
The Clone self-reporting path records agent lifecycle and progress events locally, independently of the hosted PostgreSQL event stream. Database-backed logs remain an additional internal source when available; they are not the only copy.

## Migration handoff
Before moving hosts:
1. Stop new work claims and allow active tasks to finish.
2. Export the local JSONL ledger and verify its hashes.
3. Copy the ledger to the new Clone-owned storage location.
4. Set `GREENCO_INTERNAL_PROGRESS_LOG_PATH` on the new host.
5. Verify the copied ledger before enabling agents.
6. Resume work only after Clone identity, Matrix routing, and agent roster checks pass.

## Open audit items carried forward
- Prove Clone database identity is isolated from Master before any database read/write/migration.
- Reconcile the English Volume 1 branch, broad language-writing branch, and language AI foundation branch without dropping any work.
- Confirm the exact Clone-owned agent roster; no Master-bound agent identity may pass Clone acceptance.
- Run unit, regression, Matrix retrieval, and agent-level acceptance on the consolidated candidate.
- Speech remains unaccepted until microphone permission, review-before-send, TTS, typed fallback, and browser/device tests pass.
- Keep Master suspended. No Master merge, deployment, or database mutation.

## Task closure rule
Every assignment follows identify → investigate → plan → implement → test → verify → record/close. A task is not complete because a branch or file exists. Record exact evidence and leave blockers open with a next action.
