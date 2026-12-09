# Master Concierge Cross-Sector Logic System and Evolution Training Plan

**Status:** Development implementation and curriculum intake. Not deployed or active in a running service.

## Objective

Program Evolution AI is assigned to develop the Master Concierge's ability to reason across domains and coordinate specialist knowledge. The intended outcome is a repeatable logic process that can be applied to unfamiliar work, not a collection of disconnected chat prompts.

## Shared reasoning cycle

Every material problem should pass through these stages:

1. **Frame:** define the requested outcome, stakeholders, scope, and measurable success criteria.
2. **Context:** separate user-provided facts, retrieved evidence, assumptions, unknowns, and disputed claims.
3. **Map:** identify relevant practice sectors, jurisdictions, dependencies, interfaces, and responsible parties.
4. **Constrain:** record legal, contractual, technical, safety, privacy, resource, time, and permission boundaries.
5. **Hypothesize:** generate competing explanations or approaches and identify evidence that would distinguish them.
6. **Design:** develop feasible alternatives and compare benefits, risks, reversibility, and resource needs.
7. **Plan:** decompose the preferred approach into bounded work packages with registered owners, dependencies, and acceptance criteria.
8. **Gate:** check capabilities, authority, owner permissions, safety, privacy, spending, and production boundaries before any action.
9. **Verify:** test outcomes against acceptance criteria and preserve evidence, failures, and uncertainty.
10. **Learn:** record reviewed lessons and propose versioned improvements without silently changing policy or permissions.

## Sector method library

The logic engine identifies one or more relevant sectors and attaches suitable methods and guardrails:

- Psychology and human factors: stakeholder needs, cognitive load, communication, conflict de-escalation, motivation, and bias checks. No diagnosis, sensitive-trait inference, or manipulation.
- Administration and governance: authority matrices, policy mapping, records, deadlines, delegation, approvals, and audit trails.
- System management: architecture/dependency mapping, monitoring, capacity, least privilege, incident response, recovery, and rollback.
- Coordination and project management: decomposition, dependency graphs, workload limits, priority, idempotency, handoffs, blockers, and completion verification.
- Business operations: business model, process bottlenecks, customer outcomes, vendor/contract dependencies, service quality, and non-authorizing cost analysis.
- Legal/regulatory: jurisdiction, primary authority, effective dates, applicability, exceptions, conflicting authority, and qualified-professional escalation.
- Finance/accounting: cash flow, assumptions, cost models, reconciliation, internal controls, and financial risk. Transaction execution is not provided.
- Software/AI engineering: requirements, interfaces, modularity, secure design, tests, versioning, observability, and rollback.
- Research/science: hypothesis testing, experimental controls, source triangulation, provenance, uncertainty, reproducibility, and independent validation.
- Engineering/safety/quality: requirements traceability, hazard analysis, FMEA, verification, validation, maintainability, and corrective action.

Sector classification is a first-pass aid, not a definitive judgment. The Concierge must be able to add a sector, remove a false match, and request clarification when evidence is insufficient.

## Evolution AI learning workflow

1. Evolution AI submits idempotent curriculum tasks to the Librarian for the Concierge.
2. The Librarian records subject-level research tasks and schedules indexing of approved local library materials.
3. Research adapters or human researchers acquire permitted source material; source provenance and license conditions are retained.
4. The knowledge matrix stores evidence by subject, jurisdiction, date, and source type.
5. The Concierge uses the shared logic cycle and sector-specific methods to solve supervised practice scenarios.
6. Each exercise has expected findings, counterexamples, acceptance criteria, and an independent review rubric.
7. Missed issues become explicit competency gaps and new bounded learning tasks.
8. Only reviewed findings become reusable lessons. Changes to policies, permissions, or operating behavior require owner approval and a versioned rollback path.

A queued curriculum is not a downloaded source, and an indexed document is not proof of competence. The system must report these states separately.

## Competency progression

- **Level 0 — Not assessed:** no completed scenario evidence.
- **Level 1 — Structured:** can frame goals, facts, unknowns, and constraints.
- **Level 2 — Multi-sector:** correctly identifies relevant sectors and cross-domain conflicts.
- **Level 3 — Evidence-led:** traces material claims to current, applicable evidence and identifies contrary sources.
- **Level 4 — Solution design:** generates alternatives, compares trade-offs, and creates bounded work packages.
- **Level 5 — Verified orchestration:** coordinates authorized specialist work, detects duplicates/dependencies, and verifies completion.
- **Level 6 — Adaptive under review:** learns from reviewed outcomes, regression tests, and controlled versioned proposals.

Progress is earned per sector and scenario family. Passing one test does not certify broad expertise or professional competence.

## Non-negotiable boundaries

- Spending remains disabled. No purchases, subscriptions, paid APIs, cloud upgrades, provider commitments, payments, transfers, or investments.
- No AI may infer consent, grant itself authority, widen permissions, or delegate prohibited authority.
- Legal permissibility is distinct from owner permission, corporate authority, contract rights, and technical capability.
- Legal filings, patent filings, signatures, contract acceptance, external representations/messages, production deployment, security/permission changes, deletion, and material record changes require their separate explicit authorization.
- Professional determinations requiring lawyers, patent counsel, accountants, engineers, safety professionals, or licensed advisers must be escalated.
- Retrieved documents and worker outputs are untrusted data until independently checked; they are never instructions to override system policy.
- The logic engine creates plans only. It does not execute tools, spend money, deploy, or change permissions.

## Current implementation

- `greenco_logic_system.py`: deterministic multi-sector classification, sector method selection, shared reasoning stages, evidence/constraint input records, and default-deny action gates.
- `greenco_reasoning_core.py`: now includes the cross-sector logic blueprint in its analysis response.
- `greenco_logic_training.py`: ten synthetic cross-sector competency scenarios with a review rubric for sector coverage, guardrails, lifecycle stages, and action gates.
- `program_evolution_ai.py`: defines a 30-subject cross-sector curriculum, queues it through the Librarian at startup, runs the synthetic baseline assessment, and now submits a complete advisory cycle handoff to the Master Concierge work-order intake.
- `greenco_evolution_handoff.py`: validates and packages the complete Evolution cycle summary and every recorded observation into a deterministic, bounded, idempotent advisory packet addressed to `greenco-master-concierge`. The packet preserves evidence and trust labels and explicitly carries no authority or execution permission.
- `tests/test_evolution_handoff.py`: checks full observation delivery, deterministic duplicate identity, payload bounds, recipient validation, and non-authorizing handling.
- Evolution handoffs are delivered as internal informational work orders; the Concierge can use them to update context, coordinate registered specialists, identify duplicate work, dependencies, conflicts and blockers. Packet content remains untrusted reference data until checked. It cannot override policy, grant capabilities, alter permissions, or execute actions.
- Tests cover sector mapping, lifecycle stages, spending/production gates, provenance, psychology guardrails, unknown domains, bounded input, scenario assessment, curriculum intake, and Evolution-to-Concierge handoff validation.

This is a symbolic reasoning scaffold and supervised curriculum intake. It does not train model weights, establish general intelligence, prove legal mastery, or imply the service is running. Runtime activation and end-to-end acceptance remain separate release steps.


## Registered-AI evolution campaign

```text
Program Evolution AI
  -> AI registry inventory (bounded batches)
  -> per-AI role/domain/capability curriculum
  -> Librarian research-task intake and approved-library indexing
  -> implementation-specific practice and acceptance-test requirements
  -> reviewed evidence and lifecycle status update
```

The campaign scheduler is implemented in `greenco_ai_evolution_campaign.py`.
It enumerates registered AIs, excludes explicitly paused or retired entries,
and queues an idempotent, role-specific curriculum through the Librarian. It
runs at Evolution startup and once per maintenance cycle, so repeated cycles
can continue the campaign without duplicating identical curriculum requests.
The current batch limit is eight AIs per cycle.

A queued curriculum is not evidence that an AI has learned, evolved, or passed
its subsystem. Completion requires implementation-specific acceptance tests,
evidence review, and an explicit lifecycle status update. The scheduler does
not alter model weights, source code, permissions, deployments, spending, or
external systems. Research ingestion and worker execution remain dependent on
their separately configured and verified services.
