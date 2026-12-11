# GreenCo Clone — Gate Register and Gate Audit
**Audit date:** 2026-12-11  
**Scope:** Isolated Clone feature-development branch only. Master/public concierge excluded.  
**Branch:** `feature/clone-gate-audit-register-2026-12-11`  
**Audit status:** Initial source/documentation inventory; not yet a complete historical or runtime gate census.

## Purpose
Record every control that can prevent, delay, restrict, or require approval for a Clone capability. Distinguish protective security controls from missing configuration, incomplete integrations, test/release controls, and obsolete/redundant blockers. No gate is opened, bypassed, deleted, or weakened by this audit.

## Gate inventory — confirmed in inspected source and records

| ID | Gate / control | What it protects or restricts | Opening / passing condition | Evidence and current assessment |
|---|---|---|---|---|
| G-001 | Clone database identity/isolation gate | All Clone database access and writes | Exact Clone service identity and explicit database-isolation attestation; writable actions additionally require the write-enable policy | Librarian Connection Checker acceptance report 2026-12-10; database diagnostic was blocked. **BLOCKED / unresolved dependency** |
| G-002 | Database write-enable gate | DDL and database mutations | Verified Clone DB isolation plus explicit write-enable configuration | Private data-flow map 2026-12-10 reports writes disabled. **CLOSED; reason is protective but blocks dependent features** |
| G-003 | Dedicated Matrix read-only connection gate | Matrix reads | Dedicated Matrix read-only URL and valid schema | Matrix reader reported unconfigured; schema check fails closed without dedicated URL. **BLOCKED by missing configuration** |
| G-004 | Matrix schema/write gate | Matrix schema creation and writes | Dedicated approved write path and verified Clone database isolation; read-only verification is separate | `greenco_knowledge_matrix.py` separates read-only schema verification from writable verification; schema creation is not the read-only path. **PROTECTIVE; live write readiness not established** |
| G-005 | ClamAV scanner gate | File intake, external knowledge acquisition, Connection Checker batch activation, recovery release | Private scanner endpoint configured/reachable; scanner self-test (EICAR) succeeds; fail-closed verdict path | Acceptance report says scanner absent/unreachable; outside smoke reported gate blocker. CI scanner verdict was stubbed, not a live ClamAV proof. **BLOCKED by unprovisioned scanner** |
| G-006 | Librarian Connection Checker activation gate | Bounded external research/download batches | Librarian opens bounded batch after Clone identity/isolation and scanner prerequisites; batch seals and auto-closes when transfers terminal | Acceptance report: Librarian is normal gate opener; admin API status/emergency-close only; automatic closure covered in disposable PostgreSQL CI. Live activation did not occur. **IMPLEMENTED IN SOURCE; LIVE ACTIVATION BLOCKED** |
| G-007 | External-source quarantine/review gate | Matrix source registration and ingestion | Bounded fetch -> quarantine -> malware verdict -> link-only/pending-rights-review registration; no auto-approval/full-text ingestion | Acceptance report documents pipeline; CI verdict stubbed. **SOURCE/CI EVIDENCE; LIVE SCANNER NOT VERIFIED** |
| G-008 | Federation egress two-condition gate | Clone-to-peer federation traffic | Both explicit Clone egress switch and separate owner approval; peer credentials/registration also required | Private data-flow map says both conditions false/locked and no peer token keys found. **CLOSED; intentional isolation boundary** |
| G-009 | Model-provider usage gate | Calls to external model provider | Provider credentials configured and `MODEL_USAGE_ENABLED=true` | Runtime release checklist. Current inspected configuration reported provider credentials absent/usage disabled. **BLOCKED by missing approved configuration** |
| G-010 | Program sandbox gate | Execution of generated code | Render SDK credentials and `PROGRAM_SANDBOX_ENABLED=true`; sandbox must maintain deny-all egress and bounded execution/output | Runtime release checklist. **DISABLED pending credentials/configuration and cost approval** |
| G-011 | Evidence/file scan gate | Evidence upload and artifact release | ClamAV configured/reachable and clean scan result | Runtime release checklist says fail-closed when scanner absent/unreachable. **BLOCKED by scanner dependency** |
| G-012 | Video-worker external-processing approval gate | Sending render manifest to separate worker | Explicit per-job approval; data sensitivity must be synthetic/public; exact approved HTTPS host and secret; signed request/response | `video_worker_client.py`; private data-flow map. **SOURCE CONTROL PRESENT; end-to-end runtime egress still unverified** |
| G-013 | Founder authentication/authority gate | Founder authority endpoints and command submission | Verified Google OIDC identity matching configured Founder email and OWNER_EMAILS | `FOUNDER_AUTHORITY_RUNTIME.md`. **RUNTIME AUTH CONFIGURATION NOT VERIFIED; command consumer absent, so queue is not operational control** |
| G-014 | Founder command execution gate | Pause/resume/stop/restart/revoke/grant/override actions | Durable audit DB plus runtime worker/agent-registry command consumer | Founder runtime contract explicitly says commands remain `pending_runtime`; no consumer exists. **INCOMPLETE IMPLEMENTATION; must not be presented as working override** |
| G-015 | Production/release approval gate | Production deployment, live payments, machine control, external paid resources | Exact-release tests and separate owner authorization | `RUNTIME_RELEASE_GATE_CHECKLIST.md`. **INTENTIONAL APPROVAL CONTROL** |
| G-016 | Generated-code execution boundary | Prevent generated source from running in web process | Use isolated sandbox only after sandbox readiness gate | Runtime release checklist. **PROTECTIVE ARCHITECTURE REQUIREMENT** |
| G-017 | Connection Checker admin authentication | Prevent unauthenticated status/administrative access | Authenticated authorized request | Acceptance report outside smoke returned HTTP 401 for unauthenticated endpoint. **AUTH GATE VERIFIED IN OUTSIDE SMOKE** |

## Important findings from the first scan
1. The Connection Checker is not a network-wide egress firewall. The acceptance report identifies separate acquisition/transport paths in the two seed scripts, finance provider, model gateway, federation/bridge clients, and app internal-service calls. These require separate classification and policy; do not assume the Librarian gate controls them.
2. The report explicitly says the legacy direct fetch function in the KJV and US-business seed scripts remains. Those acquisition paths must be migrated to the Checker or explicitly disabled before claiming all knowledge downloads are gate-controlled.
3. A scanner verdict stub in CI is not proof that live ClamAV is provisioned or working.
4. A passing outside authentication smoke test is not the same as passing the Connection Checker readiness gate.
5. The database identity/isolation blocker and absent scanner are real external/configuration dependencies; bypassing them would remove protections rather than repair their prerequisites.
6. Founder command submission is not equivalent to agent control: the runtime command consumer is missing.
7. Source and CI evidence do not prove current deployed behavior unless the exact deployed commit and runtime configuration match.

## Gate classification rules
- **SECURITY:** protects data, execution, identity, network, or recovery integrity. Keep unless a reviewed replacement provides equivalent protection.
- **CONFIGURATION:** capability is blocked by missing credentials, service, URL, identity attestation, or environment configuration. Repair dependency; do not label as code defect.
- **INTEGRATION:** code exists but is not connected end-to-end (e.g. Founder command consumer).
- **APPROVAL:** deliberate owner authorization for external, financial, production, or irreversible actions.
- **RELEASE/TEST:** blocks promotion until evidence is complete.
- **OBSOLETE/REDUNDANT:** candidate for removal only after proving no caller depends on it and replacement controls are tested.

## Audit rules and owner boundaries
- Do not change Master, production, live databases, Render settings, secrets, paid resources, or external service configuration as part of this audit.
- Do not read, print, copy, or request secret values. Record only whether required secret/configuration names are present when authorized.
- Never open a security gate merely to make a feature appear operational.
- Every gate change requires before/after evidence, affected-function tests, rollback instructions, and a register update.
- A gate is not "complete" merely because code exists. Record source evidence, automated test evidence, live runtime evidence, and any remaining dependency separately.
- Preserve owner approval for spending, deployment, external data transfer, payments, and irreversible actions.

## Remaining scan work
- [ ] Enumerate all environment switches, feature flags, authorization checks, permission scopes, approval booleans, fail-closed branches, disabled routes, and worker prerequisites across the complete Clone source tree.
- [ ] Trace each gate to every caller and the actual user-visible functions it blocks.
- [ ] Compare gate history across relevant Clone branches/commits and PRs to recover creation date, introducing commit, and rationale.
- [ ] Inspect tests for gates that are implemented but untested, or tested only with stubs/mocks.
- [ ] Reconcile this inventory with current deployed Clone commit and runtime state without changing settings.
- [ ] Identify undocumented, duplicated, contradictory, orphaned, and permanently closed gates.
- [ ] Add a decision for each: KEEP, REPAIR PREREQUISITE, CONNECT MISSING INTEGRATION, REPLACE, or REMOVE AFTER TEST.
- [ ] Test each relevant capability with the gate closed and, in a disposable isolated environment, with the legitimate prerequisites satisfied.
- [ ] Complete historical attribution (first introducing commit/PR and rationale) for every gate where history is available.

## Current status
**Initial inventory recorded; full scan remains OPEN.** No gates were opened, bypassed, deleted, or modified. No deployment, live database operation, Matrix mutation, secret access, or paid resource action occurred during this audit.
