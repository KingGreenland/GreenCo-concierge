# Clone System Integration Recovery Plan
Date: 2026-12-10
Target: isolated Clone Concierge only
Base: fix/librarian-retrieval-observability-and-gap-gating
Integration branch: integration/clone-system-reconciliation-2026-12-10

## Safety boundaries
- Do not modify main, Master, or production.
- Do not deploy, merge into the deployed branch, alter Render settings/secrets, migrate databases, change credentials, or spend money without explicit owner approval.
- Preserve all source branches and commits. No force pushes or destructive branch operations.
- Do not treat a unit test, CI pass, HTTP health response, roster entry, or code presence as proof of an end-to-end working capability.
- Keep DB isolation and scanner gates intact. No bypasses.

## Evidence-based starting point
- The deployed Clone branch is the base listed above (commit c02e95d7d8da2429406bedcd7bfac2ef639725f7 at audit time).
- The current Render Clone service is srv-dc9j8jou01pc73a9sa10; it is running on the above branch with auto-deploy disabled.
- PR #210 (fix/clone-direct-agent-communication) is an open draft, eight commits ahead of the base. Its own validation notes say runtime round-trip and full CI are still required.
- PR #210 implements only three callable adapters (Conversation AI, Reasoning Core, Librarian retrieval); the wider roster contains agents without callable adapters. Unsupported agents correctly report not delivered.
- Language/writing branch feature/clone-universal-language-writing-speech-2026-12-08 is 97 commits ahead and 1,221 behind the base. It changes app.py, concierge-widget.html, bridge, knowledge matrix, reasoning core, and adds language catalog and tests. It must be selectively reconciled, not blindly merged.
- English language volume branch feature/english-language-volume-integration-2026-12-08 is 10 commits ahead and 1,221 behind. It adds the volume, source metadata, operations log, and tests.
- Librarian lifecycle branch feat/clone-librarian-lifecycle-asset-rights-2026-12-10 is 197 commits ahead and 43 behind. It changes database, matrix/catalog, orchestrator, archive and asset-rights systems, plus tests.
- Sitewide capability branch feat/clone-sitewide-capability-coverage is 90 ahead and 43 behind; it overlaps core Librarian/matrix files.
- Internal test coverage branch fix/clone-internal-testing-coverage-2026-12-09 is 141 ahead and 357 behind; it overlaps app, bridge, test access, sandbox and test system.
- Chat rebuild branch feature/greenco-chat-rebuild is 46 ahead and 3,488 behind; it adds a separate chat stack and changes app.py. It needs architectural review before adoption.
- Clone command interface branch feature/clone-only-command-interface is 12 ahead and 1,392 behind; it adds a separate command client/interface and changes app.py.
- Video/creative branches and product-acceptance branch are separately diverged and require staged subsystem review; do not pull wholesale into core until their runtime dependencies and ownership are mapped.

## Integration order and acceptance gates
1. Freeze a source inventory: enumerate branch heads, commits, changed files, dependencies, entry points, tests, and runtime manifests. Preserve original refs.
2. Establish ownership for shared files (especially app.py, greenco_clone_mcp_bridge.py, greenco_knowledge_matrix.py, greenco_knowledge_catalog.py, librarian_orchestrator.py, database.py, runtime manifest, and widget/client files).
3. Reconcile core chat/command path and agent messaging into one supported interface. Acceptance: authenticated Clone-only request reaches a real callable agent and returns a correlated readable reply; Master routing is rejected.
4. Reconcile language/writing catalog and English volume into the same runtime retrieval/writing path. Acceptance: runtime tests prove agents can read, compose, and return plain-language responses using the approved catalog.
5. Reconcile Librarian/Matrix lifecycle, section management, provenance, compression/archive and asset ownership. Acceptance: disposable DB tests plus Clone-isolated runtime checks; live gate remains closed until scanner and DB isolation are verified.
6. Add specialist adapters only where the specialist has a callable implementation and a safe, bounded contract. Never equate registry/roster membership with delivery.
7. Reconcile internal test harness, evolver, sandbox, creation/programming, video/creative and site-wide capabilities in separate bounded subsystems with their own acceptance suites.
8. Run full CI, security checks, disposable Postgres acceptance, browser smoke, and authenticated Clone runtime round-trip. Record exact commands/results and skipped tests.
9. Only after owner approval, prepare a deployment candidate; no production/Master changes are in this plan.

## Definition of done
A capability is complete only when its code is integrated on this branch, dependencies and configuration are accounted for, tests pass, runtime behavior is verified in the isolated Clone, security/isolation boundaries hold, and the evidence is recorded. Otherwise mark it BLOCKED or PARTIAL with exact evidence and next action.

## Current blockers already known
- PR #210 is not installed in the running Clone and no authenticated runtime round-trip has been performed.
- Only three of thirteen listed agents have adapters in PR #210.
- Librarian live gate is blocked pending a reachable configured ClamAV scanner with self-test and independently verified Clone DB identity/isolation. No migration is authorized.
- Two legacy knowledge seed scripts still need egress-gate review before claiming all downloads are gated.
- Clone service ingress currently permits 0.0.0.0/0; do not describe it as private.
- No connected authenticated action currently provides a direct user-to-Clone message round-trip from this assistant session.

## Verified progress — 2026-12-10
- PR #211 initial head passed all three workflows: Concierge security/regression, disposable PostgreSQL acceptance, and CodeQL. This validates that commit only; it does not validate the later commits listed below.
- The integration branch initially contained pre-existing versions of language helper files. Their blob SHAs and lengths differed from the language feature branch; they were not treated as exact imports.
- The canonical English Language Volume 1 markdown, YAML source manifest, operations log, and volume acceptance test have now been copied from feature/english-language-volume-integration-2026-12-08 into this integration branch in separate commits. The volume content is first-party GreenCo material; Webster 1913 remains metadata-only and has not been downloaded or ingested.
- The integration branch now contains the source volume, corrected staging manifest, operations log, volume acceptance test, language intelligence module, and draft language catalog. Live Matrix indexing and retrieval remain blocked by the scanner and DB-isolation prerequisites below.
- The complete language intelligence module has now been selectively restored from the language feature branch, together with its 81 KB reviewed draft catalog. The catalog loader is explicitly opt-in, stores in memory unless a durable repository is injected, does not release packages, and does not start agent rollouts. Existing integration communication helper v1.1.0 was retained because it is newer than the source branch helper; its 13-agent roster is covered by tests.
- PR #211 is still a draft integration candidate. Re-run all workflows on its latest head before treating the new volume artifacts as CI-validated.

## Status
Integration recovery branch created from deployed Clone base. No feature branches have been merged and no runtime configuration has been changed. Four canonical English-volume artifacts have been selectively integrated; runtime indexing, retrieval, and agent-wide delivery remain unverified.
