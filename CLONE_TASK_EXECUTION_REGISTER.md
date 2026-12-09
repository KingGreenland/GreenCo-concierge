# Clone Concierge — Persistent Task Execution Register

**Owner scope:** Clone only (`srv-dc9j8jou01pc73a9sa10`, service scope `clone`).
**Master isolation:** Master service remains suspended and is not a task source or execution target.
**Purpose:** Give the Clone a durable ordered task list that can be reviewed by the owner and checked independently through queue metrics, worker notes, runtime heartbeats, and evidence references.

## Execution contract

The existing `coordinator_work_orders` PostgreSQL queue is the execution engine. It already provides idempotent intake, priority ordering, dependency checks, atomic claims, per-task leases/heartbeats, bounded retries, dead-letter handling, explicit adapter allowlists, and human-approval gates.

A task is not complete merely because it was queued, claimed, or self-reported. Completion requires:
1. A registered adapter actually ran.
2. The queue status is `completed`.
3. The result includes a completion kind and evidence reference.
4. A worker note and runtime record can be retrieved.
5. A separate verification task or owner review confirms the result where appropriate.

The worker may only execute registered adapters. It must never interpret task text as executable code.

## Authority and safety

- Clone-scoped work only; reject Master, legacy-unscoped, and cross-service work.
- No production/main changes, merges, releases, deployments, purchases, paid provider calls, external account actions, credential changes, permission changes, or irreversible operations.
- Safe, read-only diagnostics and knowledge-coverage draws may run without per-task approval only when their adapter is explicitly allowlisted.
- Any source write, deployment, external research acquisition, publication, financial/legal/vendor commitment, or destructive action remains blocked for owner approval.
- Keep concurrency low (maximum two active tasks per worker) and use bounded polling/backoff.
- If the database or Librarian is unavailable, preserve the task and record a blocker; do not silently mark it complete.

## Ordered task list

| ID | Priority | Task | Assigned capability | Acceptance evidence | Status |
|---|---:|---|---|---|---|
| CLONE-TASK-000 | 100 | Wire this register to idempotent queue seeding, task-status reporting, and worker-note evidence so the Clone can read and execute its own ordered list after restart. | software / operations | Exact task IDs appear in Clone-scoped PostgreSQL queue; repeated startup creates no duplicates; status and evidence are queryable. | OPEN — register committed; executable seeding and status integration not yet wired |
| CLONE-TASK-001 | 100 | Verify Clone-only task queue ownership and confirm no Master/legacy work is claimable. | operations / clone coordination | Scope inventory shows Clone-only eligible work; Master remains untouched. | BLOCKED — requires live database/worker verification |
| CLONE-TASK-002 | 95 | Audit worker activation, heartbeat, lease recovery, retry, and dead-letter visibility. | operations / runtime monitor | Worker heartbeat and recent runtime events; retry/lease tests pass. | OPEN — worker runtime not verified |
| CLONE-TASK-003 | 95 | Verify each registered specialist has a reachable task adapter and truthful capability declaration. | engineering / capability audit | Adapter-to-agent matrix; unsupported domains remain visibly blocked. | OPEN — adapter inventory exists; end-to-end execution unverified |
| CLONE-TASK-004 | 90 | Build and verify the English language knowledge volume: grammar, vocabulary, spelling, sentence construction, reading comprehension, writing formats, and plain-language explanations. | knowledge / Librarian | Indexed source records, retrieval tests, write/read round-trip, and agent access audit. | OPEN — content and Matrix write permissions require verification |
| CLONE-TASK-005 | 85 | Add dictionary and usage coverage, including standard English, idioms, and clearly labeled slang/register notes. | knowledge / Librarian | Source provenance, licensing check, duplicate comparison, retrieval tests. | OPEN |
| CLONE-TASK-006 | 85 | Verify multilingual language identification and translation workflow without enabling unbounded external calls. | knowledge / Librarian | Language-ID and translation test set; confidence and fallback behavior recorded. | OPEN |
| CLONE-TASK-007 | 80 | Verify text-to-speech and speech-input capability as optional, load-limited features. | software / integration review | Provider/configuration status, resource limits, opt-in tests; no paid provider use. | OPEN — do not enable until dependencies and cost are verified |
| CLONE-TASK-008 | 80 | Verify every active AI can read its approved knowledge section and submit a governed write proposal. | knowledge / access audit | Per-agent read test, write proposal test, permission-denial test, and audit trail. | OPEN |
| CLONE-TASK-009 | 75 | Reconcile all prior Clone development requests against the cumulative backlog and identify duplicates, missing work, and stale status claims. | research / discrepancy assessment | Cross-referenced task register with source conversation/commit evidence. | OPEN |
| CLONE-TASK-010 | 70 | Run regression, security, browser, database, and Clone-interface acceptance checks on the exact candidate commit. | testing / engineering | Exact SHA, test output, failures, and rollback checkpoint. | OPEN |
| CLONE-TASK-011 | 65 | Produce a concise owner-facing report with completed work, evidence links, blockers, and next task. | operations / reporting | Queue status, worker notes, logs, test artifacts, and exact revision. | OPEN |

## Current runtime facts

- The Clone service is configured on Render's free plan and has automatic deploys disabled.
- The existing coordinator worker is an in-process poller in the web service, not a separately deployed background worker.
- The worker starts only when its Clone-scoped opt-in is enabled; the current repository readiness record says automation is not yet verified.
- Free web-service sleep/restart behavior means continuous 24/7 execution cannot be promised.
- The existing worker's adapter set is deliberately limited. It can perform bounded research/discrepancy assessments, Librarian operations, selected coding diagnostics/training, operations advisories, and engineering evidence checks. It cannot autonomously edit source or deploy.
- This register is a durable plan, not proof that the tasks have been queued or executed. Queue seeding and live worker activation must be separately evidenced.

## Review protocol

For every task update, record: task ID, prior status, new status, exact commit/deploy SHA where relevant, worker ID, work-order ID, evidence reference, test result, blocker, and next action. Keep this file append-oriented; do not erase failed attempts or prior evidence.
