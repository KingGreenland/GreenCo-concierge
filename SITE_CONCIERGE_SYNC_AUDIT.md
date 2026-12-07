# Site-to-clone reconciliation — 2026-12-06

## Scope and isolation

- Reference: public site source branch `main`.
- Development target: isolated Concierge clone branch `feature/concierge-evolution-coordinator`.
- This reconciliation is authored on `feature/site-concierge-sync-2026-12-06`, branched from the isolated clone.
- Production `main` and the public Render service were not modified.
- The clone's Render test service was not resumed, deployed, or reconfigured.

## Comparison result

The clone is a substantially larger and more developed codebase than the public-site branch: the root inventory contained 247 entries on the clone branch and 84 on `main`. The branches have diverged; a wholesale merge would be unsafe and would introduce competing implementations.

The clone already contains richer counterparts for several site-side concepts:

| Site-side capability | Clone implementation retained |
|---|---|
| AI registry and availability | `greenco_ai_registry.py`, presence heartbeats and lifecycle events |
| Task assignment, leases, retries and dead-letter handling | `coordinator_work_orders.py` |
| Coordinator capacity and governance | `coordinator_governance.py`, `COORDINATOR_GOVERNANCE.md` |
| Librarian and shared knowledge retrieval | `librarian_orchestrator.py`, `greenco_knowledge_matrix.py` |
| Evolution evidence gates and supervised evolution | `greenco_ai_evolution_gate.py`, `greenco_ai_evolution_campaign.py`, `evolution_governance.py` |
| Master Concierge coordination and bounded specialist handoffs | `greenco_master_control.py`, `concierge_coordination_ai.py` |

The clone's existing systems remain the single runtime registry, queue, and knowledge system. The smaller site-side `ai_workforce_store.py` was deliberately not copied: it would create a second worker registry, task queue, heartbeat ledger, work-note store, and information-matrix ledger alongside the clone's established systems.

## Site-only material brought into this clone

- `AI_STAFFING_AND_RESERVE_ROSTER.md`: nine logical specialist roles, universal worker rules, reserve-slot definitions, and staffing boundaries.
- `READY_FOR_ACTION.md`: reserve roster and readiness/assignment conventions.
- `ai_workforce.py`: pure nine-role catalog and universal-plus-specialized work-contract definitions.
- `workforce_role_adapter.py`: read-only mapping of the nine roles onto existing clone registry entries. It creates no duplicate workers or queue.
- `cross_specialization.py`: pure validation and candidate-planning logic for compatible Librarian capability overlays. It does not execute code or promote capabilities.
- `FOUNDER_AUTHORITY_RUNTIME.md` and `governance/MASTER_OWNERSHIP.md`: founder authority hierarchy, reserved actions, and explicit distinction between repository policy and runtime enforcement.
- `PAYMENT_RAIL_RESEARCH_2026-12-05.md` and `PAYMENT_RAIL_RESEARCH_2026-12-06.md`: payment-provider and rail research snapshots; reference material only.

## Important remaining differences and gates

1. **Per-worker work tables:** the site branch has a separate table-per-worker abstraction linked to Matrix entries. The clone currently uses shared work orders, coordinator runtime events, AI registry events, and the Librarian knowledge matrix. These are not identical to dedicated per-worker work tables. Do not create a second full queue/registry to imitate them. A future additive note/event table should attach worker IDs to the existing work-order lifecycle and preserve the current queue as the source of truth.
2. **Cross-specialization persistence:** the pure planner is now present, but the site's separate `cross_specialization_store.py` and its parallel specialist registry were not imported. Candidate persistence, package approval endpoints, and promotion/rollback integration still need to be implemented against the clone's existing AI registry and governance model.
3. **Nine-role assignment at initial reconciliation:** the read-only adapter mapped eight roles to existing component IDs; Integration & Deployment was initially unassigned rather than fabricated or double-counted. The 2026-12-06 clone follow-up below adds a dedicated source component and adapter. A mapped component is not proof of a separately running AI.
4. **Founder authority:** the charter is imported as repository policy. It does not by itself implement or prove authenticated runtime override enforcement or corporate adoption.
5. **Payments:** the research documents do not activate Stripe, Bitcoin, checkout, commission collection, or payouts. Provider onboarding and all financial actions remain gated.
6. **No autonomous model claim:** this reconciliation does not add a model provider, credentials, separate processes, or paid services.

## Source provenance

The imported code and documents were read from the site's `main` branch at the time of this comparison. The isolated clone branch is the development base. Files copied as reference snapshots must be reviewed again before any later production merge.

## Verification status

- Source files and documentation added to the isolated development branch.
- Pure logic tests added for the site workforce catalog, cross-specialization planner, and clone role adapter.
- Full clone regression, PostgreSQL integration, Conversation-AI tests, and CodeQL passed. Render runtime verification was not performed because the test service was not deployed.
- No deployment was performed.


## Verification update — 2026-12-06

- Exact code/test commit `9ad58f13e131aff0f1a0375bb34c275f26d24847`: compileall passed; 1,141 regression tests passed.
- Conversation-AI workflow passed.
- Disposable PostgreSQL coordinator and AI-registry acceptance passed.
- KJV/knowledge acceptance workflow passed.
- CodeQL passed for final reconciliation branch head `375eb672ff02d990aa70a06c13f697df1a7d8699`.
- The Render test service was inspected but not changed. It remains configured to the clone branch with auto-deploy disabled; the merged source has not been deployed.
- No production branch, service, database, environment variable, payment provider, or model provider was changed.


## Final verification checkpoint

Tested source commit `375eb672ff02d990aa70a06c13f697df1a7d8699` passed:
- 1,141 full regression tests and Python compilation
- Conversation-AI tests
- CodeQL security analysis
- Disposable PostgreSQL coordinator and AI-registry acceptance
- KJV/business/local-library/Librarian PostgreSQL acceptance

Pull request #130 was merged into the isolated clone branch as commit `504181537dd869eb97b6f7aea0d0d8e1901178f0`. The Render test service still tracks that clone branch with auto-deploy disabled; no deployment was performed.


## Clone follow-up — 2026-12-06

- The previously unbound Integration & Deployment role now has a dedicated source component, specialist logic profile, Librarian draw point, registry entry, startup self-report hook, and capability-filtered coordinator adapter. Its operations are metadata/evidence validation only; it cannot execute tests, run source, migrate production data, change traffic, or deploy.
- PostgreSQL-backed coordinator lifecycle notes are appended to greenco_ai_worker_notes and mirrored to the clone's existing Librarian knowledge_access_audit table. Audit records restrict work-order deletion; disposable CI tests explicitly clean only their own note rows.
- The advancement classification policy is now returned in every role build contract and workforce inventory. The clone adds owner-reviewed sequential rank proposals, evidence fingerprints, append-only decisions, and owner-only API visibility for registered investment agents.
- CI found and prompted correction of two stale component-count expectations, one missing specialist knowledge draw point/profile, and a disposable-test teardown conflict. The PostgreSQL workflow now includes explicit advancement and worker-note acceptance tests. Exact-head CI is pending; no final pass is claimed.
- No new source has been deployed to Render. The test service ingress exposure issue remains unmodified and must be addressed before any test-service deployment. The production service remains suspended.
