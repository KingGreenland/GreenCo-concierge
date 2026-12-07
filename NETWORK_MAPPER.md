# GreenCo Network Mapper

**Status:** Read-only diagnostic utility; automated CI verified. It still needs to be run inside the isolated Render service to observe that service's actual environment.

## Run

```bash
python network_mapper.py
python network_mapper.py --json
python -m unittest tests.test_network_mapper -v
```

Run it from the same service/container whose connections you want to inspect. The mapper sees only that process environment; it does not automatically enumerate other Render services.

## What it maps

- The primary PostgreSQL connection configured through `DATABASE_URL`.
- Additional configured environment keys ending in `_DATABASE_URL` or `_DB_URL`, including Matrix-specific names.
- Explicit Redis/Key Value endpoint variables.
- Code-declared GreenCo components that are candidates for use of the shared `database.py` helper.
- Read-only PostgreSQL `SELECT 1` reachability and bounded Redis TCP reachability.

The report distinguishes a configured endpoint from a reachable endpoint. It never prints connection strings, passwords, hostnames, or query results.

## Safety and interpretation

- Read-only: no DDL, writes, restarts, environment changes, allowlist edits, or deployments.
- Does not enumerate private networks or scan arbitrary IP ranges.
- Environment-variable presence does not prove application code consumes an endpoint.
- A successful PostgreSQL probe proves only that the process can execute a trivial read-only query. It does **not** prove Matrix schema initialization, expected records, Librarian ingestion/synchronization, registry heartbeats, queue processing, or independent AI processes.
- A local run cannot establish what another Render service can see. Cross-service topology requires an authorized per-service report or service metadata inspection.

## GreenCo validation sequence

1. Run inside the isolated test service and collect sanitized topology.
2. Compare every discovered endpoint with actual code consumers.
3. Verify Matrix tables and expected records using read-only application-level queries.
4. Verify Librarian ingestion and registry heartbeat records.
5. Verify work-order queue and worker presence separately.
6. Only after all evidence is available, label a path as an operational Matrix connection.
