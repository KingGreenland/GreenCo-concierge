# GreenCo Network Mapper

**Status:** Initial read-only diagnostic utility. Not yet deployed or run inside the Render service.

## Run

```bash
python network_mapper.py
python network_mapper.py --json
python -m unittest tests.test_network_mapper -v
```

Run it from the same service/container whose connections you want to inspect. The mapper sees only that process environment; a run from a developer machine cannot establish what a separate Render service can see.

## What it maps

- The primary PostgreSQL connection configured through `DATABASE_URL`.
- Code-declared GreenCo components that use the shared `database.py` connection helper.
- Optional Redis/Key Value/secondary database endpoint variables, if present.
- TCP reachability for optional endpoints and a read-only PostgreSQL `SELECT 1` probe for the primary database.

## Safety

- Read-only: no DDL, writes, restarts, environment changes, allowlist edits, or deployments.
- Never prints connection strings, passwords, hostnames, or database query results.
- Does not enumerate private networks or scan arbitrary IP ranges.
- Does not assume that an environment variable is used by application code merely because it exists.

## Important interpretation

A successful PostgreSQL probe confirms that the process can execute a trivial read-only query. It does **not** prove Matrix schema initialization, data synchronization, expected records, worker execution, or independent AI processes. Those require separate application-level checks.

Optional endpoint discovery is based on environment-variable names. Confirm actual code consumers before treating those links as active dependencies.
