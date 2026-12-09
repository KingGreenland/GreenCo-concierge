# GreenCo Clone Filing System ownership boundary

**Status:** source changes committed to the active Clone branch; deployment and database separation remain unverified.

## Identity

- Public system name: **GreenCo Clone Filing System**
- Clone registry identity: `greenco-filing-system-clone`
- Clone service: `greenco-concierge-evolution-test`
- New entry point: `greenco_filing_system.py`
- Existing Matrix and Librarian modules remain internal implementation dependencies during the compatibility transition. Their legacy filenames are not the system's public identity.

## Ownership and access

The Clone Filing System facade rejects requests unless the runtime is the configured Clone Render service. The underlying Matrix module also rejects the known Master Render service before schema access or database operations. Clone web routes and the Clone worker adapter use the facade. Filing-specific work-order capability names and the Clone agent registry/draw-point identity are aligned with the new name.

Master references retained in Clone source are negative controls, audit checks, or legacy compatibility references; they are not authorized fallbacks. Master service remains separately suspended. Do not enable a Master worker or route it to the Clone Filing System.

## Data safety and unresolved isolation

No records, source documents, database tables, credentials, or storage objects were deleted or moved. The prior audit found both services define `DATABASE_URL`, but did not establish whether the values point to the same PostgreSQL database. A source-level service identity check is not a substitute for separate database credentials/schema grants or separate databases. Therefore:

- Do not declare database-level separation complete.
- Do not enable coordinator workers until queue ownership and database scope are verified.
- Do not deploy until latest-head CI passes and the clone runtime acceptance gate is reviewed.
- Keep Master suspended and preserve all existing records.

## Verification required

1. Run unit and regression tests for new identity, registry/draw-point routing, filing request intake, worker capabilities, and Master denial.
2. Confirm latest-head GitHub Actions results.
3. Verify deployed Clone service reports the new Filing System identity and Master connection/fallback flags remain false.
4. Perform owner-authenticated, read-only database fingerprint comparison without exposing connection strings.
5. Verify cross-scope read/write denial at database permissions and query layers.
6. Only after backup/restore evidence and scope verification, plan any data separation or migration.

A passing source test does not prove a deployed service or database is isolated.
