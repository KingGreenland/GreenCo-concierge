# GreenCo AI Runtime and Knowledge Draw-Point Status

**Snapshot:** 2026-12-05 23:24 UTC  
**Work order:** GKG-2026-12-05-DEV-001  
**Test service:** `https://greenco-concierge-evolution-test.onrender.com`  
**Service ID:** `srv-dc9j8jou01pc73a9sa10`  
**Latest fully verified bootstrap report:** deployment `dep-dca9mrek1f9s7398h9n0`, commit `1630b9b197edb5974fc48ad62cc1e1df0e558ea1`  
**Production:** not modified

## Status meanings

- **Registered:** identity appears in the GreenCo registry and startup self-registration completed.
- **Available:** its code module or application surface is present in the test service.
- **Draw point verified:** the common knowledge helper returned bounded reference excerpts for that identity.
- **Task-evaluated:** representative tasks were executed and scored against role-specific acceptance criteria.
- **Evolved:** a measured improvement passed regression and task evaluation, was approved, and was released.

A successful draw-point smoke test proves retrieval access only. It does not prove independent model intelligence, autonomous work, or role competence.

## Six AI components

| Registered identity | Code / location | Current activity and draw-point result | Evolution state |
|---|---|---|---|
| `greenco-master-concierge` | Application-level concierge identity in the Render test service | Self-registration logged; 3 bounded excerpts returned using local Markdown fallback. Master coordination remains owner-controlled. | Initial reference baseline established; supervised task evaluation pending |
| `greenco-conversation-ai` | `greenco_conversation_ai.py` | Conversation test suite passed; 3 bounded excerpts returned using local Markdown fallback. | Initial reference baseline established; end-to-end knowledge-grounded conversation evaluation pending |
| `greenco-reasoning-core` | `greenco_reasoning_core.py` | 2 bounded excerpts returned through PostgreSQL full-text retrieval. | Initial reference baseline established; reasoning accuracy and evidence-use tests pending |
| `greenco-conversation-blend` | `greenco_conversation_blend.py` | 3 bounded excerpts returned through PostgreSQL full-text retrieval. | Initial reference baseline established; source synthesis and contradiction tests pending |
| `greenco-coordination-ai` | `concierge_coordination_ai.py` | 1 bounded excerpt returned through PostgreSQL full-text retrieval. Coordinator control loop startup is logged, but activation remains owner-controlled. | Initial reference baseline established; dependency, handoff, and task-completion tests pending |
| `greenco-master-control` | `greenco_master_control.py` | 3 bounded excerpts returned through PostgreSQL full-text retrieval. | Initial reference baseline established; authorization, approval, audit, and fail-safe tests pending |

## Test-service profile — not an AI agent

| Identity | Location | Current activity | State |
|---|---|---|---|
| `greenco-concierge-evolution-test` | Render service `srv-dc9j8jou01pc73a9sa10` | Hosts isolated builds, indexing, regression, health checks, and knowledge smoke tests; 3 excerpts returned through local fallback. | Active test environment; not a separate AI model or autonomous agent |

## Verified shared knowledge state

At the latest completed bootstrap:
- 20 domains, 80 categories, and 160 subcategories.
- 53 external official-source metadata records, all pending rights review and link-only.
- 28 approved internal sources.
- 41 document records and 268 chunks, including retained historical versions.
- 21 research tasks created in the database queue.
- Subject retrieval smoke: 21/21 passed.
- Draw-point smoke: 7/7 registered identities passed.
- Indexing pass: 28 documents added, 164 chunks added, zero indexing errors.
- External full-text ingestion was not enabled.

## Current limitations

- The 21 research tasks are queued; a durable research worker is **not deployed**.
- External source records are links and metadata, not downloaded source bodies.
- Draw-point retrieval is exposed through a shared helper and was smoke-tested for every identity; ordinary task-path wiring into each AI module and role-specific task evaluation remain outstanding.
- The coordinator loop is running in owner-controlled mode. No unrestricted autonomous actions or self-modification are enabled.
- The last complete bootstrap report showed 2 uncategorized documents, 3 proposed categories, and 1 unsupported JSON metadata file. Code fixes for long-document classification and JSON file tracking passed the latest CI, but those fixes have not yet been deployed and re-indexed.
- The latest CI-verified branch revision is `652748e9f917407fa8df6af506afb2304d4cc048`; the test service has not yet been deployed to that revision.
- Bootstrap was set to false without triggering another deploy; the current live test process started without bootstrap stage logs. Verify again after the next controlled deploy.

## Next evolution gates

1. Deploy the latest CI-passing revision to the test service only.
2. Run one controlled bootstrap with the switch enabled; verify source metadata, queued task statuses, long-document classification, JSON tracking, 21/21 subject retrieval, and 7/7 draw points.
3. Turn bootstrap off and verify a clean restart with no bootstrap stages.
4. Wire the shared retrieval helper into each AI's task path on demand, without adding unnecessary per-message database load.
5. Run role-specific supervised task tests, record scores and failure cases, and only then begin an approved evolution cycle.


## Latest re-index verification — 2026-12-05 23:31 UTC

The later controlled bootstrap on commit `00c627fb7dc156f1c563069c72ff3e97b9ee3d5f` supersedes the earlier counts above:

- Render deployment: `dep-dca9s4e8bjmc739d9on0`.
- Matrix: 82 sources, 45 document records, 287 chunks, 21 research tasks.
- Sources: 29 approved internal sources and 53 pending external source metadata records.
- Taxonomy: 20 domains, 80 categories, 160 subcategories.
- File catalog: 30 files; zero duplicates, zero missing files, zero unsupported files.
- Current active documents: zero uncategorized.
- Three proposed categories remain inactive for review.
- Indexing pass: 29 documents added, 171 chunks added, zero errors.
- Subject retrieval: 21/21 passed.
- Draw-point retrieval: 7/7 registered profiles passed. This is six AI components plus one test-service profile.
- Research queue: 0 newly created, 21 already queued; status counts show 21 queued. Worker status remains `not_deployed`.
- External source ingestion remains disabled; all 53 external records are metadata-only, link-only, and pending rights review.

The bootstrap flag was then set to false and a clean restart completed on deployment `dep-dca9upbm8hqs73ao4jp0`, still on commit `00c627fb7dc156f1c563069c72ff3e97b9ee3d5f`. No bootstrap-stage logs appeared after that restart.

Render's configured `/health` health-check path remains the platform monitor. A separate daily knowledge maintenance thread was not confirmed in the final restart logs, so it is not claimed as active. The durable recovery record is maintained in `knowledge-population-checkpoint-2026-12-05.md`.
