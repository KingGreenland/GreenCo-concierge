# GreenCo Program Evolution AI — Development Checkpoint (2026-12-06)

## Identity and scope
- AI ID: `greenco-program-evolution-ai`
- Module: `program_evolution_ai.py`
- Repository: `KingGreenland/GreenCo-concierge`
- Branch: `feature/concierge-evolution-coordinator`
- Latest implementation commit: `cbe0935ec47e27218205e427925bbb53a13d36c8`
- Target service: `greenco-concierge-evolution-test` (`srv-dc9j8jou01pc73a9sa10`)

## Implemented in source
- Opt-in background monitor with a 5-minute default interval (bounded between 60 and 3600 seconds).
- Runtime guard: it will start only when `GREENCO_PROGRAM_EVOLUTION_ENABLED=true`, the exact isolated development Render service ID is present, and a database URL is configured.
- Persistent evolution cycle, observation, and AI resource/funding-coordination report tables.
- Monitoring for work-order status, dead letters, queued/retry work, coordinator worker heartbeat age, unfinished Concierge tasks, and Librarian research backlog.
- Evidence-backed owner-reviewable upgrade research proposals for material findings.
- Bounded, idempotent Librarian follow-up intake using existing knowledge work-order capability. This creates research-intake tasks; it does not fetch arbitrary external URLs or bypass source review.
- Network/configuration gap reporting uses environment-variable names only and never logs secret values.
- AI registry entry and self-reporting for Program Evolution AI.
- Funding/resource reports are informational only: no amount is requested, no transfer is initiated, and funding state is `not_authorized`. Reports are addressed to the Master Concierge for coordination.
- Existing work orders are observed, not reassigned or closed. Dead-letter jobs are retained for review.

## Safety and authority
- Master Concierge remains the authority owner.
- No source-code self-modification, autonomous merge, production deployment, permission change, purchase, paid model/provider activation, payment, payout, trading, external messaging, or plant-control write is implemented.
- Upgrade proposals are research/review records only. Existing evolution proposal execution/deployment authorizations remain false.
- Remote Concierge/worker provisioning is reported as not enabled; this AI identifies configuration needs but does not provision remote services.
- The module is not a general-purpose LLM. External web research is not yet an active runtime capability; the Librarian intake is queued through existing bounded adapters for future research/human review.

## Test status
- Python module compilation passed in the first CI run for commit `3f661ce2edb158bf54c4a3fdc67c234660c54ded`, before the final Librarian intake and test additions.
- That run's regression and conversation test jobs failed only on the pre-existing inventory assertion expecting 7 core AIs after the new eighth AI was registered. The assertion was updated to 8 and the new AI is explicitly asserted.
- Added `tests/test_program_evolution_ai.py` for feature-flag, development-service isolation, database requirement, secret-safe network diagnostics, and protected-area policy.
- The later commits have not yet produced a confirmed completed CI run. Do not mark the feature fully tested until the latest branch head's tests complete.

## Deployment state
- Render development service remains suspended.
- `GREENCO_COORDINATOR_WORKER_ENABLED` remains false.
- `GREENCO_PROGRAM_EVOLUTION_ENABLED` has not been enabled.
- Public ingress was previously found to allow `0.0.0.0/0`; do not resume the service until ingress is restricted to the owner's approved IP or an approved private topology.
- Production `main` and production service remain untouched.

## Next gates
1. Confirm current branch-head CI, including the new tests; correct any failures.
2. Add a live PostgreSQL integration test for observation upserts, proposal idempotency, Librarian work-order idempotency, and AI funding-report fan-out.
3. Restrict development ingress and verify owner authentication.
4. Enable Program Evolution AI only after ingress is secured; verify first cycle, status report, durable observations, proposal creation, and Librarian intake against the real development database.
5. Verify it does not interfere with active Concierge or coordinator jobs under concurrency.
6. Only after successful isolated acceptance, ask before enabling broader remote development or any paid/external integrations.
