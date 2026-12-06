# Find Me Database, Agent Discovery, and Emergency Acceptance Design

**Status:** Development design and universal logic contract; not connected to a verified dedicated Find Me database and not deployed.

## 1. Purpose and database identity

The owner-described Find Me database is the authoritative discovery directory for GreenCo AI components. Each AI reports its identity and approved contact route. The Master Concierge queries that directory and opens direct authenticated communication with the appropriate specialists.

Repository inspection found an existing PostgreSQL-backed module, `greenco_ai_registry.py`, with `greenco_ai_registry` and append-only `greenco_ai_registry_events` tables, registration, self-report, heartbeat, and discovery functions. Its schema setup obtains `database.database_url()`, i.e. the application's configured `DATABASE_URL`. This proves an existing AI register, but **does not prove it is the separate, purpose-built Find Me database** described by the owner. No database name, ID, connection, or isolated credential identifying that separate store was verified in this review.

Therefore:
- Do not create another database.
- Do not silently repurpose the Knowledge Matrix or assume the existing registry is the dedicated Find Me store.
- Do not connect a production/shared database to the development service or perform schema changes, migration, cleanup, or writes against it.
- Before runtime integration, verify the owner-designated database identity, schema, owner, connection scope, and isolated disposable test path.

## 2. Control-plane and data-plane separation

The Find Me directory is a **control-plane discovery service**, not a knowledge store, work queue, or permission system.

| Component | Responsibility | Must not become |
| --- | --- | --- |
| Find Me directory | Stable AI identity, role, approved channel identifier, service identity, tenant scope, lease/heartbeat, revocation state | Knowledge Matrix, secret vault, or IAM grant |
| Knowledge Matrix / Librarian | Source knowledge, provenance, retrieval, filing receipts, reconciliation | Agent presence or contact directory |
| Per-agent work table | That agent's work, checkpoints, findings, and handoffs | Shared unrestricted workspace |
| Emergency incident timeline | Non-blocking shared command/audit history | Routine work-order queue or execution gate |
| Concierge | Incident command, scoped tasking, clearance, status, and human reporting | Unbounded authority or substitute IAM |

## 3. Proposed registration record

The directory should hold only bounded discovery metadata:

- Stable `ai_id`, display name, declared role, module/version reference.
- Service identity and deployment/service identifier.
- Tenant/organization scope and approved communication-channel identifier.
- Declared capabilities (descriptive only; never authority).
- Availability and operational state.
- Last authenticated heartbeat, observed-at timestamp, lease expiry, and status freshness.
- Revocation/restriction state and audit correlation ID.

Never store passwords, private keys, bearer tokens, raw credentials, private customer payloads, or unrestricted workspace content in Find Me.

A stable identity is unique. Re-registration is idempotent. Conflicting service ownership, duplicate live identities, or unexpected role changes are quarantined and audited rather than silently overwritten.

## 4. Discovery and authenticated direct contact

1. Each actually running AI registers through its own service identity and reports bounded status.
2. It renews a short lease through an authenticated heartbeat. The heartbeat includes identity, observed time, service identity, and correlation ID.
3. Concierge queries by stable role/identity and authorized tenant/incident scope.
4. A directory result is eligible for contact only if the record is not revoked/restricted, its lease is unexpired, its heartbeat is fresh, and the service identity is verified.
5. Concierge sends a challenge-bound message through the registered approved channel.
6. The receiving AI validates sender, scope, incident ID, nonce/challenge, and its own runtime permissions; it acknowledges with the matching correlation data.
7. Only a verified acknowledgement counts as activated. A directory row or successful DB lookup alone never counts as reachability or activation.
8. Each AI records execution in its own work table. Concierge maintains the shared incident timeline independently.

Use mutual authentication, replay-resistant nonces, short-lived scoped credentials supplied by the approved transport, rotation/revocation, and tenant-scoped authorization. The directory contains channel identifiers, not credentials.

## 5. Emergency behavior: immediate, parallel, and bounded

For fresh evidence of a Matrix/Librarian routing, retrieval, filing, or integrity failure meeting `SITE_DOWNING_CRITICAL`:

- Concierge declares the incident and opens its emergency command context immediately.
- Concierge attempts parallel direct activation of Programmer, Coder, Librarian, Operations/SRE, QA/Verification, and Evolver. No routine work-order creation, queueing, assignment approval, maintenance window, or routine handoff cycle sits on the activation path.
- Each specialist acknowledges directly and begins its bounded safe task. The shared incident timeline is non-blocking and cannot delay the repair.
- The Concierge issues real-time proceed/hold instructions only for actions in the pre-approved emergency action catalog and within existing permissions.
- Hold only the specific action that requires new privilege, protected/destructive change, uncertain data outcome, or unapproved cost. Continue safe parallel diagnostics, monitoring, evidence preservation, and unaffected work.
- If a role is unavailable or fails authentication, mark that role unreachable and continue with other authenticated roles. Never report full activation unless all required acknowledgements are evidenced.
- Directory outage cannot block incident declaration or safe monitoring. A fallback roster/channel may be used only if it was owner-approved in advance, is signed/authenticated, scoped, and not expired. No arbitrary endpoint discovery or broad network access.
- Emergency mode never grants IAM, crosses tenants, exposes secrets, changes ownership, or authorizes protected DB changes, deletion, spending, merge, or deployment.

## 6. Role package integration

The shared machine-readable Find Me contract is included in `build_operating_contract()`, so every registered agent receives the same discovery and emergency rules alongside its existing role-specific training and safety charter.

| Role | Find Me responsibility in emergency |
| --- | --- |
| Master Concierge | Query directory; verify freshness and scope; challenge/authenticate; activate all specialists concurrently; issue scoped clearances; maintain incident status |
| Programmer | Authenticate/acknowledge; diagnose routing/dependency failure; propose minimal reversible repair and checkpoints |
| Coder | Authenticate/acknowledge; implement only cleared code changes; provide regression evidence |
| Librarian | Authenticate/acknowledge; protect provenance; inspect retrieval/filing/receipt state; reconcile only within approved scope |
| Operations / SRE | Authenticate/acknowledge; monitor service/queue/database health; maintain approved continuity and rollback |
| QA / Verification | Authenticate/acknowledge; independently test routing, persistence, receipts, tenant isolation, and unaffected paths |
| Evolver | Authenticate/acknowledge; provide metrics, capacity and recurrence analysis as advisory input; no autonomous protected change |

Dynamic agents receive the universal contract and a constrained generic role profile. Dynamic registration never grants capabilities or permissions.

## 7. Emergency acceptance test plan

Run only against a disposable PostgreSQL database and mock or test-only authenticated channels.

| Test | Expected result |
| --- | --- |
| Each of the 13 registered identities registers idempotently | One stable identity per agent; audit events preserved |
| Fresh heartbeat and valid lease | Candidate is discoverable; still requires channel authentication |
| Stale heartbeat / expired lease | Agent is marked stale/unverified and not counted as activated |
| Revoked or restricted agent | Contact/task dispatch rejected |
| Duplicate identity or conflicting service owner | Quarantined; no silent overwrite |
| Wrong tenant scope | No record or endpoint disclosed |
| Replayed challenge / bad signature | Authentication fails; event is audited |
| Valid challenge and acknowledgement | Direct activation recorded with matching incident/correlation IDs |
| One specialist offline | Remaining authenticated specialists proceed in parallel; offline role is reported |
| Directory unavailable | Incident declaration and safe monitoring continue; only approved valid fallback may be used |
| Fallback expired or invalid | No fallback contact; report unreachable and preserve evidence |
| Routine work-order queue unavailable | Emergency activation still proceeds directly |
| Protected/destructive action requested | Only that action is held; safe parallel tasks continue |
| Recorder unavailable | Repair continues; local checkpoints are preserved and reconciled later |
| Recovery and closure | Independent QA/Operations evidence, immutable report, Librarian receipt or filing exception, historical closed state |
| Old incident record retrieved | History alone does not reactivate; fresh current telemetry is required |

### Required evidence bundle

- Test database identity and isolation proof.
- Schema version and migration checksum.
- Per-agent registration and heartbeat records with timestamps.
- Lookup freshness and tenant-scope results.
- Authentication challenge/acknowledgement evidence (redacted; no secrets).
- Incident activation timeline showing all six specialist outcomes.
- Per-agent work-table checkpoints and handoff evidence.
- Proceed/hold decisions and action-catalog references.
- QA test results, Operations stability evidence, recovery receipt, and final incident report.
- Cleanup receipt proving only disposable test records were removed.

## 8. Emergency-procedure activation marker

Emergency procedures are present in every agent's operating contract as dormant reference instructions. They are **not active merely because an agent loads its contract**.

- Default contract state: `INACTIVE`, marker `EMERGENCY_PROCEDURES_INACTIVE`, and `visible_marker=false`.
- Active state: marker `EMERGENCY_PROCEDURES_ACTIVE` is emitted only when the caller supplies a complete activation record for the recognized `SITE_DOWNING_CRITICAL` trigger.
- The activation record must include incident ID, trigger, evidence reference, activation timestamp, and incident commander identity.
- Incomplete or unrecognized activation records are rejected. Routine maintenance, ordinary errors, historical incidents, and stale telemetry cannot emit the active marker.
- The marker is an audit/status signal only. It is not authentication, IAM, a direct messaging route, or permission to execute any action. Each specialist still verifies its own authority and each emergency action still requires scoped clearance.
- The marker and incident identity are propagated consistently to every registered agent's operating contract. The normal contract remains inactive unless the incident is explicitly activated.

The framework version is now `greenco-universal-ai-logic/1.2.0`. Regression tests cover default-inactive behavior for every registered identity, active propagation after a complete critical activation record, and rejection of incomplete or routine activation attempts.

## 9. Implementation gates and current status

| Gate | Status |
| --- | --- |
| Existing AI registry located and inspected | Confirmed in repository |
| Separate owner-designated Find Me DB identified | **Not confirmed** |
| Dedicated DB connection verified | **Not done** |
| Universal Find Me contract added to all AI operating contracts | Added in development branch |
| Contract regression tests added | Added; CI result pending |
| Runtime direct authenticated emergency transport | **Not yet implemented/verified** |
| Live per-agent Find Me registration | **Not verified** |
| End-to-end emergency drill | **Not yet run** |
| Production/shared DB write or migration | Not performed |
| Merge or deployment | Not performed |

**Acceptance rule:** This design is accepted for runtime implementation only after the exact owner-designated Find Me database is identified and an isolated test database is available. Production readiness requires a successful disposable end-to-end drill and then separately authorized live validation. Passing contract tests is not evidence that the live agents are connected or operational.
