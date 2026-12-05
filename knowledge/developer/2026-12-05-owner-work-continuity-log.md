# GreenCo Global — Owner Work Continuity Log

**Checkpoint date:** 2026-12-05  
**Repository:** `KingGreenland/GreenCo-concierge`  
**Active knowledge branch:** `feature/knowledge-matrix-gap-fill-v2`  
**Primary knowledge PR:** [#108](https://github.com/KingGreenland/GreenCo-concierge/pull/108)  
**Purpose:** Durable resume point for the day's GreenCo concierge, AI registry, knowledge-matrix, site, and operations work.

## Owner authority and operating constraints

- Founder / owner authority: Cory Greenland (King Greenland).
- No spending, purchases, paid upgrades, new paid services, permission changes, external account changes, production modifications, production deployments, agent activation, or production merges without explicit approval.
- The stated initial budget ceiling remains **$300**; no purchase is authorized by this log.
- Development-branch code and documentation work may continue. Test-only deployment/bootstrap requires a clearly identified test service and confirmation of the selected Render workspace.
- Do not report a module, agent, service, or workflow as operational until its actual runtime behavior has been tested.
- Preserve rollback points. Do not rewrite history or remove prior checkpoints.

## 1. AI inventory and authority model

Seven registered GreenCo AI components have distinct knowledge draw assignments:

1. `greenco-master-concierge` — Master Concierge
2. `greenco-concierge-evolution-test` — Concierge Evolution Test
3. `greenco-conversation-ai` — Conversation AI
4. `greenco-reasoning-core` — Reasoning Core
5. `greenco-conversation-blend` — Conversation Blend
6. `greenco-coordination-ai` — Coordination AI
7. `greenco-master-control` — Master Control

**State:** Registered as software components / logical AI roles. Their draw-point mappings are coded. This does not establish seven independent model instances, separate worker processes, or seven autonomous agents. Runtime status must be reported per component from a live self-report/health check; unknown remains unknown.

**Authority:** Master Concierge retains final user-facing answer authority. Coordinator packages are advisory. Child/specialist execution, spending, permission changes, and external actions remain separately gated.

**Related work:** PR #82 contains the authenticated Concierge/coordinator work, owner status hooks, and the latest member-chat runtime-path correction. It remains a draft, unmerged. The latest recorded main regression run at commit `64a419d9b6b96f90d2f657950769a59461a57af8` ran 878 tests (21 skipped) and failed two tests:
- `test_member_chat_builds_ephemeral_coordination_package_for_master`: test still expects the old model-gateway `reply` field although the endpoint now uses the local conversation engine response shape.
- `test_control_layer_returns_advisory_package_without_execution_authority`: fixture supplies two shared context turns while the assertion expects one.
Browser smoke, CodeQL workflow, and disposable member-acceptance workflow reported success for that commit. The two regression failures remain unresolved. This run is not validation of later commits.

## 2. Concierge and website

- Member chat code was changed to use the GreenCo-owned local conversation engine (`greenco_local`, zero external model calls) rather than requiring the paid model gateway.
- The local engine is an inspectable rule/classifier prototype, not a general-purpose LLM.
- Coordinator consultation is advisory and should fail open so it cannot block the baseline answer.
- Latest recorded Render checkpoint for commit `64a419d9b6b96f90d2f657950769a59461a57af8`: build completed, deploy was still `update_in_progress`; runtime startup, health check, and a real browser chat round-trip were not confirmed.
- Ghost Space URL previously reported: https://greenco-ghost-space.onrender.com. Current external browser verification was inconclusive; do not treat it as newly verified.
- Site chat, Internet access, access-denied, and Safari connection reports remain user-facing acceptance items until tested from the intended device and deployment.

## 3. Knowledge matrix and librarian

**Current development-branch artifacts:**
- 20 top-level knowledge domains.
- 80 starter categories and 160 starter subcategory nodes.
- Expanded subject guides covering programming/Python, AI systems/evaluation, web design/accessibility, web/API security, system and web-server administration, networking/IP configuration, databases, research methods, business administration, accounting, law/IP/patents/licensing, product engineering/manufacturing, robotics, industrial safety/environment, operations reliability, and customer delivery.
- 63 official external-source metadata records. They are link-only and pending rights review; source bodies have not been copied.
- 60 acceptance-case specifications (beginner, operational, boundary) across all 20 domains. These are test definitions, not passing test results.
- Seven AI-specific draw-point mappings and an `agent_knowledge_draw` worker adapter operation.
- Missing knowledge can create a queued research task when the database is available.
- External source registration is pending/link-only. External crawling/fetching is not implemented as an autonomous process.
- Approved research ingestion includes topic association, catalog classification, provenance, and audit records.

**Known indexing state:**
- An earlier isolated test bootstrap at commit `af10a58ab51b7bd90626c8d5496420a5b3aefc71` indexed 19 internal Markdown files (94 chunks in that pass); the reported matrix total then was 22 documents / 133 chunks.
- That bootstrap predates the newest guides, source manifest additions, and librarian integration. Newer content is not confirmed indexed or retrieval-tested.
- Bootstrap was turned back off after the earlier pass.
- The Render PostgreSQL external IP allowlist was empty in the prior attempt. Do not change it as part of this work.
- No current live database status/counts have been verified in this checkpoint.

**Important release issue:** `store_approved_research` currently requires a non-empty `approval_ref`, but the inspected function does not itself validate that the reference is a genuine owner-approved work order. The worker-dispatch authorization path must be traced and tested before this operation can be considered securely approval-gated. Do not ingest external content until this is resolved.

**PR #108:** open and unmerged; latest known head `bbbaf6f2846f0081bee088baa6f2836d96842a0b`. No workflow runs were returned for that latest commit. The branch is 18 commits ahead and 10 behind its target branch, with a diverged comparison status. Do not merge. Review/reconcile branch history and obtain exact-head CI first.

## 4. Other development work staged during the day

The repository also has open development PRs for separate workstreams. They are not thereby deployed or production-ready:
- #87 modular GreenCo-owned core architecture / AI Coder foundation
- #88 AI Coder integration into Program Studio
- #89 disposable Master Concierge fault-injection/repair test
- #92 isolated video evolution renderer/quality foundation
- #94 owner control panel and finance audit dispatch
- #95 Digital Commons hosting foundation
- #96 standalone GreenCo Chat v2
- #106 draft knowledge retrieval verification suite
- #108 knowledge matrix gap-fill and librarian integration

PR #44 covers the Investment Matrix virtual/read-only research and paper-strategy work. Live trading, brokerage, money movement, or spending is not authorized. Keep investment activity in simulation/read-only mode unless separately approved.

## 5. System monitor and interruption recovery

**Requested outcome:** Monitor the working server connection, preserve a paused checkpoint if interrupted, and resume from the exact stopping point without losing work.

**Current state:** A durable owner continuity log is now recorded here. A continuously running external monitor that detects Render disconnects and automatically writes a pause record is **not** verified or active. The current session cannot truthfully claim that such a monitor is running. The application documentation describes only best-effort/manual monitoring; a durable monitor/heartbeat and checkpoint writer remain to be designed, tested, and approved.

When resuming:
1. Read this log first.
2. Re-check GitHub PR/branch heads and CI; never rely on stale SHAs.
3. Re-check the selected Render workspace and exact test service before any Render inspection.
4. Record the latest completed operation, evidence, failures, and next action here.
5. Do not repeat non-idempotent actions blindly.

## 6. Ordered remaining work

1. Trace the actual work-order authorization path and harden the research-ingestion approval check; add positive and negative tests.
2. Reconcile PR #108 against its target branch without merging; run the complete test suite and CodeQL on the exact resulting head.
3. Fix the two recorded PR #82 regression failures on the correct branch and rerun the full suite.
4. Verify all seven AI status/self-registration reports and connect them to the owner-facing status view; label each as module, logical agent, independent process, or model instance accurately.
5. Wire each AI's draw point into its actual request path and run per-agent tests.
6. Obtain explicit Render workspace selection; then read-only inspect the isolated test service and database state.
7. After test approval and exact-head CI, perform test-only deployment/bootstrap, index the latest internal guides and metadata, turn bootstrap off, and verify counts/provenance/retrieval.
8. Run beginner, operational, and boundary acceptance cases across all 20 domains; record actual outcomes, not just specifications.
9. Implement and test approved external source acquisition (fetching, rights checks, safe downloads, malware scanning/quarantine, extraction, provenance, rate limits, and ingestion queue) before claiming autonomous research capability.
10. Verify the real website/member-chat experience on the target device and deployment, including the previously reported connection/access problems.
11. Build and verify a durable interruption monitor/heartbeat and automatic checkpoint mechanism.
12. Keep all production rollout, merge, agent activation, payment processing, finance execution, and paid infrastructure behind explicit owner approval.

## 7. Current stopping point

- Latest knowledge PR head: `bbbaf6f2846f0081bee088baa6f2836d96842a0b`.
- Latest recorded coordinator/member-chat CI commit: `64a419d9b6b96f90d2f657950769a59461a57af8`.
- Latest PR #108 workflow query: no runs returned.
- No new deployment, database allowlist change, live database bootstrap, merge, production change, purchase, or paid service was performed during this continuation.
- Next required user input for Render monitoring: identify/confirm the intended workspace. The only workspace currently listed is `My Workspace` (`tea-dc82m7mtlv9c73c8utug`); do not silently assume it is the intended one.
