# GreenCo monthly system-wide maintenance overlay

The maintenance overlay applies across the Concierge, specialist agents, program
modules, test capabilities, dependencies, integrations, and CI workflows.

## Tester parity

Every service-level tester receives the same versioned compatibility overlay
while retaining its own locks, state, check registry, and result history. On
startup, the Concierge checks the overlay version and upgrades stale tester
instances locally. This happens even if an individual tester has not received
an upgrade recently. An overlay registration failure is visible and must not
be represented as a successful upgrade.

## Monthly discovery

A scheduled GitHub Actions run executes on the first day of each month and can
also be started manually. It compiles all Python modules, runs the full unit
and regression suite against an ephemeral PostgreSQL database, discovers
outdated Python dependencies, audits known dependency vulnerabilities, checks
tester overlay parity, reviews source inventory coverage, and publishes a
maintenance report artifact.

Dependabot separately opens weekly pull requests for Python dependencies and
GitHub Actions versions. These are system-wide upgrade discovery channels,
not silent production mutations.

## Installation and rollback controls

- The monthly CI job evaluates the current compatibility overlay against every registered tester profile in an ephemeral test process. It does not install or mutate overlays in live agent runtimes.
- Dependency and source upgrades are proposed as pull requests and must pass CI.
- Failed checks block adoption; retain the last known-good revision for rollback.
- No production deployment, paid service activation, or purchase is authorized.
- Monthly reports identify missing coverage and stale capabilities; new unique
  program-specific tests should be added to the relevant agent's isolated test
  profile and then included in the full-system regression suite.
- Reports are stored as GitHub Actions artifacts; they are not represented as
  durable PostgreSQL operating-log entries after the ephemeral CI database is
  destroyed.


## Current activation boundary — 2026-12-10

The workflow is a proposed scheduled GitHub Actions job. It is not active until this pull request is reviewed and merged into the Clone development line. It uses only an ephemeral PostgreSQL service created for that CI run; it does not connect to the managed Matrix, the suspended Master service, Render, customer accounts, or production data. It does not deploy code, install software into live agents, change credentials, open network ingress, or spend money. Its report is a CI artifact, not a durable Matrix operating-log record. A passing monthly run is maintenance discovery evidence, not live Clone acceptance.


### Disposable database test identity

The pull-request job sets the Clone service identifier and database identity variables only inside the GitHub Actions job, where `DATABASE_URL` points to the job's own ephemeral PostgreSQL container. The database is destroyed with the job. No Render connection string, Matrix reader/writer credential, managed database host, or production record is supplied. This permits database integration tests to exercise the Clone gate against disposable CI data without changing the live Clone or Master services.

### Dependency audit finding — 2026-12-10

The first workflow execution detected seven known advisories in the pinned `cryptography` 46.0.7 release. The dependency constraint is raised to `>=50.0.0,<52`, matching the earliest reported fixed release while remaining bounded. The next workflow run must verify the resolved dependency and audit result; this source change is not itself proof that the vulnerability is remediated.
