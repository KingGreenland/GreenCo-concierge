# Clone Concierge — Non-Blocking Completion Control

**Status:** proposed development policy; not deployed or runtime-enforced  
**Scope:** Clone Concierge development and its agents only. Never grants access to, modifies, or reconnects the Master Concierge.

## Purpose
Prevent a blocked task, missing prerequisite, or long-running test from halting unrelated safe work. The coordinator must drive assignments to a verified terminal state, preserve a resumable ledger, and report genuine approval gates precisely.

## 1. Work classes
Every task must be classified before execution:
- **A — Safe autonomous work:** offline tests, static analysis, code review, documentation, vocabulary/library authoring, source inventory, synthetic fixtures, test-plan creation, and non-production refactoring on a branch. Continue without asking the owner for routine approval.
- **B — Bounded, reversible work:** branch creation, CI reruns, disposable test resources within existing free quotas, and isolated test execution. Continue when within existing account permissions and no purchase or production impact is involved; record a rollback path.
- **C — Protected operations:** production deployment, live database writes or schema changes, credential rotation, service routing, firewall/IP allowlist changes, external data publication, destructive cleanup, paid resources, or any action that could expose secrets or destroy/overwrite user data. Prepare the plan and validation evidence autonomously, but stop only that operation at its explicit approval/safety gate.
A Class C gate must not freeze unrelated Class A or B tasks.

## 2. Dependency-aware execution
- Maintain a directed task graph. A blocked prerequisite blocks only its dependents, not the whole project.
- Each task has an owner, scope, class, prerequisites, acceptance criteria, timeout, evidence location, status, and rollback plan where applicable.
- When blocked, record the exact missing fact, the smallest action needed to clear it, and a safe alternative. Immediately select the next unblocked task.
- Never repeatedly ask the owner for approval already given for routine non-destructive work. Approval is scoped: it does not silently authorize spending, destructive changes, production writes, or unrelated scope.
- A conversation pause or tool interruption is not task cancellation. Resume from the ledger and reconcile actual repository/runtime state before repeating actions.

## 3. Required task states
Use only these states: queued, ready, in_progress, blocked_dependency, approval_required, failed_retryable, failed_terminal, completed_verified, completed_staged, deferred_owner.
completed_staged is not deployed or live. completed_verified requires recorded acceptance evidence. A task may not be marked complete based only on code being written, a PR being opened, or a workflow being queued.

## 4. Stop and retry rules
- All automated jobs and tests must have explicit job and step timeouts, bounded retries, and concurrency controls.
- On timeout, capture logs, classify the failure, and retry only if the failure is retryable and the retry budget remains.
- Never wait indefinitely on an old CI run. Cancel only an exact, verified stale run belonging to the intended workflow and repository.
- A failed task must not be silently dropped. Record its result, next action, and dependency links.
- Do not cancel the entire coordinator because one agent fails. Isolate the failed agent, preserve its logs, and continue independent work.

## 5. Database and data protection
- Never print, copy into logs, or expose secret connection strings or tokens.
- Prove Clone/Master database identity using a safe, non-disclosing method before any write, migration, indexing, or restore.
- Keep the external database allowlist closed unless a separately reviewed, narrowly scoped need is approved.
- Preserve existing data before changing database configuration. Verify backup integrity and a restore into an isolated target before relying on a backup.
- If data safety cannot be proven, block only database-dependent tasks; continue offline development and tests.
- Do not purchase a database plan, service, storage, or other resource without explicit owner approval.

## 6. Logs and durable continuity
Every agent/system must maintain its own append-only operating log. The coordinator maintains a master task/dependency ledger, chronological development log, decision/approval register, failure/retry register, evidence references and commit/deployment identifiers, and a backout reference for every change that could affect runtime behavior.
Never log secrets. Record only secret key names, non-reversible identifiers/fingerprints when safe, and where the owner securely manages the value.

## 7. Completion and communication
- Work continuously through every ready task in priority order; do not stop to provide routine progress narration.
- Report concise milestones when a meaningful phase completes, and immediately disclose only material blockers, data-loss risks, security incidents, or required owner decisions.
- At a pause point, persist exact next actions and current evidence. Do not claim background work continues while no execution is running.
- Final completion requires per-agent acceptance, shared-library retrieval, operating-log integrity, inter-agent coordination, recovery tests, CI evidence, and deployment/runtime verification where authorized.

## 8. Initial application plan
1. Apply this policy to the Clone completion ledger as a proposed control standard.
2. Reclassify every outstanding task by work class and dependency.
3. Continue all safe offline work while database identity/preservation remains blocked.
4. Keep database writes, production deployment, credential changes, allowlist changes, and spending behind their existing gates.
5. Validate the policy with synthetic scenarios: one blocked database task alongside independent coding/tests; one failing agent alongside healthy agents; one timed-out CI job; and a conversation interruption/resume.
6. Do not activate a new scheduler, change service startup, or deploy this policy until separately validated.
