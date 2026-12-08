# GreenCo system-wide operating logs

**Status:** Implemented in the active Clone development line; runtime/database persistence and backup restoration still require verification.

## Operating rule

Every loaded GreenCo module and every registered AI identity has an independent operating-log stream. The stream key is `system_id`. An authorized coordinator within its own deployment can enumerate streams through the central index; an agent-scoped `SystemOperationalLog` facade can read and append only that agent's own stream. The Clone API allowlist excludes the Master Concierge identity.

The durable source of truth is PostgreSQL table `greenco_operational_events`. Local memory histories are diagnostic conveniences only and are not treated as durable records. No JSONL or local-disk fallback is represented as durable because ordinary container filesystems may be ephemeral.

## Record format and integrity

Each event stores:
- monotonic event sequence and unique event ID
- system/agent identity and UTC occurrence time
- event type, severity, actor and optional correlation ID
- bounded, recursively sanitized JSON metadata
- previous-event hash and SHA-256 event hash

PostgreSQL triggers reject `UPDATE`, `DELETE`, and `TRUNCATE` operations on the event store. Per-system advisory transaction locks serialize hash-chain writes. The hash chain is tamper-evident, not a substitute for independent database backups or administrator-level protection.

## Secret and payload policy

The logger redacts metadata keys containing password, secret, token, authorization, cookie, credential, API key, private key, database URL, connection string, DSN, access key, or refresh key. It bounds nesting, item counts, string lengths, and total metadata size. Callers must not pass prompts, customer payloads, raw source documents, credentials, payment details, or private personal data as log metadata.

## Current integrations

- Every loaded module receives a module-scoped logger during internal test-access binding.
- Every registered agent tester writes request, completion, rejection, check-registration, ready, and offline events to that agent's own stream.
- Master Concierge and Evolver receive independent streams in their respective deployments; the Clone allowlist excludes the Master Concierge identity.
- Recovery controller records snapshot, plan, manifest, and synthetic-drill requests in its own stream and the requesting agent's stream.
- Librarian records source registration, approval, rejection, document ingestion, and knowledge draws; the requesting agent's stream records its draw result.
- System Monitor records startup, samples, and sanitized failures.
- System Maintenance records tester-overlay synchronization and monthly report generation.
- Evolver records connection diagnostics and evolution-cycle start, failure, and completion.

## Central index and scoped access

- `greenco_operational_log.list_systems()` enumerates known streams and latest activity.
- `greenco_operational_log.read_events(system_id)` reads a selected stream for trusted internal/admin use.
- `greenco_operational_log.verify_chain(system_id)` verifies the bounded latest event-chain segment.
- Agent facades expose `record_operational_event()` and `read_own_operating_log()` only for their own identity.

Do not expose unrestricted central-index or cross-system read functions to customer-facing routes. Any future UI must enforce the existing owner/admin authorization boundary before reading other systems' records.

## Durability, retention, and recovery

PostgreSQL availability is required for durable writes. If the database is missing or unavailable, each write returns `recorded=false` and `durable=false`; callers must not report that event as safely archived. The system does not silently fall back to memory.

The table is append-only at the application/database-trigger layer. No automatic retention deletion is configured. Backup schedules, backup encryption, restore testing, and independent off-site copies are separate operational controls and are not verified by this code change. Keep the log table in the same database backup scope as the GreenCo operational data, and test restoration before relying on it as a recovery record.

## Future matrix rule

Every new matrix must use a unique identity such as `greenco-matrix-<name>`, write its own events, and expose only scoped read access to its authorized agents. Matrix-specific events should include lifecycle, indexing, retrieval, approvals, changes, errors, health, backup checkpoints, and recovery outcomes. A matrix is not considered log-enabled until its write path and retrieval path both pass tests.

## Verification status

Unit tests cover secret redaction, metadata bounds, invalid identities, durable-write reporting, append-only trigger creation, per-agent logger scoping, and representative integrations. A real PostgreSQL-backed acceptance test and a restore drill remain required before claiming live durable logging is operational.
