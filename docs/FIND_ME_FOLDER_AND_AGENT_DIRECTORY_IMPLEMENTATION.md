# Find Me folder and AI specialist integration

**Implementation status:** code package and tests committed on the isolated universal-specialist integration branch. Dedicated database configuration and live discovery remain unconfigured and unverified.

## What was found

The earlier repository work contains `docs/FIND_ME_DATABASE_AND_EMERGENCY_ACCEPTANCE_DESIGN_2026-12-06.md`. It describes Find Me as a control-plane directory, not a literal folder already connected to a verified database. The existing `greenco_ai_registry.py` is a general AI registry using the application's configured database. It is not proof of a separate owner-designated Find Me database.

## Folder/package added

- `find_me/__init__.py`
- `find_me/directory.py`
- `find_me/profiles.py` (stable profiles for all 13 registered AIs)
- `find_me/runtime.py` (owner-opt-in startup registration gate, invoked from `app.py`)
- `tests/test_greenco_find_me.py` (included in CI's `test_greenco_*.py` discovery pattern)

The directory package stores only stable AI identity, role, module reference, service identity, tenant scope, approved channel identifier, descriptive capabilities, availability, authenticated heartbeat, lease, revocation and audit events.

It does not store credentials, customer payloads, knowledge documents, work orders, or agent work notes. It does not itself authenticate a transport or grant permissions. The approved transport must authenticate the service identity and deliver a challenge-bound message before a directory entry is considered reachable.

## Isolation gates

The package requires all of the following before it can connect:
- `GREENCO_FIND_ME_DATABASE_URL`
- `GREENCO_FIND_ME_EXPECTED_DATABASE_ID`
- `GREENCO_FIND_ME_DATABASE_ID`
- The resource ID must match the database hostname.
- The database must be distinct from `DATABASE_URL` and the protected shared database.

No Render, production, or shared database is created, migrated, connected, or written by this development change. CI creates a separate ephemeral PostgreSQL database solely for acceptance tests; its local-only exception requires an explicit test flag and localhost host, and it cannot be used by the deployed service. Do not configure production values until the owner-designated Find Me database identity and connection scope are confirmed.

## Runtime registration gate

`app.py` calls the Find Me startup adapter during AI self-registration. It does nothing unless `GREENCO_FIND_ME_REGISTRATION_ENABLED=true`, the dedicated database configuration passes validation, and `RENDER_SERVICE_ID`, `GREENCO_FIND_ME_TENANT_SCOPE`, and `GREENCO_FIND_ME_APPROVED_CHANNEL_ID` are all present. If those conditions are met, it registers the 13 known identities idempotently. Registration alone does not renew a heartbeat, establish a direct channel, or prove an AI is reachable. No Find Me production environment variables have been configured by this development change.

## How the three data systems remain separate

| System | Owns |
| --- | --- |
| Find Me | AI identity, role, approved contact channel, authenticated heartbeat, lease, revocation |
| Librarian / Knowledge Matrix | Source material, provenance, indexing, retrieval, filing receipts and reconciliation |
| Individual AI workspace | That AI's notes, work orders, checkpoints, findings and handoffs |

## Worker logic integration

The shared 12-stage contract is now attached to structured outputs from the main entry points for:
- Master Control
- Reasoning Core
- Conversation AI
- Conversation Blend
- Fix Coding AI
- Business Operations AI
- Game Creation AI
- Video worker adapter
- Program Evolution AI
- Librarian request, planning, draw and knowledge-check operations

Program Creation AI and Creator Agent already attach the universal contract and per-specialist contracts to their plan outputs. The work-order dispatcher attaches a contract to dispatched jobs. Draw-point profiles provide the 13 registered specialist roles with their knowledge specialization.

A contract is operating guidance, not a permission grant. Existing runtime adapters, authentication, tenant checks, approval gates and human authority remain controlling.

## Emergency behavior

Emergency procedures remain dormant by default with `EMERGENCY_PROCEDURES_INACTIVE` and `visible_marker=false`. The framework emits `EMERGENCY_PROCEDURES_ACTIVE` only after a complete, timezone-aware, fresh activation record with incident ID, recognized trigger, evidence reference, activation timestamp, evidence-observed timestamp and incident commander. This is a status marker only; it does not authenticate the caller, contact workers, grant permissions, or execute actions. Historical incident records cannot activate them. No emergency contact transport or direct all-hands activation is claimed as live until the Find Me database and authenticated channel are configured and tested.

## Remaining acceptance gates

1. Confirm the owner-designated Find Me database resource ID and isolated test resource.
2. Configure its dedicated secret privately; never place the DSN in source control or logs.
3. Run schema creation, identity conflict, heartbeat, tenant-scope, lease, discovery and revocation tests against the separate ephemeral PostgreSQL CI database.
4. Verify authenticated heartbeats, lease expiry, revocation and tenant-scoped discovery.
5. After the owner-designated database is confirmed, connect the actual authenticated AI runtime identities to registration and heartbeat. Startup registration is now wired behind explicit owner opt-in; authenticated heartbeat renewal and challenge/acknowledgement transport remain pending.
6. Verify direct authenticated contact and challenge-bound acknowledgement; discovery alone is not proof of reachability.
7. Run the full worker, Librarian, Matrix, work-order, permission and regression suite on this branch.
8. Verify the live clone only after CI passes and with explicit approval for clone deployment.

No production database, suspended main service, public deployment, paid resource, or emergency activation was changed.
