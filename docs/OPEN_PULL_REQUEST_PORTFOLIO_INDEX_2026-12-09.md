# Open pull-request portfolio index — 2026-12-09

**Repository:** `KingGreenland/GreenCo-concierge`  
**Scope:** 78 open pull requests inventoried from GitHub on 2026-12-09.  
**Target branch for current isolated work:** `feature/clone-capability-integration`.  
**Important:** this is a portfolio/branch index, not a diff review or acceptance sign-off. No PR was merged, closed, deployed, or modified by this inventory.

## Summary

- Open PRs inventoried: **78**.
- Core Clone/Concierge/Matrix/agent work, customer creation/delivery work, finance/investment work, video work, and CI/dependency work are spread across multiple branches and base branches.
- Many PRs are drafts and depend on other feature branches rather than the current live Clone branch.
- PR #167 remains draft and targets `feature/concierge-evolution-coordinator`.
- Render's Clone service is configured to `fix/librarian-retrieval-observability-and-gap-gating`; this branch lineage must be reconciled before integration.
- PRs are not assumed to be independent or mergeable merely because they are open. Review full diff, dependencies, migrations, CI, and deployment scope before any merge.

## Full index

| PR | Title | Workstream | Head branch | Base branch | Review state | Last updated |
|---|---|---|---|---|---|
| [#167](https://github.com/KingGreenland/GreenCo-concierge/pull/167) | Clone capability integration: language service, program logic, and simulation contracts | Clone / Concierge / Matrix / agents | `feature/clone-capability-integration` | `feature/concierge-evolution-coordinator` | Draft | 2026-12-09 |
| [#166](https://github.com/KingGreenland/GreenCo-concierge/pull/166) | [DRAFT] Clone-only coordinator operating cycle and program knowledge library | Clone / Concierge / Matrix / agents | `fix/librarian-retrieval-observability-and-gap-gating` | `main` | Draft | 2026-12-09 |
| [#164](https://github.com/KingGreenland/GreenCo-concierge/pull/164) | Clone portable brain integration: language, communication and migration controls | Clone / Concierge / Matrix / agents | `integration/clone-portable-brain-language-2026-12-08` | `fix/librarian-retrieval-observability-and-gap-gating` | Draft | 2026-12-09 |
| [#163](https://github.com/KingGreenland/GreenCo-concierge/pull/163) | Clone-only internal progress ledger and migration register | Clone / Concierge / Matrix / agents | `feature/clone-internal-progress-ledger-migration-2026-12-08` | `fix/librarian-retrieval-observability-and-gap-gating` | Ready | 2026-12-08 |
| [#162](https://github.com/KingGreenland/GreenCo-concierge/pull/162) | Transfer Matrix ownership to Clone and integrate writing, language, communications | Clone / Concierge / Matrix / agents | `review/clone-writing-language-communications-2026-12-08` | `fix/librarian-retrieval-observability-and-gap-gating` | Ready | 2026-12-08 |
| [#160](https://github.com/KingGreenland/GreenCo-concierge/pull/160) | Enforce strict Clone-only agent and operating-log isolation | Clone / Concierge / Matrix / agents | `fix/clone-only-tester-isolation-2026-12-08` | `fix/librarian-retrieval-observability-and-gap-gating` | Ready | 2026-12-08 |
| [#159](https://github.com/KingGreenland/GreenCo-concierge/pull/159) | Add non-blocking completion control for Clone Concierge | Clone / Concierge / Matrix / agents | `docs/nonblocking-completion-control-2026-12-08` | `fix/librarian-retrieval-observability-and-gap-gating` | Ready | 2026-12-08 |
| [#157](https://github.com/KingGreenland/GreenCo-concierge/pull/157) | Bound PostgreSQL acceptance workflow runtimes | Finance / investment | `fix/postgres-acceptance-timeouts-2026-12-08` | `feature/concierge-evolution-coordinator` | Ready | 2026-12-08 |
| [#154](https://github.com/KingGreenland/GreenCo-concierge/pull/154) | Harden the deployed Clone MCP bridge | Customer creation / delivery | `fix/clone-mcp-bridge-hardening-2026-12-08` | `fix/librarian-retrieval-observability-and-gap-gating` | Ready | 2026-12-08 |
| [#151](https://github.com/KingGreenland/GreenCo-concierge/pull/151) | Complete Clone source classification and monthly maintenance automation | Clone / Concierge / Matrix / agents | `fix/source-inventory-classification-2026-12-08` | `fix/librarian-retrieval-observability-and-gap-gating` | Ready | 2026-12-08 |
| [#150](https://github.com/KingGreenland/GreenCo-concierge/pull/150) | Stage English Language Volume 1 in active Clone knowledge library | Clone / Concierge / Matrix / agents | `feature/english-language-volume-integration-2026-12-08` | `fix/librarian-retrieval-observability-and-gap-gating` | Ready | 2026-12-08 |
| [#149](https://github.com/KingGreenland/GreenCo-concierge/pull/149) | Run GreenCo regression CI across active development branches | Finance / investment | `fix/ci-branch-coverage-2026-12-08` | `main` | Ready | 2026-12-08 |
| [#145](https://github.com/KingGreenland/GreenCo-concierge/pull/145) | Complete Librarian admission, ingestion safety, and bounded research workflow | Clone / Concierge / Matrix / agents | `feature/librarian-system-completion-2026-12-07` | `feature/independent-agent-testers-2026-12-07` | Draft | 2026-12-08 |
| [#142](https://github.com/KingGreenland/GreenCo-concierge/pull/142) | Shared internal testing service for active agents and Evolver | Finance / investment | `feature/internal-testing-system-foundation` | `fix/librarian-retrieval-observability-and-gap-gating` | Draft | 2026-12-08 |
| [#140](https://github.com/KingGreenland/GreenCo-concierge/pull/140) | Temporary Connection Checker: PostgreSQL control plane and owner API | Customer creation / delivery | `feature/connection-checker-live-feed` | `feature/concierge-evolution-coordinator` | Draft | 2026-12-07 |
| [#139](https://github.com/KingGreenland/GreenCo-concierge/pull/139) | Fix Librarian retrieval failure visibility and research-gap gating | Clone / Concierge / Matrix / agents | `fix/librarian-retrieval-observability-and-gap-gating` | `feature/concierge-evolution-coordinator` | Ready | 2026-12-09 |
| [#138](https://github.com/KingGreenland/GreenCo-concierge/pull/138) | Add read-only GreenCo network mapper | Clone / Concierge / Matrix / agents | `feature/greenco-network-mapper` | `feature/concierge-evolution-coordinator` | Draft | 2026-12-07 |
| [#129](https://github.com/KingGreenland/GreenCo-concierge/pull/129) | Integrate reconciled Concierge clone and repair development | Clone / Concierge / Matrix / agents | `integration/repair-union-2026-12-06` | `integration/concierge-reconciliation-2026-12-06` | Draft | 2026-12-06 |
| [#128](https://github.com/KingGreenland/GreenCo-concierge/pull/128) | Integrate Concierge clone development with Librarian and Matrix repairs | Clone / Concierge / Matrix / agents | `feature/librarian-routing-reconciliation-2026-12-06` | `integration/concierge-reconciliation-2026-12-06` | Draft | 2026-12-06 |
| [#127](https://github.com/KingGreenland/GreenCo-concierge/pull/127) | Integrate universal AI logic, specialist packages, and Find Me directory | Customer creation / delivery | `feature/universal-specialist-logic-integration` | `feature/concierge-evolution-coordinator` | Draft | 2026-12-06 |
| [#126](https://github.com/KingGreenland/GreenCo-concierge/pull/126) | Find Me database discovery and emergency acceptance contract | Clone / Concierge / Matrix / agents | `feature/find-me-emergency-discovery-2026-12-06` | `feature/adaptive-ai-workspaces-2026-12-06` | Draft | 2026-12-06 |
| [#125](https://github.com/KingGreenland/GreenCo-concierge/pull/125) | Librarian routing and Matrix filing reconciliation | Customer creation / delivery | `feature/librarian-routing-reconciliation-2026-12-06` | `feature/adaptive-ai-workspaces-2026-12-06` | Draft | 2026-12-06 |
| [#121](https://github.com/KingGreenland/GreenCo-concierge/pull/121) | Adaptive per-AI workspaces and telemetry-governed capacity | Finance / investment | `feature/adaptive-ai-workspaces-2026-12-06` | `safety/founder-runtime-enforcement-2026-12-06` | Draft | 2026-12-06 |
| [#119](https://github.com/KingGreenland/GreenCo-concierge/pull/119) | FINALIZED — PENDING ISOLATED TESTING: Founder runtime controls | Clone / Concierge / Matrix / agents | `safety/founder-runtime-enforcement-2026-12-06` | `safety/founder-ci-base` | Draft | 2026-12-06 |
| [#116](https://github.com/KingGreenland/GreenCo-concierge/pull/116) | Route portable knowledge access through the Librarian | Clone / Concierge / Matrix / agents | `feature/portable-knowledge-routing-2026-12-06` | `feature/concierge-evolution-coordinator` | Draft | 2026-12-06 |
| [#114](https://github.com/KingGreenland/GreenCo-concierge/pull/114) | Add governed adaptive resource provisioning and task orchestration | Finance / investment | `feature/governed-resource-provisioning` | `main` | Draft | 2026-12-06 |
| [#113](https://github.com/KingGreenland/GreenCo-concierge/pull/113) | Project: adaptive coordinator v2 | Finance / investment | `project/adaptive-coordinator-v2` | `feature/concierge-evolution-coordinator` | Ready | 2026-12-06 |
| [#109](https://github.com/KingGreenland/GreenCo-concierge/pull/109) | Add language and conversation programming knowledge module | Customer creation / delivery | `feature/language-conversation-knowledge-v1` | `feature/concierge-evolution-coordinator` | Draft | 2026-12-05 |
| [#108](https://github.com/KingGreenland/GreenCo-concierge/pull/108) | Knowledge matrix audit: fill thin subject coverage and add acceptance cases | Clone / Concierge / Matrix / agents | `feature/knowledge-matrix-gap-fill-v2` | `feature/concierge-evolution-coordinator` | Ready | 2026-12-05 |
| [#106](https://github.com/KingGreenland/GreenCo-concierge/pull/106) | [Draft] GreenCo knowledge matrix — per-subject and per-agent retrieval verification | Customer creation / delivery | `feature/concierge-evolution-coordinator` | `main` | Draft | 2026-12-09 |
| [#96](https://github.com/KingGreenland/GreenCo-concierge/pull/96) | Add original standalone GreenCo Chat v2 service | Clone / Concierge / Matrix / agents | `feature/greenco-chat-rebuild` | `feature/digital-commons-control-plane` | Draft | 2026-12-05 |
| [#95](https://github.com/KingGreenland/GreenCo-concierge/pull/95) | Build GreenCo Digital Commons hosting foundation and conversational concierge MVP | Clone / Concierge / Matrix / agents | `feature/digital-commons-control-plane` | `main` | Draft | 2026-12-05 |
| [#94](https://github.com/KingGreenland/GreenCo-concierge/pull/94) | Add owner control panel and finance audit dispatch | Finance / investment | `feature/admin-coordinator-finance-control` | `feature/concierge-evolution-coordinator` | Ready | 2026-12-05 |
| [#92](https://github.com/KingGreenland/GreenCo-concierge/pull/92) | Isolated Video Evolution Engine — renderer and quality foundation | Video Evolution | `feature/video-evolution-isolated-development` | `feature/video-production-package-v2` | Draft | 2026-12-08 |
| [#89](https://github.com/KingGreenland/GreenCo-concierge/pull/89) | Fault-injection test: Master Concierge detects and repairs a flawed program | Clone / Concierge / Matrix / agents | `testing/master-concierge-fault-injection` | `integration/ai-coder-on-unified-master` | Draft | 2026-12-05 |
| [#88](https://github.com/KingGreenland/GreenCo-concierge/pull/88) | Integrate GreenCo AI Coder into unified Concierge Program Studio | Customer creation / delivery | `integration/ai-coder-on-unified-master` | `integration/unified-product-acceptance` | Draft | 2026-12-05 |
| [#87](https://github.com/KingGreenland/GreenCo-concierge/pull/87) | Establish GreenCo-owned modular core architecture | Customer creation / delivery | `greenco-global-core-v1` | `feature/concierge-evolution-coordinator` | Draft | 2026-12-05 |
| [#86](https://github.com/KingGreenland/GreenCo-concierge/pull/86) | Activate request-scoped Master Concierge orchestration | Clone / Concierge / Matrix / agents | `master-coordinator-activation` | `integration/unified-product-acceptance` | Draft | 2026-12-05 |
| [#85](https://github.com/KingGreenland/GreenCo-concierge/pull/85) | Repair input-validation security findings and add Concierge interface | Customer creation / delivery | `security-repair-concierge-interface` | `integration/unified-product-acceptance` | Draft | 2026-12-05 |
| [#82](https://github.com/KingGreenland/GreenCo-concierge/pull/82) | Add authenticated Concierge Evolution and conflict-resolution coordinator | Customer creation / delivery | `feature/concierge-evolution-coordinator` | `integration/unified-product-acceptance` | Draft | 2026-12-09 |
| [#81](https://github.com/KingGreenland/GreenCo-concierge/pull/81) | GreenCo unified product integration and virtual acceptance candidate | Customer creation / delivery | `integration/unified-product-acceptance` | `main` | Draft | 2026-12-04 |
| [#78](https://github.com/KingGreenland/GreenCo-concierge/pull/78) | Final isolated acceptance rerun: member workspace and evidence tests | Customer creation / delivery | `feature/virtual-acceptance-test-1-final-check` | `feature/member-billing-licensing-ledger` | Ready | 2026-12-04 |
| [#77](https://github.com/KingGreenland/GreenCo-concierge/pull/77) | Virtual acceptance: member workspaces and evidence safeguards | Finance / investment | `feature/virtual-acceptance-test-1-verify` | `feature/member-billing-licensing-ledger` | Ready | 2026-12-04 |
| [#76](https://github.com/KingGreenland/GreenCo-concierge/pull/76) | Add member workspace, complaint security, and acceptance coverage | Finance / investment | `feature/virtual-acceptance-test-1` | `feature/member-billing-licensing-ledger` | Draft | 2026-12-04 |
| [#73](https://github.com/KingGreenland/GreenCo-concierge/pull/73) | Add member license permissions and billing attribution ledger | Customer creation / delivery | `feature/member-billing-licensing-ledger` | `feature/user-identity-passkey-foundation` | Draft | 2026-12-04 |
| [#72](https://github.com/KingGreenland/GreenCo-concierge/pull/72) | Add per-user identity registry and passwordless passkeys | Customer creation / delivery | `feature/user-identity-passkey-foundation` | `feature/runtime-artifact-release-validation` | Draft | 2026-12-04 |
| [#71](https://github.com/KingGreenland/GreenCo-concierge/pull/71) | Validate runtime integration and operations readiness | Customer creation / delivery | `feature/runtime-artifact-release-validation` | `feature/final-program-readiness-and-central-connector` | Draft | 2026-12-04 |
| [#70](https://github.com/KingGreenland/GreenCo-concierge/pull/70) | Add supervised model generation, artifact delivery, and sandbox runtime | Customer creation / delivery | `feature/runtime-artifact-and-operations-readiness` | `feature/final-program-readiness-and-central-connector` | Draft | 2026-12-04 |
| [#69](https://github.com/KingGreenland/GreenCo-concierge/pull/69) | Add Concierge character skins, custom creator and animated downloads | Customer creation / delivery | `feature/concierge-character-skins-studio-v1` | `feature/browser-e2e-test-readiness-v1` | Draft | 2026-12-04 |
| [#68](https://github.com/KingGreenland/GreenCo-concierge/pull/68) | Add isolated browser E2E testing for beta readiness | Finance / investment | `feature/browser-e2e-test-readiness-v1` | `feature/greenco-threat-defense-recovery-v1` | Draft | 2026-12-04 |
| [#67](https://github.com/KingGreenland/GreenCo-concierge/pull/67) | Add GreenCo Guard file integrity and recovery core | Other / review | `feature/greenco-threat-defense-recovery-v1` | `feature/member-feature-settings-controls-v1` | Draft | 2026-12-04 |
| [#66](https://github.com/KingGreenland/GreenCo-concierge/pull/66) | Add member Settings feature toggles and safe activation controls | Customer creation / delivery | `feature/member-feature-settings-controls-v1` | `feature/program-optimizer-v1` | Draft | 2026-12-04 |
| [#65](https://github.com/KingGreenland/GreenCo-concierge/pull/65) | Add conservative GreenCo Program Optimizer | Customer creation / delivery | `feature/program-optimizer-v1` | `feature/creator-studio-preview-v1` | Draft | 2026-12-04 |
| [#64](https://github.com/KingGreenland/GreenCo-concierge/pull/64) | Add rotatable Creator Studio geometry preview | Customer creation / delivery | `feature/creator-studio-preview-v1` | `feature/delivery-ui-validated-form` | Draft | 2026-12-04 |
| [#63](https://github.com/KingGreenland/GreenCo-concierge/pull/63) | Finalize delivery form validation and IP gate tests | Customer creation / delivery | `feature/delivery-ui-validated-form` | `feature/versioned-project-artifacts` | Draft | 2026-12-04 |
| [#60](https://github.com/KingGreenland/GreenCo-concierge/pull/60) | Fix stale terms-page commission regression assertion | CI / dependency maintenance | `fix/terms-policy-test-regression` | `main` | Draft | 2026-12-04 |
| [#56](https://github.com/KingGreenland/GreenCo-concierge/pull/56) | Add private versioned project artifact library | Customer creation / delivery | `feature/versioned-project-artifacts` | `feature/isolated-code-sandbox-and-jobs-v2` | Draft | 2026-12-04 |
| [#55](https://github.com/KingGreenland/GreenCo-concierge/pull/55) | Add isolated code testing sandbox and durable job queue | Customer creation / delivery | `feature/isolated-code-sandbox-and-jobs-v2` | `feature/research-source-connectors-v2` | Draft | 2026-12-04 |
| [#52](https://github.com/KingGreenland/GreenCo-concierge/pull/52) | Add scholarly research connectors and project citation workspace | Customer creation / delivery | `feature/research-source-connectors-v2` | `feature/provider-neutral-model-gateway` | Draft | 2026-12-04 |
| [#50](https://github.com/KingGreenland/GreenCo-concierge/pull/50) | Add provider-neutral AI gateway and specialist project assistant | Customer creation / delivery | `feature/provider-neutral-model-gateway` | `feature/project-file-media-intake` | Draft | 2026-12-04 |
| [#49](https://github.com/KingGreenland/GreenCo-concierge/pull/49) | Add secure private file and media intake to project workspaces | Customer creation / delivery | `feature/project-file-media-intake` | `feature/member-project-workspaces` | Draft | 2026-12-04 |
| [#48](https://github.com/KingGreenland/GreenCo-concierge/pull/48) | Add durable member project workspaces and workflow API | Customer creation / delivery | `feature/member-project-workspaces` | `feature/final-program-readiness-and-central-connector` | Draft | 2026-12-04 |
| [#47](https://github.com/KingGreenland/GreenCo-concierge/pull/47) | Update psycopg and align CI authentication tests | CI / dependency maintenance | `fix/dependabot-psycopg-ci-alignment` | `main` | Draft | 2026-12-04 |
| [#46](https://github.com/KingGreenland/GreenCo-concierge/pull/46) | Persist privacy-minimized agent learning aggregates | Clone / Concierge / Matrix / agents | `feature/durable-learning-aggregates` | `feature/final-program-readiness-and-central-connector` | Draft | 2026-12-04 |
| [#44](https://github.com/KingGreenland/GreenCo-concierge/pull/44) | Build Investment Matrix virtual market training | Finance / investment | `feature/investment-matrix-virtual-market-training` | `feature/investment-bot-paper-trading-foundation` | Draft | 2026-12-05 |
| [#43](https://github.com/KingGreenland/GreenCo-concierge/pull/43) | Clarify unsupported derivatives in paper trading selector | Finance / investment | `fix/paper-market-selector` | `feature/ai-autonomous-investing-governance` | Draft | 2026-12-04 |
| [#42](https://github.com/KingGreenland/GreenCo-concierge/pull/42) | Harden autonomous investing and market-source review controls | Finance / investment | `feature/autonomous-investing-hardening-and-observability` | `feature/ai-autonomous-investing-governance` | Draft | 2026-12-04 |
| [#41](https://github.com/KingGreenland/GreenCo-concierge/pull/41) | Add governance foundation for optional AI autonomous investing | Finance / investment | `feature/ai-autonomous-investing-governance` | `feature/global-market-reconnaissance-agent` | Draft | 2026-12-04 |
| [#40](https://github.com/KingGreenland/GreenCo-concierge/pull/40) | Add governed global market reconnaissance agent foundation | Finance / investment | `feature/global-market-reconnaissance-agent` | `feature/global-investment-intelligence-manager` | Draft | 2026-12-04 |
| [#39](https://github.com/KingGreenland/GreenCo-concierge/pull/39) | Add global Investment Intelligence Manager and bot promotion governance | Finance / investment | `feature/global-investment-intelligence-manager` | `feature/investment-bot-paper-trading-foundation` | Draft | 2026-12-04 |
| [#38](https://github.com/KingGreenland/GreenCo-concierge/pull/38) | Add governed investment bot research and paper-trading foundation | Finance / investment | `feature/investment-bot-paper-trading-foundation` | `feature/currency-monetization-and-cash-digital-ramp` | Draft | 2026-12-04 |
| [#37](https://github.com/KingGreenland/GreenCo-concierge/pull/37) | Add GreenCo pre-funded investment account and separate sales checkout policy | Finance / investment | `feature/currency-monetization-and-cash-digital-ramp` | `feature/final-program-readiness-and-central-connector` | Draft | 2026-12-04 |
| [#34](https://github.com/KingGreenland/GreenCo-concierge/pull/34) | Consolidate GreenCo Concierge feature stack for final integration review | Customer creation / delivery | `feature/final-program-readiness-and-central-connector` | `main` | Draft | 2026-12-04 |
| [#23](https://github.com/KingGreenland/GreenCo-concierge/pull/23) | Update google-auth requirement from <3,>=2.35 to >=2.63.1,<3 | CI / dependency maintenance | `dependabot/pip/google-auth-gte-2.63.1-and-lt-3` | `main` | Ready | 2026-12-04 |
| [#9](https://github.com/KingGreenland/GreenCo-concierge/pull/9) | Update psycopg requirement from <4,>=3.2 to >=3.3.9,<4 | CI / dependency maintenance | `dependabot/pip/psycopg-gte-3.3.9-and-lt-4` | `main` | Ready | 2026-12-04 |
| [#8](https://github.com/KingGreenland/GreenCo-concierge/pull/8) | Bump github/codeql-action from 3 to 4 | CI / dependency maintenance | `dependabot/github_actions/github/codeql-action-4` | `main` | Ready | 2026-12-04 |
| [#7](https://github.com/KingGreenland/GreenCo-concierge/pull/7) | Bump actions/setup-python from 5 to 7 | CI / dependency maintenance | `dependabot/github_actions/actions/setup-python-7` | `main` | Ready | 2026-12-04 |
| [#6](https://github.com/KingGreenland/GreenCo-concierge/pull/6) | Bump actions/checkout from 4 to 7 | CI / dependency maintenance | `dependabot/github_actions/actions/checkout-7` | `main` | Ready | 2026-12-07 |

## Required PR-by-PR audit before integration

For each PR:
1. Read its full body, commits, changed-file list, and all review comments.
2. Identify the exact user/business function and the authoritative system owner.
3. Compare its head and base ancestry against the live Clone branch and other open PRs.
4. Identify duplicated files, schema migrations, incompatible contracts, stale snapshots, and overlapping functionality.
5. Inspect CI on the exact head SHA and reproduce failures where possible.
6. Identify required owner approvals, secrets, external services, resource costs, and deployment effects.
7. Classify as keep-and-integrate, port selected changes, superseded, duplicate, blocked, or close as not planned.
8. Preserve original branches and rollback references; do not delete or merge automatically.
9. Record the exact acceptance tests and runtime evidence required.
10. Only close/merge after owner-approved integration and verified acceptance.

**Current status:** all 78 PRs have a branch/base/title/workstream index. Full diff-by-diff review, dependency graph, and acceptance reconciliation remain open.

## CI evidence spot-check — core Clone/Matrix PRs

Exact-head GitHub check-run spot-check on 2026-12-09 (not a substitute for reviewing every workflow log):

| PR | Head SHA | Observed check results | Interpretation |
|---|---|---|---|
| #166 / #139 | `86bed3e6e838806db16dfc93667526c278e3e20d` | Regression test failed; component-autoconnect passed | Same head is the current Clone branch head and draft/active PR source; branch is not the live deployed commit. |
| #164 | `96161d2e…` | CodeQL and Python analysis passed; regression and browser smoke failed | Portable-brain integration candidate is not accepted. |
| #163 | `6522f6b7…` | CodeQL and Python analysis passed; regression failed | Progress-ledger migration candidate is not accepted. |
| #162 | `b58e61a3…` | CodeQL and Python analysis passed; regression and browser smoke failed | Writing/language/Matrix candidate is not accepted. |
| #160 | `bd127ab1…` | CodeQL and Python analysis passed; regression failed | Clone isolation candidate is not accepted. |
| #159 | `bc8716b5…` | CodeQL and Python analysis passed; regression failed | Non-blocking completion documentation candidate still has regression failures. |
| #157 | `f3faf78d…` | Regression, KJV acceptance, PostgreSQL acceptance, CodeQL and analysis passed | Workflow timeout fix has positive exact-head CI evidence; still requires diff/branch review. |
| #154 | `a182b65d…` | CodeQL and Python analysis passed; regression failed | MCP bridge hardening candidate is not accepted. |
| #151 | `eb3587e8…` | CodeQL passed; regression failed | Source-classification/monthly-maintenance candidate is not accepted. |
| #150 | `3520a72a…` | CodeQL passed; regression failed | English volume candidate is not accepted. |
| #149 | `7770cd19…` | Regression checks failed | CI branch-coverage candidate is not accepted. |
| #145 | `b75b0e4b…` | CodeQL, Python analysis and regression checks passed | Librarian admission candidate has positive exact-head CI evidence; runtime/source admission still requires separate gates. |
| #142 | `b98b3bb5…` | Most checks cancelled | No passing acceptance conclusion from this run. |
| #140 | `fb42f6bd…` | CodeQL, Python analysis, KJV, PostgreSQL and one regression check passed; other regression runs cancelled | Connection Checker candidate has partial CI evidence, not a complete acceptance. |
| #138 | `ba44a5bb…` | CodeQL, Python analysis, KJV, PostgreSQL and regression checks passed | Network mapper candidate has positive CI evidence; no live network probes are authorized by that fact. |

### Failure details captured from the #166 regression job

The failed suite reported failures in speech curriculum coverage, Master/Coordinator impersonation rejection, clone bundle source-integrity checks, transitive import manifest coverage, widget route, work-order/governance allowlist parity, exact Clone database approval gate, first self-report registration, Clone-owned coordination work-order intake, worker verification status, and portable bundle verification. These failures need individual root-cause and test repairs; a passing static analyzer or component-autoconnect check does not offset them.

### CI review rule

A PR is not accepted solely because CodeQL passes or because another PR on a related branch passed. Each candidate must pass its own exact-head regression, browser (where relevant), PostgreSQL, KJV/knowledge, security, and specialized acceptance checks. Cancelled checks are `not_run`, not pass. Failed test logs need a repair commit and a fresh exact-head run.


## Core PR overlap and consolidation findings

A changed-file overlap analysis was run for the 16 highest-priority Clone/Matrix PRs (#166, #164, #163, #162, #160, #159, #157, #154, #151, #150, #149, #145, #142, #140, #139, #138). The strongest overlaps are:

| PR pair | Shared changed files | Interpretation |
|---|---:|---|
| #164 / #162 | 45 | #164 is a broader portable-brain candidate that substantially overlaps the writing/language/communications branch. Do not merge both independently. |
| #164 / #139 | 25 | #164 modifies many of the active Clone baseline's core runtime/DB/Matrix/agent files. Needs full semantic diff review and migration compatibility check. |
| #164 / #163 | 19 | #164 substantially overlaps the internal progress-ledger/migration branch. |
| #166 / #139 | 17 | Same Clone source branch is being presented through separate PRs to different bases; #166 explicitly says review-only and must not merge/deploy. |
| #162 / #139 | 13 | Writing/language branch overlaps active Clone app, registry, self-report, MCP, and Matrix integration. |
| #142 / #139 | 13 | Internal testing foundation overlaps active Clone app, DB, registry, test-access, and system files. |
| #164 / #145 | 12 | Portable-brain candidate overlaps Librarian/Matrix/research worker/admission code. |
| #162 / #145 | 11 | Writing/language and Librarian changes overlap Matrix/research code. |
| #145 / #139 | 10 | Librarian completion branch modifies active Clone Matrix/catalog/worker/bootstrap and tests. |

Additional smaller overlaps exist across #163/#162/#142/#145/#154/#160. The exact shared path lists were computed from GitHub changed-file inventories; a path overlap does not by itself establish whether the code is identical or conflicting.

### Integration decision

- Treat #139's `fix/librarian-retrieval-observability-and-gap-gating` as the current Render-configured Clone source branch, but note that live Render is behind its head and auto-deploy is off.
- Treat #164 as a consolidation candidate, not an approved replacement. It is not accepted because its exact-head regression and browser checks fail.
- Treat #162 and #163 as overlapping partials; do not merge both independently into #139 or #164.
- Treat #142 and #145 as distinct functional foundations with overlapping core files; compare their latest versions against #139/#164 before selecting any source.
- PR #166 is review-only and explicitly prohibits merge/deploy.
- No merge order can be approved until issue #156 database isolation/backup and branch/runtime divergence are resolved.

This overlap map is an initial dependency warning, not a completed semantic diff review. Each changed file still requires code-level review and test evidence.
