# Master Concierge clone — activation and acceptance notes

## Scope

This is a test-clone implementation on `master-coordinator-activation`. It is not production deployment and does not change the separate video-generation program.

## Seven completion work areas

1. **Master orchestration:** `master_concierge.py` creates a bounded request package and preserves Master-only authority.
2. **Coordinator management:** the coordinator registry records domains, enabled state, and per-coordinator in-flight workload limits. Stage leases enforce the limit under a PostgreSQL row lock.
3. **Research staging:** submitted evidence is size-bounded, source-labelled, and staged separately from the existing Concierge result. No external search is falsely represented as completed.
4. **Durable task lifecycle:** optional PostgreSQL tables persist idempotent tasks and stage records. Worker leases expire; failed stages are requeued; expired or exhausted stages require human review. Structured conflicting claims are flagged for Master review.
5. **API integration:** standard Concierge command requests are staged through the Master. Existing video requests retain their separate early-return path.
6. **End-to-end tests:** API tests cover request routing and Master package presence; service tests cover boundaries, idempotency, evidence staging, storage gating, and worker behavior.
7. **Security and acceptance:** no payment, purchase, email, deployment, or other external action is authorized by the Master worker. The existing route-level access checks remain authoritative.

## Enabling durable queue on the test clone

The queue is intentionally disabled unless both environment variables are configured:
- `MASTER_TASK_STORE_ENABLED=true`
- `DATABASE_URL` points to the clone's PostgreSQL database

On first enqueue, the service creates the three `master_concierge_*` tables and registers the four coordinator roles. Do not point this setting at a production database for clone testing.

## Running the staged worker

Configure a separate Render background worker for the test clone only, with start command:

```bash
python master_worker.py --poll-seconds 5
```

For a one-cycle check:

```bash
python master_worker.py --once
```

The included worker performs deterministic validation and packaging only. It records coordinator completion/failure metrics in PostgreSQL. It does not provide LLM reasoning or fresh web research. A separately configured, explicitly approved research/model provider is still required for those capabilities. Do not set provider usage or costs to enabled without owner approval.

## Acceptance status

Code implementation is present, but operational certification requires:
- CI green on the final commit;
- the queue explicitly enabled against a disposable test database;
- successful enqueue, coordinator lease, workload-limit, completion, retry/failover, and performance-counter tests against the disposable PostgreSQL service (wired into the member-acceptance workflow);
- a separately deployed test worker and a successful end-to-end run;
- independent review of the resulting task/audit records.

Until those checks pass, label the clone **activated for controlled testing**, not fully operational.
