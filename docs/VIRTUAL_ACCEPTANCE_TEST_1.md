# GreenCo Virtual Acceptance Test 1.0

**Status:** IN PROGRESS — BASELINE BROWSER PASS, FULL PROGRAM NOT YET ACCEPTED  
**Test branch:** `feature/virtual-acceptance-test-1`  
**Source baseline:** `f7b4b74a95e3b0d435d6690b34fe4c3800b9f662`  
**Latest test-only head:** `2d672447d6b41699e18f2404f1ab68c6d22f9e47`  
**Environment:** GitHub Actions disposable runner; local application; no production data or credentials  
**Safety:** No live payments, payouts, investment trades, email delivery, paid model calls, or industrial/plant control.

## 1. Acceptance rules

Every visible page, navigation link, button, form, and API-backed feature receives an individual test record. Each record must include:
- Test ID, page/feature, representative simulated job, expected behavior and actual result.
- HTTP/API result, persistence/retrieval evidence, permissions and isolation result.
- Timing or resource observations where measurable.
- Failure details, repair reference, retest result, and evidence/run ID.

Statuses:
- **PASS:** behavior executed and independently asserted.
- **FAIL:** behavior executed and did not meet acceptance criteria.
- **BLOCKED:** cannot safely or credibly execute because a dependency, credential, service, test fixture, or implementation is missing.
- **NOT IMPLEMENTED:** no functioning behavior exists to test.
- **NOT RUN:** test has not yet been executed.

A page returning HTTP 200 is not proof that its controls or business workflow work. A demonstration, preview, policy module, or planned capability is not counted as an operational service.

## 2. Baseline results already verified

### 2.1 Integrated-source automated checks

Source commit: `f7b4b74a95e3b0d435d6690b34fe4c3800b9f662`

| Check | Result | Evidence |
|---|---|---|
| Python compile and regression suite | PASS | GitHub Actions run 47375091771 |
| Browser smoke suite | PASS | GitHub Actions run 47375091781 |
| CodeQL security analysis | PASS | GitHub Actions run 47375091773 |

The regression workflow compiled the Python modules and ran `python -m unittest discover -s tests -v`. The browser workflow started a local application and ran the Playwright suite.

### 2.2 Individual browser smoke scenarios

Browser job: 145187966494  
Workflow run: 47375091781  
Result: **11 tests passed in 8.960 seconds**.

| Test ID | Scenario | Result |
|---|---|---|
| WEB-001 | Homepage renders and primary navigation contains expected destinations | PASS |
| WEB-002 | Public routes: /, /products, /business-operations, /member, /game-creator, /advanced-bidding, /privacy, /terms, /greenmail, /programs, /creator-studio, /extensions | PASS |
| WEB-003 | Low-memory phone extension experience and local note save | PASS |
| WEB-004 | High-memory phone extension options and controls | PASS |
| WEB-005 | Program Studio blocks external source generation until explicit processing consent | PASS |
| WEB-006 | Homepage mobile viewport has no horizontal overflow | PASS |
| WEB-007 | Health and status endpoints return expected JSON structure | PASS |
| WEB-008 | Phone viewport layout at 320, 360, 375, 390 and 430 pixels | PASS |
| WEB-009 | Concierge widget opens, fits a small phone, minimizes and responds to a sample message | PASS |
| WEB-010 | Initial mobile page payload remains within configured resource limits | PASS |
| WEB-011 | Concierge shows a recoverable message when the browser connection is interrupted | PASS |

Performance observation: the 11 browser tests completed in 8.960 seconds in the GitHub-hosted runner. This is test-suite runtime, not a production latency or load benchmark.

### 2.3 Capability status observed during isolated smoke test

The app reported HTTP health status `ok` and `ready: true`; however, its status payload also reported:
- Database disconnected.
- Artifact scanner not configured and unreachable; upload scanning remains fail-closed.
- Model provider and isolated sandbox not configured.
- Authentication and persistent storage unavailable in that runner.
- AI Concierge runtime, task management, payments, transaction billing and provider webhooks disabled.
- Program planning and Creator planning/parametric OpenSCAD starter export available.
- Program code generation, execution and deployment disabled.
- CAD adapters, vision model, workflow connectors, industrial read connectors and live plant control disabled.
- IP release gate and independent IP reviewer inactive.
- All listed payment methods disabled.

These are not automatically defects in an intentionally unconfigured test runner. They are **BLOCKED / NOT IMPLEMENTED** for the corresponding end-to-end acceptance tests until a dedicated test dependency or implementation is available. Do not enable production credentials or paid services to make a test pass.

### 2.4 Member/account acceptance — first isolated database run

Test-only branch head: `3a4601f93105a57513dc824b4a86e975302c51aa`  
Workflow run: `47380027920` — **PASS**  
Job: `145205313345`  
Environment: disposable PostgreSQL 16 service, fresh synthetic test accounts, local application, browser requests restricted to the local app, AI/payment/trading/intake/plant-control integrations disabled.  
Result: **1 end-to-end Playwright scenario passed.**

| Test ID | Scenario | Result |
|---|---|---|
| MEM-001 | Register synthetic member A; obtain distinct user and concierge IDs | PASS |
| MEM-002 | Save member A's personalization preferences and retrieve them | PASS |
| MEM-003 | Register synthetic member B and prove user/concierge IDs differ from A | PASS |
| MEM-004 | Prove member B profile/preferences do not inherit member A's settings | PASS |
| MEM-005 | Verify member A remains isolated in its own browser session | PASS |
| MEM-006 | Logout member A and verify the old session receives HTTP 401 | PASS |
| MEM-007 | Re-login member A and verify authenticated profile access returns | PASS |
| MEM-008 | Delete both synthetic accounts and verify sessions become unauthorized | PASS |

**Defect found and repaired:** free-license creation used the database cursor returned by the INSERT statement as though it were the returned license row. Registration therefore failed with HTTP 503. The test branch now calls `.fetchone()` on the RETURNING result in `member_commercial.py`. The same disposable-database scenario passed after the repair. This fix remains isolated on the test branch pending full review and later integration.

Scope limits: password-reset/recovery email, passkeys, biometric enrollment, trusted-device challenge delivery and actual external identity providers were not exercised; they remain BLOCKED or NOT RUN. The single scenario does not certify every member/account control or production authentication readiness.

### 2.5 Member backup-code recovery acceptance

Test-only head: `816d7d66673909b31b3bd7235df43087ffe76842`  
Workflow run: `47380481440` · Job: `145206925192`  
Result: **PASS — 1 end-to-end scenario in 6.334 seconds**.

The isolated two-member scenario also passed:
- Generate ten one-time recovery codes after current-password verification.
- Recover the synthetic member account using one code.
- Confirm the old authenticated session is invalidated.
- Confirm reuse of the consumed recovery code is rejected (HTTP 400).
- Sign in with the recovered password and confirm access is restored.

Temporary diagnostic traceback logging was removed before this passing run.

### 2.6 Member project workspace implementation

The isolated acceptance branch adds a member-owned project workspace module and authenticated API routes:
- Create, list and retrieve project briefs under the signed-in member ID.
- Update title, description, category and tags; delete only under the owning member ID.
- Record project lifecycle events and enforce allowed status transitions.
- Require explicit member approval before moving to `approved` or `delivered`.
- Require the member license to include `workspace.read` or `workspace.write`.
- Provide a member-facing UI to create, refresh, edit, advance, inspect activity and delete projects.
- No model execution, code execution, external connectors, payments or deployment are enabled by this project module.

PostgreSQL integration tests cover schema initialization under concurrency, persistence, cross-member denial, update/delete ownership, event history, status transitions and approval gates. Browser acceptance scenarios cover two-member isolation and the project API lifecycle; a separate UI scenario covers create, edit and refresh through the member page.

**Status:** project API, UI and test code are committed to the isolated branch. The current revision's acceptance runs have been created but remain queued; project tests are **NOT YET PASS**. Do not merge this branch until the project-specific tests complete successfully and all discovered failures are repaired and retested.

### 2.7 Workflow verification and revision boundaries

Previously verified head `816d7d66673909b31b3bd7235df43087ffe76842`:
- Python compile and regression suite: **PASS — 543 tests in 3.318 seconds** (run `47380482511`).
- Browser smoke suite: **PASS — 11 tests in 9.739 seconds** (run `47380481528`).
- Disposable PostgreSQL member acceptance: **PASS — 1 end-to-end scenario in 6.334 seconds**, including backup-code recovery (run `47380481440`).
- CodeQL security analysis: **PASS** (run `47380481588`).

The project API, project UI and expanded project tests were added after that passing head. On current head `ff01a1887e3e0b18829bbe0d78d7750ac15af609`, the four GitHub Actions runs are queued:
- Regression tests: run `47382191568`.
- Browser smoke: run `47382191498`.
- CodeQL: run `47382191613`.
- Disposable PostgreSQL member acceptance: run `47382191716`.

No result is claimed for these queued runs. The earlier passing results do not validate code added afterward. CodeQL success on the earlier revision does not mean all security risks are eliminated.

## 3. Program-wide test queue

Run one group at a time. Within each group, test each route/control/action separately and attach evidence.

| Group | Test scope | Status |
|---|---|---|
| A | Homepage, public navigation, page links, responsive layouts, legal disclosures | PARTIAL PASS — browser smoke only |
| B | Concierge launcher, widget, message lifecycle, conversation continuity, interruption recovery | PARTIAL PASS — one simulated conversation and offline recovery |
| C | Member registration, login/logout, backup-code recovery, passkeys, identity, devices, account deletion | PARTIAL PASS — registration, identity, backup-code recovery, session revocation, login/logout and deletion passed; passkeys and device lifecycle remain untested |
| D | Member preferences, profile, personalization, privacy and tenant isolation | PARTIAL PASS — preference persistence and two-member isolation passed; broader privacy/profile controls not run |
| E | Project/workspace creation, read/update/delete, job state, assignment and history | IMPLEMENTED ON TEST BRANCH; CI PENDING — CRUD, tenant isolation, workflow approvals and event history test scenarios added; assignment/job scheduling not yet tested |
| F | File intake, image/media upload, scan/quarantine, download, artifact versioning and recovery | NOT RUN |
| G | Program Studio: planning, consent, generation gates, artifact creation, tests, cancellation and sandbox failure | PARTIAL — consent gate smoke only |
| H | Creator Studio: plain-language plan, visual/spec input, OpenSCAD export, CAD/workflow adapters | NOT RUN |
| I | Game Creator, platform catalog, estimate, quote, bidding, release and commission preview | NOT RUN |
| J | Business Operations, vendor network, business projects and business-matrix federation | NOT RUN |
| K | Email/Greenmail, complaint reporting, emergency profile/call workflows and notifications | NOT RUN |
| L | IP clearance, security reviewer, product registration, agreements and release approvals | NOT RUN |
| M | Revenue share, billing ledger, payment methods, webhook signatures, refunds and reconciliation | SIMULATION ONLY / NOT RUN |
| N | Investment research, paper trading, risk controls, portfolio reporting and agent governance | SIMULATION ONLY / NOT RUN |
| O | Admin authentication, authorization, audit logs, access grants and revocation | NOT RUN |
| P | Guard/anti-malware, integrity monitoring, backup, restore, rollback and incident handling | NOT RUN |
| Q | Performance, concurrency, queue retry, rate limiting, soak and resilience testing | NOT RUN |
| R | Release branch parity, deployment, live health, database and backup verification | BLOCKED — no production changes authorized |

## 4. Repository and release-branch discrepancy

The integrated test baseline is on `feature/member-billing-licensing-ledger`. A GitHub compare against the repository default branch `main` reported a diverged history: integration branch 675 commits ahead and 7 behind, with 178 changed files in the comparison response.

This is a release-management risk. Do not merge the integration branch wholesale into `main`, and do not deploy it, until the histories and feature dependencies are reconciled and a release candidate is selected. Several open feature pull requests target intermediate feature branches rather than the integration branch or `main`.

## 5. Next execution gates

1. Establish a reproducible isolated browser acceptance harness on the exact integration baseline, with disposable PostgreSQL and blocked outbound network.
2. Execute Groups A and B in expanded per-control form; retain individual results rather than relying on a route-level smoke test.
3. Execute member/account/workspace workflows using disposable users and database fixtures; prove cross-member access is denied.
4. Execute file/security/recovery workflows using benign test files and quarantined malware test fixtures only; no live customer files.
5. Execute creation, CAD, bidding, finance and investment features with mocked providers and simulated data.
6. Execute admin and IP release controls with negative authorization cases.
7. Run load, interruption, retry and restore drills in disposable environments.
8. Re-run the complete suite after each repair and on the final release candidate.

## 6. Release restrictions

- No production deployment or production database mutation.
- No real payments, payouts, investment trades, external emails, provider spend or customer data.
- No live plant/equipment/controller writes.
- No broad external network access for sandboxes.
- No feature may be marked PASS solely because its page renders or its policy module exists.
- The user's existing $300 initial capital ceiling and explicit-approval requirement remain in force.

### 2.8 Latest member workspace revision — CI queued

Latest branch head: `b85be3cdc5ddf03927761bf3471ae9a3daf44595`.

The project workspace UI and browser assertions were further refined to:
- Wait for the asynchronous empty state and activity-history rendering.
- Exercise create, edit, refresh, status transition, activity history and delete through the member-facing page.
- Check the one-time recovery-code reuse rule separately from the HTTP rate-limit response.
- Correct the lifecycle event assertion to require at least the ten expected creation/transition events.

GitHub Actions runs associated with this exact head were created but remained queued when this report was updated:
- Regression tests: `47383704317` (pull request) / `47383697310` (push).
- Browser smoke: `47383704035` (pull request) / `47383697524` (push).
- Disposable member acceptance: `47383704018` (pull request) / `47383697170` (push).
- CodeQL: `47383704129` (pull request) / `47383697340` (push).

These queued runs provide no pass/fail evidence. Do not treat the workspace UI/API acceptance as passed on this head until the disposable member acceptance run completes successfully. The separate verification branch's older smoke/regression results do not substitute for this exact revision.

### 2.9 Member identity test fixture review

A source review of the member identity/preferences/recovery acceptance test found a cleanup reference to an undefined `context_anon` variable. That test creates only member contexts A and B, so the test's `finally` block could raise an unrelated `UnboundLocalError` after its assertions. The cleanup now closes only the contexts actually created by that scenario.

This is a test-harness repair, not a product behavior change. It was committed at head `79196958b28cfdf5ef3d0da33c76d430517e0772`. The regression, disposable member acceptance and CodeQL runs for this head were queued when inspected; no new pass is claimed. The browser smoke workflow did not appear in the push run list for this commit, so the previous browser result remains the only smoke evidence until a run is triggered on a later applicable event.

### 2.10 Project brief validation hardening

Source review found that the project description validator's whitespace allowlist was double-escaped, rejecting normal line breaks and tabs. It also did not reject ASCII DEL (0x7F). The validator now accepts newline, tab and carriage return while rejecting DEL and other disallowed control characters. Three database-independent regression tests were added for allowed formatting, prohibited control characters and the description length limit.

Code commits:
- Validator repair: `17217bf981e99d93147f1dedc33acc23e4bde6b7` and `724956168ae17365afdd857fb6289fcadf447f23`.
- Validation tests: `d1f2ad47448fe3c0836e646253d717bd89ad8484`.

These changes have not yet been verified by an executing CI run.

### 2.11 File security and recovery baseline review

- Artifact intake uses metadata/type checks, file size limits, path/active-content filename rejection, SHA-256 integrity metadata and ClamAV INSTREAM scanning.
- Scanner absence, timeout, invalid response or detection fails closed. The isolated health baseline reported ClamAV unconfigured/unreachable; therefore uploads requiring this scanner remain **BLOCKED** rather than being accepted without scanning.
- Existing artifact-security and complaint-evidence unit tests cover clean scan, malware detection, scanner outage, invalid content signatures, path traversal and evidence size/type constraints. They do not prove a production scanner is configured or that a complete customer file lifecycle is operational.
- PostgreSQL backup tests currently mock dump/restore subprocesses and validate encryption, tamper detection, non-production confirmation and no-clean restore behavior. They are not a real disposable-database restore drill. Group P therefore remains **NOT ACCEPTED** pending an isolated end-to-end backup, restore and data-integrity exercise.

### 2.12 Latest CI state

Latest code head: `724956168ae17365afdd857fb6289fcadf447f23`. Regression, browser smoke, disposable member acceptance and CodeQL workflows were created for this head and were queued at the time of inspection. No results are claimed until those jobs complete.

### 2.13 Member profile and preference isolation acceptance expansion

Expanded the disposable PostgreSQL + browser acceptance scenario to:
- Save different personalization and conversation preferences for two synthetic member accounts.
- Confirm each account continues to read its own preference values after both accounts have been updated.
- Reject emergency-profile storage when explicit consent is false.
- Save synthetic emergency information with explicit consent, verify it appears only in the owning member's profile, and delete it.
- Confirm the other member cannot see the first member's emergency information.

The workflow creates a disposable Fernet encryption key and disposable PostgreSQL database for these scenarios. No real member information, emergency services, external identity providers or production database are used. These scenarios are added to the test suite but are **not accepted until the current workflow run passes**.

### 2.14 Malformed preference enum handling

A malformed preference value such as a list or object previously could raise an uncaught `TypeError` during enum membership checking. At the API boundary this could be reported as a generic service failure rather than a controlled invalid-input response. Validation now requires enum values to be strings before checking the allowed set. A regression test covers null, integer, boolean, list and object values.

Code commits:
- Member isolation and emergency consent acceptance expansion: `20b5915f5afbcf9353344d36a923b636db580195`.
- Enum validation correction: `06e8c43d9e0448671d6bedc0f678f9e30e6cccef`.
- Enum malformed-value regression test: `2e9afd291c3e3a50678f65074a6d8c3f05fe4e08`.

All workflows on the latest test commit were queued at inspection. No pass is claimed yet.

### 2.15 Preference API negative-path acceptance

Extended the disposable two-member scenario to submit a malformed preference enum (an array where a string is required). The API is expected to return HTTP 400 and leave the member's previously saved preferences unchanged. This verifies the controlled validation behavior at the HTTP boundary, not only in the validator unit test.

Test commit: `987440c0a9b458c8f0a032a0d483cd751a41bacb`. Latest test revision is awaiting GitHub Actions; no execution result is claimed.

### 2.16 Recovery archive parser hardening

A source review found that an encrypted archive with a non-object JSON manifest could raise an unhandled attribute error. The parser now rejects this shape with a controlled recovery error. Recovery state serialization also rejects NaN and positive or negative infinity. Two regression tests cover the malformed manifest and all three non-finite numeric forms.

Code commits:
- Parser correction: `5a3070504167be9f13cfc7a8baf1bc5eb685e631`.
- Regression tests: `784096c8782fedde352a2a628f22dae1e7553dbd`.

### 2.17 General member artifact lifecycle finding

The branch contains a fail-closed malware-scanning and integrity helper, plus complaint-evidence integration. It does not contain a general member artifact upload/list/download/version/delete API or persistent member-owned artifact repository. Recovery export also excludes project files and generated artifacts. Group F is therefore **NOT IMPLEMENTED** for general member files. Complaint evidence is a narrower separate capability.

A future general file service requires member-scoped persistence, scan-before-store, bounded downloads, immutable hash/version records, authorization, quarantine/rejection handling and retention/recovery behavior. Scanner unavailability must continue to block file acceptance.

### 2.18 Recovery rate-limit assertion correction

Final review of the expanded member acceptance scenario found its consumed recovery-code reuse assertion expected HTTP 400, although the shared synthetic loopback client is intentionally rate-limited and the endpoint returns HTTP 429 at that point. The assertion now expects 429; the underlying one-time recovery-code consumer is still independently checked to reject reuse. This is a test expectation correction, not a relaxation of recovery security.

Commit: `d1c84a581f696d98897244381c1cc3bb6db703fb`. Current workflow verification remains pending.

### 2.19 Recovery archive duplicate-entry rejection

The archive parser now requires exactly two entries, one manifest and one state file. Previously, a ZIP containing duplicate names could pass the set-based allowlist. Duplicate entries are now rejected, with a regression test constructing a correctly encrypted duplicate-entry archive.

Code commits:
- Parser change: `ef1627923fed17f7b970f422848e9998745851ac`.
- Regression test: `ecead7f14cbc6a2c2bc808f5b2eb466b9a4e5eb1`.

This is static/source-level hardening pending execution by the latest CI run.

### 2.20 Member file lifecycle implementation — Group F

Added a general member-owned artifact service and member-page controls on the isolated acceptance branch.

**Implementation**
- New `member_artifacts.py` persists immutable file versions in PostgreSQL under the authenticated member UUID.
- A dedicated `MEMBER_ARTIFACT_ENCRYPTION_KEY` is required. File bytes are Fernet-encrypted before database persistence; no fallback plaintext mode exists.
- Uploads are limited to 10 MiB and PDF, JPEG, PNG, GIF, WebP, UTF-8 text or RFC 822 email. Unclassified binary content is rejected.
- Filename/path validation, declared-type/content signature checks and ClamAV INSTREAM scanning run before storage. Scanner outage, invalid response or malware detection blocks persistence.
- Each accepted upload receives a UUID, SHA-256 digest, clean scan status, creation time and per-filename version number. Version assignment is serialized per member and normalized filename.
- Listing, download, version deletion and upload are scoped to the signed-in member. The API also enforces the existing `workspace.read` / `workspace.write` license permissions and same-origin request checks.
- Downloads re-decrypt and verify byte length and SHA-256 before returning bytes. Files are never rendered inline or executed.
- Added member-page upload, refresh/list, download and per-version deletion controls. Uploads show a clear rejection if the scanner or encryption dependency is unavailable.
- Health capabilities now expose `member_artifact_storage` only when PostgreSQL, the dedicated encryption key and a reachable scanner are all present.

**Acceptance coverage added**
- PostgreSQL integration tests: encrypted-at-rest check, version increments, owner isolation, scanner outage with no persistence, missing-key rejection, ciphertext tamper detection and deletion of one version without deleting another.
- Browser/API acceptance: unauthenticated denial; two synthetic member accounts; upload two versions; private listing; download content equality; cross-member read/delete denial; owner deletion; and deterministic EICAR test-pattern rejection with no stored infected record.
- Browser UI acceptance: upload through the member page, verify the file appears, download it, and delete the selected version.
- Pure input tests: valid base64, malformed/empty/non-text base64, payload size boundary and UUID validation.

**Important test limitation:** browser acceptance uses a local protocol-compatible ClamAV test fixture that responds to PING and INSTREAM and flags the deterministic EICAR test marker. This validates application wiring and fail-closed handling; it is not a real antivirus engine and does not establish production scanner effectiveness. Production uploads remain blocked until a genuine ClamAV service is configured and monitored. The existing scanner unit tests separately cover protocol handling and scanner outage/failure responses.

**Not yet accepted:** these new tests and routes require execution on the latest commit. No production scanner, encryption secret, database or customer file store has been configured. Recovery archives still do not include member artifacts; backup/restore acceptance remains a separate Group P requirement.

**Additional storage safeguards:** member storage is capped at 100 retained file versions and 100 MiB total, with a 100-version cap per normalized filename. A per-member PostgreSQL advisory lock serializes quota and version allocation across concurrent uploads. Upload and deletion audit events are written transactionally to a tenant-scoped audit table; account deletion cascades the member's artifact records and audit history. Regression coverage includes quota enforcement and upload/deletion audit entries.

The member artifact encryption key is a separate required secret. It must be backed up and rotated under an approved key-management procedure; losing it makes stored files unrecoverable. No production key has been created or installed.

### 2.21 Program Studio and isolated execution review — Group G

Source review and defensive input hardening completed; end-to-end acceptance remains pending.

**Implemented and observed**
- `/api/programs/plan` produces a review-only plan without model calls or code execution. It remains available without provider configuration.
- Program briefs are size-bounded, categorized, screened for a limited set of explicitly malicious patterns, and produce required approval phases. The screen is only an initial filter, not a comprehensive safety classifier.
- `/api/programs/generate` is owner-authenticated and rate-limited. It requires explicit external-processing consent, only permits public/non-sensitive briefs to the external model, and requires provider credentials plus the owner-controlled `MODEL_USAGE_ENABLED=true` flag.
- Added a separate per-request `model_usage_cost_approved=true` gate. External provider processing consent and spending consent are distinct; no model call should occur without both.
- Generated source is stored as an owner-email-scoped artifact with SHA-256 validation and 30-day expiry. The route returns it for review and does not execute or deploy it.
- `/api/programs/artifacts/test` requires owner authentication, an explicit per-run user approval and an existing owner-owned Python artifact.
- The Render sandbox runner is disabled by default; requires the SDK, API key, workspace ID, explicitly selected sandbox group and owner enablement. It applies deny-all network egress, does not forward the Render API key to the guest, limits source to 100 KB, command runtime to 15 seconds, sandbox lifetime to 60 seconds, output to 64 KB, and attempts termination on all execution paths.
- Sandbox results are stored with owner-scoped run records. Deployment remains disabled.

**Defects corrected**
- Program category and data-sensitivity validation now reject non-string and unhashable values with controlled request errors.
- Program descriptions and list fields reject unsupported control characters.
- Model source language validation now rejects non-string/unhashable values cleanly.
- Removed a duplicate `store: false` JSON request key.
- Sandbox input now converts invalid Unicode into a controlled validation error before provisioning.

**Tests added/expanded**
- Program planning tests cover invalid category/sensitivity types and control characters.
- Model gateway tests cover language validation and separate data-processing and cost approvals.
- Sandbox tests cover invalid Unicode, deny-all egress, source size limits, run cleanup and failure cleanup.

**Not accepted / blockers**
- Tests mock the model provider and Render SDK. No live model-provider request or Render Sandbox was made; no paid usage or external sandbox was started.
- Program source text is currently stored in the `program_artifacts.source_text` database column without application-level encryption. This is a source/IP confidentiality gap to address before storing customer-confidential source.
- Program artifacts and sandbox execution are currently scoped to the administrator's email session, not the individual member UUID and member license permissions. This is not yet the intended per-member Concierge workspace.
- The Program Studio page currently exposes planning, not a complete member-facing generation/review/test workflow.
- The limited malicious-request regex is not a complete security review; generated source must remain untrusted and must not execute automatically.

Group G remains **IN PROGRESS / NOT ACCEPTED** until the latest regression, browser, disposable database and CodeQL checks pass, and the source encryption/member ownership gaps are resolved or explicitly excluded from the release scope.

### 2.22 Creator Studio and adapter catalog review — Group H

**Verified by source review and new test coverage; latest CI execution pending.**

- Creator planning and OpenSCAD starter generation are authenticated to a signed-in member and gated by the member's `creator.plan` / `creator.artifact` license permissions.
- Creator Studio's visual reference input is a local browser preview only. It sends filename and MIME metadata, not image bytes. There is no connected vision provider or image-to-CAD interpretation.
- The only connected CAD output is a simple parameterized OpenSCAD box/cylinder source file. It is a starter model, not a certified drawing or manufacturing-ready design.
- AutoCAD, FreeCAD, Fusion, SOLIDWORKS, browser automation, workflow connectors and industrial read connectors remain catalogued/planned, not connected.
- Industrial writes, program download to PLC, start/stop/reset and setpoint actions remain blocked regardless of owner approval. No live plant connection or actuation is available.
- Creator learning signals are in-process aggregate counters only, require explicit opt-in and do not train a model or persist durable learning.

**Hardening completed**
- Creator titles/descriptions/metadata and list fields reject prohibited control characters.
- Visual references require a safe filename and an explicit allowlisted JPEG/PNG/GIF/WebP/PDF MIME type; SVG and path-bearing filenames are rejected.
- OpenSCAD filenames now fall back to a safe default when a title contains no ASCII filename characters.
- Industrial adapter operation values must be strings and owner authorization must be the literal boolean `true`, not a truthy string.

**New acceptance coverage**
- Browser scenario: unauthenticated Creator plan request is denied; a synthetic member creates a plan, generates a parameterized OpenSCAD model and downloads the resulting file.
- Unit tests cover Creator control-character validation, safe visual-reference metadata, non-ASCII title filename handling and malformed industrial operation/approval values.

Group H remains **IN PROGRESS** until the latest tests pass. Image interpretation, actual file upload for visual references, native CAD automation, browser automation, industrial read-only connectors, PLC project retrieval and live plant control remain **NOT IMPLEMENTED / BLOCKED**. Live plant writes remain prohibited.

### 2.23 Game Creator, market estimates, release gates and bidding — Group I

**Source review, input hardening and browser scenario added; current CI execution pending.**

- Game Creator produces a structured planning document and an indicative market/porting estimate for selected targets. The platform catalog covers web, PC, mobile, console, VR and legacy targets. Catalog entries do not imply GreenCo partner status, SDK access, trademark rights or certification.
- The only downloadable game artifact is a deterministic HTML5 collect-the-stars starter template. It is not model-generated game logic or a native build for the selected console/mobile/PC target.
- Multi-platform estimate distinguishes production budget, per-platform adaptation, published third-party fees and excluded costs. It is planning-only and never charges or purchases anything.
- Release-readiness checks compare submitted evidence flags to common and platform-specific gates. Evidence is self-reported; even a complete checklist remains pending independent verification. Publishing and payment collection remain disabled.
- GreenCo's 5% commission calculator is a preview only. It requires settlement confirmation and calculates from settled receipts after sales tax, refunds and final chargebacks; platform/store and payment-processing fees are disclosed separately and not deducted from the commission base. It never collects or pays funds.
- Bidding supports event planning and advisory weighted bid ranking only. It does not verify bidders, accept live submissions, award contracts, sign agreements, purchase goods or move money.

**Hardening completed**
- Generated HTML5 prototype now escapes user-controlled game concepts before embedding them in a JavaScript string, preventing a concept containing a closing script tag from breaking out into executable markup.
- Game brief fields reject hidden control characters.
- Platform aliases and production/port budget categories reject malformed and unhashable values with controlled validation errors.
- Commission preview validates currency codes and bounds amount-string length/precision.
- Bidding plan text rejects hidden control characters; bid prices, scores and weights are bounded before float conversion to avoid overflow on extremely large integer inputs.

**Acceptance coverage**
- Existing regression tests cover game planning, HTML5 template generation, multi-platform estimates, release blockers, 5% settled-receipt commission calculation, bidding plans and advisory ranking.
- Added regression cases cover script-tag injection, malformed platform/budget values, invalid commission currency/oversized amounts, extreme bid numbers/weights and hidden control characters.
- Added browser acceptance scenario selects web plus Windows/Steam, verifies the multi-platform estimate and no-automatic-charge policy, then downloads the HTML5 starter.

Group I remains **IN PROGRESS** until regression/browser/CodeQL checks pass. Native engine code generation, asset generation, builds, platform SDK adapters, live marketplaces, publishing, commission collection, live bid intake, bidder identity verification, awards and payment/escrow remain **NOT IMPLEMENTED / DISABLED**.

### 2.24 Business Operations, tenant matrices and federated Concierge — Group J

**Source review, defensive fixes and synthetic browser acceptance coverage added; current CI execution pending.**

- Business project intake validates the brief, rejects likely credentials, prepares a deterministic review plan and stores projects under the authenticated member's business workspace. It does not execute code, authorize spending or deploy changes.
- Company matrices are persisted per business UUID. The creator is the initial owner; only owners/admins may change company name, local Concierge display name or Plant Automation matching preference. Operator/billing roles cannot change company settings.
- Plant Automation and opportunity matching are coupled settings. Even when enabled, they only support demand matching/planning. Automatic material purchase and machine dispatch remain disabled, with human acceptance and separate purchase approval required.
- Federation contracts bind a named business Concierge to one company UUID and permit only allow-listed handoff types and bounded text. No machine commands or payment instructions are included in transport messages.
- Company credentials are shown once, stored as a SHA-256 verifier at the receiving business endpoint and signed per request using HMAC over timestamp, nonce, method, path and exact body. Nonce replay is rejected. HTTPS is required at the deployment edge.
- The central worker uses a durable PostgreSQL queue, idempotent message IDs, bounded retries, lease recovery and dead-letter state. It is disabled by default and only starts when `GREENCO_FEDERATION_WORKER_ENABLED=true`.
- Central outbound connector now disables ambient proxy settings, rejects redirects, resolves DNS at connection time, rejects any non-global IP result and connects to the resolved IP while retaining TLS hostname verification. This prevents a configured DNS name from redirecting the connection to loopback/private/link-local destinations.

**Defects corrected**
- Federation reply polling referenced a nonexistent `EnvironmentPeerConfigProvider`; it now defaults to the same database-backed approved peer registry as delivery.
- Malformed/unhashable message types, roles and handoff states now produce controlled validation errors rather than unhandled type errors.
- Company-admin approval and the company-approval-required flag must be literal booleans; truthy strings are rejected.
- Business project fields, company/Concierge names and federation text reject prohibited control characters.
- Business matrix creation now validates the member UUID before database writes.
- The central transport rejects malformed roles, message types and control characters.

**Acceptance coverage added**
- Disposable two-member browser scenario: member A submits a business project, creates a company matrix and enables opportunity matching; member B sees neither member A's projects nor company matrix and cannot retrieve its matrix ID.
- The browser scenario verifies that enabling Plant Automation still reports human acceptance required, automatic purchasing false and machine dispatch false.
- Unit tests cover federation polling's database-peer default, public DNS address filtering, connector message validation, business matrix identity and federation approval/type checks.

**Not accepted / blocked**
- No real company peer has been paired and no live cross-company message was sent. Worker delivery/reply tests use mock peers/connectors and the worker remains disabled by default.
- Actual production HTTPS edge configuration, peer DNS/certificate operations, secret-manager installation and remote peer security review remain outstanding.
- The company matrix is a persisted tenant foundation; the broader federated master-matrix hierarchy, durable AI agent coordination, and cross-company production/billing execution are not live.
- Plant Automation is planning/matching only. No PLC, HMI, SCADA, robot or machine connection is enabled.

Group J remains **IN PROGRESS** pending exact-head regression, browser, PostgreSQL and CodeQL results, plus real deployment-edge and peer-pairing acceptance before any live federation is enabled.

### 2.25 Greenmail, emergency handoff and complaint reporting — Group K

**Defensive validation, send-consent repair and browser scenarios added; current CI execution pending.**

**Greenmail / email**
- Greenmail address formatting and local draft composition are available. Mailbox provisioning, inbound mail, Microsoft 365 and other provider adapters are not connected. Domain ownership is not verified; the page explicitly describes addresses as previews.
- Outbound SMTP can operate only when trusted SMTP settings are configured. Every send requires a signed-in member, a recipient-specific `email_account` send grant, explicit per-message send confirmation and separate approval of any possible delivery cost.
- The UI now requires the grant ID and both confirmations, checks member sign-in and SMTP configuration, and resets confirmations after every attempt. The API passes both approval booleans to the service. The previous UI owner-only status did not match the member-grant API and could enable a send button without the required grant; that mismatch is corrected.
- SMTP uses STARTTLS, validates host/sender/port and requires SMTP username/password to be configured together. Status reports configured settings, not a successful live SMTP connection.

**Emergency profile / dispatcher handoff**
- Emergency profile values are encrypted by the member account storage layer, member-scoped, require explicit consent to save/use, and can be deleted by the owning member.
- The emergency page links to the device's normal `tel:911` dialer. It does not place calls in the background, contact dispatch, claim dispatch confirmation or transmit GPS coordinates to GreenCo.
- Device location is requested only after a human presses the location button. Coordinates are placed in the local dispatcher statement, marked approximate/client-reported and kept separate from the saved street address. No location POST or location history is created.
- Emergency profile validation now rejects hidden control characters. Dispatcher location timestamps must be timezone-aware ISO 8601 and are explicitly marked as client-reported/unverified.

**Complaint reporting**
- Public complaint intake remains disabled unless the owner explicitly enables it. When enabled, report fields, evidence content/metadata and audit details are encrypted before storage; evidence scanning is fail-closed.
- Reporter authority-disclosure consent is a strict boolean. An administrator can record a disclosure decision only when consent exists, but the action records a decision and does not transmit report data to an authority.
- Complaint text supports ordinary multiline descriptions while rejecting hidden controls. Incident type, currency code, status, audit actors and disclosure fields are type-checked. Evidence base64 size is bounded before decoding.

**Acceptance coverage added**
- Browser test checks Greenmail address preview, draft template and disabled sending when no provider is configured.
- Browser test signs in a synthetic member, saves an emergency profile, requests one-time device location, prepares dispatcher notes, verifies the `tel:911` link and confirms that no POST/call is made.
- Unit tests cover SMTP config and cost approval, email controls, emergency profile controls/timestamps, complaint incident/currency types, bounded evidence payloads and audit input validation.

**Not implemented / blocked**
- No hosted Greenmail mailbox, inbound email, external mail provider connection, SMS, push notification, automated notification service or phone-call integration is deployed.
- No emergency call is placed and no AI system diagnoses or dispatches. Humans must contact emergency services directly.
- Complaint intake/evidence storage remains disabled by default; no report is automatically sent to police, regulators or any third party.

Group K remains **IN PROGRESS** until exact-head regression, browser, PostgreSQL and CodeQL results pass and any configured provider is separately verified in an approved non-production environment.


## 2.14 Unified product candidate reconciliation — 2026-12-04

The unified candidate is now `integration/unified-product-acceptance`, head `22969c867833c6f1cec08b2d1a9f2b043f400ec6`, with draft review PR #81. It combines the incoming member identity/project/recovery work with the unified homepage/Concierge navigation and Program Studio asynchronous sandbox/cancellation implementation. The branch is reconciled with current `main` (zero commits behind) and GitHub reports the draft PR mergeable. It remains unmerged and undeployed.

The CI regression workflow was broadened from `tests/` only to repository-root plus package discovery using `python -m unittest discover -s . -p 'test_*.py' -v`, so root-level test modules are no longer silently excluded. All CI workflows are scoped to main/integration release lines and use per-workflow concurrency cancellation to supersede older queued runs.

Exact-head regression, browser smoke, disposable PostgreSQL member acceptance and CodeQL were queued/pending when this section was written. No exact-head pass is claimed. The prior baseline passes in Sections 2.1–2.5 remain valid only for their recorded commits. The current full program remains IN PROGRESS.


## 2.15 Final unified source audit — 2026-12-04

The active candidate is `integration/unified-product-acceptance`, tracked by draft PR #81. The current branch is reconciled with `main`; PR #81 is mergeable but remains draft, unmerged and undeployed.

The final source audit added the complete program inventory beyond the first website workspaces: central orchestrator, Business Matrix/federation, Open Discovery Initiative, social/science/news/jobs marketplace, health/wellness and critical-event detection, human connection, device command center, piggyback connectivity, signal finder, video evolution, avatar/voice, the long-range 12,000-acre recycling/manufacturing campus, and future funding/investment strategy systems. Their implementation/live boundaries are explicitly recorded in `MASTER_PRODUCT_INDEX.md`; source/specification presence is not acceptance.

The Program Studio browser polling code had a missing `sleep` helper and uninitialized active run ID. Both were corrected. A virtual Playwright test now mocks artifact generation, asynchronous status polling and cancellation, then asserts the cancellation endpoint is called and the run reaches a cancelled terminal state. Additional browser tests cover funding-category filters, a synthetic reference-FX response, planning-only bidding, and local SHA-256 file hashing.

The regression workflow uses the curated `tests/` package. Active root-level suites are mirrored under `tests/`; the obsolete root `test_app.py` is intentionally excluded in favor of `tests/test_app.py`. Stale workflow runs are superseded through concurrency cancellation. Exact-head regression, browser smoke, disposable PostgreSQL member acceptance and CodeQL remain queued/pending. No current exact-head pass is claimed. The current release remains IN PROGRESS.


### 2.26 IP clearance and independent preliminary review — Group L

**Validation hardening and test-discovery repair added; current CI execution pending.**

- Product IP clearance cases are stored with a deterministic release gate. Missing or inconsistent rights status, ownership evidence, confidentiality/public-disclosure review, freedom-to-operate review, counsel reference, implementation verification or owner approval keeps release blocked.
- The external reviewer is a separate AI review service using public web search and only non-secret case metadata. Its instructions explicitly prohibit legal advice, definitive patentability/novelty claims or a guaranteed freedom-to-operate conclusion. A passing result is preliminary only; qualified counsel and creator/owner approvals remain separate.
- Model usage is disabled by default. A new owner-controlled `IP_GUARD_USAGE_ENABLED=true` flag is required in addition to the service token, explicit model name, API key and HTTPS main-service URL. No model call or paid usage is possible while this flag is false.
- The precheck now requires literal boolean evidence flags, matching rights/protection route, non-empty product and counsel references, and a bounded jurisdiction text field matching the actual database schema.
- Database write boundaries now validate product IDs/names, creator references, actor types, status enums, booleans, text fields, reviewer references/sources and allowed field names. Unknown fields and malformed types are rejected rather than silently ignored.
- No confidential drawings, source code, credentials or private documents are sent to the external reviewer.

**Defects corrected**
- The reviewer precheck previously required `jurisdictions` to be a list even though the database stores it as text; no real case could pass that gate. It now validates the persisted text representation.
- Root-level IP reviewer tests were outside the configured `tests/` discovery directory. They are now copied into `tests/test_ip_guard_service.py`, with added tests for the explicit cost gate, HTTPS requirement and strict evidence booleans.
- Added `tests/test_ip_clearance_database.py` to cover database-boundary validation without requiring a live database.
- Root-level infrastructure, participation-ledger and revenue-share regression suites were also copied under `tests/` so the configured CI discovery actually runs them. The older root `test_app.py` was not duplicated because a newer `tests/test_app.py` already exists.

**Not accepted / blocked**
- No external model review has been run, no OpenAI API key or IP reviewer token has been configured, and the usage flag remains disabled.
- No patent attorney, independent law firm, public patent database subscription or human reviewer has been engaged.
- AI review output is not legal clearance. Product publication must remain blocked until the documented legal/counsel and owner release gates are satisfied.

Group L remains **IN PROGRESS** until the current regression, browser and CodeQL checks pass and the IP gate is tested with synthetic fixtures. External legal review and any paid provider usage require separate explicit approval.
