# Clone Audit and Migration Control Register — 2026-12-08

**Program owner:** GreenCo Clone Concierge
**Runtime target:** Clone service only
**Master:** suspended; prohibited target for all work in this register
**Purpose:** preserve work and internal operational knowledge before moving the system off current hosting providers.

## Verified deployment boundary
- Clone service identity: `srv-dc9j8jou01pc73a9sa10`
- Clone configured source branch: `fix/librarian-retrieval-observability-and-gap-gating`
- Clone last observed live commit: `3191a9f61a5015090359d7814e07685e148710ef`
- Clone auto-deploy was disabled at audit time.
- Master service identity: `srv-dc83l9tg1s2s738k9cfg`
- Master was suspended; configured branch was `main`; last recorded deployment was December 3, 2026.
- No Master deployment was found in the December 6–8 deployment history reviewed.
- These are historical observations, not a guarantee of current provider state. Recheck only if a deployment decision is later authorized.

## Repository hygiene finding
- December 7–8 default-branch history includes development-only documentation/test content that was later removed (including commit references `6c138ef` and `5091d48`). The reviewed Render history shows no corresponding Master deployment. Preserve the cleanup commits; do not rewrite default-branch history during migration.
- `main`, the Clone configured branch, and the language feature branches have materially divergent ancestry. Never use a blind merge to resolve this.

## Source workstreams preserved
The following branches contain distinct work and must not be deleted or overwritten:
1. `review/clone-writing-language-communications-2026-12-08` — broad Clone writing, language, reporting, speech and tests; PR #162; head `b58e61a3cea5a6c2a0bcaa7ae11184ebca285dfe`.
2. `feature/clone-universal-language-writing-speech-2026-12-08` — broad language/writing/speech implementation.
3. `feature/english-language-volume-integration-2026-12-08` — English Language Volume 1, its operating log, source register and tests.
4. `feature/language-ai-foundation` — separate language Matrix adapter and resource bootstrap.
5. `feature/librarian-system-completion-2026-12-07` and knowledge-matrix feature branches — librarian, retrieval, and Matrix work.

The feature branches have divergent ancestry relative to the Clone configured branch. Do not merge, rebase, cherry-pick or force-push them blindly. Compare file-by-file, preserve both sides, then reconcile on a dedicated Clone integration branch.

## Provider-independent program ledger
- The Clone source now includes `greenco_internal_progress.py`, an append-only JSONL progress ledger with secret-field redaction, event hashes, verification and export helpers.
- The Clone source now includes `greenco_runtime_identity.py`; the known Clone service remains recognized, and a future non-Render host can be identified only with both explicit Clone flags. The known Master service ID overrides those flags. The Render-specific early proxy bootstrap remains Render-only so a new host does not inherit Render subprocess behavior.
- Clone AI self-report submission is wired to record progress locally before queuing provider/database-backed reporting.
- The ledger default path is `data/operations/internal_progress.jsonl` under the application directory.
- For migration-safe persistence, configure `GREENCO_INTERNAL_PROGRESS_LOG_PATH` to a mounted, Clone-owned data directory. A container-local path can disappear when a container is replaced; do not call it migration-safe until the path is confirmed persistent and an export is verified.
- The ledger is not a replacement for agent-level acceptance tests. It records progress claims and runtime events, not proof of independent AI execution.

## Current portable-Concierge integration candidate — 2026-12-08

- Integration branch: `integration/clone-portable-brain-language-2026-12-08`
- PR: #164 (draft, open, unmerged); latest observed head: `cd5b6cccb643dde834336da730c3b1b3900e0f79`.
- No deployment, merge, database migration/write, provider move, or Master change has been performed.
- The architecture contract now defines the Concierge as the independent brain and the website as a connected client branch. The current `app.py` still serves both API and website pages; the physical website split remains unfinished and is explicitly documented.
- The portability manifest now enumerates 109 critical runtime modules/assets plus knowledge roots, website assets, deployment adapters and legacy compatibility modules. A complete Git checkout remains the canonical source package.
- Clone database access fails closed until Clone identity and `GREENCO_CLONE_MATRIX_ISOLATED=true` are explicit. Matrix mutation additionally requires `GREENCO_MATRIX_OWNER=clone`. The flag is an owner attestation, not independent database proof.
- Registry, work-order, Evolver, Matrix, Librarian and database diagnostic paths have isolation guards. Clone Control can create an advisory route and record it locally; actual work-order persistence/dispatch remains blocked until isolation.
- The internal JSONL progress ledger is active as a code path, with secret redaction, hash-chain verification, export, and owner-protected API. All 15 Clone agent/support operating-log streams are initialized through this ledger before database isolation. Current default storage is container-local.
- Ledger durability requires both `GREENCO_STORAGE_PERSISTENT=true` and `GREENCO_STORAGE_PERSISTENCE_VERIFIED=true`; the latter must follow a successful write/restart/read-back test. Neither has been verified on the running Clone.
- The shared language service now loads 36 profiles (29 human-language, 7 technical) into memory and registers the 11 Clone communication agents. Agents can read their language profile and bounded sections of English Language Volume 1 through the internal communication helper and protected API/MCP bridge. Packages remain drafts; no rollout/installation or Matrix persistence is claimed.
- Dictionary/source pointers for Webster, Wiktionary, Green's Dictionary of Slang, Merriam-Webster, OED, Cambridge and a future KJV reference are link-only with rights review pending. No external dictionary content has been copied.
- Browser-native speech input/output remains optional with typed fallback. Browser/device acceptance is not complete. Model-assisted writing remains gated by per-request provider-processing and model-cost approval.
- GitHub Actions for code head `cd5b6cccb643dde834336da730c3b1b3900e0f79` were pending when last checked; earlier runs were cancelled by subsequent commits. No passing CI result is established.

## Open items — do not mark complete prematurely
- [ ] Obtain passing automated security, regression and browser-smoke workflows for the latest integration head; current runs were queued/pending.
- [~] Internal progress ledger and protected read/export/verify API implemented in source; actual running-Clone integration and persistence remain unverified.
- [~] Portable Clone identity and Master override implemented; full repository-wide service-ID assumption scan remains open.
- [~] Database access gates added to registry, work orders, Evolver, Matrix, Librarian and diagnostic paths; independently prove the actual database is Clone-only before enabling the gate.
- [ ] Configure a Clone-owned persistent mount, write the internal ledger, restart/replace the runtime, read it back, verify its hash chain, and only then set the persistence-verification flag.
- [~] Shared in-memory language catalog loaded for 11 agents; English volume can be read locally in bounded sections. Matrix indexing, retrieval quality and agent acknowledgements remain unverified.
- [~] Dictionary and future KJV source pointers registered link-only; complete rights/provenance review before any content ingestion.
- [ ] Run the owner-approved read-only database acceptance test after isolation proof; do not run DDL, writes or migrations before then.
- [ ] Complete per-agent competency tests for all 11 Clone agents, including language-context reading, plain-language reporting, writing workflow, and individual operating-log verification.
- [ ] Test speech on iOS Safari, desktop Safari, Chrome and Firefox: microphone permission, transcription review-before-send, TTS, failure handling and typed fallback.
- [ ] Separate the website client into its own host/service and verify it communicates with the Clone only through the documented API on a clean host.
- [ ] Reconcile remaining PR #162/base overlaps file-by-file; preserve original branches and avoid blind merge/rebase.
- [ ] Complete export/restore on a clean provider using the full repository checkout, Matrix snapshot, internal logs, configuration templates and secure credential transfer.
- [ ] Deploy only to Clone after all gates pass and a rollback point is recorded.
- [ ] Keep Master suspended and untouched.

## Task-control standard
Every assignment follows: identify → investigate → plan → implement → test → verify → record/close. The task owner must record the exact evidence, timestamp, affected component, result and any blocker in the Clone internal ledger. A branch, file, provider dashboard status, or component self-report alone is not proof of completion.
