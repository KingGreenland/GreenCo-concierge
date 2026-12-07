# Clean Recovery and Disaster-Recovery Architecture

## Purpose

GreenCo must maintain a known-good, isolated recovery release so a public-facing
production system can be replaced quickly after abuse, compromise, destructive
configuration changes, or a failed upgrade. Recovery must not depend on rebuilding
the application during an incident.

## Three-environment model

1. **Production master** — serves public users and performs approved operations.
2. **Clean recovery environment** — isolated, access-restricted, immutable known-good
   release. It receives no public traffic and no experimental changes.
3. **Development clone** — receives feature work, experiments, upgrades, and tests.
   It is never the source of an emergency recovery unless it has passed the complete
   release certification process and has been promoted as a new clean artifact.

The current development clone is not automatically a recovery artifact. It must first
pass release qualification.

## Recovery artifact requirements

- Immutable application release bundle identified by source commit and SHA-256 digest.
- Signed/verified build provenance in the eventual deployment adapter.
- Security scan, dependency review, unit/integration/regression tests, configuration
  validation, and recovery-environment health checks recorded in an append-only ledger.
- No API keys, passwords, private keys, or other secrets inside the artifact.
- No customer database snapshot inside the clean application artifact.
- No automatic import of production files, uploads, plugins, or user-generated code.
- Separate encrypted backups for customer records, transactions, and audit logs, with
  point-in-time recovery and restore validation.
- Credentials are reissued or rotated during recovery; do not copy possibly compromised
  credentials from production.
- Network and identity isolation: separate service identity, least-privilege access,
  no shared writable filesystem, and no public route to the recovery environment.
- Regular recovery drills that verify restore time and data recovery objectives.

## Incident recovery sequence

1. Detect and declare the incident; preserve security/audit evidence.
2. Immediately disable or restrict public ingress to the affected production service.
3. Revoke/rotate potentially exposed credentials and tokens.
4. Verify the clean artifact digest, provenance, and recorded test results.
5. Confirm the recovery environment is isolated and its configuration is known-good.
6. Restore the application release, then restore only validated customer data from the
   separate protected backup according to the incident's recovery point.
7. Run health, authentication, authorization, payment-webhook, database, and audit
   integrity checks.
8. Require explicit human operator approval before switching public traffic.
9. Reopen traffic gradually with rate limits, abuse controls, monitoring, and a rollback
   path. Keep the compromised environment quarantined for investigation.
10. Record timeline, actions, evidence, data-loss window, and lessons learned.

## Non-negotiable controls

- A clean application image is not proof that restored data or credentials are clean.
- Never reconnect an infected or compromised writable volume to the recovery system.
- Never restore unreviewed user uploads, generated programs, extensions, or research
  downloads as part of the base application.
- Never allow an automated agent to promote a release, change public routing, or restore
  customer data without explicit operator authorization.
- Maintain at least one recovery copy outside the production account or failure domain
  when budget and provider capabilities allow; no paid service is assumed by this design.
- Recovery must be tested, not merely documented.

## Current implementation status

The accompanying `greenco_recovery.py` module provides a small, deterministic control
plane for artifact metadata, SHA-256 integrity verification, clean-room eligibility,
record serialization, and explicit authorization gates. Unit tests cover these gates.

It does **not** yet create cloud snapshots, provision a second Render service, isolate
network access, store an immutable ledger, rotate secrets, restore PostgreSQL, or switch
DNS/traffic. Those require provider-specific adapters, protected backup storage,
credentials, and a separately approved deployment change. The existing clone remains
the development environment; no production or Render service was changed by this
feature commit.
