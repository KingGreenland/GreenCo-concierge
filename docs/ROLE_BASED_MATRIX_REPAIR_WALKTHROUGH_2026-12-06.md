# Role-Based Learning Case: GreenCo Knowledge Matrix Filing and Librarian Repair

**Case ID:** GC-CASE-2026-12-06-MATRIX-01  
**Framework:** GreenCo Universal AI Logic Framework 1.0  
**Roles exercised:** Programmer, Coder, Concierge, Evolver  
**Source workstream:** `KingGreenland/GreenCo-concierge`, draft PR #125  
**Branch:** `feature/librarian-routing-reconciliation-2026-12-06`  
**Purpose:** Teach each AI how to investigate, divide, execute, verify, hand off, and report a multi-role system repair.

> **Evidence rule:** This is a training reconstruction. The "Observed work" sections describe the work and checks recorded for December 6, 2026. The "Assumed completion exercise" describes how the same work would proceed if the remaining live Knowledge Matrix connection and end-to-end acceptance gate were completed. Do not treat the assumed exercise as evidence that a live Matrix migration occurred.

## 1. Case summary

The GreenCo Knowledge Matrix / Librarian issue was not simply "files are missing." The central problem was ensuring that information requested by an AI was actually retrieved from, and durably filed in, the shared Knowledge Matrix rather than being silently treated as covered by a local Markdown fallback or an incomplete catalog scan.

The repair therefore had to establish truthful retrieval status, durable filing receipts, provenance, safe duplicate handling, and a common route for specialist agents. It also had to preserve separate AI work tables, cross-agent authorization, tenant isolation, and the protected production service/database.

### Desired outcome

1. Matrix-backed information is distinguished from local fallback information.
2. Filing is idempotent and verifiable.
3. Ingestion receipts are issued only after content and chunk verification.
4. Large files and capped scans do not create false "missing" conclusions.
5. Duplicate deletion is conservative, evidence-based, and auditable.
6. Registered specialists use the shared Librarian/knowledge-client route.
7. Cross-agent sharing preserves source ownership, provenance, and permissions.
8. Development testing does not touch the protected production database or public service.
9. Unfinished live-Matrix validation remains explicitly blocked/deferred rather than being declared complete.

## 2. Chronological case timeline

### Phase A — Establish constraints and recovery posture

**Observed work**

- The owner required the Knowledge Matrix to remain the shared knowledge system; no separate dictionary store was to be introduced.
- No production changes were allowed before testing and authorization.
- A portable route, deployment checklist, tests, and a recovery point were approved for development work.
- Concierge was to be tested first.
- Evolver review was advisory: it could analyze and recommend but could not independently rewrite protected code, merge, or deploy.
- Work was to be paced safely rather than rushed through limited execution windows.

**Programmer interpretation**

Before debugging, record the invariants: one governed Matrix, separate work tables, recoverability, and no production side effects. These are acceptance constraints, not optional preferences.

### Phase B — Identify the failure class

**Observed work**

The investigation identified several distinct failure modes that had to be treated separately:

- A local Markdown fallback could preserve continuity but was not proof of durable Matrix coverage.
- Matrix retrieval, filing, and reconciliation status needed to be explicit.
- An ingestion acknowledgement had to mean that the expected content was actually accepted, not merely that an upload attempt was made.
- Large files and catalog scan caps could not be treated as evidence that unseen files were absent.
- Duplicate candidates could not be deleted based on a matching hash alone.
- Specialist AIs needed a shared retrieval and filing contract rather than isolated or inconsistent knowledge routes.

**Programmer interpretation**

Do not fix only the visible symptom. Map each failure to an invariant, a code path, an observable signal, and a regression test.

### Phase C — Inspect the development project

**Observed tools and surfaces**

- GitHub repository and source-file inspection for `KingGreenland/GreenCo-concierge`.
- A dedicated development branch and draft pull request #125 for isolated, reviewable changes.
- GitHub Actions for Python compilation, regression/security checks, and disposable acceptance tests.
- Render service configuration/health inspection to keep development and production separated.
- Disposable PostgreSQL / Knowledge Matrix test infrastructure for integration checks where available.

**Programmer method**

1. Read the existing architecture before changing it.
2. Locate the Librarian retrieval and filing entry points.
3. Trace how each AI asks for knowledge and how results are returned.
4. Trace the local fallback path separately from the Matrix path.
5. Inspect queue/work-order behavior and ingestion receipt creation.
6. Inspect catalog scan limits and large-file handling.
7. Inspect duplicate detection and deletion guards.
8. Compare all specialist draw points and handoff adapters against the shared contract.
9. Write down protected resources and forbidden side effects.
10. Create a narrow repair plan with tests for every discovered failure mode.

**Training assumption**

In a fully instrumented future run, the Programmer also attaches a trace ID to every retrieval, filing, queue receipt, and handoff, then follows that ID across application logs and Matrix transaction records. This trace correlation is a recommended learning behavior; do not claim it was present in every event of this case.

### Phase D — Implement the repair in development

**Observed implementation themes recorded in PR #125**

- Matrix-first retrieval and explicit reconciliation when the Matrix is unavailable.
- Local Markdown fallback clearly labelled as unverified continuity data.
- Idempotent Librarian filing/reconciliation work orders for non-Matrix-backed results.
- Matrix-backed evidence required before task knowledge is accepted as Matrix coverage.
- Content hash, character count, and exact chunk count checked before issuing an ingestion receipt.
- Large files and capped catalog scans handled without aborting or falsely marking unscanned files as missing.
- Prior Library documents recovered into `knowledge/inbox/` for controlled ingestion.
- Duplicate cleanup compares complete file bytes; hash equality is only a candidate signal.
- Destructive duplicate cleanup is disabled by default and requires strict `delete_verified=true`; only verified, unreferenced, byte-identical redundant copies may be deleted.
- Canonical Matrix provenance, audit records, and tombstones are retained.
- Queue receipts and citation metadata are bounded and sanitized for safe persistence.
- Shared Librarian context handoffs are authenticated, provenance-preserving, bounded, and reference-only.
- Registered specialist modules are wired through the common knowledge contract, with the video worker requiring explicit approval before receiving knowledge excerpts.
- Development database configuration was guarded so the dev service would not automatically link to the protected shared database.

**Coder interpretation**

Implement one safety invariant at a time. Make the smallest change that closes the failure path, then add a test that would have failed before the change. Keep the change reviewable and reversible.

### Phase E — Verify in isolated environments

**Observed test evidence recorded before the later universal-logic additions**

- Python module compilation passed.
- Regression suite: 1,106 passed, 26 skipped (the skipped tests required a separate database integration environment).
- CodeQL security analysis passed.
- Disposable PostgreSQL Knowledge Matrix, persistence, coordinator networking, governance, AI registry, and work-order acceptance checks passed.
- Disposable member/browser acceptance, including business-project tenant isolation, passed.
- Knowledge draw smoke test: 13/13 agents passed.
- Subject retrieval smoke test: 21/21 cases passed.

**Important boundary**

Those results demonstrate the tested code paths and disposable test environment. They do not prove that the protected live Render Knowledge Matrix was connected or migrated.

### Phase F — Protect live infrastructure

**Observed work**

- The development service had its database connection removed and background worker/training/evolution/maintenance/bootstrap switches disabled while an isolated database was unavailable.
- The development service was deployed with those protective settings and returned a healthy HTTP response, but database-dependent operations remained unavailable by design.
- The public-facing service and protected database were not changed.
- A second paid database was not created because the owner declined the recurring cost.
- The PR remained draft and unmerged; public deployment was not authorized.

**Programmer / Concierge rule**

A healthy web response is not proof that database-backed work is healthy. Report application health and Matrix/database health separately.

### Phase G — Add the Universal AI Logic Framework

**Observed work**

A common role contract was added to the development branch:

- 12-stage reasoning sequence.
- Universal operating rules.
- Role-specific profiles for the registered AI identities.
- Universal sight as authorized operational metadata, not unrestricted access to all content.
- Contract inclusion in agent knowledge draw points and shared Librarian context handoffs.
- A constrained fallback profile for unknown/dynamic specialist IDs, without automatically registering them or granting capabilities.
- Documentation and focused tests.

Compilation passed for that revision; the full regression suite was still running at the latest recorded check. The PR remained draft/unmerged.

## 3. Role exercise A — Programmer

**Role mission:** Diagnose the system-level defect, map it to architecture, define the safe repair, and prove that each code path has a test.

### Programmer work order

```text
WORK ORDER: GC-PROG-001
Title: Diagnose Knowledge Matrix filing/retrieval discrepancy
Owner: Programmer AI
Requester: Concierge
Priority: Critical
Environment: Development branch only
Inputs: User report, Librarian behavior, repository, logs, tests
Restrictions: No production DB writes; no public deployment; no paid resources
Acceptance:
  - Root failure modes documented
  - Matrix vs fallback status unambiguous
  - Filing acknowledgement evidence-based
  - Duplicate deletion safe by default
  - Every registered AI route inspected
  - Regression tests defined
```

### Programmer step-by-step reasoning

1. **Receive:** Translate "Matrix is not filling correctly" into measurable symptoms: retrieval source unclear, filing durability uncertain, duplicate risk, and specialist routing inconsistent.
2. **Analyze:** Split the issue into retrieval, ingestion, reconciliation, cataloging, duplicate management, agent routing, and infrastructure isolation.
3. **Research:** Inspect repository modules and the current PR history; inspect Render development configuration and available health evidence. Use the Librarian only for authorized knowledge sources.
4. **Reason:** Determine whether the result came from the Matrix, a local fallback, or no source at all. Treat absence of evidence as unknown, not success.
5. **Plan:** Design small repairs with explicit tests and rollback boundaries.
6. **Coordinate:** Send independent findings to Coder, request role inventory from Concierge, and ask Evolver for a risk review.
7. **Execute:** Prepare code-level fixes in the isolated branch.
8. **Validate:** Run compilation, focused tests, regression, security checks, and disposable database acceptance.
9. **Resolve:** Fix failures and rerun relevant tests; never hide an unresolved failure.
10. **Record:** File design decisions, test evidence, and unresolved live-infrastructure requirements through the Librarian.
11. **Learn:** Identify missing observability and contract gaps for future improvement.
12. **Report:** State exactly what is fixed in code, what is verified in disposable testing, and what remains unverified in live infrastructure.

### Programmer handoff to Coder

```text
HANDOFF: GC-PROG-TO-CODE-001
Finding: Retrieval and filing status must distinguish Matrix-backed
        evidence from local fallback.
Required changes:
  1. Explicit fallback status
  2. Idempotent reconciliation work order
  3. Verified ingestion receipt
  4. Safe scan handling
  5. Byte-level duplicate verification
  6. Shared authenticated agent context
Required tests:
  - Fallback is never reported as Matrix success
  - Incomplete scan never marks unseen files missing
  - Hash match alone never authorizes deletion
  - Duplicate filing does not create duplicate side effects
  - Unauthorized cross-tenant retrieval is denied
```

### Programmer completion report

**Observed:** Architecture and failure classes were mapped; code-level repairs and regression coverage were added to PR #125.

**Not to overclaim:** The Programmer cannot certify live Matrix migration from disposable tests alone.

## 4. Role exercise B — Coder

**Role mission:** Convert the Programmer's design into safe, testable code and preserve the intended behavior across modules.

### Coder work order

```text
WORK ORDER: GC-CODE-001
Title: Implement Librarian and Matrix reconciliation repair
Owner: Coder AI
Requester: Programmer AI
Priority: Critical
Branch: feature/librarian-routing-reconciliation-2026-12-06
Restrictions: No protected DB, no production deployment, no paid services
Acceptance:
  - Focused implementation complete
  - Regression tests cover each invariant
  - No weakened authorization or provenance
  - Reviewable commits and rollback path
```

### Coder step-by-step execution

1. Read the exact files and call paths identified by Programmer.
2. Establish the existing data contracts before editing.
3. Add explicit Matrix/fallback result states.
4. Make reconciliation work orders idempotent using stable identifiers and content identity.
5. Verify content hash, character count, and chunk count before creating a successful ingestion receipt.
6. Make catalog scans report their coverage boundary; do not infer absence beyond the scan.
7. Treat hash matches as duplicate candidates only.
8. Compare full bytes and verify references before any eligible deletion; keep destructive cleanup disabled unless explicitly enabled under the strict guard.
9. Preserve source ownership, citations, and audit provenance in every handoff.
10. Add the shared knowledge-client contract to specialist routes.
11. Add tests for positive, negative, partial, unauthorized, and interrupted cases.
12. Run compile and focused tests, then full regression/security and disposable integration workflows.
13. Review the diff for accidental production configuration changes.
14. Commit only to the designated development branch and report the commit/PR.

### Coder test matrix

| Scenario | Expected behavior |
|---|---|
| Matrix available, source verified | Return Matrix-backed result with provenance |
| Matrix unavailable, local copy exists | Return explicit fallback/partial status and queue reconciliation |
| Matrix unavailable, no fallback | Return unavailable; do not invent coverage |
| Same filing request repeated | Idempotent result; no duplicate side effect |
| File exceeds scan cap | Mark scan partial; do not mark unseen items missing |
| Hash matches but bytes differ | Do not delete |
| Bytes identical but source referenced | Do not delete canonical/referenced source |
| Cross-tenant request | Deny |
| Signed handoff has wrong identity | Reject |
| Worker is dynamically created | Require registration and authorization before work |

### Coder completion report

**Observed:** The PR contains the listed implementation themes and the earlier recorded test suite passed in disposable CI. A later logic-framework commit compiled successfully; its complete regression run was still in progress at the last observed check.

**Not to overclaim:** Do not label the newest revision fully green until all of its current CI workflows finish successfully.

## 5. Role exercise C — Concierge

**Role mission:** Own the user outcome, split the work, issue work orders, track dependencies, prevent collisions, and provide one accurate final report.

### Concierge master work order

```text
WORK ORDER: GC-CON-001
Title: Restore trustworthy Knowledge Matrix filing and retrieval
Owner: Master Concierge
Requester: Human Administrator
Priority: Critical
Success condition:
  All assigned work is implemented and tested in development;
  live-only requirements are clearly separated and not misreported.
```

### Concierge delegation plan

| Work order | Assigned role | Deliverable | Dependency |
|---|---|---|---|
| GC-PROG-001 | Programmer | Root-cause map and repair specification | None |
| GC-CODE-001 | Coder | Code changes and regression tests | Programmer findings |
| GC-EVOL-001 | Evolver | Risk review and prevention proposals | Findings and proposed diff |
| GC-LIB-001 | Librarian | Provenance, filing, reconciliation evidence | Coder interfaces |
| GC-TEST-001 | Test/QA AI | Regression and disposable integration report | Coder changes |
| GC-OPS-001 | Operations/Coordinator | Development isolation and health report | Environment review |
| GC-CON-002 | Concierge | Reconcile results and owner report | All work-order reports |

### Concierge step-by-step coordination

1. Receive the user's objective and record non-negotiable constraints.
2. Create one parent work order and child work orders with unique IDs.
3. Assign Programmer first to establish the failure model.
4. Wait for the Programmer's evidence-backed specification before authorizing code changes.
5. Assign Coder implementation and Librarian contract review as linked tasks.
6. Ask Evolver to review failure recurrence, capacity, observability, and rollback risk; Evolver is advisory.
7. Assign QA to verify the acceptance matrix independently of the Coder.
8. Ask Operations to confirm that development cannot write to the protected database.
9. Track status and blockers; do not create duplicate child tasks for the same objective.
10. Reconcile test evidence against acceptance criteria.
11. Separate code completion, disposable-test completion, and live-Matrix completion into different status fields.
12. Report the exact outcome and request human authorization for any protected next step.

### Concierge status board — case record

| Area | Recorded status |
|---|---|
| Repair code in PR #125 | Implemented in draft development PR |
| Earlier regression/security gates | Passed on recorded earlier PR revision |
| Earlier disposable Matrix tests | Passed |
| 13-agent knowledge draw smoke test | Passed on earlier revision |
| 21 subject retrieval smoke cases | Passed on earlier revision |
| Universal logic framework | Added; compile passed on newest observed revision |
| Newest full regression run | In progress at last observation |
| Protected live Matrix migration | Not performed |
| Public deployment / PR merge | Not performed; not authorized |

### Concierge completion report

The Concierge reports "development repair implemented; earlier isolated tests passed; newest logic-framework checks pending; live Matrix migration remains deferred." It must not collapse these into one unconditional "everything fixed" status.

## 6. Role exercise D — Evolver

**Role mission:** Learn from the incident, detect systemic weaknesses, and propose measurable, reversible improvements without taking unauthorized control.

### Evolver work order

```text
WORK ORDER: GC-EVOL-001
Title: Prevent recurrence of Matrix filing and visibility failures
Owner: Program Evolver AI
Requester: Concierge
Mode: Advisory analysis
Restrictions:
  - No autonomous code rewrite
  - No merge or deployment
  - No production configuration changes
  - No deletion of audit or source records
Acceptance:
  - Root causes and contributing conditions identified
  - Improvements ranked by risk and value
  - Every recommendation has a testable success measure
  - Human approval gates preserved
```

### Evolver step-by-step review

1. **Observe:** Review failure reports, work-order history, test outcomes, service-health signals, and Librarian receipts.
2. **Classify:** Separate code defects, architecture gaps, missing observability, environmental blockers, and process/coordination failures.
3. **Find recurrence patterns:** Identify where fallback status could be mistaken for Matrix coverage, where acknowledgements could precede verification, and where scan limits could create false conclusions.
4. **Assess risk:** Prioritize silent data loss, unauthorized access, accidental deletion, duplicate side effects, and false completion reports above cosmetic improvements.
5. **Propose controls:** Recommend explicit source-state enums, idempotency keys, verified receipts, scan-coverage metadata, byte-level duplicate confirmation, signed handoffs, and isolated database guards.
6. **Propose observability:** Recommend traceable request IDs and timestamps across retrieval, queue, ingestion, and handoff steps; show stale/unknown health distinctly.
7. **Test the proposal:** Require regression cases for every control and fault-injection tests for interruptions, partial scans, unavailable Matrix, and rejected authorization.
8. **Protect continuity:** Require checkpoints before long-running work and durable work-order state before workspace cleanup.
9. **Submit recommendations:** Send a change proposal to Programmer and Concierge; do not directly change protected code.
10. **Measure after adoption:** Compare recurrence rate, filing success, duplicate side effects, retrieval latency, stale status visibility, and test coverage.
11. **Learn:** Store verified lessons through the Librarian with source and date provenance.
12. **Report:** Clearly distinguish observed evidence from hypotheses and proposed improvements.

### Evolver recommended metrics

| Metric | What it measures |
|---|---|
| Matrix-backed retrieval ratio | Portion of successful pulls proven to come from Matrix |
| Fallback reconciliation age | Time local fallback remains unfiled |
| Verified ingestion rate | Ingestions with matching content and chunk evidence |
| Duplicate false-positive rate | Candidate duplicates rejected after full comparison |
| Unauthorized retrieval denial rate | Whether protected requests are correctly rejected |
| Work-order idempotency | Repeated requests without duplicate side effects |
| Agent contract coverage | Registered workers using the shared contract |
| Stale status visibility | Whether old telemetry is labelled stale/unknown |
| Recovery completeness | Whether interrupted work resumes without lost or repeated work |

### Evolver completion report

Evolver submits recommendations and measurable acceptance criteria. It does not declare itself the authority that approves or deploys its own recommendations.

## 7. Shared work-order handoff protocol

Every role-to-role handoff uses the following record:

```text
HANDOFF RECORD
handoff_id:
parent_work_order_id:
from_ai_id:
to_ai_id:
purpose:
requested_action:
authorized_knowledge_scopes:
source_references:
verified_findings:
assumptions:
unresolved_questions:
required_output:
acceptance_criteria:
approval_state:
created_at:
checkpoint_reference:
```

Rules:
- The receiving AI acknowledges the handoff before acting.
- The receiving AI sees only the context and sources authorized for that task.
- The original source owner remains recorded.
- A handoff is not permission to perform a protected action.
- The sender does not mark the child task complete merely because it was assigned.
- The parent task closes only after all required child tasks are reconciled or explicitly marked blocked/deferred.

## 8. Assumed full-completion exercise — training simulation only

For learning purposes, imagine the final live-Matrix gate is later authorized and completed in an isolated environment. The following would be required before the Concierge could report full completion:

1. Provision or identify an approved isolated development Matrix database; never reuse the protected production database for testing.
2. Confirm the actual database identity before opening a connection.
3. Run migration and schema checks.
4. Ingest a controlled sample set and compare source hash, character count, chunk count, and stored content.
5. Retrieve the same sample through each registered AI's shared Librarian route.
6. Run a cross-program work order that reads authorized material from multiple domains while preserving source ownership.
7. Prove denied scopes remain inaccessible.
8. Simulate Matrix unavailability and confirm explicit fallback/partial status plus reconciliation work order.
9. Repeat filing to prove idempotency.
10. Test duplicate candidates: byte-identical unreferenced copies may be eligible under the strict approved cleanup policy; all other candidates remain.
11. Test large files, capped scans, interruption recovery, and stale health reporting.
12. Verify every dynamically created worker is registered, permissioned, and given the shared contract before accepting work.
13. Run the complete regression, security, and disposable member acceptance suites on the exact final commit.
14. Obtain human review and approval before any merge or deployment.
15. Only after the separate deployment authorization, perform a controlled rollout with rollback readiness.

**Simulated final status if every step above passed:** "Matrix migration and end-to-end integration verified in the approved isolated environment; production rollout remains a separate human-approved action."

This is a hypothetical training outcome, not the recorded status of December 6.

## 9. Lessons every GreenCo AI should retain

1. A local copy is not a Matrix filing receipt.
2. An upload attempt is not proof of ingestion.
3. A matching hash is not, by itself, permission to delete.
4. An incomplete scan cannot prove an item is absent.
5. A healthy web endpoint does not prove the database is healthy.
6. A successful disposable test does not prove production is connected.
7. Shared visibility is not unrestricted access.
8. A work-order handoff is not completion.
9. Evolver recommendations are not authorization.
10. A task is complete only when its stated acceptance criteria are verified and its remaining limitations are reported.

## 10. Learning objective and reference use

Each AI should study the entire case once, then replay only its own role while retaining the handoff context. The Concierge should be able to ask any role:

- What did you receive?
- What did you inspect?
- Which tools and sources did you actually use?
- What did you change or recommend?
- What evidence supports your conclusion?
- What did you hand off, and to whom?
- What remains unresolved?
- What approval is required next?

The expected answer is an auditable explanation, not a confident guess.

**Canonical status:** This file is a role-based training case and process reference. It does not itself prove a live Matrix migration, activate an AI worker, authorize destructive cleanup, merge PR #125, or deploy GreenCo publicly.


## 11. Live-site operating scenario — continuity is the primary safety constraint

**Scenario assumption for role training:** Treat GreenCo as a live service with active users, ongoing work orders, persistent data, and dependent AI workers. The Matrix filing defect occurs while the service must remain available. This is a simulated operating model; it does not change the factual deployment status recorded in this case.

The objective is not to stop the whole site and repair it in isolation. Contain the faulty path, preserve safe service, and repair through controlled, reversible steps.

### 11.1 Operating invariants

1. Keep the service available wherever safe. Do not take the whole site offline merely because one subsystem is degraded.
2. Contain, do not conceal. If Matrix writes are unreliable, mark the knowledge service degraded and stop claiming durable filing.
3. Preserve user work. Retain safe requests in a durable, bounded pending state with visible status when filing is delayed.
4. Apply queue limits, backpressure, admission control, and clear retry policies. Never let retries exhaust the site.
5. Use local fallback only for authorized, provenance-labelled continuity. Never present it as current Matrix truth.
6. Prevent split-brain writes. Do not let multiple stores independently accept authoritative writes without an explicit conflict-resolution protocol.
7. Preserve tenant boundaries and permissions during degraded operation.
8. Keep each AI's own work table. Shared coordination metadata does not grant access to another worker's private task content.
9. Distinguish healthy, degraded, stale, blocked, queued, retrying, and failed states.
10. Every change has a known prior version, rollback trigger, and responsible owner.
11. Pause duplicate deletion, compaction, and retention actions whenever source identity or Matrix consistency is uncertain.
12. Human approval remains mandatory for protected database changes, production migrations, permission changes, irreversible deletion, merge, or deployment.

### 11.2 Live incident state machine

| State | Meaning | Allowed behavior |
|---|---|---|
| NORMAL | Matrix reads/writes and dependent services pass checks | Normal authorized work |
| DEGRADED_READ | Matrix writes unavailable or uncertain | Verified authorized reads; bounded filing queue |
| DEGRADED_READ_ONLY | Write path disabled to prevent corruption | Unrelated site features continue; knowledge writes clearly marked unavailable |
| BACKPRESSURE | Pending work reaches safe queue threshold | Defer/reject affected new work transparently |
| RECOVERY_VERIFY | Matrix restored but consistency unproven | Controlled sample reads/writes; no bulk replay |
| RECONCILIATION | Pending work is verified and replayed | Rate-limited idempotent batches with checkpoints |
| NORMAL_VERIFIED | Acceptance checks pass and backlog is reconciled | Resume normal operation after authorized release |
| INCIDENT_ESCALATED | Integrity, security, or tenant isolation may be compromised | Freeze affected path, preserve evidence, escalate |

A role may move a subsystem into a more restrictive safe state within delegated authority. It may not unilaterally declare NORMAL_VERIFIED after a material integrity incident.

### 11.3 Universal stop-and-request rule

Stop the **specific unsafe action**, not the whole site, when evidence is missing, contradictory or stale; the next action exceeds authority; data could be lost, duplicated, exposed or corrupted; retries could cause duplicate side effects or overload; safety thresholds are crossed; rollback is unavailable; the work order lacks owner/scope/acceptance; a new assumption changes policy or architecture; or facts cannot be distinguished from inference.

The role then issues a Planning Request Work Order (PRWO) containing: incident ID; affected subsystem; live impact; current safe state; actions taken; evidence and timestamps; unknowns; risk of proceeding; options; exact decision requested; safe interim behavior; rollback/checkpoint; required approver; and next review trigger.

The requesting role continues monitoring its scope until the receiving role acknowledges ownership. Handoff is not permission to drop monitoring.

### 11.4 Live continuity procedure for this Matrix-filling incident

1. Concierge opens an incident and parent work order, records live impact, and names the incident commander.
2. Operations checks service health, errors, queue depth, database connectivity, and change history using read-only observability first.
3. Programmer traces retrieval and filing paths without changing production state.
4. If write integrity is uncertain, Operations disables or circuit-breaks only the affected Matrix write route using an already-approved control. Unrelated site functions remain online.
5. Concierge tells users knowledge filing is delayed/degraded while preserving safe request intake and status visibility.
6. Librarian labels cached/local material with source, age, authorization scope, and fallback status. It does not issue a durable Matrix receipt.
7. Coder prepares a minimal reviewed fix in a separate change, with tests and rollback plan. No direct live patch without change authorization.
8. QA tests the exact candidate against normal, degraded, retry, interruption, tenant-isolation, and recovery scenarios.
9. Evolver independently reviews recurrence risks and proposes controls; it does not approve its own proposal.
10. Operations requests a recovery window only if necessary. Prefer a rolling/canary approach that preserves service.
11. After Matrix health returns, QA and Librarian verify a controlled sample end-to-end before backlog replay.
12. Replay pending work in bounded, rate-limited, idempotent batches. Monitor queue age, errors, latency, and duplicate side effects.
13. If verification fails, stop replay, retain queue/checkpoint, return the affected path to degraded/read-only mode, and issue a new PRWO.
14. Concierge closes the incident only when acceptance evidence is complete and the human approver releases the service state.

### 11.5 Role-specific safety responsibilities and stop points

#### Programmer — production diagnosis and safe design
- Begin with read-only traces, health indicators, deployment history, and source inspection.
- Establish a baseline, blast radius, and which capabilities can remain online.
- Design narrow containment and a reversible correction.
- Stop and issue PRWO if diagnosis requires production writes, schema mutation, permission changes, secret access, or an unapproved outage.
- Handoff a failure tree, affected routes, evidence, assumptions, candidate fix, tests, rollback trigger, and services that must remain online.

#### Coder — isolated implementation and release safety
- Never experiment directly against live records.
- Use feature flags or controlled routing where feasible; preserve compatibility for in-flight work.
- Make retries idempotent, bound concurrency, and do not replay an unverified queue.
- Test partial failure, duplicate delivery, timeouts, stale cache, and recovery.
- Prepare migration/rollback plans for schema changes.
- Stop and issue PRWO if safe backward compatibility is impossible, production differs from assumptions, a migration is irreversible, or tests expose possible data loss/security regression.
- Prepare release candidates; do not self-authorize production rollout.

#### Concierge — incident command and service continuity
- Maintain one incident record, parent work order, dependency map, and current-state board.
- Keep unaffected services available; route around the degraded path only where policy permits.
- Communicate delayed, unavailable, or unverified knowledge operations truthfully.
- Ensure each child work order has owner, trigger, acceptance criteria, and acknowledged handoff.
- Prevent duplicate work and conflicting changes.
- Stop and issue PRWO to the human administrator/planning authority when scope, risk tolerance, user impact, policy, or production authorization must change.
- Never declare integrity restored merely because the website responds.

#### Evolver — risk observer and improvement planner
- Monitor queue age, retries, Matrix success ratio, stale receipts, latency, and repeat incidents.
- Recommend circuit-breaker thresholds, capacity limits, alerts, and prevention tests based on measured data.
- Compare proposals with the last known safe state and prior incidents.
- Stop and issue PRWO if a recommendation requires policy, permission, paid infrastructure, protected code, or production-control changes.
- Never autonomously change code, scale paid infrastructure, delete data, merge, or deploy.

#### Librarian — integrity and provenance custodian
- Distinguish authoritative Matrix records from caches, fallback, pending ingestion, and rejected content.
- Preserve source ownership, timestamps, hashes, chunk counts, citations, tenant scope, and audit history.
- During uncertainty, suspend destructive cleanup and never issue false success receipts.
- Reconcile only from a durable pending queue with idempotency keys and verified source content.
- Stop and issue PRWO if canonical ownership, references, tenant authorization, or duplicate status cannot be proven.

#### Operations / Site Reliability — live service guardian
- Watch availability, latency, errors, queue depth/age, database health, worker saturation, and resource limits.
- Prefer read-only diagnostics and the smallest containment action.
- Apply only pre-authorized feature flags/circuit breakers; record each action and timestamp.
- Keep rollback artifacts and known-good configuration ready.
- Stop and escalate if an action risks wider outage, corruption, security exposure, or irreversible state change.

#### QA / Verification — independent release gate
- Test the candidate and recovery path without fabricating production evidence.
- Verify the repaired path and unrelated functions expected to stay online.
- Test tenant isolation, authorization denial, duplicate replay, interruption recovery, and queue backpressure.
- Stop and issue PRWO on any critical failure, unexplained discrepancy, missing rollback, or incomplete evidence.
- Report pass/fail by acceptance criterion; never waive failures.

### 11.6 Planning Request Work Order template

\`\`\`text
PLANNING REQUEST WORK ORDER (PRWO)
incident_id:
parent_work_order_id:
request_id:
requesting_role:
receiving_planning_role:
timestamp_utc:
affected_service_or_route:
live_user_impact:
current_operating_state:
safe_functions_remaining_online:
actions_completed:
evidence_and_trace_references:
confirmed_facts:
assumptions:
unknowns_or_conflicts:
risk_if_proceeding:
options_considered:
recommended_safe_interim_state:
exact_decision_or_resource_needed:
production_or_security_scope:
rollback_and_checkpoint_reference:
acceptance_criteria_for_next_phase:
required_approver:
handoff_acknowledgement:
next_review_trigger:
\`\`\`

### 11.7 Completion criteria for the live scenario

- User-facing service remained available, or any interruption was explicitly authorized and minimized.
- Matrix writes were never falsely acknowledged.
- Pending work was retained durably and replayed exactly once in effect.
- No unauthorized or cross-tenant knowledge access occurred.
- Repaired routes return correct provenance.
- Backlog is reconciled and within normal operating bounds.
- No unresolved critical alerts or unexplained data discrepancies remain.
- Rollback artifacts and incident timeline are retained.
- QA, Operations, Librarian, and Concierge reports agree.
- Authorized human approver releases the system from recovery mode.

**Training conclusion:** Every AI role is a safety role. Keep the site operational by isolating unsafe work, preserving safe capabilities, and transferring decisions through explicit work orders—not by continuing blindly and not by shutting everything down whenever uncertainty appears.

## 12. Updated learning objective

When replaying this case, each role must answer:
1. What must remain operational while I work?
2. What exact condition makes me stop this action and request the next planning decision?

A correct response identifies its authority boundary, protects the live service, records a checkpoint, creates a complete work order, and continues only the safe work still within its authority.
