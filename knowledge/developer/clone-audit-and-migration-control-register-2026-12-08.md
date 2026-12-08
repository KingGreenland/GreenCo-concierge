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

## Open items — do not mark complete prematurely
- [ ] Confirm this ledger branch's automated tests pass, including migrated-host identity and Master override tests.
- [~] Added a machine-readable portability manifest, read-only package audit and owner-protected `/api/clone-interface/portability` endpoint; automated endpoint and package-audit tests are pending.
- [~] Implemented an HTTPS + Clone-bearer-token protected in-program summary/events/verify/export API at `/api/clone-interface/internal-progress`; route and runtime acceptance tests are still pending.
- [ ] Confirm persistent storage for the ledger or establish a verified owner-controlled export before host migration.
- [~] Matrix write ownership was moved to the portable Clone identity plus explicit `GREENCO_MATRIX_OWNER=clone`; unit tests were added for migrated-host identity and Master override. Full runtime/database acceptance remains blocked by unproven database isolation.
- [ ] Complete a repository-wide scan for remaining provider/service-ID assumptions in all Clone agents and workers before moving hosts.
- [ ] Prove Clone database identity is isolated from Master. Both services had database URL keys and only one managed database was visible in the reviewed workspace; identity was not proven. No DB query/write/migration is authorized until isolation is demonstrated.
- [ ] Reconcile the language-writing branch, English Volume 1 branch and language AI foundation branch without losing content or source provenance.
- [ ] Check the language volume for source rights, licensing, attribution, duplicate material and quality before indexing.
- [ ] Verify the language catalog loader and resource adapter actually load from the Matrix, not just from in-memory constants.
- [ ] Confirm exact Clone-owned agent roster and remove/replace Master-bound identities only after tracing their dependencies. Strict Clone-only runtime acceptance has not passed.
- [ ] Run unit/regression tests, Matrix retrieval tests, and individual agent competency tests on the consolidated candidate.
- [ ] Test speech on iOS Safari, desktop Safari, Chrome and Firefox: microphone permission, transcription review-before-send, TTS, failure handling and typed fallback.
- [ ] Deploy only to Clone after all gates pass and the migration/rollback plan is verified.
- [ ] Keep Master suspended and untouched.

## Task-control standard
Every assignment follows: identify → investigate → plan → implement → test → verify → record/close. The task owner must record the exact evidence, timestamp, affected component, result and any blocker in the Clone internal ledger. A branch, file, provider dashboard status, or component self-report alone is not proof of completion.
