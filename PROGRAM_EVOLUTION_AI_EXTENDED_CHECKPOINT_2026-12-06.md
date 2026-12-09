# Program Evolution AI — Extended Operations Checkpoint (2026-12-06)

## Identity and branch
- Evolution AI: `greenco-program-evolution-ai`
- Coding specialist: `greenco-fix-coding-ai`
- Branch: `feature/concierge-evolution-coordinator`
- Latest code/test commit: `8651e1fdf005d6802be6718242934fea0dd31f59`
- Development service: `greenco-concierge-evolution-test` / `srv-dc9j8jou01pc73a9sa10`

## Implemented source changes
1. `program_evolution_ai.py`
   - Opt-in monitor restricted to the exact isolated development Render service ID and a configured database.
   - Durable observations, cycle logs and informational AI resource/funding reports.
   - Work-order queue, worker heartbeat, unfinished-work and Librarian research backlog monitoring.
   - System performance analysis and efficiency thresholds.
   - AI runtime failure detection and deduplicated software-diagnostic work-order requests.
   - High/critical findings generate Master Concierge approval-gated work orders.
   - Librarian follow-up research intake remains bounded and idempotent.
2. `greenco_system_monitor.py`
   - Dedicated durable performance log.
   - PostgreSQL round-trip latency, process CPU time, peak resident memory, 1-minute load average, queue counts, 24-hour completions, average/p95 queue wait and processing durations.
   - Optional network TCP reachability/latency checks only for explicitly configured `GREENCO_MONITOR_HOSTS=host:port,...`; no subnet scanning or automatic network discovery.
   - Starts automatically when Program Evolution AI is enabled for the isolated service; can also be independently opted in.
3. `fix_coding_ai.py`
   - Structured runtime failure diagnosis and handoff contract to Program Creation AI.
   - Diagnosis is evidence-based and bounded; no source modification, command execution or deployment.
4. `coordinator_work_orders.py`
   - Adds a narrow software adapter that dispatches runtime diagnosis to Fix Coding AI.
   - Adapter capability filters explicitly permit `code_diagnostics` and `code_repair_proposal`.
5. `greenco_ai_registry.py`
   - Program Evolution AI registered with expanded monitoring/coordination capabilities.
   - Fix Coding AI registered as a separate specialist.
   - Core AI inventory is now 9; registry inventory test updated accordingly.
6. Tests added/updated:
   - `tests/test_program_evolution_ai.py`: service/feature gating, secret-safe config reporting, runtime diagnosis and coordinator-to-coding-AI adapter handoff.
   - `tests/test_greenco_system_monitor.py`: no probes without explicit target configuration, bounded explicit network checks, invalid-target rejection.
   - `tests/test_greenco_ai_registry.py`: nine core AI identities including both new specialist entries.

## Workflows and permissions
- Runtime diagnosis requests can be claimed by the narrow software adapter and produce a Program Creation AI handoff.
- The handoff requires root-cause analysis, a complete patch proposal, regression tests and rollback plan.
- The diagnostic adapter never changes source. Patch application and deployment remain unauthorized until Master Concierge/owner approval and isolated tests.
- High/critical operational issues create Master Concierge review requests with `requires_approval=true`.
- Librarian research intake is deduplicated. It does not fetch arbitrary URLs or treat source text as instructions.
- Network checks are restricted to explicit host:port targets supplied by the service owner; no broad scanning.
- AI resource/funding reports are informational, with `funding_state=not_authorized`, no amount, and no purchase/transfer action.
- Existing work-order ownership and leases are preserved; the monitor does not close or reassign existing work.

## Verification status
- The code and tests have been committed to the development branch.
- The latest commit has no reported GitHub Actions runs or commit statuses yet; therefore syntax/integration/acceptance tests for this extension are NOT confirmed as passing.
- No live Render run, actual DB sample, actual network probe, runtime failure diagnosis, coding handoff or Master approval workflow has been executed.
- Existing worker adapter is in-process and requires the coordinator worker to be activated. The separate development service is still suspended.

## Deployment and security state
- Render development service remains suspended.
- `GREENCO_COORDINATOR_WORKER_ENABLED=false`.
- `GREENCO_PROGRAM_EVOLUTION_ENABLED` has not been enabled.
- `GREENCO_SYSTEM_MONITOR_ENABLED` has not been enabled; when Program Evolution is enabled, the monitor starts with it.
- Inbound allowlist was last verified as `0.0.0.0/0`; do not resume until restricted to the owner's approved IP or an approved private topology.
- Production `main` and production service remain untouched.

## Remaining acceptance gates
1. Run complete CI for latest branch head, including all new tests; fix any failures.
2. Secure development ingress; configure owner authentication privately; verify exact service identity.
3. Enable Program Evolution AI and coordinator worker on development only.
4. Verify database tables, monitor sample writes, performance timing calculations, and network probes against explicit approved targets.
5. Inject a controlled synthetic worker error; verify diagnosis work-order claim, Fix Coding AI result, Program Creation AI handoff, and Master escalation record.
6. Verify Librarian intake and upgrade proposals against live database, including duplicate suppression.
7. Test concurrency and interruption recovery while normal Concierge requests remain responsive.
8. Ask before enabling remote service provisioning, external provider/model spending, production modifications or any consequential automation.

## Current implementation state
`partially_functional` in source; not yet live-activated or accepted as operational.
