# GreenCo Coordinator Operational Checkpoint — 2026-12-06

## Scope and safety boundary

- Repository: `KingGreenland/GreenCo-concierge`
- Working branch: `feature/concierge-evolution-coordinator`
- Current source checkpoint before this log: `bc41b9d56a251850e4e53d1152a14d2ff5f85ea9`
- Target service: `greenco-concierge-evolution-test` (`srv-dc9j8jou01pc73a9sa10`)
- Production service `greenco-concierge` / branch `main` was not changed.
- The development service must not be publicly accessible. Its Render settings exposed `0.0.0.0/0` and a public `onrender.com` URL. The service was suspended after that was confirmed. It remains suspended.
- No paid model/provider, subscription, plan upgrade, external worker service, payment, purchase, or financial action was enabled.

## Source and automated acceptance

GitHub Actions for source commit `bc41b9d56a251850e4e53d1152a14d2ff5f85ea9` completed successfully:

- Concierge regression/security suite: 923 passed, 25 skipped.
- Conversation AI suite: 61 passed, 3 skipped.
- Disposable PostgreSQL member/coordinator acceptance: passed. It ran PostgreSQL persistence, coordinator network, complaint evidence, member artifact, coordinator governance, AI registry, coordinator work-order capability, and member acceptance scenarios.
- The coordinator work-order capability test and Librarian handoff serialization regression passed.
- The CI disposable database reported 7/7 AI draw-point smoke cases and 21/21 subject retrieval smoke cases; it indexed 2 synthetic documents / 4 chunks and queued 21 research tasks. These are CI fixtures, not proof of equivalent live Render database content.
- Code compilation and the CI security/regression workflow passed.

The earlier worker defect involving database timestamp serialization in the Librarian follow-up result was corrected on the development branch and covered by a PostgreSQL regression assertion.

## Render development-service actions

- The service was resumed briefly to inspect its startup and current deployment, then suspended again when its public ingress configuration was confirmed. It is currently suspended and does not serve traffic.
- Commit `bc41b9d56a251850e4e53d1152a14d2ff5f85ea9` built and reached Render status `live` before the service was suspended.
- Startup logs confirmed AI self-registration, the coordinator control loop, and the knowledge maintenance loop. They did not prove a live chat round-trip or a worker heartbeat.
- The environment variable `GREENCO_COORDINATOR_WORKER_ENABLED` was briefly set to `true`, but that deploy was canceled when the service was suspended. It was then reset to `false` without deploying, so an accidental resume cannot start the worker before ingress is secured. Worker activation remains pending.
- The worker is an in-process queue poller in `app.py`; it is not a separate deployed background-worker service.
- No authenticated admin status read, actual live work-order execution, live Librarian indexing/retrieval, or live chat round-trip was verified in this session.
- Direct read-only SQL inspection of Render Postgres is blocked because its external IP allowlist is empty. Preserve that restriction; do not add a broad allow rule.
- The owner Google OIDC configuration keys were absent from the development service's environment-variable name listing. Owner-only admin APIs therefore remain unverified; do not bypass authentication.

## Current functional boundary

Implemented in source and covered by automated tests:
- PostgreSQL work-order queue with idempotency, priority/dependencies, capability allowlists, approval gates, bounded retries/dead-letter handling, leases and recovery.
- Coordinator governance with individual capacity ceilings, member/domain/scope assignment, workload leases and performance records.
- Runtime heartbeat/checkpoint/recovery monitor logic.
- Librarian knowledge-matrix indexing/retrieval and asynchronous completion handoff.
- Advisory master coordination packet and shared local conversation-engine consultation.
- Candidate child-coordinator creation request and master-approved commitment gates.

Not yet proven operational:
- A running worker heartbeat on the actual Render database.
- Real user-facing chat round-trip on the isolated service.
- Live knowledge corpus contents and actual database retrieval.
- Authenticated owner status/override workflow.
- Autonomous external research or fresh web ingestion.
- General-purpose model-backed reasoning, code generation, and autonomous code execution.
- Independent child-agent process provisioning. Child coordinator records are logical nodes in a shared process; remote service provisioning is explicitly disabled.
- Direct chat-turn and ordinary business-task paths are not yet proven to submit work orders end-to-end.

The local conversation engine is a GreenCo-owned Naive Bayes intent classifier plus deterministic response policies and symbolic planning. It is not a general-purpose LLM. Model usage remains gated; no paid provider was configured.

## Remaining gates before declaring operational

1. Restrict the development service's ingress in Render Dashboard: remove `0.0.0.0/0` and permit only the owner's approved IP, or use an approved private deployment topology. Do not resume it while unrestricted public ingress remains.
2. Configure owner Google OIDC values and verify sign-in for the authorized owner. Do not bypass owner authentication.
3. After ingress is secured, explicitly enable `GREENCO_COORDINATOR_WORKER_ENABLED=true`, then resume/deploy the development branch.
4. Verify `/health`, database connectivity, authenticated `/api/admin/coordination/work-orders`, worker runtime state, and durable heartbeat.
5. Submit a synthetic work order and verify claim, adapter result, parent completion, Librarian follow-up, duplicate suppression, retry/dead-letter, and interruption recovery against the actual Render database.
6. Run a real Concierge chat round-trip and browser smoke test against the restricted development service.
7. Verify knowledge-matrix status and retrieval against the actual Render database.
8. Connect a model provider only after an approved provider/credential and usage budget are supplied. No model spend or paid service without explicit owner approval.
9. Keep production `main`, customer intake, payment collection, payouts, external messages, trading, and plant-control writes disabled until their separate approvals and tests pass.

## Rollback reference

The last source commit before this checkpoint is `bc41b9d56a251850e4e53d1152a14d2ff5f85ea9`. No production branch or service change was made. The development service is suspended; its settings and environment variables are retained. The coordinator worker-enable flag is currently `false` pending private-ingress verification.
