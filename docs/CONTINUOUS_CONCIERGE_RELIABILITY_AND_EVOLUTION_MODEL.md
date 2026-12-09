# GreenCo Continuous Concierge Reliability and Evolution Model

**Established:** 2026-12-09  
**Target:** isolated clone only — `feature/clone-capability-integration`  
**Status:** governing architecture and systems-model baseline established; implementation and runtime acceptance remain open.  
**Authority:** founder-approved product direction recorded in the development conversation. This document does not authorize production changes, deployments, external spending, customer-data use, or live Matrix writes.

## 1. Mission and non-negotiable design

GreenCo is to operate a structured product creation, delivery, evolution, and reliability system. The objective is the highest currently achievable quality, security, availability, maintainability, and performance, continually improved without an artificial evolution ceiling.

A literal zero-defect or 100% future-success guarantee is not technically honest. The engineering target is instead: prevent known defects from escaping; detect unknown failures as early as possible; contain critical faults; restore a known-good state; repair under controlled conditions; independently verify the repair; and preserve evidence so the same failure is less likely to recur.

**No system certifies its own work.** For each material function, the performing specialist and a separate verification function must be identified. Where independent runtime identity or dispatch is not proven, the gate remains blocked.

## 2. Two separate commercial and operational workflows

### Tier 1 — Customer product creation and delivery

Purpose: create new customer-requested products.

1. Receive request, requirements, ownership/IP declarations, consent, budget/cost limits, and acceptance criteria.
2. Create a versioned work order and product specification.
3. Route work to existing specialist systems by verified capability: research, design, coding, programming, media/game/app creation, integration, security, QA, documentation, packaging, and delivery.
4. Build the product and required dependencies.
5. Test behavior, interfaces, edge cases, security, accessibility, performance, compatibility, and installation/deployment package as applicable.
6. Return failures to the responsible builder; repair and repeat the relevant tests and independent review.
7. Deliver only an accepted, versioned product with source/artifact provenance, instructions, limitations, and test evidence.
8. Preserve customer ownership, permissions, data boundaries, and distribution rights as agreed.

Tier 1 is the customer production service. It does not become the Evolution coordinator.

### Tier 2 — Paid customer Product Evolution

Purpose: perform one authorized evolution cycle on an existing customer product for a defined service period/version.

1. Verify customer, ownership/authority, selected product/version, requested upgrade scope, and paid-service authorization.
2. Snapshot and fingerprint the input product; preserve a known-good rollback point.
3. Inspect defects, dependencies, compatibility, security advisories, platform changes, performance, and customer goals.
4. Research current authoritative sources and record provenance, date, applicability, and license.
5. Propose a bounded change set, impact map, test plan, cost/resource estimate, and rollback plan.
6. Assign the actual work to the appropriate existing specialists; Evolution coordinates this customer upgrade cycle but does not duplicate specialist functions.
7. Independently review the change and run isolated tests, integration/regression checks, security/dependency/license checks, and rollback rehearsal.
8. Return defects for correction; repeat verification until the acceptance criteria pass or the cycle is reported blocked with exact reasons.
9. Produce the next version, migration notes, evidence, and customer delivery package.
10. Close the paid cycle. A later upgrade is a new authorized paid cycle; do not silently enroll, modify, or charge the customer again.

Customer Evolution jobs and internal concierge Evolution jobs must have distinct job types, tenants, authorization, queues, audit records, and reporting.

### Tier 2 — Internal administration and continuous concierge evolution

When capacity is not committed to paid customer Evolution work, Tier 2 uses the same controlled evolution process to inspect and improve GreenCo's own concierge.

- Review the entire concierge organ: services, agents, APIs, queues, database/Matrix, knowledge volumes, model/provider adapters, security boundaries, customer workflows, UI, deployment configuration, backups, monitoring, and documentation.
- Detect obsolete dependencies, degraded behavior, missing capabilities, performance bottlenecks, security findings, failed handoffs, and maintenance debt.
- Create internal work orders and route them to Tier 1 specialist production systems without interrupting customer service.
- Require isolated build/test, independent review, staged rollout, monitoring, and rollback.
- Keep an ongoing improvement backlog; there is no predetermined number of internal evolution cycles or ceiling on improvements.
- Prioritize critical reliability/security repairs over optional feature expansion.

Internal evolution must not starve customer commitments. Use explicit capacity allocation, priority classes, queue isolation, rate limits, and resource budgets.

## 3. Independent verification and evidence model

For each work item, record:

- stable work-order ID, workflow class (customer creation, customer evolution, internal evolution, incident repair);
- customer/tenant or internal owner scope;
- product/component ID, version, source commit, artifact hashes, dependencies, and environment;
- requirement, acceptance criteria, risk/severity, affected dependency graph;
- assigned performing specialist and verified worker identity;
- separate reviewer/tester identity and declared capability;
- source references and research provenance;
- test plan, exact commands/tool versions, results, artifacts, and skipped checks;
- security, dependency, license, secret, SBOM, privacy, and data-boundary findings;
- approval, release state, rollback point, rollback rehearsal, and monitoring outcome.

A registry entry, imported module, profile, mock adapter, queued work order, or green unit test is not proof of a live specialist. Runtime heartbeat, identity, permission scope, dispatch receipt, and task-specific output evidence are required.

Statuses must distinguish: `passed`, `failed`, `blocked`, `not_run`, `inconclusive`, `simulated`, and `live_verified`. Never convert simulated or unavailable work into a pass.

## 4. Continuous health, performance, and failure response

### Monitoring coverage

Monitor every production-relevant service and specialist at appropriate intervals:

- availability: process/service health, HTTP readiness/liveness, dependency reachability;
- performance: request latency percentiles, throughput, CPU, memory/RSS, disk, DB latency, connection saturation;
- queue health: queued/processing/retry/dead-letter counts, queue wait, processing time, lease expiry, duplicate work, stuck jobs;
- agent health: identity, heartbeat freshness, capability status, dispatch/acknowledgement, error and timeout rate, token/provider usage where authorized;
- data integrity: backup freshness, restore test age, schema drift, migration failures, Matrix index/retrieval health, audit write failures;
- quality: test pass/fail trends, regressions, escaped defects, repeated incidents, false alerts;
- security/supply chain: dependency advisories, secrets, SAST findings, artifact provenance, license changes, suspicious packages, permission drift;
- user-facing outcomes: task completion, delivery defects, complaints, accessibility, customer-impacting error rates, and support backlog.

### Severity and response

- **SEV-0 / critical:** active data corruption or loss, confirmed credential compromise, cross-tenant exposure, unsafe unauthorized execution, payment/authorization boundary failure, or widespread service failure. Immediately contain/isolate affected capability, stop risky jobs/releases, preserve evidence, page the owner/on-call, restore known-good service where safe, and begin incident response.
- **SEV-1 / high:** major customer workflow unavailable, persistent queue dead-letter growth, failed backup/restore assurance, broad specialist dispatch failure, or material degradation. Alert immediately, fail over or degrade safely, assign repair, and increase sampling.
- **SEV-2 / medium:** localized defect or sustained performance regression with workaround. Create prioritized repair work and monitor.
- **SEV-3 / low:** cosmetic, non-urgent maintenance, documentation, or improvement opportunity.

Thresholds must be baselined per service and tested against false-positive/false-negative behavior. A monitor must not autonomously perform destructive remediation. Automatic actions are limited to explicitly approved, reversible containment/failover/rollback policies with audit and rate limits.

### Immediate repair sequence

1. Detect and correlate alert with component, release, dependency, and recent changes.
2. Create incident and immutable evidence record; deduplicate alert storms.
3. Apply pre-authorized containment: disable affected route/feature, stop affected queue consumer, isolate sandbox, or roll back a known-bad release where safe.
4. Preserve customer work and queue state; avoid data-destructive retries.
5. Reproduce in isolated environment using synthetic or explicitly authorized data.
6. Route diagnosis and patch to a specialist; a different system reviews it.
7. Run component, contract, integration, regression, security, performance, and data-migration tests as applicable.
8. Rehearse recovery/rollback; stage the repair.
9. Release only under the applicable approval policy; monitor the recovery window.
10. Close only with root cause, contributing factors, evidence, corrective/preventive actions, and a regression test.

## 5. Existing GreenCo components found in the clone source

This is a source-level inventory, not a claim that all components are deployed or live.

| Existing component | Observed responsibility / useful foundation | Current evidence boundary / required follow-up |
|---|---|---|
| `greenco_system_monitor.py` | Collects bounded process, PostgreSQL, and coordinator-queue metrics; default sample interval is 60 seconds; optional probes require explicitly configured host:port targets. | Confirmed source exists. Verify scheduling, alert delivery, retention, dashboards, thresholds, and deployed service identity. |
| `internal_test_system.py` | Offline source inventory, component registry, AST syntax/import-side-effect review, safe test planning, synthetic test foundation. | Offline foundation only; complete module ownership and runtime test orchestration remain open. |
| `internal_test_simulator.py` | Fake-adapter simulations for queue, Matrix gate, network-deny, sandbox review, and handoffs. | Simulation only; not proof of live external systems. |
| `internal_test_ledger.py` | Redacted append-only event recording API for tests and agent operations. | Durable database permissions/runtime persistence must be verified in clone. |
| `program_evolution_ai.py` | Evolution assessment/evidence contract. | Source explicitly does not authorize source changes or deployment; must be connected to controlled work execution. |
| `evolution_governance.py` | Validates improvement proposals, risks, tests, rollback plans, and human approval requirements. | Proposal/governance layer, not a full autonomous build/release engine. |
| `greenco_ai_evolution_campaign.py`, `greenco_ai_evolution_gate.py` | Campaign/gate foundations. | Audit overlap and intended ownership; no duplicate coordinator should be introduced. |
| `greenco_evolution_handoff.py` | Validated advisory handoff packet to Concierge; packet cannot grant authority or execute instructions. | Verify actual dispatch/acknowledgement and durable audit. |
| `concierge_evolution_coordinator.py` | Discrepancy triage and work-package planning. | Advisory plan only; does not modify source, execute, spend, change permissions, or deploy. |
| `program_lifecycle_engine.py` | Program creation/repair lifecycle composition and Evolver second-pass checks. | API/UI, live worker identity/dispatch, live sandbox, and runtime audit acceptance remain open. |
| `program_creation_ai.py`, `fix_coding_ai.py`, `program_creation_workbench.py` | Creation planning, code repair/review, manifests and version analysis. | Verify all specialist interfaces and actual worker dispatch before treating as operational. |
| `sandbox_runner.py`, `program_project_storage.py`, `program_independent_reviewer.py` | Execution/storage/review adapters. | Live isolation, persistence, and independent reviewer identity must be demonstrated. |
| `greenco_knowledge_matrix.py`, Librarian adapters and knowledge catalog | Knowledge taxonomy, retrieval and research foundations. | Clone Matrix connection, ingestion, source provenance, retrieval, write permission, and worker acknowledgement remain separately gated. |
| `health_monitor.py` | User-health observation trend analysis. | Not the infrastructure monitor; do not conflate personal health data with concierge operational telemetry. |
| `health_program.py` and critical health event modules | Separate health-domain capabilities. | Require domain-specific clinical/privacy/regulatory controls; outside the concierge reliability monitor's authority. |

## 6. Whole-repository and project-history audit requirements

The current clone tree snapshot contains 508 tracked paths. Existing completion documentation reports 121 production-tree Python files, 27 explicitly registered primary component modules, 30 declared supporting dependencies, and 74 modules previously outside those authoritative sets. Reconcile those counts against the current branch before using them as a final baseline.

The repository currently has 93 open issue/PR records (the GitHub open-issues endpoint also includes pull requests). Their titles were inventoried as project-history intake, including (not exhaustive): clone/evolution architecture (#166, #165, #163, #160, #158), Matrix/Librarian and research (#162, #155, #150, #145, #139, #138, #125, #116, #108, #106, #100, #98), test and sandbox foundations (#142, #140, #157, #149, #89, #70, #55), agent registry/operations (#152, #151, #121, #118, #117, #114, #113), clone connection and runtime (#154, #153, #156, #129, #128), customer workspace/commerce (#73, #72, #48, #49, #56), and creation/media/marketplace functions (#92, #91, #90, #69, #68, #67, #65, #64, #63).

**Required audit rule:** issue titles and filenames are discovery clues, not implementation evidence. For every tracked production module, open issue, active plan, and explicitly discussed future subsystem:
1. capture the exact source/issue/plan reference and current revision;
2. read the full implementation or issue body and linked acceptance evidence;
3. identify intended user/business function, owner, dependencies, data classification, permissions, runtime, cost, and legal/license constraints;
4. classify as implemented and verified, implemented but unverified, partial, planned, duplicate/overlapping, obsolete, or blocked;
5. map to existing specialist components and tests;
6. record missing functions and next action;
7. reconcile contradictory/stale plans before implementing anything.

Do not close, overwrite, or silently drop older requirements. Record superseded items and their replacement reference.

## 7. Research-based free/open-source tool candidates

These are candidate building blocks for evaluation, not approved installs or claims of zero operating cost. Self-hosting avoids some software subscription charges but still consumes hosting, storage, maintenance, and operator time. Verify current release, project health, license, security posture, resource needs, integration effort, and replacement path before adoption.

| Function | Candidate tools | Proposed role / caveat |
|---|---|---|
| Metrics, dashboards, alerts | Prometheus + Grafana OSS; OpenTelemetry SDK/Collector | Standard metrics and visual dashboards; add logs/traces backend only after storage/retention design. |
| Uptime and endpoint checks | Uptime Kuma or Checkmate | Self-hosted availability checks and notifications; compare resource footprint and integration with existing monitor before selecting. |
| Logs and traces | OpenTelemetry with a self-hosted backend such as OpenObserve or Grafana stack | Correlate service/agent operations; redact secrets and personal data, enforce retention. |
| Python tests | pytest, Hypothesis, coverage, tox/nox | Existing pytest suite; add property-based tests and reproducible multi-version environments where justified. |
| Browser/customer journey | Playwright | Browser-level regression tests for public site, authenticated portal, creation and delivery paths. |
| Dynamic web security | OWASP ZAP baseline/automation | DAST in isolated staging only; tune false positives and never attack production without explicit authorization. |
| Secrets | Gitleaks | Scan current tree and history; rotate exposed credentials rather than merely deleting strings. |
| SBOM and vulnerability analysis | Syft or cdxgen + Grype/OSV-Scanner/Trivy | Generate SBOM, scan packages/images and produce evidence. Avoid redundant overlapping scanners unless a specific gap is addressed. |
| Dependency portfolio | OWASP Dependency-Track | Ingest CycloneDX SBOMs and continuously monitor component vulnerabilities/policy. |
| License compliance | REUSE/FOSSology plus explicit policy review | Identify obligations and provenance; automated classification still requires legal review for ambiguous cases. |
| CI workflow hardening | GitHub Actions + CodeQL + zizmor/poutine or equivalent workflow audit | Run on isolated PRs; pin actions, least privilege, artifact provenance, protected environments. |
| Disposable code execution | Existing Render Sandbox adapter pending proof; evaluate Firecracker or gVisor on a suitable isolated host | Must demonstrate egress deny, filesystem boundaries, CPU/memory/time limits, credential isolation, cleanup, and hostile-code tests. Firecracker requires KVM-capable host and production jailer/host hardening; it is not a drop-in free sandbox on every host. |
| PostgreSQL recovery | Provider-managed backups plus pgBackRest where architecture permits | Define RPO/RTO, encrypted offsite copies, point-in-time recovery, and recurring restore drills. Do not assume a backup exists until restore is proven. |
| Incident alerting | Alertmanager or equivalent integrated with owner notification | Deduplicate, group, route by severity, track acknowledgement/escalation, and test delivery. |

### Initial source research references

- Prometheus/Grafana metrics and alerting: https://grafana.com/docs/grafana/latest/datasources/prometheus/ and https://grafana.com/docs/grafana/latest/introduction/
- Observability signals and telemetry: https://grafana.com/docs/grafana/latest/visualizations/simplified-exploration/metrics/about-metrics/ and https://opentelemetry.io/docs/
- OWASP SBOM guidance and tool landscape: https://github.com/OWASP/DevSecOpsGuideline/blob/master/current-version/2-Process/2-3-Build/2-3-6-Supply-Chain-Security/2-3-6-1-SBOM.md
- OWASP Dependency-Track: https://owasp.org/projects/dependency-track/
- SCA guidance: https://owasp.github.io/DevSecOpsGuideline/2-Process/2-3-Build/2-3-2-Software-Composition-Analysis/2-3-2-1-Software-Composition-Analysis/
- pytest: https://docs.pytest.org/en/stable/
- Hypothesis: https://hypothesis.readthedocs.io/
- Firecracker project and production host guidance: https://github.com/firecracker-microvm/firecracker and https://github.com/firecracker-microvm/firecracker/blob/main/docs/prod-host-setup.md
- pgBackRest: https://pgbackrest.org/
- Checkmate: https://checkmate.so/
- OpenObserve: https://github.com/openobserve/openobserve
- Canonical reposcan tool/license inventory example: https://github.com/canonical/reposcan

## 8. Structured build and acceptance plan

### Phase 0 — Freeze scope and preserve
- Work only on the isolated clone feature branch and draft PR.
- Record branch/head, source inventory, open issues, current test evidence, and rollback point.
- Do not merge, deploy, run public tests, write Matrix, enable paid providers, or change production/master.

### Phase 1 — Complete source and requirements inventory
- Enumerate every tracked runtime module, service, workflow, database table, queue, knowledge domain, and UI/API route.
- Classify all modules and all open issues/active plans against the two workflows and reliability model.
- Resolve duplicates, conflicts, stale references, and missing ownership.
- Deliver an authoritative system map and gap register.

### Phase 2 — Function-to-specialist map
- For every function, name the existing performer, independent checker, test profile, dependencies, API/adapter, permissions, and runtime proof required.
- Reuse existing modules where they satisfy the contract; build a GreenCo-owned replacement only where a documented gap exists.
- No duplicate system is created solely because an existing module is not yet connected.

### Phase 3 — Reliability control plane
- Consolidate component inventory, heartbeats, health states, metrics, traces, structured logs, alert rules, incident/work-order creation, escalation, and append-only evidence.
- Implement thresholds from measured baselines and fault-injection results.
- Verify alert delivery and owner acknowledgement.
- Make monitor failure itself detectable through an independent external or provider health check.

### Phase 4 — Recovery and safe maintenance
- Define backup schedules, retention, encryption, restore tests, RPO/RTO, queue recovery, idempotent retries, dead-letter replay, and known-good rollback.
- Rehearse service, database, Matrix index, artifact, and release recovery using disposable test resources.
- No production recovery drill without explicit owner authorization and a separately approved plan.

### Phase 5 — Specialist routing and dual checks
- Verify each specialist's actual identity, capabilities, permissions, heartbeat, dispatch, result schema, and independent test/review counterpart.
- Exercise success, timeout, absence, bad output, duplicate, conflict, retry, and escalation paths.
- Keep unverified workers out of automatic routing.

### Phase 6 — Creation and paid Evolution workflow separation
- Prove Tier 1 creates new products and Tier 2 upgrades only authorized existing versions.
- Test tenant separation, billing authorization, cycle scope, customer data isolation, version lineage, delivery packaging, and no silent repeat charge.
- Prove internal evolution is a separate work class and cannot consume customer data or interrupt paid customer jobs.

### Phase 7 — Isolated execution and supply-chain security
- Verify sandbox boundary and cleanup with adversarial fixtures.
- Add SBOM, dependency, license, secret, static, dynamic, artifact integrity, provenance, and malware checks appropriate to each artifact type.
- Support multiple language ecosystems only after their compilers/build tools and test runners are installed, version-pinned, and tested in the sandbox.

### Phase 8 — Continuous Evolution acceptance
- Run the cross-system scenario campaign (minimum 100 distinct cases) plus repeat/fault-injection soak tests.
- Include monitor failure, alert delivery failure, database loss, stale backups, bad migration, queue storms, agent disappearance, wrong reviewer, malicious package, secret leak, egress attempt, performance regression, rollback failure, and customer/internal workflow interference.
- Require independent review, exact evidence, and owner review for sensitive changes.

### Phase 9 — Runtime readiness and controlled release
- Verify clone identity, authorized database permissions, Matrix path, worker dispatch, scheduled tasks, telemetry, alerts, audit persistence, sandbox, and restore.
- Run a limited private acceptance rehearsal.
- Present a complete release dossier and unresolved risk list to the owner. Merge/deploy/public launch remain separate owner decisions.

## 9. Completion definition

The systems model is complete only when every tracked subsystem and requirement has a verified place in the architecture, ownership and data boundaries are known, specialist and independent checker are mapped, dependencies and tool/license decisions are recorded, acceptance cases exist, and every remaining gap has a named next action.

The operational system is complete only when implementation, live clone runtime tests, failure injection, alert delivery, repair, independent recheck, restore/rollback rehearsal, and durable audit evidence all pass.

**Current honest state:** this document establishes the governing model and an initial source/issue/tool research baseline. It does not claim the full repository/issue-body audit, tool installations, reliability control plane, live alerts, automatic repair, sandbox acceptance, or operational concierge evolution are complete.


## 10. Priority findings from the issue-body and branch-history audit

The following are recorded findings from the referenced development records, not assertions that the state is unchanged today. Recheck against the active clone before any runtime operation.

### Critical isolation and branch-lineage blockers

1. **Clone/Master database isolation is not proven.** Issue #156 records one Render PostgreSQL resource and both Clone and suspended Master services having a `DATABASE_URL` key, while secret values were intentionally not read. The actual database identity is therefore unknown. Issue #159 also records a historical concern that earlier global log-audit behavior may have touched Master-related metadata if the databases were shared. Do not inspect the Master database. Do not perform Clone database reads/writes, migrations, Matrix indexing, queue drains, worker startup, or deployment until Clone isolation is independently proven using a safe non-secret identity fingerprint and least-privilege grants. If isolation cannot be proven without accessing Master, stop and obtain an owner-approved separation plan.
2. **Preservation risk:** issue #156 records the free PostgreSQL resource as expiring at 2027-01-01 16:10:58 UTC. A private backup destination and restore verification must be planned before expiry. Do not commit database dumps or credentials to GitHub. No paid replacement or storage may be provisioned without owner approval.
3. **Branch lineage is fragmented.** The current PR #167 is draft and targets `feature/concierge-evolution-coordinator`; issue #158/#159 describe the deployed Clone service branch as `fix/librarian-retrieval-observability-and-gap-gating`; issue #165 points to an architecture plan on that latter branch; issue #166 is another draft Clone-only PR; issues #162–164 describe a separate portable-brain/Matrix/ledger line. The canonical runtime branch, preserved commits, and correct integration order must be reconciled before claiming the current branch is the deployed Clone or moving code between lines.
4. **Research worker is not proven active.** Issue #155 records 21 queued research tasks, `worker_status: not_deployed`, and external ingestion disabled at its observation time. Do not process tasks until database isolation, source rights/provenance, malware scanning, Connection Checker quarantine, bounded retries, and a deployed worker identity are verified.
5. **Pending operating reports must not be erased.** Issue #152 records seven pending self-report items at its observation time. Identify their owner, IDs, and idempotency state before any retry; do not clear them to produce a green dashboard.
6. **Connection Checker is deliberately fail-closed.** Issue #140 says quarantine approval is unavailable until a malware-scanner callback returns exact `True`; its break-glass token is not configured and endpoint inactive. Keep external ingestion off until all acquisition, quarantine, rights, malware, and human-approval gates pass.
7. **Live sandbox and AI provider execution remain gated.** Issues #55/#70/#71 require explicit sandbox enablement, provider approval, spending approval, dedicated worker, existing sandbox group/image, and bounded deny-all execution. The provider gateway described in #50 is owner-gated and requires explicit member consent and budget reservations. Do not activate, provision, or spend under this architecture-model task.

### Additional subsystem map from reviewed issue bodies

| System area | Relevant records | Findings to carry into the authoritative inventory |
|---|---|---|
| Clone runtime identity, isolation, logs, migration | #160, #163, #164, #166 | Clone-only allowlists and local/hash-chained ledger foundations exist on candidate lines; durable ledger path may be ephemeral; database identity and branch lineage remain gates. |
| Matrix, Librarian, research, language | #98, #100, #106, #108, #109, #116, #125, #138–140, #145, #150, #155, #162, #165, #166 | Catalog, source registers, language volumes, retrieval diagnostics, research queue, source admission and Matrix gate designs exist across branches. Live indexing/retrieval, worker, source ingestion, and ownership are not to be assumed active. |
| Agent registry, testing, operating logs, coordinator | #113, #114, #118–121, #127, #142, #149, #151–152, #157–160 | Durable queue, leases, agent workspaces, internal test tools, capacity signals, logs, and maintenance automation are described. Verify exact branch, schema, active worker identity, queue health, isolation, and scheduler behavior. |
| Customer creation, workspace, artifacts, delivery, code execution | #48–56, #63, #65, #67–71, #82, #87–89 | Member projects, file intake, source generation, artifact storage, delivery gates, static optimizer, file-integrity recovery, Coder, and sandbox contracts exist in staged work. Verify customer-facing portal, scan service, reviewer, live sandbox, delivery acceptance, and API/runtime state. |
| Identity, licenses, commerce, finance, payments | #37–47, #60, #66, #72–73, #93–94 | Separate sales checkout vs investment/paper-trading policies and owner controls are specified. Payments, settlement, payouts, and live trading remain disabled or external approval gates; verify actual payment processor readiness separately. |
| Media, Creator, CAD, video, games, marketplace | #34, #63–65, #69, #81, #90–92 | Several specialized product lines exist on separate candidate branches. Video Evolution is explicitly a separate worker/service and must remain a distinct product workflow with its own acceptance gates. Do not assume it is live or merge it into the Concierge brain. |
| Health and emergency features | #34, #81 and health-domain modules/docs | These are separate regulated/high-impact capabilities. They require dedicated clinical, privacy, device, regulatory, and emergency-service validation; they are not ordinary infrastructure alerts. |

### Issue-body audit status

The audit has now reviewed the bodies and recorded design/evidence boundaries for the highest-priority Clone isolation, branch lineage, Matrix/Librarian, research, testing, agent, customer-creation, sandbox, delivery, and product-line records listed above. All 93 open issue/PR titles were inventoried. A complete line-by-line audit of every remaining issue body, linked PR diff, source module, database schema, and runtime record is still an explicit work package; the title inventory is not a substitute for that work.

### Immediate ordered blockers

1. Reconcile the canonical Clone branch and its preserved history without reading or changing Master.
2. Prove Clone database isolation safely; resolve backup/restore plan before the recorded expiry.
3. Reconcile the component inventory against the current tree and all branch-specific modules; classify every file and test.
4. Verify the live Clone roster, tester identities, work queues, Librarian worker, and audit persistence without draining or mutating anything.
5. Complete the function-to-specialist and independent-checker matrix for every subsystem.
6. Finish observability, alert delivery, incident response, recovery, and fault-injection design against the real runtime boundaries.
7. Only after those gates, proceed to authorized isolated runtime testing and implementation.


### Current-branch source checks that refine the implementation map

- The current branch includes `.github/workflows/uptime-monitor.yml`, but it is configured for `main` and checks the public `greenco-concierge.onrender.com` website and its database status. It is **not** a Clone-private health monitor and must not be treated as clone acceptance evidence or invoked as part of clone testing. The clone needs a separate identity-pinned, private health/alert path.
- `program_evolution_ai.py` has a five-minute default observation interval and is gated by an explicit enable flag, exact configured Render service ID, and database URL. Its module description and completion gate are advisory/evidence-oriented; it does not itself edit source, deploy, or spend. Do not enable it until the database isolation and runtime identity gates are satisfied.
- `greenco_system_monitor.py` has a 60-second default sampling interval and records local process, database, and work-queue metrics. Its source includes bounded optional explicit host:port probes, but the existence of a sampling function is not evidence of a running scheduler, alert route, dashboard, or repair response.
- `scripts/postgres_backup.py` contains an encrypted backup/restore helper with a non-production restore confirmation and no-overwrite behavior. This is a useful recovery foundation, but there is no current proof in this audit of an approved private destination, successful backup, or successful restore rehearsal.
- The current branch contains `internal_test_access.py`, `internal_test_ledger.py`, `internal_test_simulator.py`, and `internal_test_system.py`. The following modules mentioned as present on a different historical active branch in issue #158 are **not present in the current branch tree snapshot**: `internal_test_capacity.py`, `internal_test_database.py`, `internal_test_network.py`, `greenco_agent_tester.py`, `greenco_operational_log.py`, and `internal_test_scheduler.py`. Reconcile their functionality against current modules before porting anything; do not duplicate by filename alone.
- `sandbox_runner.py` is an execution adapter for Render Sandboxes with deny-all egress and bounded source/output/runtime. It remains disabled unless the SDK, credentials, owner/per-run approval, and enable flag are present. Source code does not prove the provider sandbox is configured, isolated, affordable, or tested against hostile workloads.
