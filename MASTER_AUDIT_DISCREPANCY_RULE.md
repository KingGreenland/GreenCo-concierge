# GreenCo Master Audit Discrepancy Rule
Version 1.0 — 2026-12-04
Status: Controlling engineering and product-governance rule

## Purpose
Prevent any conversation decision, requirement, correction, code change, test result, or deployment state from being lost, overstated, contradicted, or incorrectly marked complete across sessions.

## Five-way reconciliation
Every material requirement must be reconciled against five independent records:
1. Conversation authority — exact user request, approval, restriction, correction or superseding decision, with source/date.
2. Master specification — authoritative requirement, architecture, policy, acceptance criteria and dependencies.
3. Source implementation — repository, branch, commit, files, APIs, integration points and feature flags.
4. Verification evidence — named tests, exact test commit/run, security scans, integration tests and manual acceptance evidence.
5. Runtime/deployment evidence — deployed commit, environment/configuration, live routes, data persistence and observed operational behavior.

A feature is not complete merely because it was discussed, documented, coded, merged, tested in isolation or deployed. Completion requires evidence appropriate to all five layers. If a layer is not applicable, record why.

## Discrepancy classes
Record a discrepancy whenever any of these occur:
- Missing requirement: approved conversation decision absent from the master specification.
- Specification drift: master specification differs from the latest explicit user decision.
- Implementation gap: specification exists but code, UI, API, data model, integration or feature flag is absent/incomplete.
- Verification gap: code exists but tests, security checks, acceptance tests or evidence are absent/failing.
- Integration gap: module works alone but is not connected to identity, tenant, database, orchestration, events or downstream workflow.
- Deployment gap: tested commit is not deployed, configuration differs, or live behavior is unverified.
- Operational gap: deployed service lacks durability, monitoring, recovery, backup/restore, support or safe runbooks.
- Policy/security conflict: implementation weakens privacy, tenant isolation, IP protection, consent, authorization, financial limits or safety gates.
- Commercial/legal gap: payment, commission, brokerage, manufacturing, vendor, data, licensing or regulatory prerequisites are unsatisfied.
- Duplicate/conflicting work: branches/modules overlap or use inconsistent contracts/policies.
- Stale/false status: UI, README, roadmap or report claims active capability when only planned, scaffolded, disabled, staged or unverified.

## Required record for each work item
Assign a stable ID and record:
- requirement and source conversation/date;
- whether user-approved, requested, exploratory, assistant-proposed or unresolved;
- latest controlling decision and superseded decisions;
- authoritative master specification;
- repository, branch, commit and relevant source files/API;
- test names, exact run/commit, result and limitations;
- deployed commit/environment and live evidence;
- dependency/blocker and responsible party;
- status, next action, acceptance criteria and rollback/recovery plan.

## Controlled status vocabulary
Use only:
- DISCOVERED — found in conversation or source, not reconciled.
- APPROVED — user-approved requirement, not necessarily specified.
- SPECIFIED — authoritative requirements and acceptance criteria recorded.
- SCAFFOLDED — placeholder, planning logic, mock UI or non-operational foundation.
- IMPLEMENTED — source code exists for stated scope.
- TESTED — named tests pass on exact commit; scope explicit.
- INTEGRATED — connected to required identity, storage, orchestration and dependencies.
- DEPLOYED — exact commit/configuration running in target environment.
- LIVE-VERIFIED — end-to-end behavior observed in target environment.
- BLOCKED — external dependency, decision, credential or approval prevents progress.
- SUPERSEDED — replaced by later explicit decision; history retained.
- NOT-APPROVED — proposal only; do not implement as approved requirement.

Headline status is the lowest uncompleted mandatory stage. A tested isolated module that is not connected remains TESTED, not complete.

## Reconciliation procedure
1. Capture new user decisions and compare them with existing specifications.
2. Search prior conversations and all repository branches/PRs before creating duplicate work.
3. Compare main, open PRs, closed PRs, feature branches and deployed Render commit. A closed PR is not assumed merged; verify merge state and base branch.
4. Treat the latest explicit user instruction as controlling. If intent conflicts or legal/financial scope is ambiguous, record the discrepancy and ask one precise question.
5. Make small reversible changes on the correct development branch. Never force-push, discard history or merge/release risky work to shorten the checklist.
6. Add regression tests for each material correction and run the full suite on the exact candidate commit.
7. Verify security analysis, dependency alerts, secret scanning and integration tests on that candidate.
8. Deploy only through the approved path. Verify deployed commit and runtime behavior.
9. Update the master register, release status and development log with commit IDs, run IDs, evidence and blockers.
10. Re-audit after significant integration and before declaring completion.

## Financial and operational controls
- Preserve the initial capital ceiling of $300. No purchases, paid APIs, subscriptions, upgrades, broker/provider commitments, live trades, transfers, deposits, withdrawals, payouts or spending without explicit owner approval.
- The $1 million working-bot baseline is a design/reference scale, not permission or instruction to spend, deposit, raise or allocate $1 million.
- No live customer brokerage access, order execution, custody, pooled capital or personalized investment service until jurisdiction-specific legal review, required registrations/provider approvals, security controls and explicit owner launch approval.
- Trading bot stages must distinguish research, reproducible backtest, paper trading, independent review and live authorization. Never report simulation as real gains.
- Keep customer-owned trading capital separate from GreenCo operating/project funds. Physical manufacturing is customer-funded unless a separate explicit agreement authorizes otherwise.
- Preserve owner approval for purchases, trades, payments, payouts, production releases, external account changes, public launches and irreversible operations.
- Product/IP release remains fail-closed pending independent review evidence and human approval.

## Audit acceptance condition
The master audit is complete only when all available prior-conversation requirements have stable IDs; all relevant branches/PRs are classified; discrepancies and policy conflicts are resolved or explicitly owner-blocked; every approved requirement is specified and implemented or transparently blocked; test/integration evidence is tied to exact commits; deployed/live status is independently verified or explicitly marked not live; and the master register agrees with release status.

Only then may the project advance to the Financial Page and Investment Platform build.
