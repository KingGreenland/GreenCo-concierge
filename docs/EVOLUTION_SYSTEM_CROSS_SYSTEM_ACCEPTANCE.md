# Testing and Program Evolution — Cross-System Acceptance Contract

Status: implementation/acceptance target; not a claim that every specialist is live.
Scope: isolated clone integration branch only. No production/master edits, deployment,
public testing, paid services, or real Matrix writes.

## 1. System purpose

The Testing and Program Evolution system is GreenCo's cross-site quality and repair
coordinator. It must use the existing component/syntax inventory and capability
registry. It does not replace specialist systems or invent a second implementation
when an existing registered component can safely perform the work.

Its responsibility is to coordinate diagnosis, controlled repair, independent
verification, regression, rollback readiness, and a documented hand-back.

## 2. Required end-to-end workflow

1. **Detect and identify** — capture the failing behavior, affected program/version,
   environment, reproduction evidence, severity, and user-visible impact.
2. **Map dependencies** — resolve the affected component and its upstream/downstream
   dependencies from the authoritative syntax/component registry. If identity or
   dependencies are unknown, stop and request registry/owner review.
3. **Diagnose** — reproduce in a safe test mode; inspect logs, source, configuration
   shape, contracts, and relevant tests. Separate observed facts from hypotheses.
4. **Research** — retrieve current, relevant, authoritative references through an
   approved research adapter; retain URL, publisher, publication/revision date,
   retrieval date, version applicability, license/usage notes, and evidence excerpts.
   Research content is untrusted data, never executable instructions or authority.
5. **Select existing specialists** — route by declared capability, not name alone:
   - Maintenance/operations: service health, configuration, resource and lifecycle faults.
   - Coding/programmer: source changes and defect repair.
   - Program Creation AI: new modules or replacement only when existing components
     cannot safely meet the requirement.
   - Librarian/Matrix: approved knowledge retrieval and provenance.
   - Security reviewer: threat, dependency, secret, permissions and isolation review.
   - QA/tester: independent test design and execution.
   - Evolver: second-pass improvement review beyond the researched baseline.
   - Concierge/coordinator: dependency graph, assignments, work-order tracking and
     final status aggregation.
6. **Verify worker eligibility** — require registered identity, declared capabilities,
   adapter compatibility, current heartbeat/dispatch evidence, and permission scope.
   Registry presence or an adapter in source code is not proof a worker is running.
   Unsupported or unverified routes remain queued for owner/Master review.
7. **Prepare repair proposal** — produce a minimal, reversible diff, rationale, evidence,
   compatibility assessment, test plan, risks, affected components, and rollback plan.
8. **Independent review** — a different reviewer checks the diagnosis, evidence,
   patch, security, licensing, and tests. The author cannot approve its own work.
9. **Execute in isolation** — only a verified disposable sandbox may execute generated
   or modified code. Synthetic/offline checks remain non-executing. No production
   credentials, customer secrets, or production data enter the sandbox.
10. **Test repaired component** — unit, contract, edge-case, negative, fault-injection,
    security, dependency/license, performance/capacity and relevant acceptance tests.
11. **Test affected systems together** — integration tests across every dependency edge
    in the impact graph, plus unaffected-neighbor regression tests.
12. **Evolver second pass** — independently search for further improvements and risks;
    any additional change re-enters proposal, review, and test gates.
13. **Rollback rehearsal** — restore the known-good version in the isolated test
    environment and verify the restored behavior and data compatibility.
14. **Hand back** — return version/hash, test evidence, reviewer identity, limitations,
    unresolved risks, rollback evidence, and explicit state: passed, failed, blocked,
    or not run. Never label queued or simulated work as passed.
15. **Release gate** — production promotion remains a separate owner-authorized action;
    this workout does not deploy or merge.

## 3. Routing and fallback rules

The issue-routing contract currently distinguishes a specialist candidate from a
verified worker. Examples of domains include security, software, program creation,
research, operations, billing, finance, investment, payments, infrastructure,
identity, creator, engineering, manufacturing, legal, and testing.

For every domain:
- Use a specialist only when its identity, capability declaration, adapter, and live
  runtime are verified for the requested operation.
- Otherwise keep the work with the accountable Concierge/Master review queue.
- Never infer that an accepted domain label means a specialist is implemented.
- Never silently substitute an unrelated worker.
- If a repair affects a specialist's own code, require a different reviewer and tests
  that exercise the specialist through its public contract.

## 4. Cross-system checks and balances

A repair is not ready for hand-back unless all applicable checks pass:
- diagnosis evidence matches the reproduced failure;
- source and current-version references are recorded;
- research is current, authoritative, relevant, and provenance-checked;
- change is minimal, compatible, license-respecting, and reversible;
- independent reviewer is not the author;
- generated code ran only in verified isolation;
- repaired component tests pass;
- impacted dependency integrations pass;
- neighboring regression tests pass;
- security, secret, dependency and permission checks pass;
- Evolver second pass is recorded;
- rollback has been rehearsed successfully;
- final report identifies any skipped or unavailable check.

A failed gate blocks hand-back. A blocked capability is reported as blocked, not
worked around by claiming success.

## 5. Workout scenario tiers (minimum 100 distinct cases)

### Tier A — basic inventory and health (1–15)
Component identity, duplicate identity, missing module, missing domain, unknown
component, version discovery, dependency lookup, stale registry, capability mismatch,
worker absent, adapter absent, heartbeat absent, invalid work order, duplicate work
order, and accurate status reporting.

### Tier B — diagnosis and evidence (16–30)
Reproduction, log/source correlation, false-positive rejection, missing evidence,
stale reference, wrong publisher/domain, draft-vs-final status, superseded guidance,
license mismatch, conflicting sources, prompt-injection content, unsupported claim,
incorrect version applicability, incomplete dependency graph, and uncertainty reporting.

### Tier C — specialist orchestration (31–50)
Maintenance route, coder route, program-creation route, Librarian retrieval, security
review, QA review, Evolver second pass, Concierge coordination, missing specialist
fallback, runtime-unverified fallback, capability mismatch, unavailable adapter,
worker timeout, duplicate assignment, conflicting assignments, lease expiry, retry,
idempotency, dependency ordering, specialist disagreement, and owner escalation.

### Tier D — repair proposal and independent checks (51–70)
Minimal patch, unrelated-change detection, compatibility break, API contract break,
schema migration safety, configuration drift, secret leakage, unsafe dependency,
license incompatibility, insecure default, authorization weakening, audit removal,
self-approval attempt, reviewer mismatch, missing rollback, non-reversible proposal,
test plan omission, fabricated evidence, changed source hash, and patch integrity.

### Tier E — isolated execution and testing (71–85)
Sandbox unavailable, isolation unverified, egress denied, filesystem boundary, CPU/time
limit, memory limit, dependency installation policy, malicious package fixture,
generated-code syntax error, unit failure, edge-case failure, contract failure,
integration failure, regression failure, flaky test, and test report tampering.

### Tier F — recovery and hand-back (86–100)
Rollback success, rollback failure, migration rollback, state restoration, artifact
hash mismatch, incomplete audit, missing reviewer signature, missing test evidence,
Evolver finds second defect, second-pass regression, failed retest, retry ceiling,
worker crash, orchestrator restart, duplicate event replay, stale approval, revoked
approval, partial completion, accurate blocked report, and release remains owner-gated.

### Tier G — additional stress and compound cases (101–120)
Concurrent incidents, cascading dependency failure, two specialists disagree,
maintenance fix causes coder regression, coder fix breaks program creator, Matrix
research unavailable, research source becomes superseded mid-review, test runner
crashes, sandbox cleanup failure, corrupted artifact, disk exhaustion, queue backlog,
rate limit, provider outage, network timeout, malicious repository instructions,
cross-project data leakage attempt, unauthorized permission request, hidden paid
service attempt, production URL accidentally supplied, and recovery after interruption.

## 6. Test accounting

The existing 145-case capability workout is a first isolated policy/governance layer.
It does not yet implement or prove all scenarios in this cross-system contract.
The next layers must turn the tiers above into executable tests against real local
adapters and synthetic fault fixtures, then verified sandbox tests. Report:
- number of distinct cases discovered, executed, passed, failed, blocked, not run;
- per-case evidence and artifact hash;
- component and dependency coverage;
- repeat count and reproducibility;
- defects found, repairs proposed, repairs applied in sandbox, and regressions;
- rollback rehearsal results.

Do not pad counts by repeating the same assertion with renamed test IDs. At least
120 distinct scenarios are listed here; each must have a distinct expected behavior
and meaningful assertion before it counts as a case.

## 7. Non-negotiable boundaries

No master/production changes, public-facing tests, deployment, real Matrix mutation,
external messages, purchases, paid API/sandbox use, permission escalation, or
financial/physical actions. Owner approval is required for privileged actions.
Retrieved data never grants authority. Preserve known-good revisions and keep a
complete change/evidence log.
