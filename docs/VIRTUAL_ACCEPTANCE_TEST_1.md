# GreenCo Virtual Acceptance Test 1.0

**Status:** IN PROGRESS — BASELINE BROWSER PASS, FULL PROGRAM NOT YET ACCEPTED  
**Test branch:** `feature/virtual-acceptance-test-1`  
**Source baseline:** `f7b4b74a95e3b0d435d6690b34fe4c3800b9f662`  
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

## 3. Program-wide test queue

Run one group at a time. Within each group, test each route/control/action separately and attach evidence.

| Group | Test scope | Status |
|---|---|---|
| A | Homepage, public navigation, page links, responsive layouts, legal disclosures | PARTIAL PASS — browser smoke only |
| B | Concierge launcher, widget, message lifecycle, conversation continuity, interruption recovery | PARTIAL PASS — one simulated conversation and offline recovery |
| C | Member registration, login/logout, recovery, passkeys, identity, devices, account deletion | NOT RUN — disposable database acceptance needed |
| D | Member preferences, profile, personalization, privacy and tenant isolation | NOT RUN |
| E | Project/workspace creation, read/update/delete, job state, assignment and history | NOT RUN |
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
