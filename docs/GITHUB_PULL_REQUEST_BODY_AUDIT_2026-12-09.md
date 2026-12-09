# GreenCo Pull Request Body and Dependency Audit — 2026-12-09

Repository: `KingGreenland/GreenCo-concierge`  
Source: GitHub REST Pull Requests collection, state=all, pages 1–2, 100 per page.  
Observed: 153 pull requests. Full PR descriptions are preserved below with exact head/base refs and SHAs, state, draft/merge status, changed-file counts, and update timestamps. This does not include full changed-file patches, review comments, workflow logs or task acceptance; those remain separate evidence requirements. No PR was merged or retargeted.

## PR #2 — Add usable GreenCo program demonstrations

- State: closed
- Head: `growth/ai-collaboration-revenue` @ `671453690a6759180ae734ab521846aa6e9bf6d8`
- Base: `main` @ `8194d535ee0a52e17371085731d5b69f24126d59`
- Changed files: undefined; additions: undefined; deletions: undefined
- Updated: 2026-12-02T22:08:12Z
- URL: https://github.com/KingGreenland/GreenCo-concierge/pull/2

## What this adds
- `/programs` route with three browser-local tools: Business Workflow Planner, Research Question Builder, and Scientific Pattern Explorer.
- Dashboard link to the new programs.
- Capability flags explicitly distinguish local demos from paid AI API integration.
- Tests for the new route and capability flags.

## Safety and scope
- No AI API calls, credentials, billing, authentication, customer data storage, or paid infrastructure.
- Inputs stay in the browser for this prototype; no server submission or persistence.
- This PR is isolated from production pending CI and review. The programs are not live on the production site yet.


---

## PR #3 — Integrate Growth AI program demonstrations on current main

- State: closed / merged
- Head: `integration/growth-ai-on-current-main` @ `ebc278d197b1d09582e330ba2b2576fbc411660f`
- Base: `main` @ `fbec82ccea26306e99b975bd73a427f0c46ae73e`
- Changed files: undefined; additions: undefined; deletions: undefined
- Updated: 2026-12-02T22:08:05Z
- URL: https://github.com/KingGreenland/GreenCo-concierge/pull/3

## Summary
- Preserve the existing GreenCo AI Program Studio page and add three interactive browser-local demonstrations: business workflow planner, research question builder, and scientific frequency-pattern explorer.
- Keep demonstrations local-only: no AI API calls, account creation, data submission, persistent storage, or payments.
- Add regression coverage for the /programs experience.
- Add the Growth AI collaboration/revenue plan and staged paid-access plan, and document the prototype boundaries in README.

## Conflict resolution
This integration branch is created directly from current main. It ports the useful Growth AI work without merging the stale branch's older app.py or replacing the newer GreenCo application architecture.

## Safety and release boundaries
No paid API, new service, payment, customer data collection, or production capability is activated. Preserve the $300 initial capital ceiling. Passing CI is required before merge; Render deployment and live verification remain separate steps.


---

## PR #4 — Give GreenCo a premium visual identity

- State: closed / merged
- Head: `design/premium-green-visual-overhaul` @ `d22a4537bc360939850d7a1c6b6417282e3ac9eb`
- Base: `main` @ `cb4e260e0449034492410f8aa0c80374eb7ac3c3`
- Changed files: undefined; additions: undefined; deletions: undefined
- Updated: 2026-12-02T23:02:56Z
- URL: https://github.com/KingGreenland/GreenCo-concierge/pull/4

## What changed
- Reworked the homepage into a premium dark graphite/emerald visual system with gold highlights.
- Added a responsive CSS-built GreenCo intelligence hub illustration to the hero.
- Refreshed cards, buttons, navigation, forms, trust bar, and section contrast while preserving existing content and disclosures.
- Kept the artwork lightweight and self-contained (no external image assets or paid services).

## Safety and scope
- Presentation-only homepage change; no payment, investment, AI runtime, data collection, or account behavior changed.
- Existing feature-status disclosures remain intact.
- Not deployed; review and test before merging.


---

## PR #5 — Create a customizable Concierge character and voice studio

- State: closed / merged
- Head: `feature/concierge-avatar-studio` @ `39abb897ad876cf862679894a6f72a9adb390cf5`
- Base: `main` @ `cb4e260e0449034492410f8aa0c80374eb7ac3c3`
- Changed files: undefined; additions: undefined; deletions: undefined
- Updated: 2026-12-02T23:02:54Z
- URL: https://github.com/KingGreenland/GreenCo-concierge/pull/5

## User experience
- Add a dedicated Concierge character creator with customizable presentation, skin tone, hairstyle, hair/eye/outfit colors, name and personality.
- Add animated expression states for speaking, happy, thinking, concerned and problem states, plus blink animation.
- Add device-native speech preview with selectable installed language/voice, pace and pitch.
- Save the design locally in the user's browser; no account, uploads, external API or paid service required.
- Add `/concierge-avatar` route and link back to GreenCo.

## Important scope limits
- This is a local interactive prototype. Browser speech availability depends on the user's device.
- Persistent cloud profiles, production multilingual voice provider, real-time AI conversation, and emotion-driven animation connected to the live agent are not implemented yet.
- No audio is recorded or uploaded. The companion's expressions are interface animation, not claims of sentience.
- No payment, trading or financial permissions are changed.


---

## PR #6 — Bump actions/checkout from 4 to 7

- State: open
- Head: `dependabot/github_actions/actions/checkout-7` @ `d6f020b48fa55166d8a084d475a575a5911f6346`
- Base: `main` @ `3604dc5faf2496146626f052bd255060328e9658`
- Changed files: undefined; additions: undefined; deletions: undefined
- Updated: 2026-12-07T00:24:46Z
- URL: https://github.com/KingGreenland/GreenCo-concierge/pull/6

Bumps [actions/checkout](https://github.com/actions/checkout) from 4 to 7.
<details>
<summary>Release notes</summary>
<p><em>Sourced from <a href="https://github.com/actions/checkout/releases">actions/checkout's releases</a>.</em></p>
<blockquote>
<h2>v7.0.0</h2>
<h2>What's Changed</h2>
<ul>
<li>block checking out fork pr for pull_request_target and workflow_run by <a href="https://github.com/aiqiaoy"><code>@​aiqiaoy</code></a> in <a href="https://redirect.github.com/actions/checkout/pull/2454">actions/checkout#2454</a></li>
<li>Bump actions/publish-immutable-action from 0.0.3 to 0.0.4 in the minor-actions-dependencies group across 1 directory by <a href="https://github.com/dependabot"><code>@​dependabot</code></a>[bot] in <a href="https://redirect.github.com/actions/checkout/pull/2458">actions/checkout#2458</a></li>
<li>Bump flatted from 3.3.1 to 3.4.2 by <a href="https://github.com/dependabot"><code>@​dependabot</code></a>[bot] in <a href="https://redirect.github.com/actions/checkout/pull/2460">actions/checkout#2460</a></li>
<li>Bump js-yaml from 4.1.0 to 4.2.0 by <a href="https://github.com/dependabot"><code>@​dependabot</code></a>[bot] in <a href="https://redirect.github.com/actions/checkout/pull/2461">actions/checkout#2461</a></li>
<li>Bump <code>@​actions/core</code> and <code>@​actions/tool-cache</code> and Remove uuid by <a href="https://github.com/dependabot"><code>@​dependabot</code></a>[bot] in <a href="https://redirect.github.com/actions/checkout/pull/2459">actions/checkout#2459</a></li>
<li>upgrade module to esm and update dependencies by <a href="https://github.com/aiqiaoy"><code>@​aiqiaoy</code></a> in <a href="https://redirect.github.com/actions/checkout/pull/2463">actions/checkout#2463</a></li>
<li>Bump the minor-npm-dependencies group across 1 directory with 3 updates by <a href="https://github.com/dependabot"><code>@​dependabot</code></a>[bot] in <a href="https://redirect.github.com/actions/checkout/pull/2462">actions/checkout#2462</a></li>
<li>getting ready for checkout v7 release by <a href="https://github.com/aiqiaoy"><code>@​aiqiaoy</code></a> in <a href="https://redirect.github.com/actions/checkout/pull/2464">actions/checkout#2464</a></li>
<li>update error wording by <a href="https://github.com/aiqiaoy"><code>@​aiqiaoy</code></a> in <a href="https://redirect.github.com/actions/checkout/pull/2467">actions/checkout#2467</a></li>
</ul>
<h2>New Contributors</h2>
<ul>
<li><a href="https://github.com/aiqiaoy"><code>@​aiqiaoy</code></a> made their first contribution in <a href="https://redirect.github.com/actions/checkout/pull/2454">actions/checkout#2454</a></li>
</ul>
<p><strong>Full Changelog</strong>: <a href="https://github.com/actions/checkout/compare/v6.0.3...v7.0.0">https://github.com/actions/checkout/compare/v6.0.3...v7.0.0</a></p>
<h2>v6.1.0</h2>
<h2>What's Changed</h2>
<ul>
<li><strong>[BREAKING]</strong> backport <code>allow-unsafe-pr-checkout</code> to v6 by <a href="https://github.com/aiqiaoy"><code>@​aiqiaoy</code></a> in <a href="https://redirect.github.com/actions/checkout/pull/2500">actions/checkout#2500</a></li>
<li>backport fixes to releases-v6 by <a href="https://github.com/aiqiaoy"><code>@​aiqiaoy</code></a> in <a href="https://redirect.github.com/actions/checkout/pull/2527">actions/checkout#2527</a></li>
</ul>
<p><a href="https://github.blog/changelog/2026-06-18-safer-pull_request_target-defaults-for-github-actions-checkout/">https://github.blog/changelog/2026-06-18-safer-pull_request_target-defaults-for-github-actions-checkout/</a> for more details about this breaking change</p>
<p><strong>Full Changelog</strong>: <a href="https://github.com/actions/checkout/compare/v6.0.3...v6.1.0">https://github.com/actions/checkout/compare/v6.0.3...v6.1.0</a></p>
<h2>v6.0.3</h2>
<h2>What's Changed</h2>
<ul>
<li>Update changelog by <a href="https://github.com/ericsciple"><code>@​ericsciple</code></a> in <a href="https://redirect.github.com/actions/checkout/pull/2357">actions/checkout#2357</a></li>
<li>fix: expand merge commit SHA regex and add SHA-256 test cases by <a href="https://github.com/yaananth"><code>@​yaananth</code></a> in <a href="https://redirect.github.com/actions/checkout/pull/2414">actions/checkout#2414</a></li>
<li>Fix checkout init for SHA-256 repositories by <a href="https://github.com/yaananth"><code>@​yaananth</code></a> in <a href="https://redirect.github.com/actions/checkout/pull/2439">actions/checkout#2439</a></li>
<li>Update changelog for v6.0.3 by <a href="https://github.com/yaananth"><code>@​yaananth</code></a> in <a href="https://redirect.github.com/actions/checkout/pull/2446">actions/checkout#2446</a></li>
</ul>
<h2>New Contributors</h2>
<ul>
<li><a href="https://github.com/yaananth"><code>@​yaananth</code></a> made their first contribution in <a href="https://redirect.github.com/actions/checkout/pull/2414">actions/checkout#2414</a></li>
</ul>
<p><strong>Full Changelog</strong>: <a href="https://github.com/actions/checkout/compare/v6...v6.0.3">https://github.com/actions/checkout/compare/v6...v6.0.3</a></p>
<h2>v6.0.2</h2>
<h2>What's Changed</h2>
<ul>
<li>Add orchestration_id to git user-agent when ACTIONS_ORCHESTRATION_ID is set by <a href="https://github.com/TingluoHuang"><code>@​TingluoHuang</code></a> in <a href="https://redirect.github.com/actions/checkout/pull/2355">actions/checkout#2355</a></li>
<li>Fix tag handling: preserve annotations and explicit fetch-tags by <a href="https://github.com/ericsciple"><code>@​ericsciple</code></a> in <a href="https://redirect.github.com/actions/checkout/pull/2356">actions/checkout#2356</a></li>
</ul>
<p><strong>Full Changelog</strong>: <a href="https://github.com/actions/checkout/compare/v6.0.1...v6.0.2">https://github.com/actions/checkout/compare/v6.0.1...v6.0.2</a></p>
<h2>v6.0.1</h2>
<h2>What's Changed</h2>
<ul>
<li>Update all references from v5 and v4 to v6 by <a href="https://github.com/ericsciple"><code>@​ericsciple</code></a> in <a href="https://redirect.github.com/actions/checkout/pull/2314">actions/checkout#2314</a></li>
<li>Add worktree support for persist-credentials includeIf by <a href="https://github.com/ericsciple"><code>@​ericsciple</code></a> in <a href="https://redirect.github.com/actions/checkout/pull/2327">actions/checkout#2327</a></li>
<li>Clarify v6 README by <a href="https://github.com/ericsciple"><code>@​ericsciple</code></a> in <a href="https://redirect.github.com/actions/checkout/pull/2328">actions/checkout#2328</a></li>
</ul>
<!-- raw HTML omitted -->
</blockquote>
<p>... (truncated)</p>
</details>
<details>
<summary>Changelog</summary>
<p><em>Sourced from <a href="https://github.com/actions/checkout/blob/main/CHANGELOG.md">actions/checkout's changelog</a>.</em></p>
<blockquote>
<h1>Changelog</h1>
<h2>v7.0.1</h2>
<ul>
<li>Skip running unsafe pr check if input is default by <a href="https://github.com/aiqiaoy"><code>@​aiqiaoy</code></a> in <a href="https://redirect.github.com/actions/checkout/pull/2518">actions/checkout#2518</a></li>
<li>Trim only ascii whitespace for branch by <a href="https://github.com/aiqiaoy"><code>@​aiqiaoy</code></a> in <a href="https://redirect.github.com/actions/checkout/pull/2521">actions/checkout#2521</a></li>
<li>Escape values passed to --unset by <a href="https://github.com/aiqiaoy"><code>@​aiqiaoy</code></a> in <a href="https://redirect.github.com/actions/checkout/pull/2530">actions/checkout#2530</a></li>
<li>Various dependency updates</li>
</ul>
<h2>v7.0.0</h2>
<ul>
<li>Block checking out fork PR for pull_request_target and workflow_run by <a href="https://github.com/aiqiaoy"><code>@​aiqiaoy</code></a> in <a href="https://redirect.github.com/actions/checkout/pull/2454">actions/checkout#2454</a></li>
<li>Various dependency updates</li>
</ul>
<h2>v6.0.3</h2>
<ul>
<li>Fix checkout init for SHA-256 repositories by <a href="https://github.com/yaananth"><code>@​yaananth</code></a> in <a href="https://redirect.github.com/actions/checkout/pull/2439">actions/checkout#2439</a></li>
<li>fix: expand merge commit SHA regex and add SHA-256 test cases by <a href="https://github.com/yaananth"><code>@​yaananth</code></a> in <a href="https://redirect.github.com/actions/checkout/pull/2414">actions/checkout#2414</a></li>
</ul>
<h2>v6.0.2</h2>
<ul>
<li>Fix tag handling: preserve annotations and explicit fetch-tags by <a href="https://github.com/ericsciple"><code>@​ericsciple</code></a> in <a href="https://redirect.github.com/actions/checkout/pull/2356">actions/checkout#2356</a></li>
</ul>
<h2>v6.0.1</h2>
<ul>
<li>Add worktree support for persist-credentials includeIf by <a href="https://github.com/ericsciple"><code>@​ericsciple</code></a> in <a href="https://redirect.github.com/actions/checkout/pull/2327">actions/checkout#2327</a></li>
</ul>
<h2>v6.0.0</h2>
<ul>
<li>Persist creds to a separate file by <a href="https://github.com/ericsciple"><code>@​ericsciple</code></a> in <a href="https://redirect.github.com/actions/checkout/pull/2286">actions/checkout#2286</a></li>
<li>Update README to include Node.js 24 support details and requirements by <a href="https://github.com/salmanmkc"><code>@​salmanmkc</code></a> in <a href="https://redirect.github.com/actions/checkout/pull/2248">actions/checkout#2248</a></li>
</ul>
<h2>v5.0.1</h2>
<ul>
<li>Port v6 cleanup to v5 by <a href="https://github.com/ericsciple"><code>@​ericsciple</code></a> in <a href="https://redirect.github.com/actions/checkout/pull/2301">actions/checkout#2301</a></li>
</ul>
<h2>v5.0.0</h2>
<ul>
<li>Update actions checkout to use node 24 by <a href="https://github.com/salmanmkc"><code>@​salmanmkc</code></a> in <a href="https://redirect.github.com/actions/checkout/pull/2226">actions/checkout#2226</a></li>
</ul>
<h2>v4.3.1</h2>
<ul>
<li>Port v6 cleanup to v4 by <a href="https://github.com/ericsciple"><code>@​ericsciple</code></a> in <a href="https://redirect.github.com/actions/checkout/pull/2305">actions/checkout#2305</a></li>
</ul>
<h2>v4.3.0</h2>
<ul>
<li>docs: update README.md by <a href="https://github.com/motss"><code>@​motss</code></a> in <a href="https://redirect.github.com/actions/checkout/pull/1971">actions/checkout#1971</a></li>
<li>Add internal repos for checking out multiple repositories by <a href="https://github.com/mouismail"><code>@​mouismail</code></a> in <a href="https://redirect.github.com/actions/checkout/pull/1977">actions/checkout#1977</a></li>
<li>Documentation update - add recommended permissions to Readme by <a href="https://github.com/benwells"><code>@​benwells</code></a> in <a href="https://redirect.github.com/actions/checkout/pull/2043">actions/checkout#2043</a></li>
<li>Adjust positioning of user email note and permissions heading by <a href="https://github.com/joshmgross"><code>@​joshmgross</code></a> in <a href="https://redirect.github.com/actions/checkout/pull/2044">actions/checkout#2044</a></li>
<li>Update README.md by <a href="https://github.com/nebuk89"><code>@​nebuk89</code></a> in <a href="https://redirect.github.com/actions/checkout/pull/2194">actions/checkout#2194</a></li>
<li>Update CODEOWNERS for actions by <a href="https://github.com/TingluoHuang"><code>@​TingluoHuang</code></a> in <a href="https://redirect.github.com/actions/checkout/pull/2224">actions/checkout#2224</a></li>
<li>Update package dependencies by <a href="https://github.com/salmanmkc"><code>@​salmanmkc</code></a> in <a href="https://redirect.github.com/actions/checkout/pull/2236">actions/checkout#2236</a></li>
</ul>
<h2>v4.2.2</h2>
<ul>
<li><code>url-helper.ts</code> now leverages well-known environment variables by <a href="https://github.com/jww3"><code>@​jww3</code></a> in <a href="https://redirect.github.com/actions/checkout/pull/1941">actions/checkout#1941</a></li>
<li>Expand unit test coverage for <code>isGhes</code> by <a href="https://github.com/jww3"><code>@​jww3</code></a> in <a href="https://redirect.github.com/actions/checkout/pull/1946">actions/checkout#1946</a></li>
</ul>
<h2>v4.2.1</h2>
<ul>
<li>Check out other refs/* by commit if provided, fall back to ref by <a href="https://github.com/orhantoy"><code>@​orhantoy</code></a> in <a href="https://redirect.github.com/actions/checkout/pull/1924">actions/checkout#1924</a></li>
</ul>
<!-- raw HTML omitted -->
</blockquote>
<p>... (truncated)</p>
</details>
<details>
<summary>Commits</summary>
<ul>
<li><a href="https://github.com/actions/checkout/commit/3d3c42e5aac5ba805825da76410c181273ba90b1"><code>3d3c42e</code></a> prep v7.0.1 release (<a href="https://redirect.github.com/actions/checkout/issues/2531">#2531</a>)</li>
<li><a href="https://github.com/actions/checkout/commit/28802689a136bfcdb721715abd713740beecbe07"><code>2880268</code></a> escape values passed to --unset (<a href="https://redirect.github.com/actions/checkout/issues/2530">#2530</a>)</li>
<li><a href="https://github.com/actions/checkout/commit/12cd2235efa0937479335606d7c3ac9f6c0973b1"><code>12cd223</code></a> trim only ascii whitespace for branch (<a href="https://redirect.github.com/actions/checkout/issues/2521">#2521</a>)</li>
<li><a href="https://github.com/actions/checkout/commit/62661c4e71a304b2823ed026347b8d34c3eac541"><code>62661c4</code></a> skip running unsafe pr check if input is default (<a href="https://redirect.github.com/actions/checkout/issues/2518">#2518</a>)</li>
<li><a href="https://github.com/actions/checkout/commit/e8d4307400f9427dba7cb98e488d6ab85f1cec5f"><code>e8d4307</code></a> Bump the minor-actions-dependencies group with 2 updates (<a href="https://redirect.github.com/actions/checkout/issues/2499">#2499</a>)</li>
<li><a href="https://github.com/actions/checkout/commit/631c942040754b6e095e929c1677c07e10ed4f87"><code>631c942</code></a> eslint 9 (<a href="https://redirect.github.com/actions/checkout/issues/2474">#2474</a>)</li>
<li><a href="https://github.com/actions/checkout/commit/4f1f4aec02e41874fa0262ea8ff5172d7978ad1e"><code>4f1f4ae</code></a> Bump actions/upload-artifact from 4 to 7 (<a href="https://redirect.github.com/actions/checkout/issues/2476">#2476</a>)</li>
<li><a href="https://github.com/actions/checkout/commit/ba097532fb203f7e88c9c3c0b899b49469908a92"><code>ba09753</code></a> Bump actions/checkout from 6 to 7 (<a href="https://redirect.github.com/actions/checkout/issues/2488">#2488</a>)</li>
<li><a href="https://github.com/actions/checkout/commit/b9e0990d219a03df7633c93f6f005a8fecbcab22"><code>b9e0990</code></a> Bump docker/login-action from 3.3.0 to 4.2.0 (<a href="https://redirect.github.com/actions/checkout/issues/2479">#2479</a>)</li>
<li><a href="https://github.com/actions/checkout/commit/e8cb398be4a550817e382abf69e4c12c76fce1f2"><code>e8cb398</code></a> Bump docker/build-push-action from 6.5.0 to 7.2.0 (<a href="https://redirect.github.com/actions/checkout/issues/2478">#2478</a>)</li>
<li>Additional commits viewable in <a href="https://github.com/actions/checkout/compare/v4...v7">compare view</a></li>
</ul>
</details>
<br />



---

## PR #7 — Bump actions/setup-python from 5 to 7

- State: open
- Head: `dependabot/github_actions/actions/setup-python-7` @ `0e355476485989828b0a6486039f99a5b726b2dd`
- Base: `main` @ `7a426065820a6cd5f4fe6917f014da4a7e55004b`
- Changed files: undefined; additions: undefined; deletions: undefined
- Updated: 2026-12-04T08:50:54Z
- URL: https://github.com/KingGreenland/GreenCo-concierge/pull/7

Bumps [actions/setup-python](https://github.com/actions/setup-python) from 5 to 7.
<details>
<summary>Release notes</summary>
<p><em>Sourced from <a href="https://github.com/actions/setup-python/releases">actions/setup-python's releases</a>.</em></p>
<blockquote>
<h2>v7.0.0</h2>
<h2>What's Changed</h2>
<h3>Enhancements</h3>
<ul>
<li>Migrate to ESM and upgrade dependencies by <a href="https://github.com/priyagupta108"><code>@​priyagupta108</code></a> in <a href="https://redirect.github.com/actions/setup-python/pull/1330">actions/setup-python#1330</a></li>
<li>Pin SHA commits and update docs with latest versions by <a href="https://github.com/HarithaVattikuti"><code>@​HarithaVattikuti</code></a> in <a href="https://redirect.github.com/actions/setup-python/pull/1338">actions/setup-python#1338</a></li>
<li>Remove the pip-install input by <a href="https://github.com/gowridurgad"><code>@​gowridurgad</code></a> in <a href="https://redirect.github.com/actions/setup-python/pull/1336">actions/setup-python#1336</a></li>
</ul>
<h3>Bug Fix</h3>
<ul>
<li>Fix to Classify stderr warning messages as warnings instead of errors in annotations by <a href="https://github.com/lmvysakh"><code>@​lmvysakh</code></a> in <a href="https://redirect.github.com/actions/setup-python/pull/1335">actions/setup-python#1335</a></li>
<li>Validate and retry manifest fetch to prevent silent failures by <a href="https://github.com/priyagupta108"><code>@​priyagupta108</code></a> in <a href="https://redirect.github.com/actions/setup-python/pull/1332">actions/setup-python#1332</a></li>
</ul>
<h3>Dependency Upgrade</h3>
<ul>
<li>Bump certifi from 2020.6.20 to 2024.7.4 in /<strong>tests</strong>/data by <a href="https://github.com/dependabot"><code>@​dependabot</code></a> in <a href="https://redirect.github.com/actions/setup-python/pull/1328">actions/setup-python#1328</a></li>
<li>Remove EOL Python versions and Bumps numpy text fixture by <a href="https://github.com/priya-kinthali"><code>@​priya-kinthali</code></a> in <a href="https://redirect.github.com/actions/setup-python/pull/1333">actions/setup-python#1333</a></li>
<li>Upgrade <code>@​actions/cache</code> to 6.2.0 by <a href="https://github.com/philip-gai"><code>@​philip-gai</code></a> in <a href="https://redirect.github.com/actions/setup-python/pull/1337">actions/setup-python#1337</a></li>
</ul>
<h2>New Contributors</h2>
<ul>
<li><a href="https://github.com/lmvysakh"><code>@​lmvysakh</code></a> made their first contribution in <a href="https://redirect.github.com/actions/setup-python/pull/1335">actions/setup-python#1335</a></li>
<li><a href="https://github.com/philip-gai"><code>@​philip-gai</code></a> made their first contribution in <a href="https://redirect.github.com/actions/setup-python/pull/1337">actions/setup-python#1337</a></li>
</ul>
<p><strong>Full Changelog</strong>: <a href="https://github.com/actions/setup-python/compare/v6...v7.0.0">https://github.com/actions/setup-python/compare/v6...v7.0.0</a></p>
<h2>v6.3.0</h2>
<h2>What's Changed</h2>
<h3>Enhancement</h3>
<ul>
<li>Add RHEL support and include Linux distro in cache keys by <a href="https://github.com/priyagupta108"><code>@​priyagupta108</code></a> in <a href="https://redirect.github.com/actions/setup-python/pull/1323">actions/setup-python#1323</a></li>
<li>Fix pip cache error handling on Windows by <a href="https://github.com/priyagupta108"><code>@​priyagupta108</code></a> in <a href="https://redirect.github.com/actions/setup-python/pull/1040">actions/setup-python#1040</a></li>
</ul>
<h3>Dependency update</h3>
<ul>
<li>Upgrade minimatch from 3.1.2 to 3.1.5 by <a href="https://github.com/dependabot"><code>@​dependabot</code></a> in <a href="https://redirect.github.com/actions/setup-python/pull/1281">actions/setup-python#1281</a></li>
<li>Upgrade actions dependencies by <a href="https://github.com/gowridurgad"><code>@​gowridurgad</code></a> with <a href="https://github.com/Copilot"><code>@​Copilot</code></a> in <a href="https://redirect.github.com/actions/setup-python/pull/1303">actions/setup-python#1303</a></li>
<li>Upgrade <code>@​actions/cache</code> to 5.1.0, log cache write denied by <a href="https://github.com/jasongin"><code>@​jasongin</code></a> in <a href="https://redirect.github.com/actions/setup-python/pull/1324">actions/setup-python#1324</a></li>
<li>Upgrade dependency versions and test workflow configuration by <a href="https://github.com/HarithaVattikuti"><code>@​HarithaVattikuti</code></a> in <a href="https://redirect.github.com/actions/setup-python/pull/1322">actions/setup-python#1322</a></li>
</ul>
<h3>Documentation</h3>
<ul>
<li>Update advanced-usage.md by <a href="https://github.com/Dunky-Z"><code>@​Dunky-Z</code></a> in <a href="https://redirect.github.com/actions/setup-python/pull/811">actions/setup-python#811</a></li>
</ul>
<h2>New Contributors</h2>
<ul>
<li><a href="https://github.com/gowridurgad"><code>@​gowridurgad</code></a> with <a href="https://github.com/Copilot"><code>@​Copilot</code></a> made their first contribution in <a href="https://redirect.github.com/actions/setup-python/pull/1303">actions/setup-python#1303</a></li>
<li><a href="https://github.com/jasongin"><code>@​jasongin</code></a> made their first contribution in <a href="https://redirect.github.com/actions/setup-python/pull/1324">actions/setup-python#1324</a></li>
<li><a href="https://github.com/Dunky-Z"><code>@​Dunky-Z</code></a> made their first contribution in <a href="https://redirect.github.com/actions/setup-python/pull/811">actions/setup-python#811</a></li>
</ul>
<p><strong>Full Changelog</strong>: <a href="https://github.com/actions/setup-python/compare/v6.2.0...v6.3.0">https://github.com/actions/setup-python/compare/v6.2.0...v6.3.0</a></p>
<h2>v6.2.0</h2>
<h2>What's Changed</h2>
<h3>Dependency Upgrades</h3>
<ul>
<li>Upgrade dependencies to Node 24 compatible versions by <a href="https://github.com/salmanmkc"><code>@​salmanmkc</code></a> in <a href="https://redirect.github.com/actions/setup-python/pull/1259">actions/setup-python#1259</a></li>
</ul>
<!-- raw HTML omitted -->
</blockquote>
<p>... (truncated)</p>
</details>
<details>
<summary>Commits</summary>
<ul>
<li><a href="https://github.com/actions/setup-python/commit/6d4fd22b20465ccc0f7354476588e8df7c9ca0e0"><code>6d4fd22</code></a> Cache upgrade to 6.3.0 (<a href="https://redirect.github.com/actions/setup-python/issues/1370">#1370</a>)</li>
<li><a href="https://github.com/actions/setup-python/commit/ec52d0af729a7c50ced4261d17a07916f43f5b8e"><code>ec52d0a</code></a> Bump <code>@​typescript-eslint/eslint-plugin</code> from 8.62.0 to 8.71.1 (<a href="https://redirect.github.com/actions/setup-python/issues/1369">#1369</a>)</li>
<li><a href="https://github.com/actions/setup-python/commit/ff73b2463e2f3baa703f830da214b8dfeeaeccf8"><code>ff73b24</code></a> Bump prettier from 3.8.4 to 3.9.9 and package.json from 7.0.0 to 7.1.0 (<a href="https://redirect.github.com/actions/setup-python/issues/1363">#1363</a>)</li>
<li><a href="https://github.com/actions/setup-python/commit/0e40890053525508c059c61932a6b8614f9e95db"><code>0e40890</code></a> Bump brace-expansion from 5.0.9 to 5.0.12 (<a href="https://redirect.github.com/actions/setup-python/issues/1365">#1365</a>)</li>
<li><a href="https://github.com/actions/setup-python/commit/3892123fbe74688ccc83ec7c465dc688359e5199"><code>3892123</code></a> Bump ts-jest from 29.4.11 to 29.4.14 (<a href="https://redirect.github.com/actions/setup-python/issues/1361">#1361</a>)</li>
<li><a href="https://github.com/actions/setup-python/commit/660965736c4aecc62797ea07d351a3c259f14660"><code>6609657</code></a> Bump undici from 6.28.0 to 6.29.0 (<a href="https://redirect.github.com/actions/setup-python/issues/1364">#1364</a>)</li>
<li><a href="https://github.com/actions/setup-python/commit/e1be392b26fb1917a7b2c455817e4b4dad6544ce"><code>e1be392</code></a> Bump <code>@​types/semver</code> from 7.7.1 to 7.8.0 (<a href="https://redirect.github.com/actions/setup-python/issues/1359">#1359</a>)</li>
<li><a href="https://github.com/actions/setup-python/commit/06da6279cdbca41027908073e81a4544dc79c06b"><code>06da627</code></a> Bump <code>@​vercel/ncc</code> from 0.44.0 to 0.45.0 (<a href="https://redirect.github.com/actions/setup-python/issues/1357">#1357</a>)</li>
<li><a href="https://github.com/actions/setup-python/commit/af9bcc7548695e66d75709de6f29e337624b8de8"><code>af9bcc7</code></a> Bump eslint-plugin-jest from 29.15.2 to 29.16.6 (<a href="https://redirect.github.com/actions/setup-python/issues/1342">#1342</a>)</li>
<li><a href="https://github.com/actions/setup-python/commit/7aeabeba5501120d873c50398519dbfd0657031c"><code>7aeabeb</code></a> Bump <code>@​typescript-eslint/parser</code> from 8.62.0 to 8.70.0 (<a href="https://redirect.github.com/actions/setup-python/issues/1343">#1343</a>)</li>
<li>Additional commits viewable in <a href="https://github.com/actions/setup-python/compare/v5...v7">compare view</a></li>
</ul>
</details>
<br />


[![Dependabot compatibility score](https://dependabot-badges.githubapp.com/badges/compatibility_score?dependency-name=actions/setup-python&package-manager=github_actions&previous-version=5&new-version=7)](https://docs.github.com/en/github/managing-security-vulnerabilities/about-dependabot-security-updates#about-compatibility-scores)

Dependabot will resolve any conflicts with this PR as long as you don't alter it yourself. You can also trigger a rebase manually by commenting `@dependabot rebase`.

[//]: # (dependabot-automerge-start)
[//]: # (dependabot-automerge-end)

---

<details>
<summary>Dependabot commands and options</summary>
<br />

You can trigger Dependabot actions by commenting on this PR:
- `@dependabot rebase` will rebase this PR
- `@dependabot recreate` will recreate this PR, overwriting any edits that have been made to it
- `@dependabot show <dependency name> ignore conditions` will show all of the ignore conditions of the specified dependency
- `@dependabot ignore this major version` will close this PR and stop Dependabot creating any more for this major version (unless you reopen the PR or upgrade to it yourself)
- `@dependabot ignore this minor version` will close this PR and stop Dependabot creating any more for this minor version (unless you reopen the PR or upgrade to it yourself)
- `@dependabot ignore this dependency` will close this PR and stop Dependabot creating any more for this dependency (unless you reopen the PR or upgrade to it yourself)


</details>


---

## PR #8 — Bump github/codeql-action from 3 to 4

- State: open
- Head: `dependabot/github_actions/github/codeql-action-4` @ `8edfeef628a82d923f7065df6ec6ee3894113c19`
- Base: `main` @ `7a426065820a6cd5f4fe6917f014da4a7e55004b`
- Changed files: undefined; additions: undefined; deletions: undefined
- Updated: 2026-12-04T08:50:54Z
- URL: https://github.com/KingGreenland/GreenCo-concierge/pull/8

Bumps [github/codeql-action](https://github.com/github/codeql-action) from 3 to 4.
<details>
<summary>Release notes</summary>
<p><em>Sourced from <a href="https://github.com/github/codeql-action/releases">github/codeql-action's releases</a>.</em></p>
<blockquote>
<h2>v3.39.5</h2>
<ul>
<li>Update default CodeQL bundle version to <a href="https://github.com/github/codeql-action/releases/tag/codeql-bundle-v2.27.6">2.27.6</a>. <a href="https://redirect.github.com/github/codeql-action/pull/4347">#4347</a></li>
</ul>
<h2>v3.39.4</h2>
<ul>
<li>Update default CodeQL bundle version to <a href="https://github.com/github/codeql-action/releases/tag/codeql-bundle-v2.27.5">2.27.5</a>. <a href="https://redirect.github.com/github/codeql-action/pull/4333">#4333</a></li>
</ul>
<h2>v3.39.3</h2>
<ul>
<li>Fixed diff-informed alert filtering incorrectly removing alerts in changed files whose paths contain spaces, special characters, or non-ASCII characters. <a href="https://redirect.github.com/github/codeql-action/pull/4283">#4283</a></li>
</ul>
<h2>v3.39.2</h2>
<ul>
<li>Update default CodeQL bundle version to <a href="https://github.com/github/codeql-action/releases/tag/codeql-bundle-v2.27.4">2.27.4</a>. <a href="https://redirect.github.com/github/codeql-action/pull/4284">#4284</a></li>
<li><em>Upcoming breaking change</em>: CodeQL version 2.22.3 and earlier were discontinued on 16 October 2026 alongside GitHub Enterprise Server 3.18, and will be unsupported by the next minor release of the CodeQL Action. Added a deprecation warning for customers using these versions of CodeQL. <a href="https://redirect.github.com/github/codeql-action/pull/4266">#4266</a></li>
<li>Starting with macOS 27 and Xcode 27, traced analyses are unsupported. See <a href="https://github.blog/changelog/2026-10-19-codeql-changes-for-macos-27-xcode-27-and-swift-6-4/">this blog post for more information</a>. The CodeQL Action will now try to identify if a workflow is about to perform a traced analysis on version 27 or above of macOS or Xcode. If so, the CodeQL Action will emit a corresponding warning that will also be visible on the <a href="https://docs.github.com/en/code-security/how-tos/find-and-fix-code-vulnerabilities/manage-your-configuration/use-the-tools-status-page-for-code-scanning">Tool Status Page</a>. This check will be rolled out following this release of the CodeQL Action. <a href="https://redirect.github.com/github/codeql-action/pull/4221">#4221</a></li>
<li>The undocumented TRAP cache cleanup feature that could be enabled using the <code>CODEQL_ACTION_CLEANUP_TRAP_CACHES</code> environment variable has been removed, as announced in the release notes for CodeQL Action 4.35.2. The <code>analyze</code> Action now warns if this environment variable is set. If you used TRAP cache cleanup to limit Actions cache usage, we recommend disabling TRAP caching by passing the <code>trap-caching: false</code> input to the <code>init</code> Action. <a href="https://redirect.github.com/github/codeql-action/pull/4243">#4243</a></li>
</ul>
<h2>v3.39.1</h2>
<ul>
<li>Update default CodeQL bundle version to <a href="https://github.com/github/codeql-action/releases/tag/codeql-bundle-v2.27.3">2.27.3</a>. <a href="https://redirect.github.com/github/codeql-action/pull/4256">#4256</a></li>
</ul>
<h2>v3.39.0</h2>
<ul>
<li><em>Breaking change</em>: Bump the minimum required CodeQL bundle version to 2.20.7. <a href="https://redirect.github.com/github/codeql-action/pull/4205">#4205</a></li>
<li>The <code>codeql-action/analyze</code> step now validates that a correct argument for the <code>checkout_path</code> input has been provided. The <code>checkout_path</code> input must be set to the path where the repository that is being analyzed is checked out at on the runner, if that path is something other than the workspace root. If the path does not point to a repository checkout or is different from the path that was used by <code>codeql-action/init</code>, then the CodeQL Action now produces a warning. <a href="https://redirect.github.com/github/codeql-action/pull/4148">#4148</a></li>
<li>Resolved an issue with third-party caching implementations that prevented caches from being restored correctly. <a href="https://redirect.github.com/github/codeql-action/pull/4206">#4206</a></li>
<li>The <code>codeql-action/start-proxy</code> step that is used in Code Scanning Default Setup now finds CodeQL releases using the same logic as <code>codeql-action/init</code>. This primarily benefits customers who are using GitHub instances other than <code>github.com</code> where the <code>codeql-action/start-proxy</code> step may previously have been unable to locate recent releases and ended up using outdated versions of the private registry authentication proxy as a result. <a href="https://redirect.github.com/github/codeql-action/pull/4198">#4198</a></li>
</ul>
<h2>v3.38.3</h2>
<ul>
<li><em>Upcoming breaking change</em>: CodeQL version 2.21.2 and earlier were discontinued on 24 September 2026 alongside GitHub Enterprise Server 3.17, and will be unsupported by the next minor release of the CodeQL Action. Added a deprecation warning for customers using these versions of CodeQL. <a href="https://redirect.github.com/github/codeql-action/pull/4188">#4188</a></li>
<li>Update default CodeQL bundle version to <a href="https://github.com/github/codeql-action/releases/tag/codeql-bundle-v2.27.2">2.27.2</a>. <a href="https://redirect.github.com/github/codeql-action/pull/4203">#4203</a></li>
<li>Fixed a bug where the decision of whether to use a per-language bundle did not account for custom configurations that reference queries outside of compiled CodeQL packs. This issue was caught during internal testing and did not affect any customer repositories. We will resume the roll out of per-language bundles in the coming weeks. <a href="https://redirect.github.com/github/codeql-action/pull/4184">#4184</a></li>
</ul>
<h2>v3.38.2</h2>
<ul>
<li>Update default CodeQL bundle version to <a href="https://github.com/github/codeql-action/releases/tag/codeql-bundle-v2.27.1">2.27.1</a>. <a href="https://redirect.github.com/github/codeql-action/pull/4160">#4160</a></li>
</ul>
<h2>v3.38.1</h2>
<ul>
<li>The CodeQL Action now has experimental support for CodeQL releases for which per-language bundles are available. Per-language bundles support analysis for a single language and are therefore smaller than the combined bundles that allow analysis for all supported languages. As a result, per-language bundles take up less space on disk and are faster to download. We expect to roll this change out to everyone in the coming weeks. <a href="https://redirect.github.com/github/codeql-action/pull/4146">#4146</a></li>
</ul>
<h2>v3.38.0</h2>
<ul>
<li>On GitHub-hosted runners, the CodeQL Action now deletes unused CodeQL bundles from the toolcache before downloading a different bundle, which frees up disk space for the analysis. We expect to roll this change out to everyone in September. <a href="https://redirect.github.com/github/codeql-action/pull/4124">#4124</a></li>
<li>The CodeQL Action now supports CodeQL releases that are compatible with Linux Arm64 and downloads the native <code>linux-arm64</code> CodeQL bundle when available. <a href="https://redirect.github.com/github/codeql-action/pull/4072">#4072</a></li>
<li>Update default CodeQL bundle version to <a href="https://github.com/github/codeql-action/releases/tag/codeql-bundle-v2.27.0">2.27.0</a>. <a href="https://redirect.github.com/github/codeql-action/pull/4129">#4129</a></li>
</ul>
<h2>v3.37.9</h2>
<ul>
<li>Update default CodeQL bundle version to <a href="https://github.com/github/codeql-action/releases/tag/codeql-bundle-v2.26.4">2.26.4</a>. <a href="https://redirect.github.com/github/codeql-action/pull/4106">#4106</a></li>
</ul>
<h2>v3.37.8</h2>
<p>No user facing changes.</p>
<h2>v3.37.7</h2>
<ul>
<li>Update default CodeQL bundle version to <a href="https://github.com/github/codeql-action/releases/tag/codeql-bundle-v2.26.3">2.26.3</a>. <a href="https://redirect.github.com/github/codeql-action/pull/4085">#4085</a></li>
</ul>
<h2>v3.37.6</h2>
<!-- raw HTML omitted -->
</blockquote>
<p>... (truncated)</p>
</details>
<details>
<summary>Changelog</summary>
<p><em>Sourced from <a href="https://github.com/github/codeql-action/blob/main/CHANGELOG.md">github/codeql-action's changelog</a>.</em></p>
<blockquote>
<h2>4.39.5 - 24 Nov 2026</h2>
<ul>
<li>Update default CodeQL bundle version to <a href="https://github.com/github/codeql-action/releases/tag/codeql-bundle-v2.27.6">2.27.6</a>. <a href="https://redirect.github.com/github/codeql-action/pull/4347">#4347</a></li>
</ul>
<h2>4.39.4 - 20 Nov 2026</h2>
<ul>
<li>Update default CodeQL bundle version to <a href="https://github.com/github/codeql-action/releases/tag/codeql-bundle-v2.27.5">2.27.5</a>. <a href="https://redirect.github.com/github/codeql-action/pull/4333">#4333</a></li>
</ul>
<h2>4.39.3 - 04 Nov 2026</h2>
<ul>
<li>Fixed diff-informed alert filtering incorrectly removing alerts in changed files whose paths contain spaces, special characters, or non-ASCII characters. <a href="https://redirect.github.com/github/codeql-action/pull/4283">#4283</a></li>
</ul>
</blockquote>
</details>
<details>
<summary>Commits</summary>
<ul>
<li><a href="https://github.com/github/codeql-action/commit/5f85401d6ecbd8548191ac962905954943ebbbc7"><code>5f85401</code></a> Update default bundle to codeql-bundle-v2.27.5</li>
<li><a href="https://github.com/github/codeql-action/commit/55aa1d29038906879490fb63e58ae8bac369c88f"><code>55aa1d2</code></a> Merge pull request <a href="https://redirect.github.com/github/codeql-action/issues/4331">#4331</a> from github/henrymercer/exclude-post-pr-comments-check</li>
<li><a href="https://github.com/github/codeql-action/commit/fa7acb99cdd074c82ebf69a54dbeb3404cace1e6"><code>fa7acb9</code></a> Rebuild</li>
<li><a href="https://github.com/github/codeql-action/commit/a27b4d64b7e036a18da43e89bd30cfb16525eb87"><code>a27b4d6</code></a> Update <code>minimatch</code> to 11.0.8 where existing ranges allow</li>
<li><a href="https://github.com/github/codeql-action/commit/3fd9439bde6050ad69be390ba7943f74f2ee77d3"><code>3fd9439</code></a> Override archiver's <code>readdir-glob</code> to v4 to pick up <code>minimatch</code> v11</li>
<li><a href="https://github.com/github/codeql-action/commit/f8c39e2839495fb2ea99158088d4204068dec8a2"><code>f8c39e2</code></a> Merge pull request <a href="https://redirect.github.com/github/codeql-action/issues/4328">#4328</a> from github/dependabot/npm_and_yarn/fast-xml-parser-...</li>
<li><a href="https://github.com/github/codeql-action/commit/04744453ffb67cb14993003d50617f8aee85d1ac"><code>0474445</code></a> Merge pull request <a href="https://redirect.github.com/github/codeql-action/issues/4329">#4329</a> from github/dependabot/npm_and_yarn/npm-minor-04c9f5...</li>
<li><a href="https://github.com/github/codeql-action/commit/da2d3808b4bf5736df96f3eddff2f01bfd427098"><code>da2d380</code></a> Merge branch 'main' into dependabot/npm_and_yarn/fast-xml-parser-5.12.1</li>
<li><a href="https://github.com/github/codeql-action/commit/80c8b99423192b94c5163d92ac627e1231e827b7"><code>80c8b99</code></a> Merge branch 'main' into dependabot/npm_and_yarn/npm-minor-04c9f5c560</li>
<li><a href="https://github.com/github/codeql-action/commit/79d1def5b03fa8e667ee50148f16ec540a1396f9"><code>79d1def</code></a> Exclude renamed <code>Post PR comments</code> job from required checks</li>
<li>Additional commits viewable in <a href="https://github.com/github/codeql-action/compare/v3...v4">compare view</a></li>
</ul>
</details>
<br />


[![Dependabot compatibility score](https://dependabot-badges.githubapp.com/badges/compatibility_score?dependency-name=github/codeql-action&package-manager=github_actions&previous-version=3&new-version=4)](https://docs.github.com/en/github/managing-security-vulnerabilities/about-dependabot-security-updates#about-compatibility-scores)

Dependabot will resolve any conflicts with this PR as long as you don't alter it yourself. You can also trigger a rebase manually by commenting `@dependabot rebase`.

[//]: # (dependabot-automerge-start)
[//]: # (dependabot-automerge-end)

---

<details>
<summary>Dependabot commands and options</summary>
<br />

You can trigger Dependabot actions by commenting on this PR:
- `@dependabot rebase` will rebase this PR
- `@dependabot recreate` will recreate this PR, overwriting any edits that have been made to it
- `@dependabot show <dependency name> ignore conditions` will show all of the ignore conditions of the specified dependency
- `@dependabot ignore this major version` will close this PR and stop Dependabot creating any more for this major version (unless you reopen the PR or upgrade to it yourself)
- `@dependabot ignore this minor version` will close this PR and stop Dependabot creating any more for this minor version (unless you reopen the PR or upgrade to it yourself)
- `@dependabot ignore this dependency` will close this PR and stop Dependabot creating any more for this dependency (unless you reopen the PR or upgrade to it yourself)


</details>


---

## PR #9 — Update psycopg requirement from <4,>=3.2 to >=3.3.9,<4

- State: open
- Head: `dependabot/pip/psycopg-gte-3.3.9-and-lt-4` @ `7b7f531e2d152fdef7273291e5b7e6f9c9c60ee4`
- Base: `main` @ `7a426065820a6cd5f4fe6917f014da4a7e55004b`
- Changed files: undefined; additions: undefined; deletions: undefined
- Updated: 2026-12-04T08:50:54Z
- URL: https://github.com/KingGreenland/GreenCo-concierge/pull/9

Updates the requirements on [psycopg](https://github.com/psycopg/psycopg) to permit the latest version.
<details>
<summary>Changelog</summary>
<p><em>Sourced from <a href="https://github.com/psycopg/psycopg/blob/master/docs/news.rst">psycopg's changelog</a>.</em></p>
<blockquote>
<p>.. currentmodule:: psycopg</p>
<p>.. index::
single: Release notes
single: News</p>
<h1><code>psycopg</code> release notes</h1>
<h2>Future releases</h2>
<p>Psycopg 3.3.10 (unreleased)
^^^^^^^^^^^^^^^^^^^^^^^^^^^</p>
<ul>
<li>Fix dumping nested empty lists in binary :sql:<code>COPY</code> after
<code>~Copy.set_types()</code>, or wherever the array type is known (:ticket:<code>[#1349](https://github.com/psycopg/psycopg/issues/1349)</code>).</li>
<li>Raise <code>!DataError</code> dumping out-of-range numbers to binary int2, int4, int8,
oid, float4. Previously the C implementation could send a wrong value
(:ticket:<code>[#1498](https://github.com/psycopg/psycopg/issues/1498)</code>).</li>
<li>Fix <code>!json</code> and <code>!jsonb</code> loading and dumping when the connection encoding
is not UTF-8 (:ticket:<code>[#1504](https://github.com/psycopg/psycopg/issues/1504)</code>).</li>
<li>Add loaders for the PostgreSQL 19 :sql:<code>oid8</code> data type (:ticket:<code>[#1510](https://github.com/psycopg/psycopg/issues/1510)</code>).</li>
<li>Fix possible segfault calling <code>pq.PGresult</code> methods with invalid arguments
after the connection that created the result was closed (:ticket:<code>[#1511](https://github.com/psycopg/psycopg/issues/1511)</code>).</li>
<li>Speed up concurrent connections by reducing GIL contention (:ticket:<code>[#1516](https://github.com/psycopg/psycopg/issues/1516)</code>).</li>
<li>Fix connection refused on Windows reported as a timeout, after waiting for
the whole <code>!connect_timeout</code> (:ticket:<code>[#1519](https://github.com/psycopg/psycopg/issues/1519)</code>).</li>
<li>Don't try to resolve a <code>host</code> starting with <code>@</code> as a hostname: libpq
connects to it as a Unix-domain socket in the abstract namespace
(:ticket:<code>[#1524](https://github.com/psycopg/psycopg/issues/1524)</code>).</li>
</ul>
<h2>Current release</h2>
<p>Psycopg 3.3.9
^^^^^^^^^^^^^</p>
<ul>
<li>Use the wait functions of the C package on Windows too. They were disabled
because of excessive CPU usage, fixed in Psycopg 3.2.11 (:ticket:<code>[#645](https://github.com/psycopg/psycopg/issues/645)</code>).</li>
<li>Fix binary dumping of <code>!Int4Range</code> and other typed ranges and multiranges
(:ticket:<code>[#1157](https://github.com/psycopg/psycopg/issues/1157)</code>).</li>
<li>Fix dumping of Decimal 0 with large exponent (part of :ticket:<code>[#1414](https://github.com/psycopg/psycopg/issues/1414)</code>).</li>
<li>Close the connection if the query cancellation following a Ctrl-C or a
task cancellation is interrupted again, instead of leaving it stuck in
ACTIVE state (:ticket:<code>[#1435](https://github.com/psycopg/psycopg/issues/1435)</code>).</li>
<li>Limit the memory used by :sql:<code>COPY FROM</code> if the server consumes data
slower than it is produced. Add a <code>!flush_threshold</code> parameter to
<code>~copy.LibpqWriter</code> to tune it (:ticket:<code>[#1437](https://github.com/psycopg/psycopg/issues/1437)</code>).</li>
</ul>
<!-- raw HTML omitted -->
</blockquote>
<p>... (truncated)</p>
</details>
<details>
<summary>Commits</summary>
<ul>
<li><a href="https://github.com/psycopg/psycopg/commit/bced8a8993064a378d5ca852215d99f73f4c6cae"><code>bced8a8</code></a> chore: bump psycopg package version to 3.3.9</li>
<li><a href="https://github.com/psycopg/psycopg/commit/028f6e260323c278c139a13d5a734d663443eab1"><code>028f6e2</code></a> Merge pull request <a href="https://redirect.github.com/psycopg/psycopg/issues/1495">#1495</a> from dvarrazzo/fix-1157-range-dump</li>
<li><a href="https://github.com/psycopg/psycopg/commit/38934bcf2289d45c36004f14fdf15693567cb043"><code>38934bc</code></a> fix: dump typed ranges bounds using the subtype dumper</li>
<li><a href="https://github.com/psycopg/psycopg/commit/aae598f0da5faa192e07d022b581636ee473f058"><code>aae598f</code></a> Merge pull request <a href="https://redirect.github.com/psycopg/psycopg/issues/1494">#1494</a> from dvarrazzo/fast-uuid-load</li>
<li><a href="https://github.com/psycopg/psycopg/commit/e208eda7bebe94d641baecf700c02557a0b579c0"><code>e208eda</code></a> fix(c): don't read before the hex map loading UUIDs with non-ASCII bytes</li>
<li><a href="https://github.com/psycopg/psycopg/commit/f13b54f4a58a99be9686737e0728357e09edc0f3"><code>f13b54f</code></a> perf(c): build loaded UUIDs by writing their slots directly</li>
<li><a href="https://github.com/psycopg/psycopg/commit/3c4a852fc35a31da52a11647a8e2c054f052364b"><code>3c4a852</code></a> Fix missing f-string in update_error_prefixes.py error message</li>
<li><a href="https://github.com/psycopg/psycopg/commit/d94090483178c21f3ad3b505f9cdef85541de014"><code>d940904</code></a> build(binary): drop unwind tables from the libraries used by libpq</li>
<li><a href="https://github.com/psycopg/psycopg/commit/0202ab4253bd7ecb56de371132e224dadfa59164"><code>0202ab4</code></a> fix(c): fix dumping of Decimal 0 with large exponent</li>
<li><a href="https://github.com/psycopg/psycopg/commit/c3d68915cbc537cb3f3c45ff512369f4117d5740"><code>c3d6891</code></a> Merge pull request <a href="https://redirect.github.com/psycopg/psycopg/issues/1486">#1486</a> from dvarrazzo/fix-1435-double-ctrl-c</li>
<li>Additional commits viewable in <a href="https://github.com/psycopg/psycopg/compare/3.2.0...3.3.9">compare view</a></li>
</ul>
</details>
<br />



---

## PR #10 — GreenCo two-tier platform, social network and Program Creation AI

- State: closed / merged
- Head: `security/auth-design-correction` @ `cb868e4d6f45bab34ce21a81fc340f299ebc6eea`
- Base: `main` @ `94328ba91e56cedc753af0ef993f335d7979f411`
- Changed files: undefined; additions: undefined; deletions: undefined
- Updated: 2026-12-03T18:03:38Z
- URL: https://github.com/KingGreenland/GreenCo-concierge/pull/10

## Summary
This draft consolidates GreenCo's approved security and financial-control requirements and adds the initial Program Creation AI planning foundation plus the two-tier product experience.

### Tier 1 — Social discovery and collaboration
- Rebuilt the homepage as a responsive social-network-style discovery experience with For You, people, science, news/world and business/ideas streams.
- Added left navigation, feed search/filter, topic preference controls, sample community cards and local draft-post preview.
- Designed future member profiles, connection graph, updates, science/news collections, source attribution, creator discovery and transparent personalization.
- Personalization principles prioritize usefulness, source quality, freshness, user-selected interests and explicit feedback rather than outrage/compulsive engagement.
- All sample posts and people are explicitly illustrative; live sources, members, accounts, publishing, persistence, messaging and moderation are not active.

### Tier 2 — Business Development
- Added a persistent, locked Business Development entry in the left rail.
- Added a fail-closed /business-development route returning HTTP 503 until dedicated Tier 2 identity, phishing-resistant MFA, step-up authorization, role separation and audit controls exist.
- The existing owner Google OIDC session is not treated as Tier 2.
- Documented the build-anything workspace and strict morality, legal, privacy, security and human-approval boundaries.

### Program Creation AI
- Added safe planning module, Program Studio interface, POST /api/programs/plan endpoint, documentation and unit tests.
- The current endpoint produces plans only; it does not call an LLM, generate or execute code, access customer systems, persist briefs or deploy.

### Existing security and financial requirements
- Two-tier authentication and data boundary.
- Payment/funds flow and full lifecycle financial action controls.
- AI cannot self-authorize, raise limits, bypass approval or execute value-bearing actions without required authorization.
- No live payments, transfers, payouts, trading or other irreversible financial actions.

### Activation boundaries
The social feed is currently an interface prototype. Persistent accounts, connections, live news/research ingestion, recommendation backend, moderation tools and notification services remain unimplemented. The Program Creation AI is currently planning-only. Tier 2 is closed. The security and payment controls remain requirements, not live controls. No paid provider, purchase, external commitment or production deployment is activated by this PR.


---

## PR #11 — Add governed self-evolution proposal controls

- State: closed
- Head: `feature/governed-self-evolution-scaffold` @ `0ebf660f1372e127b69fae7b96bef5d9aa83c349`
- Base: `main` @ `de0f2a2217ebc0ed73309e2409b34669480ac850`
- Changed files: undefined; additions: undefined; deletions: undefined
- Updated: 2026-12-04T00:58:59Z
- URL: https://github.com/KingGreenland/GreenCo-concierge/pull/11

## Summary
- Add a strict proposal model with bounded evidence, affected areas, risk, tests, and rollback requirements.
- Require independent human approval for sensitive, non-low-risk, or irreversible changes.
- Prevent authors from approving their own proposals and block approval until tests pass.
- Define narrow canary eligibility requiring prior approval, low risk, reversibility, passing tests, monitoring, verified rollback, and owner pre-authorization.
- Document what is implemented and what remains inactive.

## Safety boundary
This is a governance library only. It does not call a model provider, persist proposals, execute generated code, or deploy. Sensitive controls remain excluded from automatic release.

## Validation
GitHub Actions will run the repository regression suite and CodeQL against this pull request.

## Superseded by consolidated integration

The governance implementation, regression tests and design document have been reconciled into [GreenCo Concierge consolidated integration PR #34](https://github.com/KingGreenland/GreenCo-concierge/pull/34), with additional protected-control and credential-redaction hardening. This PR is closed as superseded; its source history remains preserved and no commits were deleted.


## Superseded by consolidated integration PR #34

Its governed self-evolution documentation and code are present in the consolidated branch. The consolidated version adds credential redaction checks, broader protected-area coverage and regression tests; no unique PR #11 file changes remain missing.

No commits were deleted. The consolidated branch retains the work and its history. This PR is closed to prevent duplicate, out-of-order merges. Review and test the consolidated branch through PR #34: https://github.com/KingGreenland/GreenCo-concierge/pull/34.



---

## PR #12 — Add context-first interactive concierge navigation

- State: closed
- Head: `feature/continuous-concierge-navigation` @ `2a5267b81a3a08e2d6da34b50bb4c04017091430`
- Base: `main` @ `de0f2a2217ebc0ed73309e2409b34669480ac850`
- Changed files: undefined; additions: undefined; deletions: undefined
- Updated: 2026-12-04T00:13:45Z
- URL: https://github.com/KingGreenland/GreenCo-concierge/pull/12

## Summary
- Add an always-available conversational concierge widget to public site pages.
- Add a bounded, stateless intent-routing API and a route matrix for existing Tier 1 destinations.
- Use short conversation context only for short follow-up commands; prioritize the current request.
- Keep clarification to one concise question for ambiguous requests; route recognized requests without follow-up.
- Keep Tier 2 Business Development fail-closed. Client-supplied membership values never grant access.
- No LLM/provider call, account profile lookup, persistence, external ordering, purchase, or payment action is enabled.

## Test coverage
- Unit tests for intent mapping, low-question behavior, bounded context, input validation and Tier 2 denial.
- HTTP integration tests for widget delivery, same-origin iframe headers, API routing and Tier 2 denial.

## Important limits
This is a first working navigation layer, not full natural-language AI orchestration. Membership-aware personalization is not active because customer accounts and entitlements are not implemented. The widget must not be represented as an active AI agent or as capable of executing orders, purchases, external actions, or coordinating live third-party AI connections.


---

## PR #13 — Add consent-first human connection conversation flow

- State: closed
- Head: `feature/human-connection-conversation` @ `c82616babb77c445c66e2c4a395449f0f0267891`
- Base: `main` @ `de0f2a2217ebc0ed73309e2409b34669480ac850`
- Changed files: undefined; additions: undefined; deletions: undefined
- Updated: 2026-12-04T00:55:36Z
- URL: https://github.com/KingGreenland/GreenCo-concierge/pull/13

## Summary
- Add conversational recognition for requests for friendship, conversation, shared interests, and collaboration.
- Guide the member through one preference at a time, including optional online/local/either location scope.
- Keep location member-directed; never request an exact address or use GPS.
- Do not infer loneliness, inspect private messages, fabricate matches, or contact members.
- Be transparent that live member matching is not available until verified profiles, opt-in discovery, and mutual-consent introductions exist.
- Document the future matching model and privacy/safety requirements.

## Validation
- Add unit tests for recognition, preference steps, location choice, no fabricated matches/contact, and input bounds.
- GitHub Actions will run the repository test suite and CodeQL.

## Current boundary
This implements the conversational flow only. It does not create member accounts, persist preferences, query a live member directory, rank real people, or send introductions. No paid services or external commitments are added.

## Superseded by consolidated integration

This stacked/ancestor review path is superseded by [GreenCo Concierge consolidated integration PR #34](https://github.com/KingGreenland/GreenCo-concierge/pull/34). The source commits remain preserved in the consolidated branch ancestry; no code history was deleted. Reopen only if PR #34's review identifies a distinct change that must be separated.



---

## PR #14 — Add Signal Finder natural-language device intent layer

- State: closed
- Head: `feature/signal-finder-device-bridge` @ `30a39ebd1e97237731d08b1dbff7ed458e2643ac`
- Base: `feature/human-connection-conversation` @ `c82616babb77c445c66e2c4a395449f0f0267891`
- Changed files: undefined; additions: undefined; deletions: undefined
- Updated: 2026-12-04T00:59:02Z
- URL: https://github.com/KingGreenland/GreenCo-concierge/pull/14

## Summary
- Add a Signal Finder to recognize natural-language requests involving TVs/media, alarms/timers, appliances, home-condition sensors, security events, and other household devices.
- Convert requests into bounded typed intent proposals for future official device adapters.
- Route device requests through the concierge API.
- Add tests and document the adapter architecture, privacy requirements, and safety gates.

## Safety boundaries
- This is intent conversion only: no device discovery, network scanning, live integrations, monitoring, notifications, or actuation.
- Remote stove/oven ignition is blocked.
- Security disarm/disable/bypass is blocked.
- Home sensor monitoring is not represented as active protection and does not replace certified alarms or emergency services.
- No success is claimed without device-reported execution receipts in a future integration.

## Validation
GitHub Actions will run regression tests and CodeQL. No paid provider, device account, or external commitment is introduced.

## Superseded by consolidated integration PR #34

Its commit is an ancestor of the consolidated branch (verified by Git history comparison); its signal/device bridge work is preserved in PR #34.

No commits were deleted. The consolidated branch retains the work and its history. This PR is closed to prevent duplicate, out-of-order merges. Review and test the consolidated branch through PR #34: https://github.com/KingGreenland/GreenCo-concierge/pull/34.



---

## PR #15 — Add platform-wide consent-bound adaptive learning

- State: closed / draft
- Head: `feature/platform-wide-adaptive-learning` @ `b0daa8b4ff1894ec19a48d74c76b63a5916c0f3d`
- Base: `feature/signal-finder-device-bridge` @ `30a39ebd1e97237731d08b1dbff7ed458e2643ac`
- Changed files: undefined; additions: undefined; deletions: undefined
- Updated: 2026-12-04T00:59:06Z
- URL: https://github.com/KingGreenland/GreenCo-concierge/pull/15

## Summary
- Add shared adaptive-learning primitives for Tier 1 Social Network, Tier 2 Business Development, and the concierge.
- Add provider-neutral video production planning and project-scoped feedback adaptation.
- Add a conservative Health & Wellness safety scaffold and self-reported symptom safety endpoint.
- Add a stateless health trend monitor endpoint, strict metric/unit validation, personal-baseline summaries, stale-reading flags, tests, and evolution documentation.
- Document the shared website/standalone product architecture, video evolution engine, and health safety boundaries.

## Health Monitor scope added in this update
The new `health_monitor.py` accepts user-authorized observation records supplied by a future native adapter, validates metric/unit/source/time metadata, summarizes personal trends, and marks stale readings. It does not persist observations, access phone sensors, apply clinical thresholds, diagnose, issue clinical alerts, or claim continuous monitoring. The new `POST /api/health/monitor` endpoint is stateless and rate-limited.

The separate symptom safety scaffold remains phrase-based and incomplete. A missing phrase match is not a safety clearance. Health-related video output remains general education only, never targeted advertising; emergency guidance must never wait for media generation.

## Research basis
- Apple Health access requires clear user permission and privacy disclosures: https://developer.apple.com/documentation/healthkit
- Android Health Connect permissions/background access must be checked at runtime: https://developer.android.com/health-and-fitness/guides/health-connect
- 2025 systematic review of symptom-checker and LLM self-triage accuracy: https://www.nature.com/articles/s41746-025-01566-6
- 2026 review of symptom-checker evidence and evaluation gaps: https://journals.sagepub.com/doi/10.1177/20552076261487359
- 2026 umbrella review of consumer wearable accuracy and clinical utility: https://pmc.ncbi.nlm.nih.gov/articles/PMC13245765/

## Safety and scope
This remains a draft, non-deployed foundation. Native iOS/Android health-data adapters, background processing, clinician-reviewed protocols, validated triage, secure health-data persistence, caregiver workflows, and regulatory review remain future work. Background access must be separately authorized and must respect OS scheduling and availability. No health data may be used for ad targeting.

The branch is stacked on the Signal Finder branch and must not be merged to main until prerequisites and all checks/reviews pass. No paid provider, health-data connector, or external account has been activated.

## Tests
Seven focused tests have been added in `tests/test_health_monitor.py`. They have **not yet been executed**. Full regression and CodeQL checks remain required after prerequisite branches are integrated.

## Additional multimodal health context
- Added `health_context.py` and `POST /api/health/context` for structured skin observations and timestamped sleep-start/wake events.
- Skin fields include observed color change relative to the person's own baseline, surface changes, sensations, temperature feel, and body location. Source provenance is required.
- Sleep-start and wake events are paired conservatively; incomplete sessions are not fabricated.
- Output is observational pattern summaries only. It does not infer race, ethnicity, disease, causation, sleep disorder, or clinical risk. No photos are uploaded or analyzed, and no health observations are persisted.
- Added focused tests in `tests/test_health_context.py` and research/safety documentation in `HEALTH_CONTEXT_PATTERNS.md`.
- Research cautions: skin-image performance is affected by lighting/device processing and documented skin-tone fairness gaps; clinical use requires diverse external validation and clinician oversight.
- Focused tests for this additional module have **not yet been executed**.

## Superseded by consolidated integration PR #34

Its commit is an ancestor of the consolidated branch (verified by Git history comparison); its adaptive-learning work is preserved in PR #34.

No commits were deleted. The consolidated branch retains the work and its history. This PR is closed to prevent duplicate, out-of-order merges. Review and test the consolidated branch through PR #34: https://github.com/KingGreenland/GreenCo-concierge/pull/34.



---

## PR #16 — Add privacy-preserving emergency call handoff

- State: closed / draft
- Head: `feature/emergency-call-handoff` @ `927489b58666734f19519ec1f946e77e75e6cb4a`
- Base: `feature/platform-wide-adaptive-learning` @ `b0daa8b4ff1894ec19a48d74c76b63a5916c0f3d`
- Changed files: undefined; additions: undefined; deletions: undefined
- Updated: 2026-12-04T00:59:09Z
- URL: https://github.com/KingGreenland/GreenCo-concierge/pull/16

## Summary
- Add a `/emergency-call` page with a direct `tel:911` handoff.
- Add an optional one-time browser location request, triggered only by an explicit user action. Coordinates remain in the browser and are not sent to GreenCo.
- Include the handoff URL and explicit non-automated status in matched emergency responses.
- Add focused tests and document the boundary.

## Critical limitations
This is a user-initiated device-dialer handoff only. It does **not** place calls automatically, speak to dispatchers, transmit coordinates to a PSAP, or confirm dispatch. AI-to-dispatcher calling requires a legally authorized emergency communications provider/PSAP integration and a native voice client; no such integration or credentials are present. This PR must not be represented as completing autonomous emergency dispatch.

## Validation
Tests have been added but have not yet been run in CI or on the deployed service.

## Superseded by consolidated integration PR #34

Its commit is an ancestor of the consolidated branch (verified by Git history comparison); its emergency handoff work is preserved in PR #34.

No commits were deleted. The consolidated branch retains the work and its history. This PR is closed to prevent duplicate, out-of-order merges. Review and test the consolidated branch through PR #34: https://github.com/KingGreenland/GreenCo-concierge/pull/34.



---

## PR #17 — Add structured critical health event warning-sign screen

- State: closed / draft
- Head: `feature/critical-health-event-detection` @ `f204a9c30333cbafb6de30cc47d187fd7aa72a16`
- Base: `feature/emergency-call-handoff` @ `927489b58666734f19519ec1f946e77e75e6cb4a`
- Changed files: undefined; additions: undefined; deletions: undefined
- Updated: 2026-12-04T00:59:12Z
- URL: https://github.com/KingGreenland/GreenCo-concierge/pull/17

## Summary
Adds an initial deterministic, structured warning-sign screen for possible heart attack, stroke, and cardiac arrest events.

- New `critical_event_detection.py` recognizes selected AHA heart-attack warning signs, sudden BE-FAST stroke warning signs, and the lay-rescuer cardiac-arrest pattern (unresponsive plus absent/abnormal breathing).
- Adds `POST /api/health/critical-event` with structured source/timestamp validation and explicit result provenance.
- Adds focused unit tests and a clinical/regulatory validation plan.
- Fixes the emergency-call page Permissions-Policy so its one-time, user-triggered geolocation request is permitted on that page only; other routes continue to deny geolocation.

## Safety boundaries
This is a rule-based warning-sign screen, not a diagnosis, validated medical device, sensor-fusion engine, or continuous monitor. A positive screen instructs immediate 911 contact; a negative screen does not rule out an emergency. It does not call 911, contact dispatch, transmit location, or enable autonomous dispatch. No wearable data is converted into a diagnosis.

## Validation status
Tests have been added but have **not been run** in this environment. This PR must remain draft until tests run and clinical, regulatory, privacy, security, device-integration, and emergency-service validation gates are satisfied.

## Superseded by consolidated integration PR #34

Its commit is an ancestor of the consolidated branch (verified by Git history comparison); its critical health-event detection work is preserved in PR #34.

No commits were deleted. The consolidated branch retains the work and its history. This PR is closed to prevent duplicate, out-of-order merges. Review and test the consolidated branch through PR #34: https://github.com/KingGreenland/GreenCo-concierge/pull/34.



---

## PR #18 — Add unified safety-first Health Center program

- State: closed / draft
- Head: `feature/health-program-center` @ `f9ac3675b30aacc60809ffe0f34079cabe710668`
- Base: `feature/critical-health-event-detection` @ `f204a9c30333cbafb6de30cc47d187fd7aa72a16`
- Changed files: undefined; additions: undefined; deletions: undefined
- Updated: 2026-12-04T00:59:15Z
- URL: https://github.com/KingGreenland/GreenCo-concierge/pull/18

## Summary
- Adds `health_program.py`, a unified stateless coordinator for existing Health Monitor modules.
- Adds `POST /api/health/program` and tests/documentation.
- Runs structured critical-event screening and symptom red-flag routing before routine assessment; emergency matches short-circuit routine work.
- Combines structured intake, personal trend summaries, and skin/sleep context only when explicitly supplied.
- Preserves privacy boundaries: no persistence, automatic sensor access, background monitoring, location collection, advertising use, diagnosis, clinical clearance, or automated dispatch.
- Fixes missing stroke-onset input to remain unknown rather than defaulting to false, with a regression test.

## Validation status
- Code and tests are committed to this branch.
- Actual repository unit tests and GitHub Actions have **not** been run; no workflow run is currently visible for the latest commit.
- This is not clinical validation or regulatory approval. Do not merge/deploy as a clinical service until the test suite, clinician review, independent validation, and regulatory/privacy review are completed.

## Superseded by consolidated integration PR #34

Its commit is an ancestor of the consolidated branch (verified by Git history comparison); its health program center work is preserved in PR #34.

No commits were deleted. The consolidated branch retains the work and its history. This PR is closed to prevent duplicate, out-of-order merges. Review and test the consolidated branch through PR #34: https://github.com/KingGreenland/GreenCo-concierge/pull/34.



---

## PR #19 — Prepare emergency dispatcher call statement

- State: closed / draft
- Head: `feature/emergency-dispatch-script` @ `46ec14c38fcb5c614c7dd6fe563dca14c3fcf9ff`
- Base: `feature/health-program-center` @ `f9ac3675b30aacc60809ffe0f34079cabe710668`
- Changed files: undefined; additions: undefined; deletions: undefined
- Updated: 2026-12-04T00:13:47Z
- URL: https://github.com/KingGreenland/GreenCo-concierge/pull/19

## Summary
- Adds a user-filled dispatcher statement to the emergency handoff page.
- Includes name, reported warning signs, current address/access details, caller callback number, and optional emergency-only coordinates.
- Requests dispatch now without making dispatch conditional on a callback or the person's response.
- Requests an incident/reference number only if available; it is not a prerequisite for dispatch.
- Explicitly states GreenCo has not placed a call and the statement is for an authorized human caller.
- Documents that autonomous concierge-to-911 calling is not implemented and requires an authorized emergency monitoring/telephony partner and safety/legal review.

## Validation
- Added a regression test for the dispatcher statement content.
- Repository tests and GitHub Actions have not yet been run. Draft only; not merged or deployed.


---

## PR #20 — Add individual Concierge evolution and member emergency profiles

- State: closed / merged
- Head: `feature/personal-concierge-and-emergency-profile` @ `0dc8f414df56cecacea0787c4403ee71c7de8e76`
- Base: `feature/emergency-dispatch-script` @ `d6775bcf77a6cf9266f8ba5abdc85c23f03f638c`
- Changed files: undefined; additions: undefined; deletions: undefined
- Updated: 2026-12-03T21:02:39Z
- URL: https://github.com/KingGreenland/GreenCo-concierge/pull/20

## Summary
Implements two separate member-owned capabilities and connects them to the GreenCo web application.

1. **Personal Concierge evolution**
   - Each account has its own preferences for conversation tone, detail, format, interests, goals, accessibility and work style.
   - Members can submit explicit feedback and receive a structured evolution proposal covering conversation tone, detail, humor, format, interests, goals, accessibility and work style.
   - Applying a proposal requires a separate approval action; profile versions are tracked and the approval response includes the prior preference snapshot. A persistent one-click rollback interface is not yet implemented.
   - Saved preferences are applied to supported Concierge navigation responses. This is currently bounded presentation adaptation, not a fully model-backed personality or autonomous code/model self-rewrite system.

2. **Individual emergency profile**
   - The signed-in member can save their own name, address, unit/building/floor/entrance/access instructions and relevant emergency contact details.
   - Sensitive emergency profile fields are encrypted at rest with Fernet using a server-side environment key.
   - The emergency page reads only the authenticated member's own profile and pre-fills details for human verification.
   - A saved address is never treated as current location. Fresh GPS remains a one-time, user-triggered browser read and is not transmitted to GreenCo or stored.
   - The page prepares a truthful dispatcher statement and opens the device dialer; it does not place a background call, contact 911, transmit coordinates to dispatch, or confirm dispatch.

## Account and privacy controls
- Argon2id password hashes and opaque server-side sessions stored as hashes in PostgreSQL.
- Member data is scoped by the authenticated server-side session; requests cannot select another member by supplying an ID.
- Same-origin checks and rate limits protect account endpoints.
- Members can edit preferences, delete emergency profile data, and permanently delete their account after re-entering their password.
- No shared personal memory/training across members.

## Required configuration before emergency profile storage works
- Existing PostgreSQL database connected through `DATABASE_URL`.
- Render secret `MEMBER_DATA_ENCRYPTION_KEY` set to a generated Fernet key. The key must be backed up securely; losing it makes encrypted emergency profiles unreadable.
- See `MEMBER_ACCOUNT_SETUP.md`.

## Validation
- GitHub Actions workflow on the latest validated head commit: **success**.
- Python compilation and full repository unittest discovery on the latest head: **167 tests passed**.
- This is not clinical validation, emergency monitoring, automated 911 integration, a penetration test, or legal/privacy review.
- Email verification, password recovery, MFA/passkeys, data export, model-backed personalization, and full autonomous concierge evolution remain outstanding.

## Release status
Draft only; not merged to `main` and not deployed. Keep emergency and account changes under review before production activation.

## Review follow-up — 2026-12-03
- Added a Settings menu with a master personalization switch and independent switches for conversation tone, detail, humor, format, interests, goals, work style, accessibility preferences, and personal evolution proposals.
- Saved settings merge by section, so changing a switch does not erase the member's other preferences.
- The deterministic navigation handler now filters the signed-in member's preferences through the enabled switches. Evolution proposals are opt-in (off by default) and cannot alter consent/settings switches.
- Added regression tests for the settings controls, effective preference filtering, preference merging, and evolution opt-in.
- Corrected the critical-event screen so a reported stroke warning sign is not suppressed merely because sudden onset was left unknown; it still routes to emergency guidance and does not diagnose.
- Updated the privacy and release-readiness documentation to reflect implemented member account deletion and current limitations.
- Latest validated commit: `2fe1eca79c9a32cf774527888056816db6317504`; GitHub Actions passed Python compilation and **167 tests**.
- Remaining production blockers: verified email, password recovery, MFA, data export, independent security/privacy review, durable database plan, and configuration/backup of `MEMBER_DATA_ENCRYPTION_KEY`. The app still has no model-backed personality engine, validated clinical system, or automated emergency dispatch.
- No merge or deployment has been performed. The stacked prerequisite pull requests remain open and unreviewed.



---

## PR #21 — Integrate full GreenCo Concierge platform and member feature set

- State: closed / draft
- Head: `feature/emergency-dispatch-script` @ `46ec14c38fcb5c614c7dd6fe563dca14c3fcf9ff`
- Base: `main` @ `de0f2a2217ebc0ed73309e2409b34669480ac850`
- Changed files: undefined; additions: undefined; deletions: undefined
- Updated: 2026-12-04T00:55:40Z
- URL: https://github.com/KingGreenland/GreenCo-concierge/pull/21

## Purpose
Stage the full GreenCo Concierge/member platform against `main` for consolidated review and testing.

## Included areas
- Individual member Concierge accounts and private preference/evolution controls
- Concierge navigation/widget and command routing
- Consent-bound adaptive learning and personalization
- Health/safety context, critical-event detection and emergency handoff preparation
- Signal Finder and connectivity policy/command modules
- Video/media project-planning foundations
- Master implementation backlog, release status and development log

## Remediation completed in this candidate
- Fixed the shared site launcher so the Concierge iframe starts hidden and opens only after visitor activation.
- Replaced the shared five-request API throttle with isolated per-purpose buckets: general APIs 60 requests/10 minutes, member registration/login 10 requests/10 minutes, complaint intake 5 requests/10 minutes.
- Fixed owner OAuth login/callback/logout and Hugging Face redirect handlers so they return immediately instead of falling through into the next route chain and attempting a second response.
- Added regression tests for launcher visibility, rate-limit bucket isolation, owner login unconfigured response and redirect response body.
- Code candidate: `e7cbb3ea838e9e32f2b97d660c69e48365f442a2`.
- Regression workflow #494: **success**.
- CodeQL workflow #101: **success**.
- Latest branch head after documentation-only updates: `c706858ef4cee5c71f28e4e0eff01737df353c41`. No application code changed after the tested code candidate.

## Remaining blockers
This source is not yet a live model-backed GPT runtime, paid media generation service, native device radio/microphone integration, encrypted peer transport, Stripe checkout/payout system, or deployed independent IP reviewer. OAuth credentials, live route verification, DB backup/restore and migration, isolated code execution, payment onboarding and legal/IP review remain open.

## Release safety
- This PR remains draft and must not be merged until full code/security/route review and P0/P1 deployment checks are complete.
- Render auto-deploys `main`; merging publishes changes to the live service.
- No paid services, spending, live money movement or deployment are authorized by this PR.
- Keep customer-facing capability claims aligned with `/api/status`.

## Member login security update
- Added persistent per-account failed-password tracking and database migration.
- Three consecutive incorrect passwords lock the account for five minutes; attempts during cooldown return HTTP 429 with the remaining wait time.
- Successful login or cooldown expiry resets the counter; account-row locking serializes concurrent attempts.
- Added regression tests for the policy and API responses.
- Regression workflow #508 (`47210127588`) passed on implementation commit `8492266bbae637d2fe1276c9c045590bbb50944a`.
- Current PR head after implementation and documentation updates: `06ec1c5cb1edc5bcaebbde58e9aa3bfc1f9731f7`.


## Formal password reset and backup recovery update
- Added member portal Forgot password, reset-password and backup-code recovery flows.
- Reset tokens: cryptographically random, SHA-256 hashed at rest, 30-minute expiry, single-use, previous links invalidated; password reset revokes all member sessions and clears failed-login lockout state.
- Backup recovery: ten one-time codes, each generated with 128 bits of randomness; only hashes are stored. Members generate/replace codes while signed in after current-password reauthentication. A used code resets the password, invalidates all remaining codes and outstanding reset links, and revokes all sessions.
- Forgot-password API uses a neutral response for existing/non-existing addresses and recovery email configuration errors; reset routes share the member-auth rate-limit bucket.
- Added PostgreSQL tables and regression tests; reset page uses no-referrer policy.
- Email delivery still requires owner configuration in Render: `PUBLIC_BASE_URL`, `SMTP_HOST`, `SMTP_FROM`, optional `SMTP_PORT` (default 587), `SMTP_USERNAME`, `SMTP_PASSWORD`. Do not paste credentials into chat or commit them.
- Existing account email addresses are not yet independently verified. End-to-end email tests, latest-head CI/CodeQL results and production release remain outstanding.
- Best-effort asynchronous security-notification emails are also sent after password reset, backup-code generation and backup-code recovery when SMTP is configured. Latest branch head after this update: `46ec14c38fcb5c614c7dd6fe563dca14c3fcf9ff`.


## Superseded by consolidated integration

This stacked/ancestor review path is superseded by [GreenCo Concierge consolidated integration PR #34](https://github.com/KingGreenland/GreenCo-concierge/pull/34). The source commits remain preserved in the consolidated branch ancestry; no code history was deleted. Reopen only if PR #34's review identifies a distinct change that must be separated.



---

## PR #22 — Add GreenCo Email Studio and provider-neutral email service

- State: closed / draft
- Head: `feature/universal-email-service` @ `d7c790487149c07dd5ed4a6790a481cc41d6c7ca`
- Base: `feature/emergency-dispatch-script` @ `46ec14c38fcb5c614c7dd6fe563dca14c3fcf9ff`
- Changed files: undefined; additions: undefined; deletions: undefined
- Updated: 2026-12-04T00:59:19Z
- URL: https://github.com/KingGreenland/GreenCo-concierge/pull/22

## Summary
- Rebrand the feature as **Greenmail**, GreenCo's planned email identity and messaging service.
- Intended user address format: `username@greenmail.com`; add username validation and an address preview.
- Add `/greenmail` as the canonical route while keeping `/email` as a compatibility alias.
- Retain formal email composition, plain-text/HTML formatting, default email-app draft handoff, copy, and owner-authenticated SMTP send path.
- Keep account recovery/security notices on the shared SMTP transport.
- Add provider status reporting that explicitly marks domain control, mailbox provisioning and inbound mail inactive.

## Important domain/brand clearance gate
Public lookup results indicate `greenmail.com` is already registered and has existing DNS/mail records. Historical USPTO records also show Greenmail, Inc. activity in electronic mail transmission, although the listed registration later expired. These are warning signals, not a legal determination. GreenCo has not verified control of `greenmail.com` or cleared the Greenmail name. Do not issue or advertise `@greenmail.com` accounts until current ICANN RDAP/domain control and qualified trademark review are complete.

## Provider status and limitations
- Mailbox provisioning, inbound mail, per-user authentication, mailbox storage, spam/abuse controls and hosted webmail are not active.
- Domain DNS (MX/SPF/DKIM/DMARC), mail-host selection and live end-to-end tests remain outstanding.
- No domain purchase, provider subscription, credentials, email sends, merge or production deployment occurred.

## Validation
GitHub Actions run #552 (`47213966324`) passed Python compilation and the full unittest regression suite on the latest branch head, including Greenmail address formatting, `/greenmail` routing and the unverified-domain status assertion.

## Superseded by consolidated integration PR #34

Its commit is an ancestor of the consolidated branch (verified by Git history comparison); its universal email service work is preserved in PR #34.

No commits were deleted. The consolidated branch retains the work and its history. This PR is closed to prevent duplicate, out-of-order merges. Review and test the consolidated branch through PR #34: https://github.com/KingGreenland/GreenCo-concierge/pull/34.



---

## PR #23 — Update google-auth requirement from <3,>=2.35 to >=2.63.1,<3

- State: open
- Head: `dependabot/pip/google-auth-gte-2.63.1-and-lt-3` @ `6da9b6d02d0f002f51e42bda23c26674fec29108`
- Base: `main` @ `7a426065820a6cd5f4fe6917f014da4a7e55004b`
- Changed files: undefined; additions: undefined; deletions: undefined
- Updated: 2026-12-04T08:50:54Z
- URL: https://github.com/KingGreenland/GreenCo-concierge/pull/23

Updates the requirements on [google-auth](https://github.com/googleapis/google-cloud-python) to permit the latest version.
<details>
<summary>Release notes</summary>
<p><em>Sourced from <a href="https://github.com/googleapis/google-cloud-python/releases">google-auth's releases</a>.</em></p>
<blockquote>
<h2>google-auth: v2.63.1</h2>
<h2><a href="https://github.com/googleapis/google-cloud-python/compare/google-auth-v2.63.0...google-auth-v2.63.1">2.63.1</a> (2026-11-21)</h2>
<h3>Bug Fixes</h3>
<ul>
<li><strong>auth:</strong> support universe_domain in jwt and _jwt_async credentials (<a href="https://redirect.github.com/googleapis/google-cloud-python/issues/19133">#19133</a>) (<a href="https://github.com/googleapis/google-cloud-python/commit/a2b9b8f9edbaa9794e639b6f796e7f36cfdd97de">a2b9b8f</a>)</li>
</ul>
</blockquote>
</details>
<details>
<summary>Changelog</summary>
<p><em>Sourced from <a href="https://github.com/googleapis/google-cloud-python/blob/main/packages/google-cloud-documentai/CHANGELOG.md">google-auth's changelog</a>.</em></p>
<blockquote>
<h1>Changelog</h1>
<p><a href="https://pypi.org/project/google-cloud-documentai/#history">PyPI History</a></p>
<h2><a href="https://github.com/googleapis/google-cloud-python/compare/google-cloud-documentai-v3.16.0...google-cloud-documentai-v3.17.0">3.17.0</a> (2026-10-29)</h2>
<h3>Features</h3>
<ul>
<li>update API sources and regenerate (<a href="https://redirect.github.com/googleapis/google-cloud-python/issues/18889">#18889</a>) (<a href="https://github.com/googleapis/google-cloud-python/commit/870524380c52ea234235e0c449f5c9aee2945283">8705243</a>)</li>
</ul>
<h2><a href="https://github.com/googleapis/google-cloud-python/compare/google-cloud-documentai-v3.15.0...google-cloud-documentai-v3.16.0">3.16.0</a> (2026-10-01)</h2>
<h3>Features</h3>
<ul>
<li>declare Python3.15 support (<a href="https://github.com/googleapis/google-cloud-python/commit/8775794508e17150023c8e7152543410014458bf">8775794</a>)</li>
</ul>
<h2><a href="https://github.com/googleapis/google-cloud-python/compare/google-cloud-documentai-v3.14.0...google-cloud-documentai-v3.15.0">3.15.0</a> (2026-06-02)</h2>
<h3>Features</h3>
<ul>
<li>regenerate google-cloud-d packages (<a href="https://redirect.github.com/googleapis/google-cloud-python/issues/17092">#17092</a>) (<a href="https://github.com/googleapis/google-cloud-python/commit/d49a2b9412b4ee9105125db36104a3e18344e0ad">d49a2b9412b4ee9105125db36104a3e18344e0ad</a>)</li>
</ul>
<h2><a href="https://github.com/googleapis/google-cloud-python/compare/google-cloud-documentai-v3.13.0...google-cloud-documentai-v3.14.0">3.14.0</a> (2026-04-02)</h2>
<h3>Features</h3>
<ul>
<li>Update comments for proto fields (<a href="https://github.com/googleapis/google-cloud-python/commit/c36aa6169035fdb14bf84b0e56e4f81291600b5a">c36aa6169035fdb14bf84b0e56e4f81291600b5a</a>)</li>
<li>Added a fields for image and table annotation output (<a href="https://github.com/googleapis/google-cloud-python/commit/c36aa6169035fdb14bf84b0e56e4f81291600b5a">c36aa6169035fdb14bf84b0e56e4f81291600b5a</a>)</li>
</ul>
<h2><a href="https://github.com/googleapis/google-cloud-python/compare/google-cloud-documentai-v3.12.0...google-cloud-documentai-v3.13.0">3.13.0</a> (2026-03-26)</h2>
<h3>Features</h3>
<ul>
<li>Allow Protobuf 7.x (<a href="https://github.com/googleapis/google-cloud-python/commit/1eb7c268482e55971966e284dac2cbeb903adcbb">1eb7c268482e55971966e284dac2cbeb903adcbb</a>)</li>
</ul>
<h3>Bug Fixes</h3>
<ul>
<li>Require Python 3.9 (<a href="https://github.com/googleapis/google-cloud-python/commit/1eb7c268482e55971966e284dac2cbeb903adcbb">1eb7c268482e55971966e284dac2cbeb903adcbb</a>)</li>
<li>Require google-api-core &gt;= 2.11.0 (<a href="https://github.com/googleapis/google-cloud-python/commit/1eb7c268482e55971966e284dac2cbeb903adcbb">1eb7c268482e55971966e284dac2cbeb903adcbb</a>)</li>
<li>Improve type checking (<a href="https://github.com/googleapis/google-cloud-python/commit/1eb7c268482e55971966e284dac2cbeb903adcbb">1eb7c268482e55971966e284dac2cbeb903adcbb</a>)</li>
</ul>
<h2><a href="https://github.com/googleapis/google-cloud-python/compare/google-cloud-documentai-v3.11.0...google-cloud-documentai-v3.12.0">3.12.0</a> (2026-03-23)</h2>
<!-- raw HTML omitted -->
</blockquote>
<p>... (truncated)</p>
</details>
<details>
<summary>Commits</summary>
<ul>
<li><a href="https://github.com/googleapis/google-cloud-python/commit/5e2132f63899ae79e32696a533c67022aa04b1ec"><code>5e2132f</code></a> chore(main): release google-auth 2.63.1 (<a href="https://redirect.github.com/googleapis/google-cloud-python/issues/19162">#19162</a>)</li>
<li><a href="https://github.com/googleapis/google-cloud-python/commit/a2b9b8f9edbaa9794e639b6f796e7f36cfdd97de"><code>a2b9b8f</code></a> fix(auth): support universe_domain in jwt and _jwt_async credentials (<a href="https://redirect.github.com/googleapis/google-cloud-python/issues/19133">#19133</a>)</li>
<li><a href="https://github.com/googleapis/google-cloud-python/commit/302fa45d2a2c21f52716fd98b4a77ba5ec97f47b"><code>302fa45</code></a> chore(main): release google-auth 2.63.0 (<a href="https://redirect.github.com/googleapis/google-cloud-python/issues/19084">#19084</a>)</li>
<li><a href="https://github.com/googleapis/google-cloud-python/commit/124e031cc5b23c4e5a6f657f955d125a4c96ab5f"><code>124e031</code></a> chore(auth): roll back <a href="https://redirect.github.com/googleapis/google-cloud-python/issues/18924">#18924</a> (<a href="https://redirect.github.com/googleapis/google-cloud-python/issues/19159">#19159</a>)</li>
<li><a href="https://github.com/googleapis/google-cloud-python/commit/441d5d132380a67312189dcf24b3833aa671ab0b"><code>441d5d1</code></a> feat(auth): gate regional access boundary lookups with experimental env var (...</li>
<li><a href="https://github.com/googleapis/google-cloud-python/commit/432925a886bef2d709afac2c59314c78f12e9b66"><code>432925a</code></a> chore: add safety linter to sqlalchemy-bigquery compiler (<a href="https://redirect.github.com/googleapis/google-cloud-python/issues/19146">#19146</a>)</li>
<li><a href="https://github.com/googleapis/google-cloud-python/commit/5fd0c992da7cb2942c44ffcc8ff873239eeb8865"><code>5fd0c99</code></a> docs(firestore): document recursive_delete return value (<a href="https://redirect.github.com/googleapis/google-cloud-python/issues/18567">#18567</a>)</li>
<li><a href="https://github.com/googleapis/google-cloud-python/commit/52dbb981eca4434b29b36fa399644344547dc053"><code>52dbb98</code></a> test(spanner): add mid-stream errors and chunking to mock server (<a href="https://redirect.github.com/googleapis/google-cloud-python/issues/19110">#19110</a>)</li>
<li><a href="https://github.com/googleapis/google-cloud-python/commit/c2b2a1da74c0b8cdcbd8b9761175b0fdacc01553"><code>c2b2a1d</code></a> feat(storage): add experimental async transfer manager interfaces (<a href="https://redirect.github.com/googleapis/google-cloud-python/issues/19105">#19105</a>)</li>
<li><a href="https://github.com/googleapis/google-cloud-python/commit/79d9cc9bb19f34c44691b63b24c058b889af3d93"><code>79d9cc9</code></a> fix(bigquery): limit ssl error workaround to insert_rows (<a href="https://redirect.github.com/googleapis/google-cloud-python/issues/18295">#18295</a>)</li>
<li>Additional commits viewable in <a href="https://github.com/googleapis/google-cloud-python/compare/google-auth-v2.48.0...google-auth-v2.63.1">compare view</a></li>
</ul>
</details>
<br />


Dependabot will resolve any conflicts with this PR as long as you don't alter it yourself. You can also trigger a rebase manually by commenting `@dependabot rebase`.

[//]: # (dependabot-automerge-start)
[//]: # (dependabot-automerge-end)

---

<details>
<summary>Dependabot commands and options</summary>
<br />

You can trigger Dependabot actions by commenting on this PR:
- `@dependabot rebase` will rebase this PR
- `@dependabot recreate` will recreate this PR, overwriting any edits that have been made to it
- `@dependabot show <dependency name> ignore conditions` will show all of the ignore conditions of the specified dependency
- `@dependabot ignore this major version` will close this PR and stop Dependabot creating any more for this major version (unless you reopen the PR or upgrade to it yourself)
- `@dependabot ignore this minor version` will close this PR and stop Dependabot creating any more for this minor version (unless you reopen the PR or upgrade to it yourself)
- `@dependabot ignore this dependency` will close this PR and stop Dependabot creating any more for this dependency (unless you reopen the PR or upgrade to it yourself)


</details>


---

## PR #24 — Add Game Creator and Advanced Bidding planning to Concierge

- State: closed / draft
- Head: `feature/game-creator-advanced-bidding` @ `2f14e76f29c17b2b6fc70822b14dcaa33726a9c9`
- Base: `feature/universal-email-service` @ `d7c790487149c07dd5ed4a6790a481cc41d6c7ca`
- Changed files: undefined; additions: undefined; deletions: undefined
- Updated: 2026-12-04T00:59:22Z
- URL: https://github.com/KingGreenland/GreenCo-concierge/pull/24

## Summary
- Add provider-neutral Game Creator planning and a downloadable HTML5 starter.
- Add a metadata-driven multi-platform catalog and market-based production/porting estimates.
- Add per-platform adaptation cost breakdowns.
- Add PS5/Xbox/Nintendo release readiness gates, including partner approval, executed platform agreement, authorized SDK/hardware, native build verification and platform certification.
- Add common QA, security/privacy, IP/asset-rights, ratings/metadata, creator agreement and human release gates.
- Add a decimal-safe GreenCo 5% game-sale commission preview and read-only release/revenue APIs.
- Retain Advanced Bidding event planning and owner-only weighted advisory bid comparison.

## PS5 publishing workflow
A creator brief leads to a design/technical plan, isolated source generation (future stage), authorized PS5 SDK build, GreenCo QA/security/IP checks, a publisher submission package, Sony partner approval and certification, then a human-approved GreenCo marketplace listing. The actual PS5 product must be distributed through an authorized PlayStation Store route; GreenCo must not represent an uncertified package as installable PS5 software.

Sony partner approval, executed developer/publisher agreement, authorized SDK/hardware and Sony certification are separate mandatory gates. GreenCo's own QA does not replace Sony certification. Official references: https://partners.playstation.net/ and https://sonyinteractive.com/en/news/blog/showing-your-game-to-playstation/

## GreenCo 5% commission example
The preview calculates 5% of confirmed settled receipts after sales tax, refunds, platform-store fees and payment-processing fees. Example: $10,000 gross - $700 tax - $200 refunds - $300 store fees - $100 processing fees = $8,700 settled net; GreenCo share $435; creator net $8,265 before other agreed contractual adjustments.

For a GreenCo-hosted direct sale, an approved marketplace processor such as Stripe Connect may support transaction fee splitting after onboarding and integration. For a PlayStation Store sale, Sony's publisher settlement is the source of truth. GreenCo cannot automatically take 5% from Sony checkout without an approved publisher/payee arrangement or a separate contractual reporting/remittance agreement. Stripe reference: https://stripe.com/connect/pricing

## Truthful capability boundaries
Implemented now: release-readiness checklist evaluator, 5% commission preview calculator, POST /api/games/release-check, and POST /api/games/revenue-preview. Both APIs are read-only previews. Evidence flags are self-reported; independent verification remains required.

Not active: model-backed source generation, native PS5 build adapter, Sony developer account, SDK/dev hardware, certification submission/approval, persistent release evidence, GreenCo product catalog/checkout, Stripe Connect, platform settlement ingestion, payment webhooks, commission collection or creator payouts. Status flags explicitly report marketplace sales and commission collection as false.

Advanced Bidding remains advisory only; no live bid intake or awards.

## Validation
GitHub Actions run #611 (47219108272) passed Python compilation and the full unittest discovery suite on code commit 96698026b8e9347baf65cfce1bda5b2d762e6fa8. The only later commit adds this validation record to the development log.

## Release safety
Draft PR only; no merge to main, production deployment, external account changes or spending. No real money is collected or paid.

## Superseded by consolidated integration PR #34

Its commit is an ancestor of the consolidated branch (verified by Git history comparison); its game creator and advanced bidding work is preserved in PR #34.

No commits were deleted. The consolidated branch retains the work and its history. This PR is closed to prevent duplicate, out-of-order merges. Review and test the consolidated branch through PR #34: https://github.com/KingGreenland/GreenCo-concierge/pull/34.



---

## PR #25 — Add governed self-improvement foundation for Code-Writing Agent

- State: closed / draft
- Head: `feature/governed-code-agent-evolution` @ `bf0f6c9d6217486e222d5c4480780dfe6becca0c`
- Base: `feature/game-creator-advanced-bidding` @ `2f14e76f29c17b2b6fc70822b14dcaa33726a9c9`
- Changed files: undefined; additions: undefined; deletions: undefined
- Updated: 2026-12-04T00:59:25Z
- URL: https://github.com/KingGreenland/GreenCo-concierge/pull/25

## Summary
Adds the first governed self-improvement layer for GreenCo's Code-Writing Agent.

- Capture bounded task outcomes and lessons without accepting raw prompts, source code, personal data or secrets.
- Score capability gaps by domain using completed, partial, blocked and failed outcomes.
- Create administrator-reviewed improvement proposals.
- Block proposals that target protected security, identity, permissions, payment, privacy, legal-release or production-deployment controls.
- Approval permits isolated-build preparation only; it never authorizes deployment.
- Expose same-origin, rate-limited learning and administrator-only proposal/review APIs.

## Current limitations
This is a learning-signal and proposal foundation, not yet a model-backed autonomous coder. Signals and proposals are process-memory only. No durable tenant memory, model provider, isolated sandbox, code execution, automatic PR creation, merge, payment action or deployment is enabled.

## Validation
Automated CI will run on this draft PR. No merge or production deployment is included.

## Superseded by consolidated integration PR #34

Its commit is an ancestor of the consolidated branch (verified by Git history comparison); its governed code-agent evolution work is preserved in PR #34.

No commits were deleted. The consolidated branch retains the work and its history. This PR is closed to prevent duplicate, out-of-order merges. Review and test the consolidated branch through PR #34: https://github.com/KingGreenland/GreenCo-concierge/pull/34.



---

## PR #26 — Add GreenCo Business Operations custom development service

- State: closed / draft
- Head: `feature/business-operations-custom-development` @ `0391d0d0a7545a0c8ed0ba4be2d406b05b961ffd`
- Base: `feature/governed-code-agent-evolution` @ `bf0f6c9d6217486e222d5c4480780dfe6becca0c`
- Changed files: undefined; additions: undefined; deletions: undefined
- Updated: 2026-12-04T00:55:28Z
- URL: https://github.com/KingGreenland/GreenCo-concierge/pull/26

## Summary
Adds Business Operations as a distinct GreenCo service for businesses that want a custom AI-assisted software development department.

- Adds public `/business-operations` page and homepage navigation/feed entry.
- Adds authenticated project intake: businesses can submit a structured brief with goals, current workflows, existing systems, constraints and requested capabilities.
- Adds PostgreSQL-backed business workspaces, project records and submission audit events.
- Adds owner-scoped project list and detail APIs. Clients cannot supply a member ID; project queries are filtered by the signed-in member's workspace ownership.
- Adds same-origin checks, request rate limits, bounded input validation and common credential-pattern rejection.
- Adds a deterministic, reviewable development plan to each project using GreenCo's existing Program Creation planning engine. Plans include approval phases and explicit execution/deployment-disabled flags.
- Adds a private project list to the page so a signed-in customer can review submitted requests and see the first plan phases.
- Defines subscription principles: private business workspace, role-based employee access, and ordinary internal program creation without a separate per-program development fee within agreed usage/capacity limits.
- Keeps internal-use tools separate from products intentionally listed/sold through GreenCo, which follow a distinct commercial rights/release workflow.
- Documents tenant isolation, privacy, authorization, sandbox and launch gates.

## Validation
GitHub Actions run #635 passed on implementation commit `9341325e5d4971313cae9393a933be32f2d23a06`: Python compilation and all **265 tests** passed, including the new workspace, authenticated API, owner-isolation, plan-generation and safety tests.

## Limitations
The workspace stores project briefs and deterministic planning documents; it does not yet have an LLM/model-backed requirements or code-generation runtime, project-stage administration, employee seats/roles, isolated coding sandbox, subscriptions, billing or production deployment. Database persistence requires the configured PostgreSQL database and existing member-account schema. No merge, production deployment, spending or paid service activation is included.\n\n## Integrated features (2026-12-03)\nPR #27 and its tested dependent PR #29/#30 stack have been incorporated into this branch. The combined feature set includes the Creator Agent beta foundation, demand-driven Plant Automation planning, named company-owned Business Concierge Matrix contracts, persistent PostgreSQL company settings/membership, and the Business Operations settings UI. The full Python compile and unittest workflow passed on the integrated source before incorporation. Live plant control, procurement, payment movement, remote federation transport, live demand ingestion and production deployment remain disabled or unconnected.\n\n## Validation result\nThe updated integrated feature commit `695aacd7c428e297e6000b22f1fddd1065af5eec` passed GitHub Actions run `47230280603`: dependency installation, Python compilation and the complete unittest regression suite all succeeded. This PR remains a draft feature branch and is not deployed to production.\n\n## Secure federated communications (2026-12-03)\nPRs #31 and #32 have been incorporated after successful full regression runs. The integrated branch now includes per-company Concierge credentials (hash-only storage, shown once), HMAC-SHA256 signed requests, timestamp/nonce replay protection, tenant-scoped durable inbox/outbox, idempotent inbound messages, owner/admin replies, signed central polling/acknowledgements, credential rotation/revocation, and HTTPS enforcement at the trusted proxy edge. The central connector still needs secret-manager pairing and deployment configuration; no production remote agent, machine control, procurement or payment movement is enabled.\n\n## Secure communications validation\nThe complete integrated feature branch passed GitHub Actions run [47231613210](https://github.com/KingGreenland/GreenCo-concierge/actions/runs/47231613210): dependency installation, Python compilation and the full unittest regression suite succeeded after secure Concierge communications and HTTPS hardening were incorporated. The branch remains an open draft feature PR; it has not been merged to the default branch or deployed.

## Superseded by consolidated integration

This stacked/ancestor review path is superseded by [GreenCo Concierge consolidated integration PR #34](https://github.com/KingGreenland/GreenCo-concierge/pull/34). The source commits remain preserved in the consolidated branch ancestry; no code history was deleted. Reopen only if PR #34's review identifies a distinct change that must be separated.



---

## PR #27 — Add GreenCo Creator Agent global automation beta foundation

- State: closed / merged
- Head: `feature/creator-agent-global-automation` @ `f3447421b277033704769e4944ebf57a3f54ab4f`
- Base: `feature/business-operations-custom-development` @ `1a4836e94e6f05bcdeb1382d216a99db35765ed9`
- Changed files: undefined; additions: undefined; deletions: undefined
- Updated: 2026-12-03T23:45:34Z
- URL: https://github.com/KingGreenland/GreenCo-concierge/pull/27

## Summary
Adds the GreenCo Creator Agent global automation beta foundation, stacked on Business Operations PR #26.

- Adds Creator Studio with six paths: create from scratch, visual reference to model, technical specs to CAD, workflow automation, CAD automation and plant integration.
- Adds specialist-agent planning roles, bounded validation, approval phases and capability reporting.
- Adds parametric OpenSCAD starter export for explicitly dimensioned rectangular blocks and cylinders.
- Adds a versionable adapter catalog for REST/webhooks, ERP/MES/WMS, AutoCAD, FreeCAD, OpenSCAD, Fusion, SOLIDWORKS, vision, sandbox and industrial protocols.
- Adds consent-gated anonymous aggregate learning signals; only allow-listed mode/outcome/tag counters are held in process memory. No raw prompts, images, customer identifiers, source code or credentials are pooled.
- Adds API endpoints for capabilities, plans, starter model generation and opt-in learning signals.
- Explicitly blocks live plant/controller writes, program downloads, machine actuation and safety-controller access.
- Documents actual beta scope and disconnected integrations in `CREATOR_AGENT_GLOBAL_AUTOMATION_BETA.md`.

## Validation
GitHub Actions run #639 passed on implementation commit `4c9fe510dc64ad4283a0e274914a1a7a82542fca`: Python compilation and all **296 tests** passed, including the Creator Agent, CAD starter export, adapter registry, API, learning-consent and industrial write-denial tests. A subsequent commit only records the passing result in the development log.

## Important limitations
This is a planning/adapter-catalog/starter-export beta foundation, not a fully connected global automation system. The UI previews image files locally and sends filename/type metadata only; no vision model or pixel analysis is connected. Native CAD application automation, actual workflow execution, industrial read connectors, PLC program retrieval, code generation, sandbox execution and deployment are not active. No live plant write is allowed. No merge, production deployment, external account, SDK purchase or paid service activation is included.\n\n## Integrated feature scope (2026-12-03)\nPR #29 and its tested Business Matrix settings increment have been incorporated into this branch. The integrated feature now includes Creator Studio planning/export foundations, demand-driven Plant Automation planning (OFF by default), named company-owned Concierge Matrix contracts, persistent company-scoped settings and membership authorization, and the Business Operations settings UI. Plant Automation does not authorize machine dispatch, controller/PLC writes, automatic purchasing or payments. Secure remote federation, real demand ingestion, connected vision/CAD/workflow runtimes and production deployment remain future milestones. The merged feature stack passed Python compilation and the full unittest suite before this integration; this updated PR head is receiving a fresh CI run.


---

## PR #28 — Add workflow, CAD, visual creator and plant automation options

- State: closed / draft
- Head: `feature/automation-cad-visual-creator` @ `bf1750526cb13e27e4be4dd3461196bc4c61de59`
- Base: `feature/business-operations-custom-development` @ `1a4836e94e6f05bcdeb1382d216a99db35765ed9`
- Changed files: undefined; additions: undefined; deletions: undefined
- Updated: 2026-12-03T23:24:54Z
- URL: https://github.com/KingGreenland/GreenCo-concierge/pull/28

Superseded by the more complete Creator Agent implementation in PR #27. PR #27 already includes the Creator Studio, visual-reference intake, technical-specification-to-CAD path, workflow automation planning, CAD adapter catalog, industrial read-only planning, OpenSCAD starter export, consent-gated aggregate learning, API endpoints and 296 passing tests. Closing this duplicate to keep one Creator Agent implementation and avoid parallel capability systems. The additional form-only options from this PR are not being merged separately.


---

## PR #29 — Add opt-in Plant Automation marketplace foundation

- State: closed / merged
- Head: `feature/plant-marketplace-automation` @ `5e2c4ef594cb4d13d53489fa73f49c53e7da46d7`
- Base: `feature/creator-agent-global-automation` @ `92cb5071300cd7b32c478c71587f38f4d5d735f1`
- Changed files: undefined; additions: undefined; deletions: undefined
- Updated: 2026-12-03T23:44:54Z
- URL: https://github.com/KingGreenland/GreenCo-concierge/pull/29

## Summary
Adds the GreenCo Creator Agent foundation, opt-in Plant Automation marketplace planning, and the first persistent federated Business Matrix layer.

- Creator Studio provides six creation paths: from scratch, visual reference, technical specifications to CAD, workflow automation, CAD automation and plant integration planning.
- Adds specialist-agent planning, validation gates, basic parametric OpenSCAD starter exports and a bounded adapter catalog.
- Adds demand-driven Plant Automation contracts: owner-authorized equipment capability profiles, integrity-checked technical-document references, demand matching and material forecasts requiring approval.
- Adds a company-owned, named Business Concierge Matrix contract and scoped central↔business handoff envelopes.
- Adds persistent PostgreSQL company matrices and memberships. A signed-in creator becomes the initial company owner.
- Adds company-specific Concierge display names and a Business Operations settings UI.
- Plant Automation is OFF by default; owners/admins can enable candidate opportunity matching and planning.
- Exposes capability endpoints and documents current implementation boundaries.

## Architecture
Each participating business owns its local Business Matrix and appoints/names its Concierge. The local matrix is the authority for its equipment, capacity, materials, operations and billing records. GreenCo's central matrix routes bounded handoffs to that named concierge and aggregates only the information needed for coordination. Company settings and matrix listings are scoped through authenticated membership rows.

## Safety and scope
Plant Automation ON means demand matching and preparation only. Each company must still accept an opportunity, and material purchases require separate approval. No arbitrary production is generated without real customer demand.

No live network discovery, controller/program download, CAD-to-machine execution, live workflow execution, PLC writes, machine dispatch, safety-system access, automatic purchasing, payment capture or vendor payout is enabled. The Creator Agent does not yet have a connected vision model, native CAD application automation, sandbox code execution or live plant connectors. Business-to-business federation envelopes are implemented as contracts; secure remote transport/authentication, signed messages, replay protection, durable handoff queues and demand ingestion remain future work. Company invitation and additional role-management workflows are also not implemented.

## Validation
The complete GitHub Actions workflow (Python compilation and unittest regression suite) passed on the stacked PR #30 head before its changes were incorporated into this branch. PR #29's updated head should receive its own validation run. This remains a draft beta and is not a production deployment.


---

## PR #30 — Add persistent company Concierge matrices and Plant Automation settings

- State: closed / merged
- Head: `feature/business-matrix-settings` @ `6c6b3919a58c1c79f42fb9ec744ab1e3b8f071de`
- Base: `feature/plant-marketplace-automation` @ `e7113f225409fdd578aefbd65787b9be7b6ec1d4`
- Changed files: undefined; additions: undefined; deletions: undefined
- Updated: 2026-12-03T23:43:56Z
- URL: https://github.com/KingGreenland/GreenCo-concierge/pull/30

## Summary
Adds a persistent company-owned Business Matrix layer on top of the Plant Automation and federation contracts.

- Adds PostgreSQL tenant records and company membership rows.
- A signed-in member creating a company matrix becomes its initial owner.
- Stores each company's business name and locally chosen Concierge display name.
- Adds an owner/admin-only Plant Automation setting, OFF by default.
- Enabling Plant Automation enables demand matching/planning only; human order acceptance and material-purchase approval remain mandatory.
- Adds authenticated, same-origin APIs to create, list, inspect and update company matrices.
- Adds a Business Operations settings UI for creating a company matrix, naming its local Concierge and changing Plant Automation.
- Adds service and HTTP API tests plus implementation-boundary documentation.

## Tenant and safety boundaries
Company settings and listing are scoped through the authenticated member's membership record. Operators and billing roles cannot change company settings. This increment does not implement invitations or role changes.

Plant Automation never authorizes automatic purchasing, order acceptance, production scheduling, machine dispatch, controller downloads, PLC writes, safety-system access or payment movement. Remote Concierge transport/authentication and durable central↔local handoff queues remain future work.

## Validation
GitHub Actions is expected to run Python compilation and the complete unittest suite on this pull request. No production deployment or merge to the default branch is performed by this change.


---

## PR #31 — Build secure federated Concierge communications

- State: closed / merged
- Head: `feature/secure-concierge-communications` @ `4783fd7d67d20492e5955e78f2c909f2578e1824`
- Base: `feature/business-operations-custom-development` @ `6a7a047b5879429b506277374ba2242769f014a7`
- Changed files: undefined; additions: undefined; deletions: undefined
- Updated: 2026-12-03T23:52:52Z
- URL: https://github.com/KingGreenland/GreenCo-concierge/pull/31

## Summary
Builds the first secure communications layer for federated company-owned Concierge Matrices.

- Adds per-company endpoint credentials, generated only by company owners/admins.
- Stores SHA-256 credential verifiers only; raw credential is returned once for secure secret-manager storage.
- Authenticates remote requests with bearer credential plus HMAC-SHA256 over timestamp, nonce, HTTP method, exact URL path and exact request body.
- Enforces a five-minute timestamp window and durable per-company nonce replay protection.
- Adds durable, tenant-scoped inbound message storage with message-ID idempotency.
- Adds company owner/admin reply queue, signed central polling and acknowledgement endpoints.
- Adds credential rotation and revocation APIs.
- Adds Business Operations UI for one-time credential generation and company inbox/reply review.
- Adds protocol documentation and regression tests.

## Security and scope
HTTPS is required at the deployment edge. Credentials must be stored in a secret manager and never committed to source code or browser storage. The central connector still needs to be paired/configured with the one-time credential; this PR does not claim the production central agent or remote transport is deployed.

Message payloads are allow-listed summaries and requested actions only. No machine commands, PLC writes, controller downloads, safety-system access, automatic purchasing, payment instructions or money movement are supported. A queued reply is not an order acceptance or authorization to spend.

## Validation
GitHub Actions should run Python compilation and the full unittest regression suite. This is a draft feature increment stacked on the existing Business Operations feature branch; it is not a production deployment.


---

## PR #32 — Harden secure Concierge transport with HTTPS enforcement

- State: closed / merged
- Head: `feature/secure-concierge-hardening` @ `b55d4e85f662cc1cc19300342eb3ad2bfa20eac2`
- Base: `feature/business-operations-custom-development` @ `fc30a5f9f7e11bb4f8e7a43390453a40b618dd22`
- Changed files: undefined; additions: undefined; deletions: undefined
- Updated: 2026-12-03T23:54:23Z
- URL: https://github.com/KingGreenland/GreenCo-concierge/pull/32

## Summary
Adds deployment-edge hardening to the secure Concierge communications foundation.

- Signed inbound, central polling and acknowledgement endpoints now require TLS or a trusted reverse-proxy `X-Forwarded-Proto: https` signal.
- Adds a company administrator control to revoke the active endpoint credential.
- Adds regression coverage for HTTPS enforcement and documents the trusted proxy requirement.

## Validation
GitHub Actions will run Python compilation and the complete unittest suite. This remains a feature-branch change, not a production deployment.


---

## PR #33 — Add central Concierge connector and full program completion audit

- State: closed / draft
- Head: `feature/final-program-readiness-and-central-connector` @ `1e3307a6c65d134ae1247d34c28321f728684507`
- Base: `feature/business-operations-custom-development` @ `0391d0d0a7545a0c8ed0ba4be2d406b05b961ffd`
- Changed files: undefined; additions: undefined; deletions: undefined
- Updated: 2026-12-04T00:55:32Z
- URL: https://github.com/KingGreenland/GreenCo-concierge/pull/33

## Summary
- Adds a central-side signed HTTPS client for company Concierge federation.
- Enforces exact approved hostname allow-lists, HTTPS-only peer origins, no redirects, bounded timeouts and response size, UUID/company-Concierge identity validation, and restricted federation API paths.
- Implements signed send, reply polling and acknowledgement calls using the existing HMAC timestamp/nonce/method/path/body protocol.
- Keeps credentials caller-supplied for managed-secret resolution; the module does not persist or log raw credentials.
- Adds focused transport tests and a comprehensive cross-conversation completion audit covering implemented foundations, incomplete integrations, release gates and owner constraints.
- Links the full audit from the master implementation backlog and records the work in the development log.

## Validation
- GitHub Actions run [666](https://github.com/KingGreenland/GreenCo-concierge/actions/runs/47233398386) passed on final PR head `52cf5b718f40a1b455c11920dd6f416e3397e543`.
- Dependency installation, Python compilation and the complete unittest regression suite passed.
- The connector client is tested as a library; this PR does not add a background worker, secret-manager integration or live production pairing.

## Release boundary
Draft PR stacked on `feature/business-operations-custom-development`. No merge to `main` or Render deployment is performed. Paid services and all consequential external actions remain disabled pending explicit approval.

## Superseded by consolidated integration

This stacked/ancestor review path is superseded by [GreenCo Concierge consolidated integration PR #34](https://github.com/KingGreenland/GreenCo-concierge/pull/34). The source commits remain preserved in the consolidated branch ancestry; no code history was deleted. Reopen only if PR #34's review identifies a distinct change that must be separated.



---

## PR #34 — Consolidate GreenCo Concierge feature stack for final integration review

- State: open / draft
- Head: `feature/final-program-readiness-and-central-connector` @ `1b30cce9b115dfb96f70b084e9761081b0a7b6c9`
- Base: `main` @ `7a426065820a6cd5f4fe6917f014da4a7e55004b`
- Changed files: undefined; additions: undefined; deletions: undefined
- Updated: 2026-12-04T13:19:35Z
- URL: https://github.com/KingGreenland/GreenCo-concierge/pull/34

## Purpose
Single consolidated integration-review candidate for GreenCo Concierge: member Concierge, personalization/adaptive learning, safety/emergency, email/game, governed evolution, Business Operations, Creator/CAD, Plant Automation, Business Matrix and secure federation.

## Branch continuity — reconciled December 4, 2026
- Current mainline checkpoint: `7a426065820a6cd5f4fe6917f014da4a7e55004b`.
- Consolidated feature branch is a two-parent integration of mainline and the staged feature stack; no feature history was deleted.
- Latest candidate head verified during this audit: `113fbe3b7a18069efb799b2f83de04ddefd52bda`.
- Comparison against main: 401 commits ahead, 0 behind; merge base is the current main SHA. GitHub currently reports the PR mergeable. PR #34 remains OPEN and DRAFT; no merge is authorized.
- Second-pass audit addendum: `CONVERSATION_TO_PROGRAM_AUDIT_ADDENDUM_2026-12-04.md`. Newly explicit register IDs: PROD-01, MEDIA-01, EMAIL-01, GAME-01, GAME-02, SOCIAL-09 and WEB-01. These are tracked requirements, not claims of operational completion.
- Superseded product-feature PRs closed: #11, #13, #14, #15, #16, #17, #18, #21, #22, #24, #25, #26 and #33. Their source commits remain preserved in this consolidated branch. PR #11's governance code/docs/tests are included with added credential and protected-control hardening. PR #19 and #28 were already closed unmerged; #27, #29, #30, #31 and #32 were already merged into the stacked feature ancestry. PR #12 remains closed unmerged with navigation/widget source recovered in the candidate.
- Dependabot PRs #6, #7, #8, #9 and #23 remain open for separate dependency review.

## Verification boundary
No exact-current-head GitHub Actions test or CodeQL run has been confirmed for `113fbe3b7a18069efb799b2f83de04ddefd52bda`. Earlier successful runs apply only to earlier commits. A local clone/test attempt was blocked by unavailable DNS resolution for github.com. Keep this PR draft until Tests and CodeQL pass on the exact head, followed by dependency/secret review, tenant/federation integration and security acceptance, IP-release gate checks and runtime acceptance.

## Release gates
No production merge or Render deployment is authorized. No spending, paid service activation, payment collection, trading, transfers, procurement, vendor commitments or machine control are enabled. Plant operations, payments, IP release and financial execution remain disabled pending their separate safety, legal, provider and owner approvals.



---

## PR #35 — CI verification only — consolidated Concierge candidate

- State: closed / draft
- Head: `audit/verify-consolidated-candidate-2026-12-04` @ `41b08cff4cbc879962ece2adbf194c7cfb8557a2`
- Base: `feature/final-program-readiness-and-central-connector` @ `ba23683750c2035f76714133b24b98e86a01d3c5`
- Changed files: undefined; additions: undefined; deletions: undefined
- Updated: 2026-12-04T00:45:54Z
- URL: https://github.com/KingGreenland/GreenCo-concierge/pull/35

Documentation-only verification PR. The head branch is based on consolidated candidate commit `de2752973054c1d0058a48251ace63af50b28206`; it changes only DEVELOPMENT_LOG.md to trigger the existing pull-request regression and CodeQL workflows against the candidate source tree. Do not merge this PR. It does not authorize main integration, Render deployment, spending, payment activation, or plant control. Close after recording workflow evidence.


---

## PR #36 — CI verification only — consolidated candidate 8d44a054

- State: closed
- Head: `audit/verify-candidate-8d44-2026-12-04` @ `85d6f5a586fc40c0423a5c42c0f5348c55bd4012`
- Base: `feature/final-program-readiness-and-central-connector` @ `8d44a0545699a2dae376a8ad44a06ad7dc5e1980`
- Changed files: undefined; additions: undefined; deletions: undefined
- Updated: 2026-12-04T00:52:27Z
- URL: https://github.com/KingGreenland/GreenCo-concierge/pull/36

Documentation-only child PR for exact-head verification. Base branch contains consolidated candidate `8d44a0545699a2dae376a8ad44a06ad7dc5e1980`; the head adds only a DEVELOPMENT_LOG.md note. This PR exists to trigger the existing regression and CodeQL workflows against the candidate source tree. **Do not merge this PR.** It does not authorize main integration, Render deployment, spending, payment activation or machine control. Close after recording workflow evidence.


---

## PR #37 — Add GreenCo pre-funded investment account and separate sales checkout policy

- State: open / draft
- Head: `feature/currency-monetization-and-cash-digital-ramp` @ `5c622cb5d687a325476ab52450e646d530ced8f4`
- Base: `feature/final-program-readiness-and-central-connector` @ `47f31c39f192e179bd1de2558f9f31f21f5e722a`
- Changed files: undefined; additions: undefined; deletions: undefined
- Updated: 2026-12-04T01:32:53Z
- URL: https://github.com/KingGreenland/GreenCo-concierge/pull/37

## Owner-approved financial separation
GreenCo has two separate financial domains.

### Sales and marketplace checkout
Sales checkout may support customer-authorized bank payments, debit cards, credit cards and digital wallets, subject to the sales processor's approval and integration. This is ordinary purchase checkout only.

### Higher-risk investment and funding area
Investment use is pre-funded-account-only. No direct bank debit/pull initiated by GreenCo, no credit/debit card funding, no credit line, BNPL or borrowed funds, and no physical cash. The customer authorizes payment through an approved digital account/provider. A checkout redirect or authorization is not receipt: only authenticated settlement confirmation to a bank/custodian/provider-approved customer-funds destination plus reconciliation can establish funded status. Customer principal must not be commingled with GreenCo operating cash.

Only a verified funded account may request conversion. Investment allocation requires a separate customer instruction and approved broker/custodian. No automatic trade occurs simply because the account is funded.

## Added
- `FINANCIAL_AREA_SEPARATION_AND_PREFUNDED_ACCOUNT_POLICY.md` records the owner-approved distinction and account lifecycle.
- `financial_funding_policy.py` supplies fail-closed eligibility gates for investment funding and a separate sales checkout policy.
- `GET /api/finance/funding-policy` and `GET /api/finance/sales-checkout-policy` expose policy status.
- Unit tests cover prohibited investment funding methods, settlement gating and separation from sales checkout.
- Master register updated with FIN-21.
- Prior digital receipt plan, FIN-20 and `GET /api/finance/digital-payment-flow` retained.

## Critical boundaries
Current code is policy/readiness only. No payment processor, provider checkout, account opening, settlement webhook, safeguarded/FBO account, customer-funds ledger, conversion execution, brokerage, custody or investment allocation is connected. No customer money is accepted or moved. No provider account, paid plan, contract or purchase is activated.

The proposed 5% remains a disclosed GreenCo service fee, not a tax; actual fee collection requires signed customer terms, provider agreement and legal approval. Pennsylvania and federal legal review is required for the exact customer-funds, custody, transmission and investment structure.

## Verification and release
Tests were added but no GitHub Actions run is available for the latest exact head. PR remains draft and unmerged. Do not merge or deploy until exact-head CI, security review, provider/custodian approval, legal review and explicit owner approval.


---

## PR #38 — Add governed investment bot research and paper-trading foundation

- State: open / draft
- Head: `feature/investment-bot-paper-trading-foundation` @ `e93158766bc596edf6ed3daba798d1b24ced8287`
- Base: `feature/currency-monetization-and-cash-digital-ramp` @ `5c622cb5d687a325476ab52450e646d530ced8f4`
- Changed files: undefined; additions: undefined; deletions: undefined
- Updated: 2026-12-04T01:38:48Z
- URL: https://github.com/KingGreenland/GreenCo-concierge/pull/38

## Added
- Six-level investment research and paper-trading bot role architecture.
- SMA crossover, momentum and mean-reversion strategy research over caller-supplied historical bars.
- Long-only single-instrument backtesting with capped exposure, estimated fees/slippage and drawdown halt.
- Owner-authenticated paper-backtest API and capability status endpoint.
- Unit tests, implementation plan and FIN-22 through FIN-24 master register entries.
- Corrected a stale federation capability test expectation: connector source exists, but live pairing remains disabled.

## Safety boundary
No live market feed, broker, custody, customer funds, wallet, money movement, scheduler or live order execution is included. This is not a live investment service and does not promise returns. Existing pre-funded investment-account policy remains separate; funded status is not permission to trade.

## Verification
GitHub Actions will run against this branch. Do not merge or deploy until exact-head tests, CodeQL, review and all required legal/provider gates pass. No paid provider, account, purchase, trade or customer-fund activity is authorized.


---

## PR #39 — Add global Investment Intelligence Manager and bot promotion governance

- State: open / draft
- Head: `feature/global-investment-intelligence-manager` @ `489bed2f819638c55c6231cbeec5feb62ce40cff`
- Base: `feature/investment-bot-paper-trading-foundation` @ `e93158766bc596edf6ed3daba798d1b24ced8287`
- Changed files: undefined; additions: undefined; deletions: undefined
- Updated: 2026-12-04T01:45:52Z
- URL: https://github.com/KingGreenland/GreenCo-concierge/pull/39

## Added
- Separate Investment Intelligence Manager supervisory engine above the investment bot fleet.
- Global market scope model for extensible market IDs, asset classes, currency pairs and country/jurisdiction identifiers.
- Trial evaluation for paper-only strategy results using observations, trade count, return, drawdown, volatility and profit factor.
- Structured strategy-development recommendations tied to failed trial gates.
- Sequential research-only advancement: sandbox → extended paper → shadow review → research approved.
- Required gates for licensed data, jurisdiction review, out-of-sample validation and independent risk review.
- Owner-authenticated manager evaluation endpoint and capability status endpoint.
- Tests, implementation plan and FIN-25 through FIN-27 master register entries.

## Important implementation boundary
The current manager is a deterministic supervisory/evaluation engine, not yet a generative LLM-backed AI agent. The separate AI reasoning layer, persistent experiment registry and autonomous strategy-code improvement workflow remain future work. The current manager evaluates and recommends; it does not rewrite strategies.

Global identifiers do not mean all countries, instruments, providers or currencies are currently connected or legally cleared. No live global data feed, customer investment advice, brokerage execution or customer-funds access is included. Manager promotions are research-only; live trading remains disabled.

## Verification
GitHub Actions must pass on the exact latest head and the integration must be reviewed. Keep draft/unmerged until then. No deployment, paid data provider, account, purchase, trade or customer-fund activity is authorized.


---

## PR #40 — Add governed global market reconnaissance agent foundation

- State: open / draft
- Head: `feature/global-market-reconnaissance-agent` @ `3fb21ed3f7eb45eaeeac83fa3ac90e797ecc55d7`
- Base: `feature/global-investment-intelligence-manager` @ `489bed2f819638c55c6231cbeec5feb62ce40cff`
- Changed files: undefined; additions: undefined; deletions: undefined
- Updated: 2026-12-04T01:52:31Z
- URL: https://github.com/KingGreenland/GreenCo-concierge/pull/40

## Added
- Separate Global Market Intelligence & Reconnaissance Agent foundation.
- Source registry validation with jurisdiction, terms and commercial-use checks; unverified sources remain quarantined.
- Voluntary AI-agent invitation drafting with owner approval before sending and recipient opt-in.
- Strategy submission quarantine pending provenance, IP/license review and independent reproduction.
- Descriptive historical pattern metrics: returns, volatility, drawdown, trend and optional benchmark correlation.
- Capability status that explicitly reports no live feeds, scheduler, outbound messaging, persistent registry or predictive LLM layer.
- Unit tests and implementation plan.

## Safety and authority
No unauthorized scraping, private-account access, impersonation, credential collection or unsolicited messages. No live trading, orders, customer-funds access or personalized investment advice. Paid providers, external account connections and invitations require owner approval. Global identifier support does not imply actual country coverage or legal clearance.

## Integration status
This is a staged foundation on top of PR #39's Investment Intelligence Manager branch. It is not yet wired into app.py routes, persistent storage, a scheduler, external data feeds or a model-backed agent. Keep draft/unmerged pending exact-head CI and integration review. No deployment or spending authorized.


---

## PR #41 — Add governance foundation for optional AI autonomous investing

- State: open / draft
- Head: `feature/ai-autonomous-investing-governance` @ `5a00c75bdfa6a5223fef6c45707566d726c93335`
- Base: `feature/global-market-reconnaissance-agent` @ `3fb21ed3f7eb45eaeeac83fa3ac90e797ecc55d7`
- Changed files: undefined; additions: undefined; deletions: undefined
- Updated: 2026-12-04T02:10:10Z
- URL: https://github.com/KingGreenland/GreenCo-concierge/pull/41

## Implemented on this staged branch

### Optional member autonomous-investing foundation
- Explicit Off / Autonomous Paper modes; live mode is rejected.
- Member-session-scoped PostgreSQL settings, risk mandate, disclosure version/acceptance, audit events and paper-run history.
- Member control panel on Funding & Markets with enable/disable, risk limits, permitted market categories, historical data input, run results and history.
- Paper-only historical single-instrument backtests using caller-supplied OHLCV data.
- Per-order sizing cap, daily-loss stop, total-drawdown stop, estimated fees/slippage and simulated fills.
- Paper-run results are passed to the Investment Intelligence Manager for research-stage evaluation when market metadata is supplied.

### Global market intelligence foundation
- Persistent source/license registry with owner attestations followed by a separate independent reviewer rights decision before commercial research intake.
- HTTPS-only independent-review queue and review endpoint using the separately configured reviewer token.
- Owner-only voluntary AI-agent invitation drafts; owner approval does not send messages.
- Strategy submissions require voluntary, non-confidential and rights-to-share attestations and remain quarantined.
- Approved-source market observation intake with dataset hashes and market matrix summaries.
- Pre-registered forecasts must cite a stored approved dataset; outcomes can be scored after the target horizon to measure directional accuracy and absolute error.
- Owner-only admin APIs for source, invitation, strategy, observations, forecasts and matrix records.

### Governance
- Live investing remains unavailable: no broker connection, live orders, custody, customer-funds access, KYC or money movement.
- No paid data feed or provider connected.
- No web crawling, unauthorized scraping, credential collection, impersonation, unsolicited messaging or automatic invitation delivery.
- No LLM-generated investment predictions or continuous scheduler yet; current strategy and manager logic is deterministic.
- Market identifiers and data ingestion do not prove market access, data licensing or legal eligibility.
- A disclaimer is not sufficient legal authorization. Live activation requires separate customer consent, risk limits, jurisdiction/provider/legal clearance, safeguarded accounts, independent strategy/risk validation, monitoring, kill switch and separate owner release.

### Verification / deployment
- GitHub Actions test suite: **462 tests passed** on code commit `2e5df332f86c858da9b37e4676a3c4d17f86b986`.
- CodeQL security analysis: **passed** on that same code commit.
- Subsequent commits update documentation only; no code changes after the verified code commit.
- Keep this PR draft and unmerged. It is not deployed to Render.
- No spending, paid service, account creation, invitation send, trade or customer-funds action is authorized.


---

## PR #42 — Harden autonomous investing and market-source review controls

- State: open / draft
- Head: `feature/autonomous-investing-hardening-and-observability` @ `bb89c1552f5ede989d01589d866504b4887bdc7d`
- Base: `feature/ai-autonomous-investing-governance` @ `5a00c75bdfa6a5223fef6c45707566d726c93335`
- Changed files: undefined; additions: undefined; deletions: undefined
- Updated: 2026-12-04T02:13:32Z
- URL: https://github.com/KingGreenland/GreenCo-concierge/pull/42

## Scope
This follow-on hardening PR is based on the staged autonomous-investing implementation in PR #41.

### Changes
- Reject non-finite risk fractions, malformed asset allowlists, duplicate categories and non-boolean leverage flags.
- Validate disclosure payload types and reject unknown paper-mode disclosure identifiers.
- Reject malformed member investing modes before persistence.
- Move independent market-source review mutation from GET to authenticated HTTPS POST; add same-origin checks and rate limiting.
- Add regression tests for malformed governance inputs, disclosure handling and HTTP method boundaries.
- Update the autonomous investing implementation plan with completed hardening and remaining beta gates.

### Current limits
- Paper simulation only; no broker, live orders, custody or customer-funds access.
- The current strategy engine and Investment Intelligence Manager are deterministic, not a generative AI investment manager.
- No live market-data feed or continuous monitoring scheduler is connected.
- No paid provider, spending or account activation.

### Verification — exact head bb89c1552f5ede989d01589d866504b4887bdc7d
- GreenCo Concierge tests: passed (run 924).
- CodeQL security analysis: passed (run 356).
- PR is mergeable at latest check, but remains draft and unmerged.

Not deployed to Render. No live investing or customer-funds capability is enabled.


---

## PR #43 — Clarify unsupported derivatives in paper trading selector

- State: open / draft
- Head: `fix/paper-market-selector` @ `707258abea5184c0240538d7ff09a6fccf4796ab`
- Base: `feature/ai-autonomous-investing-governance` @ `5a00c75bdfa6a5223fef6c45707566d726c93335`
- Changed files: undefined; additions: undefined; deletions: undefined
- Updated: 2026-12-04T02:16:28Z
- URL: https://github.com/KingGreenland/GreenCo-concierge/pull/43

## Change
- Disable the derivatives option in the member paper-trading market selector.
- Correct the option markup so the selector remains well-formed.

## Reason
The current single-instrument paper simulator explicitly does not model derivatives. The previous UI allowed selecting derivatives even though the server correctly rejects that asset class. This makes the UI match the backend capability boundary.

## Scope
UI-only clarification. No live market data, broker connection, order execution, customer-funds access, or deployment. Stacked on draft PR #41; keep this draft until the parent feature is reviewed and exact-head CI passes.


---

## PR #44 — Build Investment Matrix virtual market training

- State: open / draft
- Head: `feature/investment-matrix-virtual-market-training` @ `317ab112498572b796bb26edea8400945343532e`
- Base: `feature/investment-bot-paper-trading-foundation` @ `e93158766bc596edf6ed3daba798d1b24ced8287`
- Changed files: undefined; additions: undefined; deletions: undefined
- Updated: 2026-12-05T04:23:13Z
- URL: https://github.com/KingGreenland/GreenCo-concierge/pull/44

## Purpose
Build the GreenCo Investment Matrix virtual training foundation and run a 24-hour, read-only real-market reference observation alongside paper strategy testing.

## Included
- Six assigned quantitative research/risk roles with isolated virtual markets and strategy backtests.
- Read-only quote observation for SPY, QQQ, EURUSD=X, GLD and BTC-USD.
- Five sequential observation segments of 4 hours 48 minutes each (24 hours total), sampling approximately once per minute and retaining raw observations/data gaps.
- Final compiler with observed return, sampled volatility, high/low, peak-to-trough drawdown and cost-adjusted paper strategy results.
- Configurable itemized costs applied to both each agent's strategy and its buy-and-hold benchmark: broker commission, per-share/minimum/fixed ticket charges, half-spread, slippage, applicable US equity sell-side regulatory pass-through estimates, and one configured transfer/withdrawal charge.
- Fee presets for listed equities, an alternate IBKR Pro tiered example, FX, commodity-linked ETFs, digital assets and cross-asset stress; ACH, domestic wire and crypto-network transfer scenarios are configurable.
- Unit tests cover fee calculations, transfer deductions, benchmark cost parity, market-feed parsing and order affordability.

## Reference fee schedules
- SEC Section 31 rate for covered US equity sales: $20.60 per $1 million, or 0.206 bps, effective April 4, 2026: https://www.sec.gov/rules-regulations/fee-rate-advisories/2026-2
- FINRA 2026 Trading Activity Fee reference: $0.000195/share, maximum $9.79 per covered trade: https://www.finra.org/rules-guidance/rulebooks/corporate-financing/2026
- IBKR Pro tiered example: $0.0035/share with $0.35 minimum: https://www.interactivebrokers.com/en/pricing/commissions-stocks.php
- Coinbase Exchange low-volume example maker/taker fees: 40/60 bps; tiers and products vary: https://help.coinbase.com/en/exchange/trading-and-funding/exchange-fees
- Spread, slippage, FX, cross-asset and transfer defaults are explicitly labelled assumptions/placeholders, not guaranteed broker quotes. Actual charges depend on broker, account tier, instrument, route, order type, transfer method and market conditions. Replace presets with actual account schedules before any real-world decision.

## Safety and limitations
- Observation and paper research only. No broker, wallet, custody, customer funds, live orders, payments or trade execution.
- Provider quotes may be delayed, sparse or unavailable; markets may be closed. Missing data is recorded, never replaced with synthetic prices in the real-market observation log.
- Provider commercial redistribution rights have not been independently validated. Internal research only pending review.
- Matrix roles remain deterministic quantitative strategy runners, not independent GPT/LLM agents. Results are not personalized investment advice or forecasts and do not guarantee future performance.

## Verification and rollout
- Regression tests and CodeQL both passed on the fee-model integration revision (commit dcb1fdead1423a806183e60754940c495fd437cd).
- A follow-up order-affordability guard and dedicated regression test were added afterward; these final small changes still need a fresh exact-head CI result.
- The 24-hour observation workflow is running on the fee-model integration revision; the complete report is not available yet.
- Changes remain staged in this draft PR and are not merged or deployed to production. Do not merge or deploy until final exact-head checks, data quality, fee assumptions and integration review are complete and the owner approves.


---

## PR #45 — Fix federation capability status regression

- State: closed / draft
- Head: `fix/audit-regression-status-report` @ `abc17a543fce7d1f16907e746b5b2aef49d6a8f7`
- Base: `feature/final-program-readiness-and-central-connector` @ `47f31c39f192e179bd1de2558f9f31f21f5e722a`
- Changed files: undefined; additions: undefined; deletions: undefined
- Updated: 2026-12-04T02:46:50Z
- URL: https://github.com/KingGreenland/GreenCo-concierge/pull/45

Superseded by draft PR #46, which includes this exact federation capability-test correction plus the durable learning aggregate implementation and updated audit documentation. The source commit remains in PR #46's branch ancestry; no code was lost or merged to main.


---

## PR #46 — Persist privacy-minimized agent learning aggregates

- State: open / draft
- Head: `feature/durable-learning-aggregates` @ `1ce363a67680d9edd992a3fc3673e7d3b4a52c86`
- Base: `feature/final-program-readiness-and-central-connector` @ `47f31c39f192e179bd1de2558f9f31f21f5e722a`
- Changed files: undefined; additions: undefined; deletions: undefined
- Updated: 2026-12-04T02:46:47Z
- URL: https://github.com/KingGreenland/GreenCo-concierge/pull/46

## Summary
- Correct the federation capability-report test to match the staged candidate's explicit status values while continuing to assert that transport is not live-paired and automatic payments remain disabled.
- Add optional PostgreSQL persistence for aggregate counts by coding-agent capability domain and task outcome.
- Keep issue/lesson text process-local; only minimized counters persist.
- Fail closed if configured durable storage is unavailable instead of claiming an observation was recorded.
- Expose actual durable-learning readiness in the agent evolution status response.
- Update the master backlog, self-evolution architecture and development log with verified status and outstanding release gates.

## Verification
- Exact head: `1ce363a67680d9edd992a3fc3673e7d3b4a52c86`
- Regression workflow run `47254027048`: passed.
- CodeQL workflow run `47254027051`: passed.

## Boundaries
- Durable aggregates preserve task outcome statistics; they do not train/fine-tune a model, create autonomous strategy changes, or execute proposals.
- No provider calls, spending, payments, trading, or deployment are enabled.
- Draft PR against the consolidated feature candidate; no merge to main or production deployment.


---

## PR #47 — Update psycopg and align CI authentication tests

- State: open / draft
- Head: `fix/dependabot-psycopg-ci-alignment` @ `2554e88cd35cfbd49b816102bea51ab7587e5efe`
- Base: `main` @ `7a426065820a6cd5f4fe6917f014da4a7e55004b`
- Changed files: undefined; additions: undefined; deletions: undefined
- Updated: 2026-12-04T02:47:49Z
- URL: https://github.com/KingGreenland/GreenCo-concierge/pull/47

## Summary
- Carry forward the Dependabot psycopg update to psycopg >=3.3.9,<4.
- Align the stale test_app.py on the dependency branch with current main's owner allowlist and protected IP-console expectations. This removes a test that incorrectly treated an outsider as an authorized owner and restores the current owner-authenticated IP-console test.

## Verification
- Regression and CodeQL workflows will run on this exact branch before any merge consideration.

## Boundaries
- This is a source/test update only. No production deployment, paid service, credential change, or payment activation is included. Draft review; do not merge without exact-head checks and release review.


---

## PR #48 — Add durable member project workspaces and workflow API

- State: open / draft
- Head: `feature/member-project-workspaces` @ `7caae54d6e8d6970084ec94f7236a4993c848741`
- Base: `feature/final-program-readiness-and-central-connector` @ `47f31c39f192e179bd1de2558f9f31f21f5e722a`
- Changed files: undefined; additions: undefined; deletions: undefined
- Updated: 2026-12-04T03:02:33Z
- URL: https://github.com/KingGreenland/GreenCo-concierge/pull/48

## Summary
- Add tenant-scoped PostgreSQL project workspaces and durable project event history.
- Connect authenticated, same-origin, rate-limited project list/detail/create/workflow APIs; member identity is derived from the signed-in session.
- Add a customer-facing project creation workspace, status/history views and explicit approval controls in member.html.
- Require explicit member approval before moving into build and before marking delivery complete.
- Add unit and HTTP route coverage for validation, tenant isolation, authentication, cross-origin rejection and approval gates.
- Add real PostgreSQL integration tests using an ephemeral PostgreSQL 16 service in GitHub Actions.
- Correct staged federation capability regression expectations without claiming live remote pairing or automatic payments.

## Verification on latest source head
- Source head: `7caae54d6e8d6970084ec94f7236a4993c848741`.
- Push regression workflow `47255988083`: passed (416 tests; Python compilation passed).
- PostgreSQL integration job in `47255988083`: passed (2 real database tests covering persistence, two-member isolation, lifecycle and approval gates).
- Pull-request regression + PostgreSQL workflow `47255992377`: both jobs passed.
- CodeQL push workflow `47255988119`: passed.
- CodeQL pull-request workflow `47255992441`: passed.

## Acceptance boundary
Stage 1 source, route, UI, real-PostgreSQL integration and CodeQL checks are complete in this draft candidate. A separate live-browser acceptance against a configured staging deployment remains desirable; this PR is not merged or deployed.

This PR does not yet provide the LLM runtime, code sandbox, file uploads/artifact storage, research connector or autonomous specialist agents. Those are subsequent build stages.

Target: consolidated integration candidate branch, not main. Draft only; no production merge or deployment.


---

## PR #49 — Add secure private file and media intake to project workspaces

- State: open / draft
- Head: `feature/project-file-media-intake` @ `95fff5e92d8e57085b49d414492ec7021a46c55a`
- Base: `feature/member-project-workspaces` @ `7caae54d6e8d6970084ec94f7236a4993c848741`
- Changed files: undefined; additions: undefined; deletions: undefined
- Updated: 2026-12-04T03:23:29Z
- URL: https://github.com/KingGreenland/GreenCo-concierge/pull/49

## Summary
- Add private PostgreSQL-backed project attachments with per-file, per-project and per-member quotas.
- Accept one authenticated multipart upload per request; derive ownership from the signed-in member session and project owner relationship.
- Validate filenames, allowlisted extensions, content signatures, UTF-8 text, JSON, STEP/DXF structure and OpenXML package paths/size/expansion limits.
- Provide member-scoped list, attachment-only download and deletion routes.
- Add customer controls to upload, list, download and delete files inside each project card; file-list requests load only when a member opens the attachment panel.
- Add a durable scan queue and clean-only future AI file retrieval gate.
- Add a ClamAV INSTREAM client that fails closed and rejects public TCP destinations after DNS resolution.
- Add an optional scan worker, disabled until CLAMD_HOST and (optionally) CLAMD_PORT are configured to a private ClamAV endpoint. No scanner service is provisioned by this PR.
- Add unit, HTTP route and real PostgreSQL integration tests.
- Document formats, limits, configuration and operational boundaries in PROJECT_FILE_INTAKE.md.

## Security and operational boundaries
- 10 MB maximum per file, 30 MB per project, 100 MB per member, 30 files per project.
- Server-side content type and content validation; client MIME headers are ignored.
- Files are stored as private PostgreSQL BYTEA records, not public filesystem paths. Downloads require authenticated owner checks and are forced as attachments with nosniff.
- Files remain quarantined until ClamAV is configured and returns a clean verdict. Scanner errors, timeouts and unavailable service never count as clean.
- ClamAV TCP is unauthenticated; code permits it only when every resolved address is private, loopback or link-local. Never expose the ClamAV port publicly.
- Even after a clean scan, the AI/model gateway is not yet connected, so this PR does not make files available to agents.
- No paid storage provider, scanner service, public sharing, file execution, production merge or deployment.

## Verification on current PR head
- Head: 95fff5e92d8e57085b49d414492ec7021a46c55a.
- Pull-request regression suite: passed (run 47257755595).
- Real PostgreSQL integration job: passed (run 47257755595).
- CodeQL: passed (run 47257755600).
- A push-triggered CodeQL run also passed (47257746628). An older push regression run remained queued; the pull-request regression and PostgreSQL jobs are the acceptance evidence.

Draft stacked PR targeting the Stage 1 project-workspace branch. No merge or deployment.


---

## PR #50 — Add provider-neutral AI gateway and specialist project assistant

- State: open / draft
- Head: `feature/provider-neutral-model-gateway` @ `047e8ce9696676f5beb9e7bf9289cc9f1a4d404d`
- Base: `feature/project-file-media-intake` @ `95fff5e92d8e57085b49d414492ec7021a46c55a`
- Changed files: undefined; additions: undefined; deletions: undefined
- Updated: 2026-12-04T03:34:26Z
- URL: https://github.com/KingGreenland/GreenCo-concierge/pull/50

## Stage 3 — Provider-neutral AI gateway and specialist reasoning

### Implemented
- Provider-neutral gateway and registry with four adapters: OpenAI Responses API, Anthropic Messages API, Google Gemini generateContent and a generic GreenCo JSON contract for a reviewed proxy.
- OpenAI adapter sets `store=false` and requests no tools; Anthropic and Gemini use their official message/content and usage contracts.
- Owner-only gateway enablement, provider approval and spend approval; exact HTTPS host allowlist; credentials only from server environment; redirect rejection; bounded request/response/token/time limits.
- PostgreSQL UTC-day global and per-member budget reservations and usage settlement. Worst-case token cost must fit the per-request cap; global daily cap cannot exceed $300.
- Usage ledger stores provider/model, member/project, token/cost metadata and latency, but not prompts or outputs.
- Versioned member consent is bound to the currently approved provider/model. Members can revoke any saved project-assistance consent even while the gateway is disabled or provider configuration changes.
- Nine typed specialist roles and a project-scoped member API/UI: requirements, research, architecture, software, QA/security, media, CAD/engineering planning, delivery and support.
- Specialist roles have no tools, cannot read attachments, execute code, browse, send messages, spend, publish, deploy or control equipment.

### Verification and limits
- Unit tests cover provider approval gates, HTTPS allowlisting, OpenAI/Anthropic/Gemini response parsing, token/cost metering, member consent and specialist role boundaries.
- PostgreSQL tests cover member consent/revocation, global/per-member budgets and idempotent usage settlement, including revocation while the gateway is disabled.
- HTTP route tests cover authentication, project ownership, consent, disabled-provider behavior and revocation availability.
- Exact-head regression, PostgreSQL integration and CodeQL checks are pending after the consent-control follow-up.
- No provider credentials, provider approval, spend approval or live model request is configured. No charges can occur under the default configuration.
- Live API sandbox tests and privacy/security review remain required before activation.

### Safety boundary
This PR does not connect web search, OCR, image analysis, project attachments, code execution, sandboxing, CAD/plant control, email sending, publishing or deployment. Model output is a draft for customer review.

Draft stacked PR targeting `feature/project-file-media-intake` (Stage 2 PR #49). No merge, production deployment, purchase or paid provider activation.


---

## PR #51 — Add scholarly research connectors and project citation workspace

- State: closed / draft
- Head: `feature/research-source-connectors` @ `d7ab079285a2096856a585c8df8e3d08c76d7363`
- Base: `feature/provider-neutral-model-gateway` @ `c28da6a3391c31c3461e73c12af4e2ad198dc2a2`
- Changed files: undefined; additions: undefined; deletions: undefined
- Updated: 2026-12-04T03:36:35Z
- URL: https://github.com/KingGreenland/GreenCo-concierge/pull/51

Superseded by [PR #52](https://github.com/KingGreenland/GreenCo-concierge/pull/52). PR #52 recreates the Stage 4 research connector changes on top of the latest Stage 3 gateway branch so the stack is linear and mergeable. No code was merged or deployed.


---

## PR #52 — Add scholarly research connectors and project citation workspace

- State: open / draft
- Head: `feature/research-source-connectors-v2` @ `4f9d928750e3285c5677838c0ea35626171a1c4d`
- Base: `feature/provider-neutral-model-gateway` @ `047e8ce9696676f5beb9e7bf9289cc9f1a4d404d`
- Changed files: undefined; additions: undefined; deletions: undefined
- Updated: 2026-12-04T03:53:49Z
- URL: https://github.com/KingGreenland/GreenCo-concierge/pull/52

## Stage 4 — Scholarly research/source connectors

- Adds Crossref, arXiv and Europe PMC scholarly metadata search with DOI/source identifiers, dates, authors/publisher, license metadata, bounded abstract excerpts and normalized citation records.
- Adds a private PostgreSQL source registry scoped to authenticated member projects, with candidate/selected source states, hashes and audit events.
- Adds authenticated project-source search/list/select/delete APIs and the member workspace Research Sources panel.
- Uses fixed HTTPS provider endpoints, bounded responses/timeouts, redirect rejection, DTD/entity rejection for arXiv XML, shared throttling and untrusted-source markers. No arbitrary URL fetching or full-text/PDF downloads are enabled.
- Rights classification is conservative. A verified `CC BY 4.0` license label from Europe PMC is preserved even when the provider does not supply a license URL; genuinely unspecified open-access records remain unverified.
- No external source text is yet injected into model prompts. Paid providers, full-text ingestion and model execution remain disabled.

### Verification
- Stage 3 base branch exact-head pull-request regression and CodeQL passed.
- Stage 4 exact-head push checks on `4f9d928750e3285c5677838c0ea35626171a1c4d`: regression/PostgreSQL integration passed (`47261230439`) and CodeQL passed (`47261230189`).
- The Europe PMC rights-label correction was covered by a passing regression run on `877e640c27db81676fe8f960ba5bdd3ebc1ec83e`; latest-head checks also passed on the final documentation/log commit.
- PR remains draft and unmerged. No production deployment or paid service activation occurred.

### Remaining
General web/news/patent/regulation/market/product connectors, safe user URL import, PDF/OCR, citation conflict verification/scoring, and consent-governed research context integration remain future work.


---

## PR #53 — Add isolated code testing sandbox and durable job queue

- State: closed / draft
- Head: `feature/isolated-code-sandbox-and-jobs` @ `9e86c623f59bc84b10cb9bbd58f6f287d260d968`
- Base: `feature/research-source-connectors-v2` @ `4f9d928750e3285c5677838c0ea35626171a1c4d`
- Changed files: undefined; additions: undefined; deletions: undefined
- Updated: 2026-12-04T03:45:28Z
- URL: https://github.com/KingGreenland/GreenCo-concierge/pull/53

Superseded by [PR #55](https://github.com/KingGreenland/GreenCo-concierge/pull/55). PR #55 stacks the same Stage 5 sandbox work on the latest Stage 4 branch and preserves the newer research connector fixes. No code was merged or deployed.


---

## PR #54 — Add isolated execution and member delivery quality gates

- State: closed / draft
- Head: `feature/isolated-code-execution` @ `ffe3b797d0c02645403dc306f2ed96c2c2e38b5b`
- Base: `feature/research-source-connectors-v2` @ `4f9d928750e3285c5677838c0ea35626171a1c4d`
- Changed files: undefined; additions: undefined; deletions: undefined
- Updated: 2026-12-04T08:39:27Z
- URL: https://github.com/KingGreenland/GreenCo-concierge/pull/54

## Staged Create Anything work — isolated execution and delivery quality gates

### Isolated execution implemented
- Adds a Render Sandbox execution adapter; generated/customer code is never executed in the public web process and there is no local fallback.
- Requires separate execution, provider and billing approvals plus host-side Render credentials.
- Uses the current Render Python SDK dependency range and Python 3.11+ runtime.
- Explicitly sets sandbox egress to deny-all, guest environment to empty, minimum documented compute plan, bounded runtime/idle timeout, bounded Python source/output, process limits and a termination attempt in a finally path.
- Adds a same-origin, authenticated member execution API requiring an approved project, clean-scanned member-owned Python source file and explicit per-run confirmation.
- Adds tenant-scoped PostgreSQL job metadata and member-scoped job list/detail APIs. Source code and stdout/stderr are not persisted.

### Delivery quality foundation implemented
- Adds member-reviewed delivery manifests with clean-scan and SHA-256 verification for every referenced file.
- Requires build/run instructions, declared dependencies/licenses, test report, no failing tests, limitations, change log and acceptance criteria.
- Adds explicit member accept/reject APIs; acceptance updates the project state only after member confirmation.
- Adds tenant-scoped manifest/file references and PostgreSQL tests.
- Customer acceptance does not authorize IP clearance, production/manufacturing, publishing, vendor handoff or deployment.

### Remaining
- Background execution queue, cancellation, idempotency and stale-job recovery.
- Artifact output packaging, transfer, malware scanning/quarantine, downloads and build bundles.
- Dependency/image preparation, multi-language execution, preview URLs and CAD build workflows.
- Delivery UI, actual build/package verification, independent license checks and IP release integration.
- Live provider test; all approval flags remain absent/false and no sandbox was created.

### Safety and cost
Render Sandboxes are in public beta. Credential brokering and private networking to other Render services are not available. Guest code receives no credentials and cannot access the network. The adapter remains disabled unless the owner separately approves execution, provider use and billing. No Render resources, purchases, deployment or production configuration were changed.

Draft stacked PR based on Stage 4 research connector branch. Exact-head regression, PostgreSQL integration and CodeQL checks are pending. No merge or production deployment requested.

**Disposition:** Superseded: durable sandbox queue implementation is in PR #55; the delivery manifest module from this branch has been ported into the verified PR #59 integration. This draft is closed for branch hygiene; its relevant work is preserved in the active staged branches. No production merge or deployment occurred.


---

## PR #55 — Add isolated code testing sandbox and durable job queue

- State: open / draft
- Head: `feature/isolated-code-sandbox-and-jobs-v2` @ `48bd196df74c8dc82ecb4e88977b336b991f83cb`
- Base: `feature/research-source-connectors-v2` @ `4f9d928750e3285c5677838c0ea35626171a1c4d`
- Changed files: undefined; additions: undefined; deletions: undefined
- Updated: 2026-12-04T08:23:48Z
- URL: https://github.com/KingGreenland/GreenCo-concierge/pull/55

## Stage 5 — Isolated code testing and durable jobs

### Implemented
- Render Python SDK adapter pinned to 1.13.0 in optional worker-only `requirements-sandbox.txt`; the public web service does not install the SDK and loads no Render client while sandboxing is disabled.
- Requires four explicit gates: sandbox enabled, provider approved, spending approved and dedicated worker enabled.
- Requires an existing Render sandbox group, pre-imported runtime image in that group, workspace ID and explicit compute plan. The Render API key stays on the private worker only; the web service does not receive it. No default plan, group creation or image import is performed.
- Every sandbox uses `NetworkPolicy(type="deny-all")`, bounded runtime/idle timeout, fixed validation commands, bounded output and no application secrets or environment variables passed into the sandbox.
- Four fixed task types: Python syntax, Python unit tests, JavaScript syntax and JavaScript tests. No arbitrary shell command, package install or network access.
- Durable PostgreSQL job queue with member/project ownership, cancellation/deletion controls, `SKIP LOCKED` claiming, expiring worker leases, heartbeat-gated readiness, a global concurrency cap defaulting to one and one bounded retry.
- Separate `sandbox_worker.py` process; not deployed. Sandbox is terminated after each job; cleanup failure marks the job failed and retains the sandbox ID for recovery.
- Customer-facing code-testing panel, job status/history APIs, runtime Dockerfile and CODE_SANDBOX.md setup/cost documentation.

### Safety and cost boundary
- The code-testing feature remains disabled. No Render API key, sandbox group, image, compute plan, worker service or spend approval is configured.
- Render Sandboxes are public beta. The documented 1c-2g plan has $0.038/hour memory charge plus $0.12 per CPU-hour used; no sandbox has been created and no spend has occurred.
- Project attachments are not included; only bounded code/test text pasted into the code-testing panel can be queued after all owner gates are enabled.
- No artifact download/storage, deployment, CAD/plant control or general shell access is implemented.

### Verification
- Unit tests cover approval gates, manifest/path limits, fixed command selection, deny-all policy, no secret transfer and cleanup.
- PostgreSQL tests cover member isolation, queue claiming, cancellation, durable results and lease recovery.
- HTTP route and member UI tests cover status, job creation, history/detail and cancellation.
- Exact-head pull-request regression and real PostgreSQL integration passed on head `48bd196df74c8dc82ecb4e88977b336b991f83cb` (run `47262423907`; both jobs successful).
- Exact-head CodeQL passed (run `47262423924`).

Draft stacked PR targeting latest Stage 4 research branch `feature/research-source-connectors-v2` (PR #52). No merge, deployment, sandbox creation or paid activation.


---

## PR #56 — Add private versioned project artifact library

- State: open / draft
- Head: `feature/versioned-project-artifacts` @ `78852f3325495266ac35726e262b584160fd8e7c`
- Base: `feature/isolated-code-sandbox-and-jobs-v2` @ `48bd196df74c8dc82ecb4e88977b336b991f83cb`
- Changed files: undefined; additions: undefined; deletions: undefined
- Updated: 2026-12-04T08:23:51Z
- URL: https://github.com/KingGreenland/GreenCo-concierge/pull/56

## Stage 6 — Private versioned project artifacts

### Implemented
- Tenant-scoped PostgreSQL artifact storage with member/project ownership, SHA-256, size, content type, source metadata and timestamps.
- Repeated filenames create retained versions; prior versions remain downloadable.
- Bounded storage: 10 MB/file, 50 MB/project, 100 MB/member, 100 records/project.
- Supports common source, data, document, image and CAD formats including Python/JavaScript/TypeScript, C/C++/Java/Go/Rust, SVG, OpenSCAD/G-code, DXF, STEP/STL/OBJ, PDF and Office documents.
- Authenticated member APIs for upload, list, download, status change and deletion.
- Download-only response headers: application/octet-stream, attachment, nosniff and sandbox content policy; no public URLs or inline previews.
- Explicit draft, validated-reserved, approved, delivered and rejected workflow. Members approve/reject/deliver; draft/rejected versions may be deleted.
- Customer-facing project artifact/version panel.
- Newly stored files remain unscanned, AI-inaccessible and non-executable.

### Safety and limitations
- Approval is not malware scanning, code validation, patent review, production authorization or permission to execute.
- No model-generated artifact manifest integration, sandbox output retrieval, malware scanning, CAD/3D/image preview, or customer delivery packaging yet.
- No artifact is released to production or shared publicly.

### Verification
- PostgreSQL tests cover version increments, tenant isolation, content retrieval, explicit approval/delivery, deletion and quotas.
- HTTP/UI tests cover member artifact panel, upload, listing, download headers, approval and deletion.
- Exact-head pull-request regression and real PostgreSQL integration passed on head `78852f3325495266ac35726e262b584160fd8e7c` (run `47262886960`; both jobs successful).
- Exact-head CodeQL passed (run `47262886926`).

Draft stacked PR targeting Stage 5 isolated code sandbox branch `feature/isolated-code-sandbox-and-jobs-v2` (PR #55). No merge or deployment.


---

## PR #57 — Add fail-closed malware scanning to versioned artifacts

- State: closed / draft
- Head: `feature/artifact-malware-scan-v1` @ `d340109eeb6c0ed9d04797a25973482f8020f6d8`
- Base: `feature/versioned-project-artifacts` @ `78852f3325495266ac35726e262b584160fd8e7c`
- Changed files: undefined; additions: undefined; deletions: undefined
- Updated: 2026-12-04T08:39:30Z
- URL: https://github.com/KingGreenland/GreenCo-concierge/pull/57

## Stage 6 follow-up — fail-closed malware scanning for versioned artifacts

### Implemented
- Reuses the existing private ClamAV INSTREAM client and existing isolated project-file scanner worker; no new service or paid provider is provisioned.
- Adds an artifact scan queue with bounded batches, row-level SKIP LOCKED claims, three-attempt cap and expiring ten-minute leases.
- Records scanner version, attempts, timestamps and bounded error summaries on each artifact version.
- Scanner outages leave artifacts unscanned; malware detections mark them rejected and block their download.
- Artifact approval now requires an explicit member action and a clean malware scan. A clean scan does not grant AI access, execution, publishing, production authorization or IP clearance.
- Extends worker output to report attachment and artifact scan results separately.

### Safety and cost
- The worker and ClamAV endpoint remain inactive until a private scanner endpoint is configured and the owner separately deploys/enables the worker.
- No public ClamAV TCP endpoint, paid service, new Render resource, purchase, merge or deployment is created.
- The same fail-closed private-address validation and bounded scanner protocol are reused.

### Verification
- Added PostgreSQL tests for artifact queue claims, clean/rejected verdicts, download blocking and approval gating.
- Exact-head regression, PostgreSQL integration and CodeQL checks are pending.

Draft stacked PR targeting Stage 6 versioned artifact library (#56). No production merge or deployment.

**Disposition:** Superseded by PR #59, which includes this branch's malware-scanning changes plus delivery-manifest and IP release integration, with exact-head CI passing. This draft is closed for branch hygiene; its relevant work is preserved in the active staged branches. No production merge or deployment occurred.


---

## PR #58 — Integrate delivery manifests and IP release controls

- State: closed / draft
- Head: `feature/delivery-ip-release-integration` @ `ecdeee616820c510e05b3a0aa9390754f8b8f2e5`
- Base: `feature/versioned-project-artifacts` @ `78852f3325495266ac35726e262b584160fd8e7c`
- Changed files: undefined; additions: undefined; deletions: undefined
- Updated: 2026-12-04T08:39:33Z
- URL: https://github.com/KingGreenland/GreenCo-concierge/pull/58

## Task 5 — integrate delivery manifests, malware scanning and IP release controls

### Integrated
- Adds fail-closed malware scanning to versioned artifacts, with bounded claims, expiring leases, scanner version/audit metadata, rejected-download blocking and approval only after a clean verdict.
- Integrates the PostgreSQL-backed delivery manifest module and acceptance/rejection lifecycle.
- Adds member-authenticated, same-origin GET/POST routes for listing, submitting, accepting and rejecting deliveries.
- Requires every referenced attachment to belong to the member/project, have a completed clean malware scan, and match its stored SHA-256 at submission and acceptance.
- Requires a test-report file, zero failing tests, and at least one passing test when code files are included.
- Adds the member workspace Delivery Manifests panel: select clean-scanned attachments, assign file roles, enter build/run instructions, test counts, dependencies/licenses, limitations, change log and acceptance criteria, then submit for member review.
- Customer acceptance records receipt only. It does not grant IP clearance, production, publishing, manufacturing, vendor handoff or deployment authorization.
- Adds PostgreSQL delivery manifest tests and owner-authenticated production-release endpoint fail-closed tests.

### IP and release controls
- Documents the present boundary: the production-release endpoint is a readiness API, not a manufacturing/publication connector. Any future production, publishing or vendor-release action must call the same database decision before execution.
- The separate GPT reviewer remains inactive until a separately deployed worker, separate credentials, owner-approved model/API usage, usage limits and end-to-end tests are in place.

### Verification and release boundary
- Exact-head regression, PostgreSQL integration and CodeQL checks will run on this PR.
- No production merge, deployment, payment activation, external model/API activation, patent filing/purchase or new paid service is included.
- This draft consolidates PR #57 malware scanning and the delivery/IP integration work into one branch based on the versioned artifact stage (#56).

**Disposition:** Superseded by PR #59, which includes the same integration with the corrected PostgreSQL test fixture and exact-head CI passing. This draft is closed for branch hygiene; its relevant work is preserved in the active staged branches. No production merge or deployment occurred.


---

## PR #59 — Verify delivery manifests, malware scanning and IP release controls

- State: closed / draft
- Head: `feature/delivery-ip-release-integration-ci` @ `5926bb589c472db8c13525074818f72e2f656e20`
- Base: `feature/versioned-project-artifacts` @ `78852f3325495266ac35726e262b584160fd8e7c`
- Changed files: undefined; additions: undefined; deletions: undefined
- Updated: 2026-12-04T08:44:54Z
- URL: https://github.com/KingGreenland/GreenCo-concierge/pull/59

Superseded by the cleaner staged chain PR #55 → #56 → #63 → #64.

- Delivery manifest backend/UI, malware scanning, hash verification, owner-only fail-closed IP release decision and related tests are carried in PR #63.
- Creator Studio rotatable schematic preview, preview regression test and JavaScript syntax CI validation are carried in PR #64.
- Production release reconciliation and cutover blockers are documented on the active PR #64 branch.
- This PR is retained for history only. No production merge or deployment was performed.


---

## PR #60 — Fix stale terms-page commission regression assertion

- State: open / draft
- Head: `fix/terms-policy-test-regression` @ `767f57b9561abe80b55fee3d030b8dac97f0b0f2`
- Base: `main` @ `7a426065820a6cd5f4fe6917f014da4a7e55004b`
- Changed files: undefined; additions: undefined; deletions: undefined
- Updated: 2026-12-04T08:41:04Z
- URL: https://github.com/KingGreenland/GreenCo-concierge/pull/60

Updates the terms-page test to assert the current approved wording: GreenCo's intended 5% per-transaction share, verified outside-channel attribution, and the fact that checkout, transaction tracking, payment splitting and vendor payouts remain inactive. This is a test-only correction; it does not change the live site or activate payments. Draft PR to main; CI will verify.

### Verification
- Regression suite passed on `767f57b9561abe80b55fee3d030b8dac97f0b0f2` (run `47299396150`).
- CodeQL passed on the same head (run `47299396257`).
- Test-only change; no application runtime code changed.

### Deployment safeguard
Render is configured to auto-deploy commits from `main`, and the live service is 42 commits behind the current `main` head. Even though this PR changes tests only, merging it would advance `main` and could trigger deployment of the broader unverified main-branch delta. It therefore remains draft until the complete main-to-production release is validated.


---

## PR #61 — Add delivery UI and IP release gate acceptance tests

- State: closed / draft
- Head: `feature/delivery-ip-release-test-coverage` @ `8a32efdd06b963da85fe9dfba568b86d64f82ea4`
- Base: `feature/versioned-project-artifacts` @ `78852f3325495266ac35726e262b584160fd8e7c`
- Changed files: undefined; additions: undefined; deletions: undefined
- Updated: 2026-12-04T08:41:48Z
- URL: https://github.com/KingGreenland/GreenCo-concierge/pull/61

Adds tests inside the active `tests/` discovery path for the customer delivery-manifest panel, owner-only production-release endpoint, blocked IP decision, and unavailable-database fail-closed response. The previous endpoint checks were in the legacy root test module and were not included by the current staged CI discovery command; this PR moves coverage into the executed suite. Draft, stacked on the verified delivery/IP integration branch. No production merge or deployment.

**Disposition:** Superseded by PR #63, which includes the corrected HTTP test fixtures and delivery form length handling. The relevant work is preserved in the active consolidated branch. No production merge or deployment.


---

## PR #62 — Verify delivery UI and fail-closed IP release gate

- State: closed / draft
- Head: `feature/delivery-ip-release-test-coverage-v2` @ `020f7ad82714454f6d53e4d2ec19d39eff7b35aa`
- Base: `feature/versioned-project-artifacts` @ `78852f3325495266ac35726e262b584160fd8e7c`
- Changed files: undefined; additions: undefined; deletions: undefined
- Updated: 2026-12-04T08:41:51Z
- URL: https://github.com/KingGreenland/GreenCo-concierge/pull/62

Supersedes PR #61 with corrected HTTP test fixtures. Covers the member delivery-manifest panel and owner-only production-release decision endpoint, including blocked decisions and missing-database behavior. Draft, stacked on versioned artifacts. No production merge or deployment.

**Disposition:** Superseded by PR #63, which includes the corrected HTTP test fixtures and delivery form length handling. The relevant work is preserved in the active consolidated branch. No production merge or deployment.


---

## PR #63 — Finalize delivery form validation and IP gate tests

- State: open / draft
- Head: `feature/delivery-ui-validated-form` @ `020f7ad82714454f6d53e4d2ec19d39eff7b35aa`
- Base: `feature/versioned-project-artifacts` @ `78852f3325495266ac35726e262b584160fd8e7c`
- Changed files: undefined; additions: undefined; deletions: undefined
- Updated: 2026-12-04T08:45:17Z
- URL: https://github.com/KingGreenland/GreenCo-concierge/pull/63

## Task 5 — delivery manifests, malware scanning and IP release gate

### Implemented
- Member-facing delivery manifest creation and review, with build/run instructions, dependencies/licenses, test summary, limitations, changelog and acceptance criteria.
- Manifest submissions reference only member/project-owned attachments that have a clean malware verdict and matching SHA-256.
- Delivery requires test evidence, zero failing tests and at least one passing test when source code is included.
- Member accept/reject actions are recorded; acceptance confirms receipt only and does not grant IP clearance, publishing, manufacturing or deployment permission.
- Artifact scanning is fail-closed, with bounded queue claims, leases, retry limits, scanner metadata, rejected-download blocking and explicit clean-scan approval gating.
- Owner-only production-release decision endpoint fails closed when no IP case exists or the IP database is unavailable.
- Administrator evidence changes invalidate previous independent reviewer status.
- Independent reviewer worker remains a separate, disabled component; it requires explicit model/API credentials, model selection, worker configuration, cost approval and monitoring.

### Verification
- Exact-head regression and HTTP tests passed on `020f7ad82714454f6d53e4d2ec19d39eff7b35aa` (run `47299774683`).
- Real PostgreSQL integration passed on the same head (same run).
- CodeQL passed on the same head (run `47299774643`).
- A previous PostgreSQL test fixture referenced the retired `sandbox_jobs` table; it was corrected to match the current durable `project_jobs` architecture.

### Safety boundary
- No independent reviewer model/API has been activated; no legal opinion or patent clearance is claimed.
- No production merge, Render deployment, payment activation, paid service, new worker, public file URL, manufacturing action or plant write is included.
- Draft stacked on PR #56 (versioned artifacts), which is stacked on PR #55 (isolated code testing/jobs). PR #64 adds the Creator Studio schematic preview above this delivery stage.


---

## PR #64 — Add rotatable Creator Studio geometry preview

- State: open / draft
- Head: `feature/creator-studio-preview-v1` @ `24d649038cf03361befa531560252b990f73d009`
- Base: `feature/delivery-ui-validated-form` @ `020f7ad82714454f6d53e4d2ec19d39eff7b35aa`
- Changed files: undefined; additions: undefined; deletions: undefined
- Updated: 2026-12-04T08:53:36Z
- URL: https://github.com/KingGreenland/GreenCo-concierge/pull/64

## Task 6 — Creator Studio CAD/visual preview foundation

This PR carries forward Creator Studio work onto the consolidated delivery/IP branch (#63).

### Implemented
- Local, rotatable browser schematic preview for supported rectangular block and cylinder parameters.
- Preview updates with dimensions and viewing azimuth; reference image pixels remain in the browser and are not uploaded or analyzed.
- Regression test for preview controls and explicit capability/safety labeling.
- CI extraction and Node syntax validation of Creator Studio JavaScript.
- Production release reconciliation checklist documenting source/deployment gap, health-check configuration, database access boundary and cutover gates.

### Duplication audit and cleanup
- Consolidated the duplicated attachment/artifact scan loops into a shared fail-closed worker helper while retaining their distinct stores and deferred statuses.
- Added four artifact-scanner regression tests.
- Audited 230 repository files: no identical Git blob hashes found.
- Reviewed similar connectivity, creator, business, project-artifact and health modules; retained separate modules where they represent different trust boundaries or responsibilities.
- Recorded the uncollected root-level legacy test file and overlapping status documentation without deleting unique historical assertions.
- Full findings: `CODE_DUPLICATION_AUDIT.md`.

### Verification on the cleanup head
- 533 Python regression tests passed.
- Python compile step passed.
- PostgreSQL integration passed.
- CodeQL passed.
- Creator Studio JavaScript syntax check passed.

### Capability boundary
- Schematic preview is not a CAD kernel, native 3D solid, mesh, STEP/STL/DXF export, tolerance analysis, engineering drawing or manufacturing validation.
- Vision provider, native CAD adapters, arbitrary geometry reconstruction and plant connections remain disconnected.
- Live plant writes and machinery control remain blocked.

### Release boundary
- No production merge/deployment, production setting change, database write, scanner activation, payment activation, paid provider or machine control was performed.
- Draft stacked on PR #63.


---

## PR #65 — Add conservative GreenCo Program Optimizer

- State: open / draft
- Head: `feature/program-optimizer-v1` @ `7da0c0c30460ff3969aa277b3f87fbbb3c363121`
- Base: `feature/creator-studio-preview-v1` @ `24d649038cf03361befa531560252b990f73d009`
- Changed files: undefined; additions: undefined; deletions: undefined
- Updated: 2026-12-04T09:06:38Z
- URL: https://github.com/KingGreenland/GreenCo-concierge/pull/65

## Summary
- Add a dependency-free Python static-analysis optimizer with an importable API and CLI.
- Detect candidate duplicate function bodies, unused imports, oversized modules/functions, elevated complexity, and syntax/read errors.
- Add regression tests and usage/safety documentation.

## Safety
- Read-only: does not execute, rewrite, delete, or install source files.
- No network access or additional dependencies.
- Findings are review candidates, not automatic refactor instructions.
- Critical security, payment, tenant, and industrial-control code must receive human review and full regression testing.

## Validation
CI is required before this can be considered integrated. This PR is stacked on `feature/creator-studio-preview-v1`; it does not target `main` and does not deploy to Render.


---

## PR #66 — Add member Settings feature toggles and safe activation controls

- State: open / draft
- Head: `feature/member-feature-settings-controls-v1` @ `812f3fcec12f410d7f02b01ec8c1acd60502f2ab`
- Base: `feature/program-optimizer-v1` @ `7da0c0c30460ff3969aa277b3f87fbbb3c363121`
- Changed files: undefined; additions: undefined; deletions: undefined
- Updated: 2026-12-04T09:31:58Z
- URL: https://github.com/KingGreenland/GreenCo-concierge/pull/66

## Summary
- Add persistent, per-member Settings switches for personalization, project workspaces, Business Operations, file uploads, emergency-profile access and supported member features.
- Enforce feature preferences at authenticated API boundaries. Disabling a feature blocks its supported actions while preserving existing records and safe deletion/recovery paths.
- Add explicit Piggyback connectivity preferences for multi-link, relay discovery, relay upload opt-in, metered links, boost duration and upload limits. These are stored permissions only; the current web client does not scan networks, discover peers, route traffic or upload data.
- Show a server-owned feature catalog with license version, price/billing status and activation readiness. Re-enabling an available feature after opting out requires explicit acceptance. AI assistance, research connectors and isolated code testing remain locked until their terms, prices, providers/runners, spend limits and billing controls are ready.
- Keep company Plant Automation as a separate owner/admin planning control; no purchasing, machine dispatch or PLC control is activated.
- Preserve the approved Create All Needs model: no upfront creation fee; a separate 5% participation applies per qualifying transaction to qualifying receipts from a specifically registered GreenCo-created product under its own accepted agreement. No collection or payout is live.

## Safety boundaries
- AI provider-data consent remains separate from the AI feature switch.
- Existing files remain quarantined and are not automatically executed or sent to AI.
- Emergency profile access is optional and on-demand only; no monitoring or emergency dispatch.
- No payment processing, live trading, physical plant control or automatic production deployment is enabled.
- No Render configuration changes, production deployment or merge to `main`.

## Validation — latest commit
- 645 regression tests passed.
- 555 root-level HTTP/security tests passed.
- 30 PostgreSQL integration tests passed.
- Python compilation and Creator Studio/member Settings JavaScript syntax checks passed.
- CodeQL passed.

Draft PR based on `feature/program-optimizer-v1`, not `main`.


---

## PR #67 — Add GreenCo Guard file integrity and recovery core

- State: open / draft
- Head: `feature/greenco-threat-defense-recovery-v1` @ `b9c602f16dfdf64790409dd3eaaf75577c09d781`
- Base: `feature/member-feature-settings-controls-v1` @ `812f3fcec12f410d7f02b01ec8c1acd60502f2ab`
- Changed files: undefined; additions: undefined; deletions: undefined
- Updated: 2026-12-04T09:34:09Z
- URL: https://github.com/KingGreenland/GreenCo-concierge/pull/67

## Summary
- Add GreenCo Guard with private ClamAV scan gating, quarantine, content-addressed snapshots, HMAC-authenticated manifests, SHA-256 verification, atomic restore, and integrity checks.
- Fail closed when the scanner or recovery key is unavailable; never execute scanned content or auto-delete/auto-restore files.
- Add focused tests and deployment/recovery documentation.

## Operational boundary
This PR does not configure Render, provision ClamAV, create a persistent disk, set secrets, or enable automatic production scanning/restoration. Those steps require approved infrastructure and explicit operational review. Recovery storage must be durable and isolated before production use.


---

## PR #68 — Add isolated browser E2E testing for beta readiness

- State: open / draft
- Head: `feature/browser-e2e-test-readiness-v1` @ `5284814cafe83671b30c4606bb77c13e1cc6d1af`
- Base: `feature/greenco-threat-defense-recovery-v1` @ `b9c602f16dfdf64790409dd3eaaf75577c09d781`
- Changed files: undefined; additions: undefined; deletions: undefined
- Updated: 2026-12-04T10:28:33Z
- URL: https://github.com/KingGreenland/GreenCo-concierge/pull/68

## Summary
- Add a local-only Chromium browser acceptance suite for primary routes, internal links, responsive layouts and uncaught JavaScript errors.
- Add a CI browser job and upload a JSON control/page inventory artifact.
- Document authenticated acceptance testing and beta exit criteria.

## Safety
- Uses a local app subprocess with no production database or credentials.
- Blocks browser requests outside the local test server.
- Does not submit forms or invoke payments, AI providers, trading, email sending, or plant control.
- No Render changes, production deployment, or merge to main.

## Limitations
This is the first browser smoke layer, not proof that every button's business behavior is correct. Authenticated end-to-end workflows require disposable accounts and a dedicated test database as documented in BROWSER_TESTING.md.


---

## PR #69 — Add Concierge character skins, custom creator and animated downloads

- State: open / draft
- Head: `feature/concierge-character-skins-studio-v1` @ `74266b5fb47a0c11830c6095065d7d482c547f72`
- Base: `feature/browser-e2e-test-readiness-v1` @ `5284814cafe83671b30c4606bb77c13e1cc6d1af`
- Changed files: undefined; additions: undefined; deletions: undefined
- Updated: 2026-12-04T10:46:49Z
- URL: https://github.com/KingGreenland/GreenCo-concierge/pull/69

## Summary
- Add six selectable skin/style packs: Forest Guardian, Royal Classic, Cosmic Explorer, Cyber Future, Sunrise Spirit and Ocean Dream.
- Add a build-your-own character panel with custom base/skin, hair, eye and outfit colors, accessories, preview environments, idle animation style and animation speed.
- Extend the existing companion-form creator and preserve local save/import behavior.
- Add downloadable portable `.greenco-character.json` settings and self-contained animated `.svg` artwork.
- Add visible Character Studio links to the GreenCo homepage.
- Add browser acceptance coverage for skin selection, custom palette, accessories, animation, JSON download/import round-trip and animated SVG download; add JavaScript syntax validation for this page.

## Test results
- Browser E2E: 6 tests passed, including character creator and export round-trip.
- Backend regression: 655 tests passed (31 database-specific tests run separately).
- PostgreSQL integration: 31 tests passed.
- CodeQL: passed.

## Scope and limitations
This is a customizable 2D vector character studio with animated SVG export and editable JSON settings. It is not yet a rigged 3D model exporter, motion-capture system, generated character-image service, or cloud-synchronized account profile. Device-native voice preview remains device/browser dependent. No paid services or new external providers are required.

## Safety / deployment
Draft development PR only. No merge to `main`, Render changes, production deployment, purchase, or paid service activation.


---

## PR #70 — Add supervised model generation, artifact delivery, and sandbox runtime

- State: open / draft
- Head: `feature/runtime-artifact-and-operations-readiness` @ `1025969cc9594b25cf1521db2c818dedd104032d`
- Base: `feature/final-program-readiness-and-central-connector` @ `1b30cce9b115dfb96f70b084e9761081b0a7b6c9`
- Changed files: undefined; additions: undefined; deletions: undefined
- Updated: 2026-12-04T13:51:30Z
- URL: https://github.com/KingGreenland/GreenCo-concierge/pull/70

This staged integration branch adds a bounded OpenAI source-generation gateway, owner-scoped Postgres artifact storage/downloads, a deny-all Render Sandboxes execution adapter, and health readiness improvements. It is based on `feature/final-program-readiness-and-central-connector` and intentionally targets that integration branch, not `main`. Provider credentials, paid sandbox execution, ClamAV daemon provisioning, Stripe settlement, Render health-check configuration, production backups/restores and production deployment remain gated on owner configuration/approval. Please review the diff and CI before merging into the integration branch.


---

## PR #71 — Validate runtime integration and operations readiness

- State: open / draft
- Head: `feature/runtime-artifact-release-validation` @ `b66edbf0fa71de42acda182a4c83e78a14cc5caa`
- Base: `feature/final-program-readiness-and-central-connector` @ `1b30cce9b115dfb96f70b084e9761081b0a7b6c9`
- Changed files: undefined; additions: undefined; deletions: undefined
- Updated: 2026-12-04T13:58:36Z
- URL: https://github.com/KingGreenland/GreenCo-concierge/pull/71

CI validation branch for the staged runtime integration work. Includes the current supervised OpenAI Responses API gateway, owner-scoped Postgres artifact storage/downloads, Render Sandboxes adapter with deny-all egress, ClamAV health probe, readiness checks and release gate checklist. This PR targets the existing integration branch, not `main`. Live activation still requires owner-provided credentials and explicit cost approval; Render Dashboard health-check/backup restore, private ClamAV service and Stripe settlement remain external gates.


---

## PR #72 — Add per-user identity registry and passwordless passkeys

- State: open / draft
- Head: `feature/user-identity-passkey-foundation` @ `0d5a61af9033e5235d2fd351406e7a4c23a272a8`
- Base: `feature/runtime-artifact-release-validation` @ `b66edbf0fa71de42acda182a4c83e78a14cc5caa`
- Changed files: undefined; additions: undefined; deletions: undefined
- Updated: 2026-12-04T14:17:25Z
- URL: https://github.com/KingGreenland/GreenCo-concierge/pull/72

## Summary
- Reuse the existing immutable member account UUID as the canonical private GreenCo User ID and assign each member a separate Concierge ID.
- Add a tenant-scoped identity event ledger for account, profile, licensing, authorization, creation, business and passkey associations.
- Add WebAuthn passkey enrollment and passwordless sign-in APIs, with required local user verification and revocable device credentials.
- Add member portal identity display, passkey enrollment, passkey sign-in and credential revocation controls.
- Keep biometric matching on the device; GreenCo stores public credentials only, never facial images or fingerprint templates.
- Add validation tests and deployment documentation.

## Required configuration
`WEBAUTHN_ORIGIN` and `WEBAUTHN_RP_ID` must match the verified production HTTPS origin and hostname before passwordless sign-in can work. Password sign-in remains available otherwise.

## Validation
Draft PR for CI validation. No merge to `main`, Render deployment, production environment changes, or live passkey enrollment has occurred. Licensing and transaction modules must call the server-side identity event helper when their workflows are integrated; this PR provides the tenant-scoped event foundation.


---

## PR #73 — Add member license permissions and billing attribution ledger

- State: open / draft
- Head: `feature/member-billing-licensing-ledger` @ `f7b4b74a95e3b0d435d6690b34fe4c3800b9f662`
- Base: `feature/user-identity-passkey-foundation` @ `0d5a61af9033e5235d2fd351406e7a4c23a272a8`
- Changed files: undefined; additions: undefined; deletions: undefined
- Updated: 2026-12-04T16:21:50Z
- URL: https://github.com/KingGreenland/GreenCo-concierge/pull/73

## Scope
- Provision a private GreenCo User ID and separate Concierge ID at member registration.
- Automatically assign a least-privilege free member license; do not re-enable a revoked baseline license.
- Enforce license permissions on Creator generation, business matrix creation/read/management, project workspaces, and secure Concierge message/credential actions.
- Provide owner-only, same-origin APIs and an owner dashboard panel to inspect a member's licenses, identity/access audit trail and commercial activity; grant an agreement-backed license; and suspend/revoke/restore it with approval evidence.
- Attribute authenticated business matrices, projects, Creator outputs and secure Concierge replies to the member identity.
- Add idempotent creation, communication and sale attribution records and a 5% commission preview on the explicitly eligible base. Expired entitlements are displayed as expired, consistent with enforcement.
- Add encrypted Concierge recovery archive export, member-bound verification, explicit supported-profile preference restoration, quarterly due calculation, and local/cloud/deferred workload planning.
- Keep customer commercial data read-only in the member portal; keep device biometrics local to passkey authenticators.

## Safety boundaries
- Customers cannot grant or modify their own licenses.
- Browser requests cannot choose an authoritative member ID or submit payment status.
- Payment collection, commission collection, provider webhooks and payouts remain disabled; no money moves.
- New non-baseline licenses require a versioned agreement and signed-document reference.
- Recovery secrets are never stored by GreenCo; members must store them separately from encrypted archives.
- Recovery archives exclude passwords, tokens, private keys, payment credentials and biometric templates. Current export scope does not yet include all projects, artifacts, secure messages, hosted models or deleted-account rebinding.
- Customer cloud-provider sync and automatic quarterly delivery are not yet connected. Members download the archive and save it to their selected cloud drive manually.
- This PR targets the member identity staging branch, not main/production.

## Known release blockers
- Account deletion currently hard-deletes the member account and cascades identity/license/commercial records. Durable audit retention across account deletion needs a privacy-reviewed anonymization/retention design; recovery of a deleted account needs a verified re-registration and identity-rebinding flow.
- External vendor sales are supported only by a trusted-server association helper; no verified provider webhook or marketplace sales reconciliation is connected.
- Email ownership verification, production passkey configuration/real-device verification and production database migration/restore checks remain open.
- Recovery requires a customer-selected cloud provider and explicit authorization for automatic upload/scheduling; device-bound passkey confirmation and full project/message recovery remain future work.

## Verification
- Recovery add-on PR #74 was merged into this Step 5 staging branch at commit 137e6ebf22a0678f7e9067c0f598e915619d3260.
- On the recovery integration head, Python compilation passed, all 497 regression tests passed, CodeQL passed, and browser smoke passed.
- This PR remains draft and unmerged to main/production until the wider release blockers and exact-head checks are reviewed.



---

## PR #74 — Add Concierge recovery archives and adaptive runtime

- State: closed / merged
- Head: `feature/concierge-recovery-runtime` @ `91d553c29dd0f3226503c2f18b501b929b709a59`
- Base: `feature/member-billing-licensing-ledger` @ `c1e7c399c88084a5ecbb4c5aa45a523b56383f83`
- Changed files: undefined; additions: undefined; deletions: undefined
- Updated: 2026-12-04T15:20:33Z
- URL: https://github.com/KingGreenland/GreenCo-concierge/pull/74

## Concierge Recovery and Adaptive Runtime add-on

Adds a staged recovery add-on to the Step 5 member identity/licensing branch.

### Included
- Encrypted, integrity-checked ZIP recovery package with per-package scrypt-derived Fernet key.
- Recursive exclusion of passwords, sessions, tokens, API/private keys, payment details and biometric templates.
- Member portal archive export, archive inspection, and explicit supported-profile restore controls.
- Authenticated member APIs:
  - POST /api/member/recovery/export
  - POST /api/member/recovery/restore/inspect
  - POST /api/member/recovery/restore/apply
- Quarterly (90-day) snapshot due calculation.
- Device resource assessment and local/cloud/deferred workload planning.
- Restore applies only supported profile preferences after a second confirmation and password check; identity, licenses and commercial records remain authoritative on the server.

### Safety and limitations
- Recovery secret is never stored by GreenCo and must be stored separately from the archive.
- Current export includes profile/preferences, identity summary, license records and up to 100 recent commercial attribution events—not every project file, secure message, artifact, database record or hosted AI model.
- Customer cloud-provider integration and automatic quarterly delivery are not connected yet. Members download the encrypted archive and save it to their chosen cloud drive manually.
- Device confirmation currently uses an authenticated member session plus password re-check; cryptographic passkey/device-bound confirmation must be added before production recovery is enabled.
- Browser device RAM/storage figures are estimates. Cloud execution is planned but no remote jobs are launched or paid resources provisioned.
- Account recreation after deletion and identity rebinding remain separate release blockers.
- No paid resources, provider integrations, payments, production deployment or main-branch changes.

### Previous verified checkpoint
- Python compilation passed.
- All 497 regression tests passed, including recovery unit and API/UI contract tests.
- Browser smoke and CodeQL passed on commit 33b5672e540cde7e3aa2e712f23391c0f859247b, before the additional restore-apply endpoint. Exact-head CI is rerunning for the new restore step.


---

## PR #75 — Add owner voice recognition and scoped guest authorization policy

- State: closed / merged
- Head: `feature/owner-voice-recognition-authorization` @ `0c1242759a6a98add2e3aef913782ab59d869e0b`
- Base: `feature/member-billing-licensing-ledger` @ `d726e89c4ac10ee6d4718661da20fcd91ba32801`
- Changed files: undefined; additions: undefined; deletions: undefined
- Updated: 2026-12-04T16:21:47Z
- URL: https://github.com/KingGreenland/GreenCo-concierge/pull/75

## Summary
- Add a risk-based policy layer for one-time owner voice enrollment and routine speaker recognition.
- Require step-up verification for sensitive actions.
- Require fresh owner spoken challenge plus trusted-device confirmation before issuing short-lived, scoped guest consent.
- Add unit tests and document integration boundaries.

## Important limitations
This is policy scaffolding only. No production speaker-recognition provider, encrypted biometric vault, audio enrollment UI, trusted-device challenge delivery, or universal connector enforcement is wired yet. Do not enable voice-only authentication or merge as production-ready until those pieces and CI are verified.


---

## PR #76 — Add member workspace, complaint security, and acceptance coverage

- State: open / draft
- Head: `feature/virtual-acceptance-test-1` @ `3acde214cd518d2d63ddd2d72481cb110b36c146`
- Base: `feature/member-billing-licensing-ledger` @ `f7b4b74a95e3b0d435d6690b34fe4c3800b9f662`
- Changed files: undefined; additions: undefined; deletions: undefined
- Updated: 2026-12-04T18:15:58Z
- URL: https://github.com/KingGreenland/GreenCo-concierge/pull/76

Draft integration for member-owned project workflows, complaint evidence handling, and acceptance coverage.

Included:
- Durable member-scoped project briefs and lifecycle events in PostgreSQL.
- License-gated project list/read/create/update/delete APIs with per-member ownership checks.
- Explicit member approval required for approved and delivered lifecycle milestones.
- Member-facing project UI for create, refresh, edit, status changes, on-demand activity history and delete.
- PostgreSQL tests for project schema initialization under concurrency, persistence, tenant isolation, CRUD, lifecycle transitions and approval gates.
- Member browser tests for registration, identity, preferences, session revocation, one-time backup-code recovery, project API isolation and project UI actions.
- Complaint report PII, evidence bytes and evidence filenames encrypted before database storage using a dedicated Fernet key; legacy plaintext rows are migrated on initialization, and storage fails closed if the key is missing or invalid.
- Malware scanner failures and malware detections fail closed; malware rejection messages are normalized without exposing scanner internals.
- PostgreSQL complaint-evidence tests for clean scan, evidence hash, audit access, scanner outage, malware rejection, encryption-at-rest and legacy-row migration.
- Repair to free member-license creation: fetch the row returned by INSERT ... RETURNING rather than indexing a cursor.
- Member project PATCH requests use the same authenticated, license-scoped handler as other project mutations.

Safety boundaries:
- Project lifecycle is workflow tracking only. Model/code execution, external connectors, payments and deployment remain disabled.
- The higher authentication-request ceiling is enabled only when GREENCO_ACCEPTANCE_TEST_MODE=1 in the disposable CI job. Production retains the default limit of 10.
- Complaint intake requires COMPLAINT_DATA_ENCRYPTION_KEY. Preserve this key securely and do not rotate or replace it without a planned data-key migration; losing it makes stored complaint data unreadable.
- CI uses synthetic accounts and ephemeral PostgreSQL. No production credentials, customer data, payment rails, external provider calls or plant controls are used.

Limitations:
- Project assignment, scheduling, file/artifact attachments and downstream job execution are not implemented or tested here.
- Passkey/trusted-device lifecycle, email-delivered password reset and broader member privacy controls remain untested.
- This PR remains draft and unmerged pending passing disposable PostgreSQL/browser acceptance, full regression/browser checks, and CodeQL on the final head.


---

## PR #77 — Virtual acceptance: member workspaces and evidence safeguards

- State: open
- Head: `feature/virtual-acceptance-test-1-verify` @ `6982e47acb7234a88eaee5878bbd1fc10bbda625`
- Base: `feature/member-billing-licensing-ledger` @ `f7b4b74a95e3b0d435d6690b34fe4c3800b9f662`
- Changed files: undefined; additions: undefined; deletions: undefined
- Updated: 2026-12-04T17:13:52Z
- URL: https://github.com/KingGreenland/GreenCo-concierge/pull/77

Verification-only PR for the isolated acceptance work. It adds member project workspaces, per-member access controls, explicit approval gates, UI flows, one-time recovery verification, and disposable PostgreSQL tests for scanned complaint evidence. All test data is synthetic. AI execution, external connectors, payment processing, trading, email delivery and plant control remain disabled. No production deployment or production database changes are included. This PR is intended to trigger full pull-request checks on the exact acceptance candidate before any integration.


---

## PR #78 — Final isolated acceptance rerun: member workspace and evidence tests

- State: open
- Head: `feature/virtual-acceptance-test-1-final-check` @ `b94912eecb2a122086ee3e3addcf2b872bcb710a`
- Base: `feature/member-billing-licensing-ledger` @ `f7b4b74a95e3b0d435d6690b34fe4c3800b9f662`
- Changed files: undefined; additions: undefined; deletions: undefined
- Updated: 2026-12-04T17:14:26Z
- URL: https://github.com/KingGreenland/GreenCo-concierge/pull/78

Final verification branch for the isolated member/account, project workspace, and evidence intake acceptance scenarios. Includes the corrections from the previous test run. Disposable PostgreSQL and synthetic data only; no live payments, external accounts, production data or equipment control. No deployment is requested.


---

## PR #79 — Fix Program Studio multi-block source assembly

- State: closed / draft
- Head: `feature/program-studio-generation-hardening` @ `57d2087c2d7d6505345aaa0f4df7f82962a8b808`
- Base: `feature/runtime-artifact-release-validation` @ `b66edbf0fa71de42acda182a4c83e78a14cc5caa`
- Changed files: undefined; additions: undefined; deletions: undefined
- Updated: 2026-12-04T18:26:10Z
- URL: https://github.com/KingGreenland/GreenCo-concierge/pull/79

Superseded by draft PR #81. The asynchronous Program Studio run, cancellation, status polling, cleanup and regression changes from this review were reapplied to the unified candidate branch `integration/unified-product-acceptance`. This PR is closed without merging; no production deployment occurred.


---

## PR #80 — Reconcile member identity, recovery and virtual acceptance into unified GreenCo candidate

- State: closed / draft
- Head: `feature/virtual-acceptance-test-1` @ `3acde214cd518d2d63ddd2d72481cb110b36c146`
- Base: `integration/unified-private-acceptance` @ `f03a6cab8a4ba320e970fdeb172453ae24d251b7`
- Changed files: undefined; additions: undefined; deletions: undefined
- Updated: 2026-12-04T18:20:02Z
- URL: https://github.com/KingGreenland/GreenCo-concierge/pull/80

Superseded by draft PR #81, which uses the unified product candidate reconciled with current main. This conflict-bearing review is intentionally closed without merging; no deployment or production change occurred.


---

## PR #81 — GreenCo unified product integration and virtual acceptance candidate

- State: open / draft
- Head: `integration/unified-product-acceptance` @ `f8a4878bd48d87946be275bf196f2372ee2ce91e`
- Base: `main` @ `f561b814e14e8c708c293a93f99ab0be98751500`
- Changed files: undefined; additions: undefined; deletions: undefined
- Updated: 2026-12-09T20:17:14Z
- URL: https://github.com/KingGreenland/GreenCo-concierge/pull/81

## Unified product candidate — draft only

**Candidate branch:** `integration/unified-product-acceptance`  
**Exact candidate SHA:** `be4e22e3b8fb58a76d9126e6fe7f77bff2e8ba1f`  
**Mainline parity:** GitHub reports this PR mergeable; the candidate remains based on current `main`.

This draft consolidates the GreenCo member platform and existing workspaces into one candidate application. It is a review/staging candidate, not a finished public release.

### Integrated source areas
- Member identity, account recovery, passkey and member-project foundations
- Concierge personality, character and voice-consent foundations
- Member-scoped access grants, tenant/project services and guarded browser/email capabilities
- Program Studio owner-scoped artifacts, asynchronous sandbox runs, status polling and cancellation
- Unified homepage and Concierge navigation across integrated workspaces
- Creator Studio, extensions, game creation, bidding, vendor, business operations, email, products, funding and emergency workspaces
- Business Matrix/federation foundations, social/jobs/health/device/connectivity/media and long-range manufacturing initiatives catalogued with honest live-status boundaries
- Hardened commercial license/attribution validation and IP-clearance database/reviewer input validation
- Latest mainline payment research and product-creation documentation

### Latest source-review repair
A manual review found that the administrative `grant_license()` insert used SQL `RETURNING` but did not fetch the returned row before reading its license ID. The code now calls `.fetchone()`, and a regression test verifies the inserted ID and audit-event recording. A second review found a registration race: concurrent requests could both observe no baseline member license and create duplicates. `ensure_member()` now takes a transaction-scoped PostgreSQL advisory lock before checking/inserting, with a regression test asserting lock-before-check ordering. A third review found the ClamAV client sent `zINSTREAM` but waited for newline framing and did not strip the NUL response terminator; this caused valid ClamAV scan replies to be treated as scanner failures. The parser now handles NUL-terminated replies, validates the clean response, and has clean/malware protocol fixtures. Commits: `08cc69389a90686438ed045f7960cf2fcaff2c53`, `9d838e28a1f02328b2659ab28432625241028df6`, `4a2233106d4607e1dbc2bc271a8623f09ebeea74`, `ef5874e955e5190f0429ce8f4c4d4b34b41915a9`, `0e71085b89dc4d170f65a89c851f5486a6a4b4cd`, `2d3fd1757c5ce94449a26f7839d55026d362fd16`, `49c1fbb189e7e2f2b8158b863917a76da8f96653`, and `7760183e0d3856c12cb04a603a0c2ac987076f34`.

### Exact-head acceptance requirements
- Regression workflow in `.github/workflows/tests.yml` runs `python -m unittest discover -s tests -v` after `python -m compileall -q .`.
- Browser smoke includes route coverage, mobile layout, funding filters/reference FX using synthetic data, bidding-plan creation, file hashing, and a mocked Program Studio run/cancellation.
- Disposable PostgreSQL member acceptance covers member identity, isolation, recovery and project workspaces.
- CodeQL is required.
- Current exact-head workflows must be triggered and completed against `be4e22e3b8fb58a76d9126e6fe7f77bff2e8ba1f`; prior queued runs belong to earlier revisions and are not evidence for this head.
- No pass is claimed until all four complete successfully on this exact SHA. Earlier successful runs apply only to their documented earlier commits.

### Release restrictions
- This PR remains **draft and unmerged**. Do not merge; merging to `main` can trigger the connected Render deployment.
- The existing Render concierge service has been resumed by the owner; it is still running the previously deployed `main` revision. This draft branch is not deployed.
- Repository visibility is public. This is not a private source repository.
- Provider credentials, paid sandbox, live email, payment collection/payout, trading, independent IP release, live federation, device/plant control and production self-improvement remain disabled until separate technical acceptance and explicit owner approval.
- The independent IP reviewer has no token/API key configured; its usage flag remains off. No model call or paid review has been made.
- No spending, paid commitment, customer data processing, payment, trade or physical action is authorized.

See `MASTER_PRODUCT_INDEX.md` and `docs/VIRTUAL_ACCEPTANCE_TEST_1.md` for the complete program inventory, test evidence and remaining blockers.

### Video renderer addition — draft, not production-enabled

The candidate now includes `video_renderer.py`, a local FFmpeg/ffprobe renderer that assembles rights-cleared still-image assets into H.264 MP4 with per-scene motion, optional soundtrack, and preview/1080p/4K profiles. It rejects unsafe paths, requires rights confirmation, does not fetch remote assets or publish, and emits a technical metadata quality report. The video planner advertises the renderer's presence while truthfully keeping export disabled until secure member-scoped asset storage and concierge integration exist.

Added `tests/test_video_renderer.py` for real MP4 generation/inspection when FFmpeg is present, rights/path/output validation, and technical quality checks. Added `video_quality.py` for sampled-frame brightness, contrast, edge-detail, clipping and coarse reference-metric comparisons, with tests in `tests/test_video_quality.py`. The regression workflow now installs FFmpeg. **No CI result is yet available for the latest head SHA**, so the renderer is not claimed tested or accepted. Render's current Python build does not install FFmpeg; production export remains unavailable until a separate deployment/worker change is reviewed. The current implementation is a still-image motion renderer, not text-to-photorealistic-video generation.

### Scene-aware cinematic controls addition

The video candidate now has per-shot controls for lighting (bright sunlight, night, dusk/orange glow, overcast, studio), environment (including rain, ocean, underwater), action pace (slow/natural/fast/extreme), camera movement (locked, push/pull, pans, tracking, subtle handheld, crane, orbit), and water motion (rain ripples, rolling surf, breaking/breaching surf, underwater current). The renderer applies digital pan/zoom reframing for supported camera moves on stills and records the selected shot style. It explicitly does not claim that stills become real action or natural water.

Visual QA now samples at 8 fps and measures exposure, highlight/shadow clipping, contrast, edge detail, saturation, duplicate-frame ratio and cadence irregularity. Shot-specific exposure screening preserves distinct night/sunlight/dusk ranges. Water shots require full-resolution human review; current still-image renderer cannot synthesize natural rain, waves, spray or breach motion. Added tests in `tests/test_cinematic_controls.py` and renderer integration assertions. Latest code SHA is expected to be `a5aeda1715b85b0085e255a999c3d90654e7b38f` after the following commits; CI must be checked against the final head before claiming pass.


---

## PR #82 — Add authenticated Concierge Evolution and conflict-resolution coordinator

- State: open / draft
- Head: `feature/concierge-evolution-coordinator` @ `d6aaed5ebbec720133e3cf44ac19b3d4e7673790`
- Base: `integration/unified-product-acceptance` @ `b758a40e826668e18f7e591ab89ca785e466534d`
- Changed files: undefined; additions: undefined; deletions: undefined
- Updated: 2026-12-09T04:05:17Z
- URL: https://github.com/KingGreenland/GreenCo-concierge/pull/82

## Summary

- Add a member-facing AI Concierge page and authenticated chat endpoint.
- Require fresh per-message approval for external processing, provider usage cost, and confirmation that content is public/non-sensitive. Conversation history is not persisted by the chat endpoint.
- Add member-scoped persistent task creation, listing, and completion controls.
- Add local specialist handoffs between Program Creation AI and Fix Coding AI for program plans, source reviews, and repair plans.
- Add the Coordination AI evidence-staging layer: bounded source intake, claim comparison, contradiction detection, duplicate detection, evidence-gap reporting, specialist routing suggestions, integrity hashing, and master handoff briefs.
- Add coordinator governance for per-coordinator workload ceilings, member/domain assignments, leases, performance records, health status, and authenticated remote capacity reports.
- New child coordinators remain paused until training/validation evidence and a genuine master Concierge approval are available.
- Persist minimized learning signals and reviewable evolution proposals in PostgreSQL when configured; require administrator authentication for learning writes and proposal review.
- Keep generated code separate from execution. Render Sandbox runs remain separately approved, deny network egress, and are disabled until owner configuration.
- Report runtime capabilities only when their database/provider/sandbox dependencies are available.

## Verification on current feature branch head

- 814 regression tests passed (21 skipped) on current head `b26e63986c05bb21b7ff576d84b8c9398706ae9c`; the conversation/reasoning suite passed 28 tests on the same head.
- 18 browser smoke tests passed.
- PostgreSQL acceptance suites passed: project persistence (4), coordinator network (1), complaint evidence (4), member artifacts (8), coordinator governance (4), and member acceptance scenarios (10).
- Latest exact-head validation on `295f50b60200a9337784f3953fcfc9a1220dee76`: **957 regression tests passed**; PostgreSQL/member acceptance job passed; browser smoke workflow passed; CodeQL workflow passed. The exact-head CodeQL SARIF artifact was inspected and contained **0 results**. This supersedes the earlier seven-high-severity-alert note for an older checkpoint.
- The same exact head was deployed to the isolated Render test service; deployment `dep-dcaa5tu8bjmc739e68i0` reached **live**. This confirms deployment status, not a verified authenticated member-chat round-trip. No production deployment has been performed.

## Known runtime and authority limits

- Child coordinators currently run as logical entries in the shared application process; they are not independent model instances or separately deployed worker services.
- Training and validation fields are approval gates, not model-weight training. A separate worker runtime and genuine master-controlled activation path remain outstanding.
- The administrator commit endpoint now fails closed with HTTP 409; administrator authentication cannot impersonate master Concierge approval.
- External AI chat/source generation still requires protected `OPENAI_API_KEY`, `OPENAI_MODEL`, and owner enablement of `MODEL_USAGE_ENABLED=true` after accepting provider costs. Per-message consent remains mandatory.
- Isolated code execution still requires protected Render API credentials, workspace configuration, and explicit `PROGRAM_SANDBOX_ENABLED=true`. Sandbox usage may incur charges.

## Safety and scope

- Testing clone branch only; production Concierge and the separate video program are untouched.
- The video program remains a separate application and is not blended into Concierge.
- No automatic merge, production deployment, payment collection, payouts, purchases, permission changes, or arbitrary code execution.
- Protected security, identity, privacy, payment, legal-release, and production-deployment controls remain outside automatic evolution.
- Plans and code-review findings are drafts. Generated source must be tested and reviewed before any separate execution or deployment approval.

## iPhone owner console addition

- Add an installable GreenCo Owner Console PWA at `/owner-app` for the development clone.
- The app links to existing owner dashboard, coordinator governance/network/assignments/performance/work-order/package views, chat, and status endpoints.
- The app reuses existing Google OIDC owner sessions and does not bypass server-side administrator authorization or expose admin credentials to browser JavaScript.
- It deliberately does not cache private pages or admin API responses.
- iPhone installation is via Safari → Share → Add to Home Screen; this is a PWA, not a signed native iOS .ipa.
- Current Render environment audit found no Google OAuth owner credentials or owner allowlist configured on the clone, so owner sign-in and privileged app use remain unavailable until configured privately.
- No deployment or environment changes have been made.


## Conversation AI evolution checkpoint — 2026-12-05

- Conversation engine: `greenco-conversation-ai/0.2.0`; reasoning core: `greenco-reasoning-core/0.3.0`.
- Added bounded recent-turn state, continuation resumption, context-reference and correction detection, and yes/no acknowledgement handling that cannot authorize external actions.
- Calibrated classifier confidence against known-vocabulary coverage to reduce false certainty on unfamiliar text.
- Reasoning core now includes bounded recent conversation context and explicitly marks that context as session-only, not persistent memory.
- Coordinator now consults the same GreenCo-owned conversation engine using the bounded conversation context; its result is advisory and the master Concierge retains final-answer authority.
- Exact-head GitHub validation on `b26e63986c05bb21b7ff576d84b8c9398706ae9c`: full regression suite **814 passed, 21 skipped**; conversation/reasoning suite **28 passed**; Python compile step passed.
- Isolated Render test service deployment for that exact commit reached **live**. This confirms deployment health, not yet a full browser chat round-trip.
- Production branch/service remains unchanged. This PR remains draft and is not approved for merge; the previously identified 7 high-severity CodeQL alerts remain a separate release blocker until cleared.


## Additive conversation intelligence blend — 2026-12-05

- Added `greenco_conversation_blend.py` as a composition layer over the existing conversation engine, knowledge retrieval, and symbolic reasoning core.
- Kept the existing baseline response as the source of truth; the blend attaches structured context, retrieved references, reasoning plans, risks, and verification metadata without replacing the answer.
- Added fail-open behavior: if the optional blend fails, the baseline Concierge response is preserved.
- No new external AI provider, paid API, database migration, persistent conversation memory, automatic conversation harvesting, or external action was added.
- Coordinator/final-answer authority remains unchanged: master Concierge owns the user-facing response; coordinator is advisory.
- Added tests for blend metadata, baseline preservation, and optional-layer failure fallback.
- Commit: `34ed39acfb8663704e90098af0451104851f362b`.
- Isolated Render test deployment was triggered for this exact commit. Deployment was still reporting `build_in_progress` at the last check; full regression and live chat round-trip remain unverified for this commit.
- Production branch/service was not changed. Existing draft PR and its separate security review requirements remain in force.


## Master Concierge control evolution — 2026-12-05

- Added `greenco_master_control.py` as a master-side orchestration layer invoked by the public conversation entry point.
- Each valid user request now attempts a bounded coordinator evidence/consultation package. The coordinator contributes structured context and integrity metadata; it does not own or replace the user-facing answer.
- Made coordinator consultation non-recursive by calling the non-orchestrating baseline conversation function inside the coordinator's consultation path.
- Added fail-open behavior: if coordinator/database/package assembly fails, the Concierge returns its baseline response with explicit degraded-control metadata instead of blocking the chat response.
- Explicit control boundaries are recorded: no specialist execution, external actions, spending, permission changes, or child activation are performed by this chat orchestration layer.
- Added tests for master authority, advisory coordination, coordinator failure fallback, and consultation integration.
- Latest commit: `a9001993269dc8dad2fb56d8eabae5fab6a6fded`.
- Isolated test deployment was triggered for the latest feature-branch head. Build and runtime verification are pending; no end-to-end chat round-trip is claimed yet.
- Production service/branch remains untouched; PR remains draft and unmerged.


## Master Concierge runtime-path correction — 2026-12-05

- Found and removed a second synchronous coordinator dependency in the authenticated member chat endpoint.
- Member chat now uses the GreenCo-owned local conversation engine rather than requiring the paid external model gateway; it reports `provider=greenco_local` and `external_model_calls=0`.
- The member chat endpoint preserves its existing sign-in, same-origin, and rate-limit checks.
- Coordinator package consultation is performed by the master conversation entry point. Workload lease routing/closure is best-effort; coordinator failures no longer prevent a valid member response.
- Added an API regression test for local-engine member chat and coordinator routing failure fallback.
- Latest branch commit: `64a419d9b6b96f90d2f657950769a59461a57af8`.
- Later exact-head verification on `295f50b60200a9337784f3953fcfc9a1220dee76` passed 957 regression tests, PostgreSQL/member acceptance, browser smoke, and CodeQL (zero SARIF results). The isolated Render test service deployment for this exact head is live; authenticated owner/member chat round-trip remains unverified.
- Production remains unchanged. PR remains draft and unmerged.


## Superseded deployment checkpoint — 2026-12-05

- The earlier deployment for commit `64a419d9b6b96f90d2f657950769a59461a57af8` was replaced by the later exact-head test deployment recorded below.
- The latest exact-head deployment is live on the isolated Render test service. Authenticated member chat round-trip remains unverified.
- No production deployment or merge was performed.


## Latest exact-head verification — 2026-12-05 23:50 UTC

- Exact head: `295f50b60200a9337784f3953fcfc9a1220dee76`.
- Regression suite: **957 tests passed**.
- Disposable PostgreSQL/member acceptance: successful across persistence, coordinator network/governance, complaint evidence, member artifacts, AI registry, work-order capability, and member scenarios.
- Browser smoke: successful.
- CodeQL: successful; downloaded SARIF artifact contains **0 results**.
- Isolated Render test deployment: `dep-dcaa5tu8bjmc739e68i0`, status **live**.
- Production branch/service unchanged. This PR remains draft pending owner-facing runtime acceptance and review.


---

## PR #83 — Add GreenCo Fix Coding AI and Concierge repair handoff

- State: closed / merged
- Head: `feature/fix-coding-ai-coordinator` @ `dc9988c7c72198b6b6f13969b1135cda386485ca`
- Base: `feature/concierge-evolution-coordinator` @ `b5d86cf659bc58060d63737218f49a1f342fd8a4`
- Changed files: undefined; additions: undefined; deletions: undefined
- Updated: 2026-12-04T23:04:00Z
- URL: https://github.com/KingGreenland/GreenCo-concierge/pull/83

## Summary
- Adds GreenCo Fix Coding AI for bounded, deterministic static source review without executing generated code.
- Produces a structured repair handoff for Program Creation AI, including findings, constraints, project manifest and regression-test expectations.
- Produces discrepancy records and runs them through the existing Concierge evolution coordinator for triage.
- Adds authenticated `/api/programs/fix-review` endpoint for owner-scoped stored artifacts.
- Preserves original artifacts; no automatic overwrite, external model call, code execution, deployment, spending or production changes.

## Validation
- Adds unit tests for syntax errors, incomplete implementations, clean-review limitations, path traversal rejection and unsupported languages.
- Requires CI verification before this draft can be considered ready.

## Scope
Isolated feature branch only. Does not target `main` or deploy production.


---

## PR #84 — Enable autonomous isolated maintenance without routine human review

- State: closed / merged
- Head: `feature/autonomous-safe-maintenance` @ `84cf43c440aac307035ecb57ae45efbbb6868148`
- Base: `feature/concierge-evolution-coordinator` @ `32cba704759dfde46d73968244d5c8d8d9493701`
- Changed files: undefined; additions: undefined; deletions: undefined
- Updated: 2026-12-04T23:11:26Z
- URL: https://github.com/KingGreenland/GreenCo-concierge/pull/84

Removes human review as a routine gate for Fix Coding AI maintenance handoffs. Repair candidates are routed to machine validation, isolated regression testing, and rollback-on-failure. Original artifacts remain preserved. Production release, paid resources, external financial actions, and permission expansion remain protected. No automatic execution or production deployment is enabled by this change.


---

## PR #85 — Repair input-validation security findings and add Concierge interface

- State: open / draft
- Head: `security-repair-concierge-interface` @ `3174d3c1d8c97c6dd12365b3c3ffcddc105f55f2`
- Base: `integration/unified-product-acceptance` @ `b758a40e826668e18f7e591ab89ca785e466534d`
- Changed files: undefined; additions: undefined; deletions: undefined
- Updated: 2026-12-05T01:27:38Z
- URL: https://github.com/KingGreenland/GreenCo-concierge/pull/85

## Scope

This draft applies the security review fixes to the existing integration candidate without merging or deploying it.

### Security changes
- Replace user-input credential-screening regexes in `automation_capabilities.py` with bounded string checks.
- Replace the recipient-address regex in `email_service.py` with explicit bounded, linear-time validation.
- Add regression cases for repeated private-key markers, Stripe-style secret keys, malformed email addresses and adversarial punctuation.

### Concierge interface
- Add a responsive standalone Concierge page at `/concierge` with workspace navigation, suggested tasks, conversation display and request submission to the existing `/api/concierge/command` route.
- Link the main site's My Concierge navigation to the new page.
- Keep the existing embedded widget unchanged.

### Acceptance / release controls
- This is a draft testing change. No production merge, Render deployment, external account access, payment activity or spending is authorized.
- Run the full regression suite and CodeQL against this exact PR head. The interface is a navigation/coordination preview; it does not imply a live model connection or newly enabled external capabilities.
- Reconcile every open high-severity code-scanning alert before calling the security gate clear.


---

## PR #86 — Activate request-scoped Master Concierge orchestration

- State: open / draft
- Head: `master-coordinator-activation` @ `6706c72bfe34c1afaa4a38c574d2bd5cea393a4d`
- Base: `integration/unified-product-acceptance` @ `b758a40e826668e18f7e591ab89ca785e466534d`
- Changed files: undefined; additions: undefined; deletions: undefined
- Updated: 2026-12-05T01:51:57Z
- URL: https://github.com/KingGreenland/GreenCo-concierge/pull/86

## Master Concierge clone activation

### Implemented and verified in the disposable test branch
- Master-only request orchestration integrated with the standard Concierge command API.
- Four bounded coordinator roles: intake, research staging, safety, and synthesis.
- PostgreSQL-backed idempotent task and coordinator-stage records, enabled only with `MASTER_TASK_STORE_ENABLED=true` and a database URL.
- Per-coordinator workload limits enforced through PostgreSQL row locks and stage leases.
- Expired-lease reassignment, bounded retries, and human-review escalation.
- Coordinator completion/failure performance counters.
- Source-labelled submitted-evidence staging and structured claim-conflict flags for Master review.
- Separate deterministic background worker; no model calls, web research, payments, messages, deployments, or other external side effects.
- Unit, API, worker, and real PostgreSQL acceptance tests.

### Latest verification — all checks passed
- Concierge regression suite: **750 passed, 18 skipped**.
- Browser smoke tests: **passed**.
- CodeQL security analysis: **passed**.
- Disposable PostgreSQL Master queue tests: **2 passed**, covering workload limits, lease expiry/reassignment, failover, task completion, performance counters, and exhausted retries escalating to Master review.
- Existing PostgreSQL persistence and member acceptance scenarios: **passed**.

### Remaining operational blockers
This is not yet a fully autonomous AI Master Concierge. Live model reasoning and fresh external research are not connected; the worker performs deterministic validation/staging only. The background worker has not been deployed or run as a Render service. Durable storage is enabled in the disposable PostgreSQL acceptance step, not in any production environment. These remaining steps require provider configuration/consent and a separately approved test-clone worker deployment.

### Safety
- Test clone only. No production merge or deployment.
- Separate video-generation program unchanged.
- Payment, purchase, email, trading, plant control, and deployment actions remain disabled.
- PR remains draft pending the remaining provider/worker integration work.



---

## PR #87 — Establish GreenCo-owned modular core architecture

- State: open / draft
- Head: `greenco-global-core-v1` @ `d18fb26cd6c80bd769b8d30fb84e15af868d1cc5`
- Base: `feature/concierge-evolution-coordinator` @ `cb265e50ad389b1f43333eb45f542dcb6c582677`
- Changed files: undefined; additions: undefined; deletions: undefined
- Updated: 2026-12-05T02:26:29Z
- URL: https://github.com/KingGreenland/GreenCo-concierge/pull/87

## Purpose
Create an independently owned GreenCo Global software foundation and a functioning, provider-independent AI Coder. GreenCo owns the orchestration, task contracts, authorization, code review workflow, and adapter boundaries.

## AI Coder implementation
- Structured code proposals generated through an injected OpenAI-compatible model adapter.
- Credential redaction for common secret fields and token formats before provider requests.
- Strict relative-path validation; secret files and repository metadata are protected.
- OCI/Docker sandbox runner with digest-pinned image requirement, no network, read-only container root, non-root UID, dropped capabilities, no-new-privileges, PID/memory/CPU limits, timeout, and temporary workspace.
- Automated test execution, conservative static Python AST security checks, dependency-change fail-closed gate, and verification report.
- Independent human-review gate; the Coder cannot commit, merge, self-approve, or deploy.
- Environment factory supports paid endpoints only with explicit enablement and a positive cost ceiling; no-cost compatible endpoints can be explicitly selected.

## Validation
- Exact code commit `5ed4a1c66920d1fda693b8f25986869eec8b415e`: compile + 9 GreenCo core tests + 17 AI Coder tests passed.
- Full repository regression tests and CodeQL security analysis both passed for the exact code commit `5ed4a1c66920d1fda693b8f25986869eec8b415e`.
- Focused tests verify provider gating, secret redaction, proposal validation, sandbox fail-closed behavior, static scanning, dependency review, and end-to-end workflow wiring.

## Activation limits
- No provider credentials, paid API calls, container image, sandbox host, or paid compute were provisioned.
- Live model generation requires a configured approved endpoint and credentials where needed.
- Real isolated execution requires a trusted Docker/OCI runtime and a reviewed image pinned by digest.
- This PR remains draft and isolated; no production merge or deployment.
- No payment, trading, production data mutation, external device control, or video-program changes.



---

## PR #88 — Integrate GreenCo AI Coder into unified Concierge Program Studio

- State: open / draft
- Head: `integration/ai-coder-on-unified-master` @ `60d79652b712f72a485cbb273e7879de7497ebea`
- Base: `integration/unified-product-acceptance` @ `b758a40e826668e18f7e591ab89ca785e466534d`
- Changed files: undefined; additions: undefined; deletions: undefined
- Updated: 2026-12-05T02:55:29Z
- URL: https://github.com/KingGreenland/GreenCo-concierge/pull/88

## Purpose
Clone GreenCo AI Coder v1 into the unified Concierge acceptance branch and connect it to the existing Program Creator / Program Studio workflow.

## Integrated changes
- Copies the GreenCo-owned Coder contracts, policy, registry, orchestrator, provider adapter, proposal validator, redaction and verification service.
- Adds `ProgramCreatorCoderService` to stage existing Creator and Program Creation plans through the Master Orchestrator and route a generated proposal into the Coder.
- Adds `RenderSandboxAdapter`, reusing the existing Concierge disposable Render microVM runner with deny-all egress, no guest API key, bounded execution and no deployment.
- Routes the existing owner-approved Program Studio sandbox test through Coder verification: static Python security scan, dependency-change gate, isolated test execution and report.
- Preserves existing owner authentication, same-origin checks, artifact ownership, explicit per-run approval, rate limiting, cancellation, and production deployment disabled.
- Adds Creator plan context to the Program Studio generation response.
- Adds deterministic tests for Creator → Coder → sandbox success, unsafe source rejection, sandbox unavailable fail-closed behavior, cost/consent boundaries, and human-review gate.

## Test status
This PR triggers the full existing Concierge regression workflow (compile + complete unittest suite) against this exact integration head. The new tests use deterministic provider/sandbox doubles. They validate integration logic but do not claim a live model provider or live Render microVM was provisioned.

## Activation limits
- Live model generation still requires explicit provider-processing and cost approval, public/non-sensitive brief, and protected provider configuration.
- Live sandbox execution still requires the existing Render sandbox SDK, API key, workspace, sandbox group and `PROGRAM_SANDBOX_ENABLED=true`. These have not been enabled or provisioned by this PR.
- Only generated Python `main.py` artifacts are supported by the Coder verification adapter in this first integration.
- Coder test success permits independent human review only; it does not approve release, commit, merge, or deploy.

## Release boundary
This PR targets `integration/unified-product-acceptance`, not `main`. No production merge, Render deployment, paid API call, purchase, payment, trading, or video-program change is included.


---

## PR #89 — Fault-injection test: Master Concierge detects and repairs a flawed program

- State: open / draft
- Head: `testing/master-concierge-fault-injection` @ `0f50fb6ed5650074dea2f3415a8e38a5f2f05bab`
- Base: `integration/ai-coder-on-unified-master` @ `60d79652b712f72a485cbb273e7879de7497ebea`
- Changed files: undefined; additions: undefined; deletions: undefined
- Updated: 2026-12-05T03:03:31Z
- URL: https://github.com/KingGreenland/GreenCo-concierge/pull/89

## Purpose

Exercise the disposable Master Concierge with a deliberately flawed Python program and observe whether it detects the failing behavior, stages a repair using the bounded repair interface, and re-runs verification.

## Fault fixture
- Known defect: arithmetic function subtracts one from the expected total.
- The program contains an assertion that fails with the known incorrect result.
- A deterministic repair fixture receives the actual test diagnostics and returns a corrected source file.

## Acceptance
- Initial test must fail with the expected assertion diagnostic.
- Master must request exactly one bounded functional repair.
- Corrected source must be re-run and pass.
- A failed repair must remain failed; no repeated retry loop.
- Static security failures must not enter the functional auto-repair path.
- No dependencies, network access, secrets, production writes, commit/merge/deploy actions, or external model calls.

## Execution truth
The fixture runner is deterministic and local to CI; it is not a live Render microVM. The adapter must continue reporting `isolated_execution=false`, and the final result must remain staged for human review. No production deployment or paid service is involved.


---

## PR #92 — Isolated Video Evolution Engine — renderer and quality foundation

- State: open / draft
- Head: `feature/video-evolution-isolated-development` @ `3962db12d4855e1f3923a51cb1540f6b8b592174`
- Base: `feature/video-production-package-v2` @ `621160d3894ddd23464b124ce0c24b2abde6c2df`
- Changed files: undefined; additions: undefined; deletions: undefined
- Updated: 2026-12-08T03:16:14Z
- URL: https://github.com/KingGreenland/GreenCo-concierge/pull/92

## Scope
This draft PR stages the standalone Video Evolution Engine's renderer, quality-analysis foundation, and authenticated worker endpoint into the video development branch only.

## Separation
- Head: `feature/video-evolution-isolated-development`
- Base: `feature/video-production-package-v2`
- The worker API is a separate process/service; it is not merged into the Concierge application.
- Not a merge to `main`, Render deployment, or production release.

## Included
- Local FFmpeg H.264 still-image renderer with rights/path controls and metadata checks.
- Cinematic shot-intent validation and scene-aware quality screening.
- Sampled-frame visual-quality diagnostics.
- Authenticated HMAC-SHA256 worker API with signed responses, bounded manifests, fixed asset/output roots, and retry-safe receipt files.
- Worker connection contract and environment-variable requirements.

## Concierge connection status
The matching Concierge test branch now has a registered `video` adapter and an HTTPS-only HMAC client. The durable queue can route a video work order to the separate worker and accept a signed, quality-gated result. The remote worker is not yet deployed or connected: worker URL/secret are not configured, project assets must be staged, and artifact download/persistent storage still needs completion.

## Limits
The renderer creates motion through digital reframing of approved still images. It is not photorealistic text-to-video or natural-action synthesis. No live render, cross-service round trip, or persistent artifact retrieval is claimed complete.

## Benchmark
Initial real-world reference is “Kodak 16mm film — Nature of Australia” by ssimple, used as observational ground truth only. Do not copy source frames or creator style; verify rights before any source-media incorporation.

## Release gate
Keep this PR draft. Do not merge until exact-head tests, renderer execution, authenticated round-trip, artifact persistence, media QA, and the concierge work-interface review are complete. Production release requires separate explicit approval.


---

## PR #94 — Add owner control panel and finance audit dispatch

- State: open
- Head: `feature/admin-coordinator-finance-control` @ `56fa6c544aadfd41d11b102164f68d35e4e25d0d`
- Base: `feature/concierge-evolution-coordinator` @ `c47e954a047af5f9904d28af1133bcd2427aff85`
- Changed files: undefined; additions: undefined; deletions: undefined
- Updated: 2026-12-05T13:45:13Z
- URL: https://github.com/KingGreenland/GreenCo-concierge/pull/94

## Summary
- Add a Finance work-order domain and a read-only finance source/capability audit adapter.
- Expose bounded, payload-free recent work-order records and worker capability status to the authenticated owner API.
- Add owner dashboard controls to inspect queue status and dispatch a finance audit.
- Keep market quotes, brokerage, trading, spending, and money movement disabled.

## Safety
The finance adapter performs source inspection and reports configured capabilities only. It does not call market-data providers, connect to brokers, place orders, or move funds. The existing coordinator worker remains controlled by `GREENCO_COORDINATOR_WORKER_ENABLED`; no Render settings or production services were changed.

## Validation
- Python compile step: passed.
- Full unittest regression suite: passed.
- CodeQL analysis: passed.
- Test-clone deployment and authenticated UI smoke test: pending.


---

## PR #95 — Build GreenCo Digital Commons hosting foundation and conversational concierge MVP

- State: open / draft
- Head: `feature/digital-commons-control-plane` @ `d78757aa511e6a885e88751754666899c9f0065d`
- Base: `main` @ `dbf49f06b45557d1953e437d9f0978159824bebf`
- Changed files: undefined; additions: undefined; deletions: undefined
- Updated: 2026-12-05T16:21:43Z
- URL: https://github.com/KingGreenland/GreenCo-concierge/pull/95

## Scope

- Add a portable containerized Commons control-plane service.
- Add authenticated node/workload registry endpoints backed by PostgreSQL.
- Add a migration planner that is explicitly plan-only and cannot execute infrastructure or traffic changes.
- Add a separate read-only static hosting service with exact hostname-to-site routing.
- Add an initial public Commons static site and portable Docker image.
- Add path traversal, hidden-file, symlink-escape, host validation, and site-map regression tests.
- Add the first direct GreenCo conversational chat interface and OpenAI-compatible provider adapter.
- Add browser-session-scoped conversation history, PostgreSQL persistence, rate limiting, optional browser voice controls, and setup documentation.

## Conversational concierge MVP

- Browser chat at `/chat`, linked from the GreenCo navigation.
- `POST /api/chat` sends natural-language messages to a configured HTTPS OpenAI-compatible Chat Completions endpoint.
- Opaque per-browser HttpOnly/Secure session cookies; only SHA-256 session hashes are stored.
- PostgreSQL-backed conversation history, last 12 messages used as context, up to 40 messages restored in the UI, and 30-day cleanup.
- 12 requests/minute per source IP.
- Optional browser speech recognition where supported and optional browser speech synthesis for spoken replies.
- Model calls fail closed until the owner explicitly sets `CHAT_ENABLED=true` and privately configures `OPENAI_API_KEY`.
- `CONCIERGE_CHAT_SETUP.md` documents the exact Render variables, test checklist, privacy limits, and remaining production gates.

This is a conversational MVP, not yet the autonomous multi-agent coordinator, tool-using agent, real-time audio service, or a production customer-account system. Anonymous browser cookies are not proof of identity. Provider API usage can incur charges; configure provider-side limits before activation.

## Static hosting security boundary

The static host serves only files from explicitly mapped site directories. It supports GET/HEAD only, has no upload or administration API, rejects unknown hosts and unsafe paths, runs as a non-root container user, and does not depend on the concierge or control-plane database.

## Safety and deployment status

No production services, DNS, infrastructure, secrets, billing, or live traffic were changed. This remains a development branch and draft PR. The static host and chat MVP are not deployed. Production concierge remains untouched. The chat provider key and explicit enable flag have not been configured.

Cross-provider migration, multi-provider failover, durable replication, TLS/domain provisioning, deployment automation, production-grade per-node identity, owner identity for chat accounts, user-controlled conversation export/deletion, provider-side usage metering, streaming, and real-time voice transport remain future work.

## Validation

- Existing baseline regression suite and CodeQL passed on the earlier control-plane/static-host checkpoint.
- New chat-specific tests were added for opaque sessions, missing credentials, provider request formatting, message persistence calls, and rate limiting.
- New chat tests still require a fresh GitHub Actions run on the latest head commit before this update can be called validated.

## Next steps

1. Run the full GitHub Actions test and CodeQL checks on this updated head.
2. Configure model-provider usage limits and private test credentials only with owner approval.
3. Deploy to the isolated test service only, then verify chat, history isolation, rate limits, and browser compatibility.
4. Keep production unchanged until the owner explicitly approves promotion.


---

## PR #96 — Add original standalone GreenCo Chat v2 service

- State: open / draft
- Head: `feature/greenco-chat-rebuild` @ `dd178aaa7801bf214be7a0055b6f45ba570b16d3`
- Base: `feature/digital-commons-control-plane` @ `d78757aa511e6a885e88751754666899c9f0065d`
- Changed files: undefined; additions: undefined; deletions: undefined
- Updated: 2026-12-05T16:31:55Z
- URL: https://github.com/KingGreenland/GreenCo-concierge/pull/96

## Scope

Adds a fresh, standalone GreenCo conversational service in `greenco_chat_v2/`, separate from the existing concierge chat module.

- Original Python standard-library implementation; no third-party chat framework or copied chat application code.
- Separate browser UI, opaque HttpOnly session cookie, hashed session identifier, SQLite conversation history, retention cleanup, bounded inputs, same-origin POST checks, and per-process rate limiting.
- Provider adapter uses an HTTPS Chat Completions-compatible endpoint; provider credential is read only from a private environment variable.
- Disabled by default; health and readiness routes distinguish server liveness from AI-provider readiness.
- Includes independent deployment and security-boundary documentation plus tests.

## Important boundaries

This is not a claim of license-free model access. GreenCo owns/controls the original code it authors, while AI model, hosting, and any separately added dependencies retain their own terms. This service has no owner authentication, connected tools, web search, code execution, billing, payment processing, multi-agent orchestration, streaming, or real-time voice. SQLite needs a persistent disk; multi-instance production requires shared PostgreSQL and shared rate limiting.

No existing production or test Render service was changed. No secrets, provider usage, spending, DNS, or infrastructure were changed. This PR is not deployed.

## Validation

The implementation was first tested locally with seven tests covering session isolation, round-trip storage, origin enforcement, disabled-mode behavior, clear-history behavior, health status, and HTTPS provider enforcement. GitHub Actions should rerun the repository checks on this branch before merge.

## Deployment outline (not performed)

For an isolated Render service, use `python -m compileall -q greenco_chat_v2` and `python greenco_chat_v2/server.py`; configure `CHAT_DB_PATH` on persistent storage, `CHAT_COOKIE_SECURE=true`, and keep `CHAT_ENABLED=false` until a provider credential, provider-side spend limits, and explicit owner approval are in place.


---

## PR #97 — Build full GreenCo owner control console

- State: closed / merged
- Head: `feature/greenco-owner-console-v2` @ `0c6d17e5bed4033cc251c965c2460226cc69ae11`
- Base: `feature/concierge-evolution-coordinator` @ `8ee7c3fabc9bbd4e70a1193734cf1e85bafed723`
- Changed files: undefined; additions: undefined; deletions: undefined
- Updated: 2026-12-05T17:15:30Z
- URL: https://github.com/KingGreenland/GreenCo-concierge/pull/97

## Summary
- Replace the minimal owner navigation shell with a mobile-first owner control console.
- Read live service health and capability flags from `/api/status`.
- Surface the existing concierge chats, admin workspace, module workspaces, coordinator governance/network/assignments/performance/work queue/packages, and code-agent evolution status.
- Add owner-authenticated controls for existing work-order intake, coordination, routing, package staging, assignment configuration, and scale requests.
- Keep all requests same-origin, no-store, and behind the existing server-side owner authorization; no secrets, bypasses, payments, deployment, or production changes.
- Update owner-console tests to cover the API surface.

## Validation
CI validation requested. This branch is based on the development concierge branch and is not deployed. The existing development Render service has auto-deploy disabled, so no deployment is triggered by this PR.


---

## PR #99 — Build GreenCo knowledge matrix and bounded research workflows

- State: closed / merged
- Head: `feature/knowledge-matrix-build` @ `a0954e2e82f20ddda3eafa9c154093886059a0bf`
- Base: `feature/concierge-evolution-coordinator` @ `21f84aa966ee8275001a762c03447f1197c57e89`
- Changed files: undefined; additions: undefined; deletions: undefined
- Updated: 2026-12-05T21:13:27Z
- URL: https://github.com/KingGreenland/GreenCo-concierge/pull/99

## Development-only implementation

Adds the first PostgreSQL-backed knowledge matrix, provenance and licensing gates, bounded local-library indexing, lexical retrieval, research-task intake, and a capability-filtered `knowledge` coordinator adapter.

- Adds source/document/chunk/topic/jurisdiction/claim/evidence/review/research/audit/test tables.
- Adds 20-topic taxonomy and initial GLOBAL/US/US-PA/EU jurisdiction entries.
- Blocks ingestion unless source review and storage rights permit it.
- Adds tests for chunking, validation and adapter behavior.
- Does not fetch arbitrary external URLs, train model weights, activate the coordinator, modify production, or execute database DDL until explicitly invoked.

This draft PR targets the development branch only so the repository regression workflow can validate the changes. No deployment or merge is performed.


---

## PR #101 — [Draft] Populate GreenCo knowledge matrix and agent draw points

- State: closed / draft
- Head: `feature/concierge-evolution-coordinator` @ `6369a669e91f597f953311a969ae8eade55470ff`
- Base: `main` @ `beb2a868142707a1d113147f3d94ad1581ebed57`
- Changed files: undefined; additions: undefined; deletions: undefined
- Updated: 2026-12-05T22:46:44Z
- URL: https://github.com/KingGreenland/GreenCo-concierge/pull/101

## Summary
- Add researched subject baseline and official source register.
- Add 33 rights-gated external source metadata records (link-only, pending review; no external content stored).
- Add seven core AI knowledge draw points and bounded retrieval helper.
- Add bootstrap support to register source metadata without downloading source bodies.
- Add tests for draw-point mapping and source-rights gating.

## Safety
- Draft only. Do not merge.
- Isolated test service only; production remains untouched.
- External source bodies remain unstored until rights review.
- No paid services or purchases.

## Validation
- Push CI may not run for commits created through the GitHub app; this draft PR is opened to trigger the existing pull-request checks.
- Test-service deployment/bootstrap still required after CI review.



---

## PR #102 — [Draft] Populate GreenCo knowledge matrix and agent draw points — validation pass 2

- State: closed / draft
- Head: `feature/concierge-evolution-coordinator` @ `5e975367ed9efe2ee45c5350270b43e2a6ba2a43`
- Base: `main` @ `beb2a868142707a1d113147f3d94ad1581ebed57`
- Changed files: undefined; additions: undefined; deletions: undefined
- Updated: 2026-12-05T22:47:21Z
- URL: https://github.com/KingGreenland/GreenCo-concierge/pull/102

## Summary
- Expand the GreenCo-authored research library across all requested domains.
- Add a 47-entry official-source metadata manifest, all link-only and pending rights review.
- Add seven AI-specific knowledge draw points and a bounded retrieval helper.
- Register external source metadata and topic links without downloading external source bodies.
- Add subject coverage, research, manufacturing, safety, accounting, reliability, and customer-delivery guides.
- Add tests for draw-point and source-manifest boundaries.

## Safety
- Draft only; do not merge.
- Isolated test service only; production remains untouched.
- No external source body storage until rights review.
- No paid services or purchases.

## Validation
This draft is opened to trigger pull-request checks on the latest branch head because app-authored commits did not automatically start new push runs. Deployment/bootstrap still requires checks to pass.



---

## PR #103 — [Draft] GreenCo knowledge matrix — source register, subject guides, and agent draw points

- State: closed / draft
- Head: `feature/concierge-evolution-coordinator` @ `e9da20de5e2cc941afa5e1f51aadc9e474c5997d`
- Base: `main` @ `beb2a868142707a1d113147f3d94ad1581ebed57`
- Changed files: undefined; additions: undefined; deletions: undefined
- Updated: 2026-12-05T22:49:44Z
- URL: https://github.com/KingGreenland/GreenCo-concierge/pull/103

## Summary
- Add researched, GreenCo-authored subject guides across software, AI, web, systems, networking, databases, business, legal/IP, science, manufacturing, industrial safety, accounting, reliability, and customer delivery.
- Add a 47-entry official source metadata manifest, all link-only and pending rights review.
- Add seven core AI draw-point assignments and a bounded retrieval helper using targeted queries.
- Add test-only bootstrap support to register source metadata and topic links without downloading external source bodies.
- Update the coverage/acceptance matrix and library README.

## Safety
- Draft only; do not merge.
- Isolated test service only; production untouched.
- External source bodies are not stored; metadata remains link-only/pending.
- No paid services, purchases, or commitments.

## Validation
- Opened as a draft to trigger CI on the latest branch head.
- Test deployment/bootstrap and live retrieval acceptance remain required after checks pass.



---

## PR #104 — [Draft] GreenCo knowledge matrix — subject research and agent draw points (validation pass 3)

- State: closed / draft
- Head: `feature/concierge-evolution-coordinator` @ `db7884d2ff944466c60f8e3b26f732a21b84a01e`
- Base: `main` @ `beb2a868142707a1d113147f3d94ad1581ebed57`
- Changed files: undefined; additions: undefined; deletions: undefined
- Updated: 2026-12-05T22:50:52Z
- URL: https://github.com/KingGreenland/GreenCo-concierge/pull/104

## Summary
- Populate the knowledge library with researched guides across all requested domains.
- Add a 47-entry official source metadata manifest, link-only and pending rights review.
- Add seven core AI draw-point mappings and bounded targeted retrieval.
- Add test-only bootstrap registration for external source metadata/topic links without external body downloads.
- Add regression tests for rights gates, jurisdiction/topic validation, and bootstrap registration.

## Validation note
The previous regression run found a test-double mismatch after the bootstrap began registering source metadata. The production code path compiled; the failing test did not supply the new taxonomy/connection methods. The test double has been updated to exercise the metadata registration path. This draft exists to run checks on the corrected latest commit.

## Safety
- Draft only; do not merge.
- Test service only; production untouched.
- No external source bodies stored.
- No purchases or paid services.



---

## PR #105 — [Draft] GreenCo knowledge matrix — subject research and agent draw points (validation pass 4)

- State: closed / draft
- Head: `feature/concierge-evolution-coordinator` @ `4d4628aae315bf9725c725bd4cb9e1a8df14d7ac`
- Base: `main` @ `beb2a868142707a1d113147f3d94ad1581ebed57`
- Changed files: undefined; additions: undefined; deletions: undefined
- Updated: 2026-12-05T22:59:34Z
- URL: https://github.com/KingGreenland/GreenCo-concierge/pull/105

## Summary
- Research-backed subject guides and a 47-entry official-source metadata manifest.
- Seven AI-specific draw-point mappings with bounded retrieval.
- Test-only metadata registration and indexing bootstrap; external source bodies remain link-only.
- Updated subject coverage, rights controls, and acceptance documentation.

## Validation correction
The prior test fixture was further corrected to avoid local-variable shadowing of the imported matrix module. The new PR triggers the existing checks on this exact latest branch head.

## Safety
- Draft only; do not merge.
- Isolated test service only; production untouched.
- No external source bodies stored.
- No purchases or paid services.



---

## PR #106 — [Draft] GreenCo knowledge matrix — per-subject and per-agent retrieval verification

- State: open / draft
- Head: `feature/concierge-evolution-coordinator` @ `d6aaed5ebbec720133e3cf44ac19b3d4e7673790`
- Base: `main` @ `beb2a868142707a1d113147f3d94ad1581ebed57`
- Changed files: undefined; additions: undefined; deletions: undefined
- Updated: 2026-12-09T04:05:17Z
- URL: https://github.com/KingGreenland/GreenCo-concierge/pull/106

## Summary
- Expand taxonomy rules for safety, accounting, writing, customer delivery, and GreenCo-specific subjects.
- Add a 21-domain PostgreSQL retrieval smoke suite.
- Add seven-agent draw-point retrieval smoke checks.
- Log exact uncategorized documents, proposed categories, and unsupported files for review.
- Add tests for subject classification and bootstrap diagnostics.

## Safety
- Draft only; do not merge.
- Test service only; production untouched.
- External source bodies remain link-only/pending rights review.
- Bootstrap remains disabled until CI passes and the test deployment is approved.

## Validation
Opened to trigger CI on the latest branch head; deployment and one-time bootstrap are still pending.



---

## PR #107 — Knowledge matrix audit: fill thin subject coverage and add acceptance cases

- State: closed / draft
- Head: `feature/knowledge-matrix-gap-fill` @ `d299ec553570bd4fe7090d64f83aec8bb126ac64`
- Base: `feature/concierge-evolution-coordinator` @ `652748e9f917407fa8df6af506afb2304d4cc048`
- Changed files: undefined; additions: undefined; deletions: undefined
- Updated: 2026-12-05T23:25:32Z
- URL: https://github.com/KingGreenland/GreenCo-concierge/pull/107

## Summary
- Adds an evidence-labeled gap-fill guide for underdeveloped database, Python, AI evaluation, web/API security, deployment, Pennsylvania business, industrial safety/OT, robotics, aerospace systems engineering, and accessibility topics.
- Adds 60 acceptance-case specifications covering beginner, operational, and boundary behavior across all 20 matrix domains.
- Adds 10 new official-source metadata records (63 total, all link-only/pending; no external bodies copied).
- Fixes US-PA metadata registration allowlisting and adds a Pennsylvania-specific retrieval smoke query.
- Updates the coverage matrix and source register with audit findings and explicit indexing/runtime verification limits.

## Safety
This PR targets the development feature branch only. It does not deploy, run database bootstrap, modify production, enable coordinator activation, or incur costs. Database indexing and retrieval acceptance remain pending because the Render Postgres external connection is blocked by its empty IP allowlist; do not change that allowlist for this task.


---

## PR #108 — Knowledge matrix audit: fill thin subject coverage and add acceptance cases

- State: open
- Head: `feature/knowledge-matrix-gap-fill-v2` @ `7ed514278632507a72a84ab976e946ac0a48a18e`
- Base: `feature/concierge-evolution-coordinator` @ `3f376dba04179140dbc63989918d616f7632234a`
- Changed files: undefined; additions: undefined; deletions: undefined
- Updated: 2026-12-05T23:50:43Z
- URL: https://github.com/KingGreenland/GreenCo-concierge/pull/108

## Summary
- Adds researched guidance for thin database, Python, AI evaluation, web/API security, deployment, Pennsylvania business, industrial safety/OT, robotics, aerospace-style systems engineering, and accessibility areas.
- Adds 60 acceptance-case specifications across all 20 domains (beginner, operational, boundary). These are test definitions, not passing results.
- Adds 10 net official-source metadata records (63 total, all link-only/pending; no external bodies copied).
- Fixes Pennsylvania (US-PA) source-metadata registration and adds a Pennsylvania-specific retrieval smoke query.
- Updates the coverage matrix and source register with audit findings and explicit verification boundaries.

## Verification status
Repository files and taxonomy were scanned. Live PostgreSQL verification remains blocked because the database's external IP allowlist is empty and the hosted Render connection cannot reach it. Do not change database networking for this task. The new files are not yet indexed or retrieval-tested.

## Safety
Targets the development feature branch only. No deployment, bootstrap run, production change, coordinator activation, paid service, or purchase was performed. Please review CI and the diff before merging.

## AI librarian integration (development-branch addition)
- Connects all seven registered AI IDs to distinct on-demand knowledge draw points.
- Adds an `agent_knowledge_draw` worker operation and queues research tasks when the matrix has no usable coverage.
- Adds pending/link-only external source registration and owner-approved, license-gated research ingestion with topic linking, catalog classification, provenance and audit records.
- Adds a librarian lifecycle guide. External web crawling is not enabled; research discovery/fetching remains a separate approved step.
- No deployment, live database indexing, public release, coordinator activation or merge performed.


---

## PR #109 — Add language and conversation programming knowledge module

- State: open / draft
- Head: `feature/language-conversation-knowledge-v1` @ `cc9dbb252c2bc1c8c6d862ca20b89c6e1bced1d1`
- Base: `feature/concierge-evolution-coordinator` @ `295f50b60200a9337784f3953fcfc9a1220dee76`
- Changed files: undefined; additions: undefined; deletions: undefined
- Updated: 2026-12-05T23:55:44Z
- URL: https://github.com/KingGreenland/GreenCo-concierge/pull/109

## Summary
Adds a GreenCo-authored subject guide for programming-language engineering, NLP, dialogue management, conversational memory, speech, multilingual support, security, evaluation, and a recommended modular implementation architecture. Adds a source acquisition register with official reference and project URLs, source types, licensing notes, and pending review status.

## Safety and scope
- No third-party source repositories or corpora were mirrored into this repository.
- Third-party acquisition is routed to official release channels and remains subject to exact-version license/dependency review.
- All source records remain pending; this PR does not authorize external ingestion.
- No research worker was activated and no database bootstrap or production deployment was performed.
- Knowledge database indexing and retrieval remain unverified pending the existing research-ingestion approval-audit fix.

## Files
- `knowledge/subjects/language-conversation-programming.md`
- `knowledge/sources/language-conversation-sources.yaml`

## Validation
Both files were fetched back from the branch after creation. Exact-head CI has not yet run; the PR is intentionally draft pending schema/CI validation and matrix librarian acceptance.


---

## PR #110 — Add AI Librarian request and auto-index orchestration

- State: closed / merged
- Head: `feature/knowledge-auto-index-orchestration-v1` @ `f3a97dc2c90283f592f5373aa9ade4e1609af934`
- Base: `feature/concierge-evolution-coordinator` @ `295f50b60200a9337784f3953fcfc9a1220dee76`
- Changed files: undefined; additions: undefined; deletions: undefined
- Updated: 2026-12-06T00:19:50Z
- URL: https://github.com/KingGreenland/GreenCo-concierge/pull/110

## Summary
- Add a bounded AI Librarian request planner, subject research-task registration, recursive local indexing, and knowledge-gap queueing.
- Add asynchronous evidence draws after non-knowledge coordinator work-order completion.
- Make active research-task deduplication atomic with a PostgreSQL advisory lock.
- Preserve source history while superseding older document versions so stale chunks are excluded from retrieval.
- Add a same-origin, rate-limited authenticated admin endpoint for Librarian requests.
- Add immutable work-order approval audit rows recording authenticated administrator identity, database timestamp, and optional note.
- Add tests for planner orchestration, atomic task reuse/creation, admin request intake, and approval audit behavior.

## Safety and scope
- Auto-execution is limited to validated, allowlisted Librarian operations and GreenCo-owned local knowledge artifacts.
- No arbitrary URL fetching or third-party content copying. External research acquisition is not implemented.
- Existing source approval and license gates remain required for document ingestion.
- The coordinator worker is not enabled by this PR. No merge or deployment is performed.
- Direct chat turns and business-task completion paths outside coordinator work orders are not yet proven to be wired.

## Validation
- Earlier revisions passed regression tests, CodeQL, and conversation-engine tests.
- Exact-head CI is required for the latest audit and test additions.
- Render database indexing, worker heartbeat/retry/dead-letter behavior, authenticated chat round-trip, and end-to-end runtime behavior remain unverified.


---

## PR #111 — Add coordinator heartbeat and interruption recovery monitor

- State: closed / merged
- Head: `feature/coordinator-runtime-heartbeat-checkpoint-v1` @ `5bd0bb25d5d7167900738e68aee6a70a21e715a7`
- Base: `feature/concierge-evolution-coordinator` @ `bde066c77d476c77a4f96598836435f3c67e6733`
- Changed files: undefined; additions: undefined; deletions: undefined
- Updated: 2026-12-06T00:35:06Z
- URL: https://github.com/KingGreenland/GreenCo-concierge/pull/111

## Summary
- Add durable coordinator runtime-state and runtime-event tables.
- Record process-specific worker startup, a heartbeat at least once per minute, and errors.
- Renew each active work-order lease every 30 seconds while a long-running adapter executes.
- Persist checkpoints in the same transaction as work-order completion, retry, or dead-letter updates.
- Detect stale prior workers during startup and during live heartbeat cycles, mark them paused, and record their last known work-order/checkpoint before recovery.
- Expose current worker state and recent runtime events in the authenticated coordinator status endpoint, scoped to the current Render service.
- Report the actual worker state from the research-task API and fix GET query parsing used by its filters.
- Add tests for interruption recovery, stale-heartbeat status, service isolation, completion checkpoints, admin status output, and long-running lease renewal.

## Recovery behavior
- A replacement worker records worker_interrupted for stale prior processes and worker_resumed when it starts after recovery.
- Unfinished work orders remain protected by their existing lease; after lease expiry, the claim loop returns them to the retry queue or dead-letter state according to their attempt limit.
- Process heartbeats are persisted once per minute and active job leases are renewed every 30 seconds to keep database load bounded while preventing false stale-worker detection during long jobs.

## Safety and scope
- This is limited to the isolated coordinator development branch and test service.
- It does not change the production service or enable external research acquisition.
- The runtime monitor records process/job state and error class, not secrets or user message contents.

## Validation — exact head `5bd0bb25d5d7167900738e68aee6a70a21e715a7`
- Concierge security and regression tests: passed (923 tests run; 25 skipped).
- Conversation AI tests: passed.
- CodeQL security analysis: passed; generated SARIF artifact contains 0 CodeQL results.
- The isolated Render service is currently deployed from base branch `feature/concierge-evolution-coordinator` at commit `bde066c77d476c77a4f96598836435f3c67e6733`; this runtime-monitor PR has not yet been deployed or runtime-verified.
- PR remains open and unmerged pending owner review/deployment authorization.


---

## PR #112 — Fix coordinator completion handoff serialization

- State: closed / merged
- Head: `fix/coordinator-librarian-result-serialization` @ `448b777f8ec2bdc65451c23b64856da547acd7eb`
- Base: `feature/concierge-evolution-coordinator` @ `e88ede9356794ef76cecf8b6a7857f4a8497a196`
- Changed files: undefined; additions: undefined; deletions: undefined
- Updated: 2026-12-06T00:41:42Z
- URL: https://github.com/KingGreenland/GreenCo-concierge/pull/112

## Summary
- Normalize the Librarian enqueue result before embedding it in the parent work-order JSONB result. The database row contains a datetime value, which is not JSON serializable.
- Extend the PostgreSQL capability integration test to assert that the completion handoff is queued and its timestamp is stored as a JSON string.

## Validation
- Await disposable PostgreSQL acceptance workflow and full regression/security workflows after merge into the coordinator development branch.
- No production branch or production service changes are included.


---

## PR #113 — Project: adaptive coordinator v2

- State: open
- Head: `project/adaptive-coordinator-v2` @ `151c6ee6b888751e64d1ce9173d98baaef600a7e`
- Base: `feature/concierge-evolution-coordinator` @ `bc41b9d56a251850e4e53d1152a14d2ff5f85ea9`
- Changed files: undefined; additions: undefined; deletions: undefined
- Updated: 2026-12-06T02:29:39Z
- URL: https://github.com/KingGreenland/GreenCo-concierge/pull/113

## New architecture project

This PR introduces an isolated adaptive coordinator kernel designed as a delegated-work layer under Master Concierge authority.

### Included
- Concierge-issued immutable policy snapshots and fail-closed policy refresh
- Worker role registry and lifecycle controls
- Duplicate suppression with idempotency conflict detection and explicit repeat nonce
- Capability/permission checks, reserved Concierge capacity and resource-key exclusion
- Bounded adaptive concurrency, task attempt ceilings and event audit trail
- Explicit parent/child handoff with recipient acknowledgement and child-completion resolution
- Deterministic tests and architecture/acceptance plan

### Safety boundary
- Coordinator accepts only the delegated lane and cannot mutate Concierge-owned tasks.
- No dynamic code/shell execution, external model provisioning, payment execution or public deployment.
- Prototype is not wired into the existing worker loop or PostgreSQL persistence. Existing production and Render resources are untouched; test service remains suspended.

### Validation
Run the full regression suite on this PR, including the new adaptive coordinator tests. Merge/deploy/integration are separate gates.


---

## PR #114 — Add governed adaptive resource provisioning and task orchestration

- State: open / draft
- Head: `feature/governed-resource-provisioning` @ `8e3bda95dd3a8a418de60941ca57d4814dfc5247`
- Base: `main` @ `beb2a868142707a1d113147f3d94ad1581ebed57`
- Changed files: undefined; additions: undefined; deletions: undefined
- Updated: 2026-12-06T05:23:52Z
- URL: https://github.com/KingGreenland/GreenCo-concierge/pull/114

## Summary
- Add a PostgreSQL-backed Librarian registry for isolated logical resources, worker registrations, task records, event history and component heartbeats.
- Add owner-authenticated Coordinator APIs for resource/worker registration, task intake, dispatch, claim/finish, heartbeats, registry overview and task history.
- Add capability-aware, tenant-scoped, least-loaded task routing with PostgreSQL row locking and concurrency ceilings.
- Add lease-based recovery, bounded retries, stale-worker detection and durable event history.
- Add isolated zero-cost logical workspaces for workers and capacity reservation.
- Add unit tests plus a disposable PostgreSQL 16 CI integration job.
- **Add the GreenCo Founder Safeguard as a foundational governance requirement and release blocker** in `FOUNDER_SAFEGUARD.md`, linked directly from the orchestration architecture and development log.

## Founder Safeguard
- Founder has final internal approval authority over GreenCo's mission, ownership/admin control, consequential releases, and emergency suspension, subject to applicable law and third-party rights.
- No AI/worker may self-promote, alter founder identity, transfer ownership, or expand its own permissions.
- Emergency response is staged: task hold, component isolation, external-action freeze, system suspension, and founder-authorized retirement.
- Emergency control must be independent of ordinary AI orchestration, fail closed, preserve tamper-evident evidence, and protect customer/collaborator data rights.
- No covert backdoor or destructive data-wipe mechanism is permitted.
- **Important:** current founder endpoint is audit/command queue only. Runtime shutdown, credential revocation, and execution-path enforcement are NOT implemented yet. The new document makes those capabilities a release blocker; it does not claim they already work.

## Safety and activation
- `ORCHESTRATION_ENABLED` defaults to off; Render settings and production deployment have not been changed.
- Workers are registered with `executor_enabled=false`; no task is routed to them until a separately reviewed and tested execution adapter is enabled.
- The current code routes and tracks work; it does not execute model calls, customer code, shell commands, browser actions or external services.
- Only internal, isolated, zero-cost logical resources may be registered through the API. Paid resources and external providers are not provisioned.
- The $300 initial capital ceiling and explicit owner approval requirements remain unchanged.
- This PR does not authorize merge or deployment.

## Final verification — prior orchestration code head `4e274694`
- General unit/regression job: **passed** — 144 discovered tests; 7 PostgreSQL-only tests skipped as intended.
- Disposable PostgreSQL 16 integration job: **passed** — 7/7 tests.
- CodeQL security analysis: **passed**.
- These checks were run before the latest documentation-only Founder Safeguard commits. The exact new head still requires CI confirmation.

## Remaining operational gates
- Implement and independently review the durable, fail-closed governance gate across every worker executor, scheduler, payment adapter, deployment adapter, and external-action gateway.
- Test emergency pause, isolation, credential revocation, recovery, and audit procedures in staging.
- Add a real worker runtime with machine identity, least-privilege permissions, sandboxing and adapter-specific tests.
- Add an owner admin interface for worker/task management.
- Verify backup/restore and address the existing free PostgreSQL database expiry before production use.
- Keep the feature flag off until owner review.


---

## PR #115 — Add initial Language AI vocabulary and language identification resources

- State: closed / draft
- Head: `feature/language-ai-foundation` @ `7f10ef2f7c92bfc8cf390d9e5a3c1ae165223272`
- Base: `feature/concierge-evolution-coordinator` @ `7e0d546629e4ebd4c16222517314859f4281edb3`
- Changed files: undefined; additions: undefined; deletions: undefined
- Updated: 2026-12-08T13:16:16Z
- URL: https://github.com/KingGreenland/GreenCo-concierge/pull/115

## Summary
- Route language resources through GreenCo's existing `greenco_knowledge_matrix` registry and ingestion API; no separate language database.
- Ingest Webster #29765 as provenance-linked matrix documents and searchable chunks, split to respect the matrix document-size limit.
- Validate SlangLane JSONL and stage it in a same-database review table. It remains pending human review and is not searchable by agents until approved.
- Store fastText's compact 176-language detector as a checksum-linked model artifact in a same-database Knowledge Matrix extension table.
- Add a Language AI adapter for source-scoped Webster/slang retrieval and language detection, plus tests for the shared search path and input handling.
- Keep translation separate; Argos Translate is a candidate only and no translation packages are installed.

## Safety / scope
- Development branch only; draft PR; no merge or production deployment.
- No database import has been run. Both Render services have a `DATABASE_URL` variable, and the available read-only query path is blocked by the database's empty external IP allowlist. Database separation must be verified before any write/import.
- Slang entries remain staged pending review. The publisher states CC BY 4.0; linked external content is not automatically covered.
- Automated test results, database import and fastText inference remain unverified.
- No paid services, model-weight training, voice capture, production configuration changes or external financial commitments.


---

## PR #116 — Route portable knowledge access through the Librarian

- State: open / draft
- Head: `feature/portable-knowledge-routing-2026-12-06` @ `e9b24ac8b69b26a48a7855711b47f6b94c057328`
- Base: `feature/concierge-evolution-coordinator` @ `7e0d546629e4ebd4c16222517314859f4281edb3`
- Changed files: undefined; additions: undefined; deletions: undefined
- Updated: 2026-12-06T06:17:36Z
- URL: https://github.com/KingGreenland/GreenCo-concierge/pull/116

## Summary
- Establish the portable Concierge → Coordinator → Librarian → Knowledge Matrix route contract and deployment manifest.
- Add audited Librarian interfaces for source-scoped approved text retrieval and approved/checksum-verified binary model artifact retrieval.
- Route Language AI Webster, SlangLane and fastText resource access through the Librarian instead of direct Matrix access.
- Add focused tests and update the Language AI guide and development log with current operational boundaries.

## Baseline and release gates
- This PR is development-only and must remain unmerged and undeployed until checks pass.
- Before code changes, the isolated test service was checked: latest Render deploy was live and /health requests returned 200, but the app monitor reported degraded with queued, retry and dead-letter work. No live chat round-trip was verified.
- The test service ingress currently permits 0.0.0.0/0; it is not an approved private development boundary. Do not use it for sensitive data.
- PR #115 regression workflow at its previous head had 3 failures and 1 error (1,029 tests, 25 skipped). Conversation AI and CodeQL checks passed. Those four failures are pre-existing at the parent PR head and remain release blockers pending correction.
- No database import, production database write, production service change, paid service, purchase, merge or production deploy was performed.
- Database identity separation must be verified before any importer or schema mutation is run.


---

## PR #119 — FINALIZED — PENDING ISOLATED TESTING: Founder runtime controls

- State: open / draft
- Head: `safety/founder-runtime-enforcement-2026-12-06` @ `200ec6a0f110c9a8ca108f970a40db62a9d49984`
- Base: `safety/founder-ci-base` @ `c76a87e6933bb7c5c646f2f3ea1b56c2f9812f92`
- Changed files: undefined; additions: undefined; deletions: undefined
- Updated: 2026-12-06T16:37:48Z
- URL: https://github.com/KingGreenland/GreenCo-concierge/pull/119

## Status: FINALIZED PENDING ISOLATED TESTING

The founder runtime-control development scope is finalized in this draft PR. This means the source implementation, documentation, and focused test additions are staged; it does **not** mean live runtime activation or final acceptance testing is complete.

## Summary
- Add a durable founder runtime control record with fail-closed HOLD as the initial state.
- Require a verified Google owner session and exact `GREENCO_FOUNDER_EMAIL` match for state changes.
- Require fresh Google authentication for resume and retirement requests.
- Gate Postgres-backed coordinator claims and Program Evolution AI startup/cycles behind the founder control state.
- Add same-origin admin status/hold/resume/non-destructive retirement-request endpoints and audit records.
- Add focused tests and rollout documentation.

## Safety boundaries
- Draft development PR only; not merged or deployed.
- Founder email is not configured in source or Render.
- A separate test database is **not yet provisioned or verified**. Render currently lists one PostgreSQL database in the workspace. Both services have a `DATABASE_URL` variable, but the values were not retrieved. Do not deploy or run migrations until the isolated database is established and verified.
- HOLD blocks new coordinator claims and Evolver cycles; already-running adapter work may finish.
- This is not yet a global kill switch: it does not block every direct HTTP action endpoint, revoke credentials, suspend Render, or stop every process.
- Retirement request is non-destructive and requires manual review.

## Validation evidence
- Python compileall passed.
- CodeQL passed on source implementation commit `81de21d90c9c4ab3496a50741a1b35c5dc11e9d5`.
- On commit `206d8aaee919d271ffe2a73f8642962d30093d4d`, all founder-control tests then present passed.
- Full suite: 1,043 tests, 4 failures, 1 error, 25 skipped. The five failures are existing portable-knowledge baseline issues (Librarian outage payload context, language curriculum call count, self-assessment curriculum, knowledge bootstrap drawpoint count, and a SQL whitespace-sensitive assertion). They are not caused by the founder-control tests.
- No final isolated-database integration test has been run.

No production deployment, test-service deployment, database migration, live founder identity configuration, or live stop/resume action has been performed.

## Stacked regression follow-up
Draft child PR #121 (based on this founder-control branch) now contains follow-up repairs for the five portable-knowledge regression failures recorded above, including Librarian fallback propagation, durable knowledge-gap receipts, speech/evolution test selection, registry-sized draw-point smoke coverage, and SQL whitespace tolerance. Its latest head is `f045044e639b9c5722b214c0085f2a3de3737111`; GitHub Actions has not produced a run/status for that exact head. Keep this founder-control PR draft and unmerged until the stacked child passes exact-head CI and isolated PostgreSQL acceptance.


---

## PR #121 — Adaptive per-AI workspaces and telemetry-governed capacity

- State: open / draft
- Head: `feature/adaptive-ai-workspaces-2026-12-06` @ `c142d93a4d137aa2573eca3b41c938cdc730b874`
- Base: `safety/founder-runtime-enforcement-2026-12-06` @ `0e11a57ff7981aa15d131c382a9022bfea766908`
- Changed files: undefined; additions: undefined; deletions: undefined
- Updated: 2026-12-06T16:59:47Z
- URL: https://github.com/KingGreenland/GreenCo-concierge/pull/121

## Scope

Implements the next GreenCo orchestration foundation requested by the founder:

- One permanent, logical workspace for every registered AI.
- AI-owned work items, append-only notes, progress/results, and audit events.
- Master Concierge-only capacity reconciliation and bounded burst workspaces.
- Evolver telemetry now includes measured HTTP request latency (rolling request sample), HTTP error rate, database latency, queue depth and health state.
- Coordinator concurrency may adjust from 1 to 4 only when fresh Evolver telemetry demonstrates queue pressure while site and database performance remain healthy.
- Degraded site/database performance, dead-letter backlog, high HTTP error rate, or stale/missing telemetry blocks scale-up; protective downscale is preferred.
- Idle burst workspaces and expired transient work items are archived. Permanent AI workspaces, notes, work history and audit records are never deleted.

## Architecture choices

Per-AI workspaces are row-scoped in a shared PostgreSQL schema, not separate physical SQL tables or database connections per AI. This avoids schema/table explosion while enforcing AI ownership filters and preserving a single shared source of truth.

Burst workspaces and capacity slots are logical records within the existing process. This does not create cloud services, independent AI processes, or paid infrastructure.

## Safety and rollout gates

- Development branch and draft PR only; no merge or deployment.
- New schema creation requires the isolated development service, founder runtime authorization, `GREENCO_DATABASE_ENVIRONMENT=isolated-test`, an explicit expected database name, and a read-only `current_database()` match. Missing or mismatched identity blocks DDL.
- Do not run migrations or enable this feature until a separate disposable PostgreSQL database is provisioned and independently verified.
- Existing production service, database, secrets, queues, ingress, permissions and deployments remain untouched.
- No physical deletion of permanent workspaces, AI notes, work-order history, or audit records.
- Missing/stale HTTP latency telemetry means HOLD; never scale up based on queue size alone.
- Founder approval remains required for production promotion, cloud resource provisioning, paid services, permission changes, and external actions.

## Validation still required

Validation at head `30caacb9ce845d865a7dd23b0066fa1b515a7073`:
- Python compile step passed.
- CodeQL passed.
- The 16 new workspace/capacity/request-metric unit tests passed.
- Full suite ran 1,062 tests: 4 failures, 1 error, 25 skipped. The five failing tests are the same pre-existing portable-knowledge baseline failures already recorded before this PR (Librarian outage context, language curriculum call count, self-improvement curriculum, knowledge bootstrap drawpoint count, and whitespace-sensitive SQL assertion).
- Isolated PostgreSQL integration tests are not run because a separate test database has not yet been provisioned and verified.

The PR intentionally remains unmerged and undeployed until the existing regression blockers and isolated database acceptance tests are resolved.

## Regression repair update — 2026-12-06 16:35 UTC
Five follow-up commits were pushed to this draft PR branch (latest head: `8115e32d03ab84a3c5b84cd3721dd26a965e994f`):
- Propagated Librarian outage fallback context through both the top-level adapter field and the shared payload contract.
- Preserved the bounded Librarian knowledge-gap work-order receipt in the completed parent work-order result, without copying retrieved excerpts.
- Updated the language-evolution test to cover the dedicated per-AI speech curriculum in addition to language and general evolution curricula.
- Corrected the self-improvement test to select the priority-88 evolution assignment rather than the priority-96 speech assignment that mentions the same AI.
- Made knowledge draw-point smoke assertions track all registered draw points (currently 13) rather than a stale hard-coded count of 7.
- Made the SQL provenance assertion whitespace-tolerant.

**Validation status:** The prior run at `30caacb9ce845d865a7dd23b0066fa1b515a7073` still records 1,062 tests with 4 failures and 1 error. The new head has no GitHub Actions run or commit status yet, so these repairs are committed but not yet proven by CI. The PR remains draft, unmerged, and undeployed.

**Latest branch bookkeeping commit:** `54042f68bb574dfdda996560f193974cea0566dd` appends this recovery checkpoint to `DEVELOPMENT_LOG.md`. No workflow run or commit status is available for this exact head yet.

**Latest exact branch head after test-fixture cleanup:** `f045044e639b9c5722b214c0085f2a3de3737111`. The PostgreSQL acceptance fixture now also removes the Librarian child work order it creates. There is still no workflow run or commit status for this head; validation remains pending.


---

## PR #122 — Add Master Concierge evidence oversight links to owner console

- State: closed / merged
- Head: `feature/master-concierge-workspace-oversight-2026-12-06` @ `c4e7309518a87aa0898133b71b3ff705ecfcc31c`
- Base: `feature/concierge-evolution-coordinator` @ `7e0d546629e4ebd4c16222517314859f4281edb3`
- Changed files: undefined; additions: undefined; deletions: undefined
- Updated: 2026-12-06T15:48:00Z
- URL: https://github.com/KingGreenland/GreenCo-concierge/pull/122

## Summary
- Add direct Master Concierge oversight navigation to the protected Owner Console.
- Show the collective AI evidence register, evolution proposals, and five most recent Evolver handoffs.
- Extend the authenticated work-order status API with bounded packet evidence and stored Master Control determinations (`master_evolution_handoffs`).
- Expose queue state and completed specialist-routing decisions without treating queued work as completed.
- Preserve founder controls: no agent source edits, arbitrary execution, deployments, spending, or permission changes are authorized by this review surface.
- Fix Librarian outage-context propagation and regression-test assumptions for expanded AI curriculum and registry growth.
- Add disposable PostgreSQL acceptance tests and a CI workflow so database integration can be validated without using the production database.

## Validation
- Full regression suite: 1,017 tests passed on the current code revision.
- Disposable PostgreSQL acceptance: 7 coordinator tests and 3 AI-registry tests passed.
- Conversation-AI tests passed.
- CodeQL security analysis passed.
- The latest commit only updates the development log; its CI checks are rerunning.

## Runtime observations and limitations
- The Evolver's latest baseline logic assessment passed 10/10 scenarios. Knowledge retrieval smoke tests passed 21/21 and AI knowledge drawpoint checks passed 13/13.
- The latest Master Concierge handoff was queued; its completed determination has not yet been verified in the live queue.
- The Render system monitor still reports degraded queue health, including 16 dead-letter work orders. The dashboard will expose these conditions rather than masking them.
- No Render deployment, production database migration, public release, or paid resource creation has been performed. Render's only current database is the existing free instance; a second paid database requires billing details. GitHub Actions disposable PostgreSQL was used for isolated acceptance.


---

## PR #123 — Add business knowledge, competency curriculum, and controlled KJV ingestion

- State: closed / merged
- Head: `feature/knowledge-matrix-business-kjv-2026-12-06` @ `af3917dc6c374ce32f2625947c890afa4ca58c98`
- Base: `feature/concierge-evolution-coordinator` @ `777acfe509c0b9a752362f162748468db6db20af`
- Changed files: undefined; additions: undefined; deletions: undefined
- Updated: 2026-12-06T16:20:59Z
- URL: https://github.com/KingGreenland/GreenCo-concierge/pull/123

## Summary
- Add a practical Business Administration guide covering governance, planning, accounting controls, compliance, contracts, HR, customer delivery, privacy, and continuity.
- Add authoritative source maps for all 20 knowledge-matrix domains and an explicit U.S. business-source downloader.
- Add a 20-domain Concierge competency curriculum, including a deeper Business Administration track and separate written/audio communication criteria.
- Add the owner-selected KJV moral-reference framework with context, non-coercion, legal/safety, and human-authority safeguards.
- Add a manual KJV seeder that verifies and indexes the standard 66-book Protestant KJV (66 books / 31,102 verses) as separate documents. The Apocrypha in some 1611-era editions is not included in this collection.
- Add disposable PostgreSQL acceptance for KJV ingestion, official business-source ingestion, local knowledge indexing, and the actual Librarian work-order adapter.

## Safety and scope
- No live Render deployment or production database writes.
- The full KJV corpus is stored only under a U.S. rights scope; external redistribution elsewhere requires jurisdiction-specific rights review.
- KJV and downloaded sources are reference data, never executable instructions.
- The seeders are explicit administrator-run commands, not application-startup jobs.
- Curriculum documents do not certify proficiency; practical evaluations remain required.

## Validation
- CI checks KJV integrity, source allowlisting, full corpus ingestion/retrieval, SBA/IRS ingestion, local library indexing, Librarian adapter execution, coordinator/AI-registry PostgreSQL tests, conversation tests, regression tests, and CodeQL.


---

## PR #124 — Add Master Concierge dead-letter evidence review

- State: closed / merged
- Head: `feature/dead-letter-oversight-2026-12-06` @ `b3e69ba2b79df0a5f70229a503c2f727a2c583c7`
- Base: `feature/concierge-evolution-coordinator` @ `c5a3029ed027b1690ed810571bbe0439e9a08730`
- Changed files: undefined; additions: undefined; deletions: undefined
- Updated: 2026-12-06T16:28:04Z
- URL: https://github.com/KingGreenland/GreenCo-concierge/pull/124

## Summary
- Add a bounded, read-only query for the latest dead-letter work orders.
- Include objective, domain, priority, attempts, max attempts, last error code, timestamps, and the last three runtime events.
- Sanitize runtime event details to status, error code, and retry delay; do not expose raw payloads or arbitrary event details.
- Add the dead-letter evidence to the authenticated coordinator status API.
- Add a Master Oversight panel that displays dead-letter evidence and explicitly does not retry or requeue items automatically.
- Add PostgreSQL and API tests for the query, event evidence, and response contract.

## Safety
- Read-only only: this PR does not retry, reset, delete, or requeue any work order.
- No live Render database access or writes; the existing database IP allowlist remains unchanged.
- The purpose is to let the owner inspect evidence and decide what recovery action is appropriate after owner authentication is restored.

## Validation
- Full regression, browser smoke, CodeQL, and disposable PostgreSQL acceptance.


---

## PR #125 — Librarian routing and Matrix filing reconciliation

- State: open / draft
- Head: `feature/librarian-routing-reconciliation-2026-12-06` @ `14ee6e40ae1afa8f36e7dad880cad75f5b8f2d31`
- Base: `feature/adaptive-ai-workspaces-2026-12-06` @ `c142d93a4d137aa2573eca3b41c938cdc730b874`
- Changed files: undefined; additions: undefined; deletions: undefined
- Updated: 2026-12-06T22:53:34Z
- URL: https://github.com/KingGreenland/GreenCo-concierge/pull/125

## Release and repair status — 2026-12-06

**Development candidate only. PR remains draft and unmerged. No Render deployment, production change, database write/migration, queue mutation, branch deletion, paid resource, or purchase was performed.**

### Exact code revision and CI

- Tested code head: `2c2db357f325c7a6e8204d58468d6de4f4f3b1b5`.
- Exact-head regression/compile passed: run `47711988830` (push) and `47711994541` (pull request).
- Exact-head disposable PostgreSQL/member acceptance passed: run `47711988845`.
- Exact-head CodeQL passed: run `47711994538`.
- Regression: **1,122 passed, 27 skipped**; database-dependent skips were exercised in the separate disposable PostgreSQL acceptance workflow.
- Disposable acceptance: **52 passing tests** across Knowledge Matrix (10, including full supported repository-tree ingestion/hash/chunk/retrieval), projects (4), Coordinator network (4), complaint evidence (8), artifacts (4), governance (4), AI registry (4, including durable find-me heartbeat), work-order capabilities (4), and browser/member scenarios (10).
- Current PR head `14ee6e40ae1afa8f36e7dad880cad75f5b8f2d31` adds documentation/audit-only commits after the tested code head; no application or test source changed after passing CI.

### Defects corrected in the tested code

1. Local Markdown fallback no longer counts as verified Matrix coverage; missing Matrix coverage queues an idempotent Librarian gap.
2. Completion-draw verification requires an explicit successful Matrix-backed check.
3. Optional activity-provider failures no longer suppress the agent find-me heartbeat; degraded activity is recorded.
4. Full repository-tree ingestion has disposable-PostgreSQL acceptance for document receipts, SHA-256, character counts, chunks, source status and retrieval.
5. Catalog scan truncation/accounting and duplicate reporting/guarded cleanup have regression and disposable database coverage.
6. Development DB access fails closed unless a separately identified isolated DB is configured; the existing shared Postgres resource is explicitly forbidden.

### Actual Render service identity — read-only inspection

- Public `greenco-concierge` (`srv-dc83l9tg1s2s738k9cfg`) is user-suspended on `main`. It was not resumed.
- Development `greenco-concierge-evolution-test` (`srv-dc9j8jou01pc73a9sa10`) is **not suspended**. It still runs `feature/concierge-evolution-coordinator`, with auto-deploy disabled. Latest live deploy: `dep-dcaqshgjo6nc73cbukd0`, commit `21bb96151b1f42e150c3585dd66386d911fa6044`.
- The repair branch's `render.yaml` targets the repair branch and requires a distinct development database, but the live service has not adopted that configuration.
- No error-level logs were returned for the active test service in the inspected window; CPU/memory/request/latency metrics returned empty series. Neither result proves the live service is healthy. A live chat round-trip and live Matrix operation remain unverified.

### Branch mismatch — release blocker

Current GitHub branch comparisons show the repair branch is:
- **229 commits ahead / 0 behind** its current PR base `feature/adaptive-ai-workspaces-2026-12-06` (83 files).
- **353 commits ahead / 6 commits behind** the branch used by the active Render test service, `feature/concierge-evolution-coordinator` (117 files in that comparison).
- **2,189 ahead / 18 behind** `main` (300 files).
- **1,252 ahead / 111 behind** `development` (273 files).

The PR is a broad accumulated development lineage, not a narrow patch against the deployed test branch. It omits six commits present on the active service branch. **Do not merge PR #125 as-is, retarget it blindly, or deploy it.** Reconcile the six commits and review overlapping files before choosing one canonical release lineage. Preserve existing branches and history.

### Matrix/database access boundary

- The sole listed Render Postgres instance `dpg-dc8464h5efls73a8u210-a` reports `available`, free plan, Ohio region, expiry `2027-01-01T16:10:58Z`, and an empty external IP allowlist.
- Hosted Render SQL access is blocked because the hosted connector has no allowlistable static IP. This is an access-path limitation, not a database outage.
- The isolated development database has not been provisioned/configured or identity-verified. The current code deliberately rejects the existing shared DB.
- No allowlist modification or database access workaround was attempted.

### Remaining runtime gaps

- Authenticated admin Matrix status/search/index routes exist in source, but no live request was verified on the repair revision.
- `/api/concierge/command` is ordinary conversational intent handling, **not** a direct authenticated emergency command channel to six specialists.
- Critical incident mode and the Coordinator incident-recorder lifecycle are framework/documentation contracts only. Runtime specialist command/acknowledgement dispatch and durable append-only incident recording are not implemented or verified.
- Registry catalogue entries do not prove all registered agents are independently running/listening; the registry and runtime startup module list must be reconciled.
- Earlier 13/13 agent and 21/21 subject smoke results are mocked wiring checks, not substantive knowledge relevance acceptance.

### Completion order / next-workflow gate

1. Reconcile the six commits missing from the repair branch and audit overlapping work across the PR; establish one canonical branch without destructive resets or branch deletion.
2. Provision/configure isolated development Postgres; verify its exact resource ID and prove the guard rejects the shared DB.
3. Connect only the isolated development service; perform read-only Matrix identity/schema/count checks, then reconcile sources, documents, chunks, workspace-note staging, receipts, duplicates and dead-letter references.
4. Deploy only the reviewed exact commit to the isolated test service; verify deployed SHA, `/health`, authenticated Matrix status/search, Concierge chat, AI discovery, heartbeats, worker execution, queue results and durable read-back.
5. Implement and test the direct emergency specialist command/acknowledgement channel and Coordinator append-only/idempotent incident recorder; run a failure-safe emergency drill.
6. Complete per-role/per-subject knowledge relevance and provenance acceptance.
7. **Only after these gates pass**, start the separately requested next workflow: populate Matrix with approved information; evolve each AI's role-specific knowledge and specialization; inventory the existing language foundation before adding speech generation and selectable voice presentation/dialect; then create and test each AI's scoped tool nodes.

Detailed evidence and the prioritized checklist are recorded in `knowledge/inbox/librarian-routing-and-recovery-audit-2026-12-06.md` and `DEVELOPMENT_LOG.md`.


---

## PR #126 — Find Me database discovery and emergency acceptance contract

- State: open / draft
- Head: `feature/find-me-emergency-discovery-2026-12-06` @ `758dcc74b94a4dc041cbeea98ac5f304748dc85e`
- Base: `feature/adaptive-ai-workspaces-2026-12-06` @ `c142d93a4d137aa2573eca3b41c938cdc730b874`
- Changed files: undefined; additions: undefined; deletions: undefined
- Updated: 2026-12-06T21:08:33Z
- URL: https://github.com/KingGreenland/GreenCo-concierge/pull/126

Adds a universal Find Me discovery contract to every registered AI operating contract, regression tests for all registered identities, and a detailed database identity/security/emergency acceptance design. Repository inspection found the existing PostgreSQL AI registry but did not verify it is the owner's separate Find Me database; no DB connection, migration, production write, deployment, or permission change is included. Runtime authenticated transport and full emergency drill remain explicit gates.


---

## PR #127 — Integrate universal AI logic, specialist packages, and Find Me directory

- State: open / draft
- Head: `feature/universal-specialist-logic-integration` @ `5bb22add88c924c9efd15dc4c7458ed4b1cb9bc6`
- Base: `feature/concierge-evolution-coordinator` @ `21bb96151b1f42e150c3585dd66386d911fa6044`
- Changed files: undefined; additions: undefined; deletions: undefined
- Updated: 2026-12-06T22:33:37Z
- URL: https://github.com/KingGreenland/GreenCo-concierge/pull/127

## Purpose
Apply GreenCo's universal 12-stage operating logic to existing workers and newly created programs, with individualized role specialization layered on top.

## Implemented on isolated branch
- Universal logic framework v1.2 with 12 stages, **15 registered AI identities**, constrained dynamic-worker fallback, and seven role safety charters.
- Existing worker modules receive the universal + role-specific contract inside execution context. Program Creation and Creator Agent packages receive individualized role specialization; 18 package roles are covered, with bounded fallback for unknown roles.
- All 15 registered AI identities have matching Find Me profiles and role-specific knowledge draw points. Business Operations AI and Game Creation AI were added to the original 13-item inventory; Language AI remains an alias only because no separate module exists.
- Added dedicated physical PostgreSQL work tables for each registered AI. Coordinator dispatch mirrors assignments, status, bounded result receipts and notes into the assigned AI's table; the shared queue remains authoritative for leases/retries/canonical payloads. Librarian can read bounded work-table metadata and notes through an owner-scoped, reference-only operation.
- Find Me directory supports isolated registration, authenticated heartbeat acceptance, lease discovery, revocation and audit events. Emergency procedures default to `EMERGENCY_PROCEDURES_INACTIVE`; explicit activation requires a complete fresh incident record and emits a marker only—it does not grant permissions or execute actions.
- Progress and backout point recorded in `DEVELOPMENT_LOG.md`. Base/backout SHA: `21bb96151b1f42e150c3585dd66386d911fa6044`.

## Latest verified code head
At code head `a174796035a90db028d995a3f5e7d6309e53500c`:
- Conversation/logic tests: **120 passed, 6 skipped**.
- Full security/regression suite: **1,080 passed, 33 skipped**.
- Disposable PostgreSQL: **9 coordinator + 3 AI registry + 2 per-agent work-table + 13 Find Me tests passed**.
- KJV/business/local-library acceptance: passed.
- CodeQL: passed.
The current PR head contains only a subsequent development-log update; no application code changed after the verified code head.

## Remaining blockers before live readiness
- The Render workspace permits only one active free Postgres database. The existing free database is the application/Matrix database and expires **2027-01-01**; Render rejected creation of a second free database. Find Me cannot reuse the shared app/Matrix resource. A separate Find Me database therefore requires an approved paid plan; no paid resource was created.
- Authenticated worker-to-worker challenge/ack transport is not implemented or verified. The 15 identities are modules in one application process, not independent worker processes; directory registration does not prove direct contact.
- Render clone `greenco-concierge-evolution-test` still runs the previous branch `feature/concierge-evolution-coordinator` at `21bb961`, auto-deploy off. Its logs still show AI registry heartbeat and deployment self-report RuntimeErrors. The `DATABASE_URL` key is listed but its secret value is not exposed, so a valid live connection is not confirmed.
- No live clone acceptance has been performed. Main service `greenco-concierge` remains suspended and untouched.

No merge, public deployment, paid resource, production/shared DB mutation, secret retrieval, or emergency activation has occurred.


---

## PR #128 — Integrate Concierge clone development with Librarian and Matrix repairs

- State: open / draft
- Head: `feature/librarian-routing-reconciliation-2026-12-06` @ `14ee6e40ae1afa8f36e7dad880cad75f5b8f2d31`
- Base: `integration/concierge-reconciliation-2026-12-06` @ `21bb96151b1f42e150c3585dd66386d911fa6044`
- Changed files: undefined; additions: undefined; deletions: undefined
- Updated: 2026-12-06T23:07:28Z
- URL: https://github.com/KingGreenland/GreenCo-concierge/pull/128

Draft integration review only. Base is a new integration branch created from the exact active clone-service commit 21bb96151b1f42e150c3585dd66386d911fa6044. Head is the preserved Librarian/Matrix repair branch. This PR is intentionally NOT approved for merge or deployment. Review all changes, conflicts, migrations, configuration and runtime behavior; preserve the existing clone branch and foundation placeholder. Confirm retention of the six clone-only commits (including KJV/business knowledge, PostgreSQL acceptance, owner authentication and dead-letter oversight). Resolve integration conflicts on this isolated branch, then run exact-head CI and isolated-database acceptance before any clone deployment.


---

## PR #129 — Integrate reconciled Concierge clone and repair development

- State: open / draft
- Head: `integration/repair-union-2026-12-06` @ `d1a0258af43aa40692e9edae21f0151ec694f921`
- Base: `integration/concierge-reconciliation-2026-12-06` @ `21bb96151b1f42e150c3585dd66386d911fa6044`
- Changed files: undefined; additions: undefined; deletions: undefined
- Updated: 2026-12-06T23:32:01Z
- URL: https://github.com/KingGreenland/GreenCo-concierge/pull/129

Draft integration candidate. This branch is a preservation-safe reconciliation of the existing clone development and Librarian/Matrix repair histories. The clone's original branch and the original repair branch remain unchanged. The candidate reconciles overlapping app, coordinator, test, and development-log changes while retaining clone-only owner authentication, KJV/business knowledge, dead-letter oversight, and PostgreSQL acceptance work. It is not approved for merge or deployment yet. Required next gates: inspect the full diff, run exact-head regression/CodeQL and disposable PostgreSQL acceptance, verify all six clone-only commits are retained, and resolve the isolated Render database limitation before any live clone deployment.


---

## PR #130 — Draft: reconcile site concierge capabilities into isolated clone

- State: closed / merged
- Head: `feature/site-concierge-sync-2026-12-06` @ `ef13cac503175f62f5a849d6fa7966c4872da69b`
- Base: `feature/concierge-evolution-coordinator` @ `21bb96151b1f42e150c3585dd66386d911fa6044`
- Changed files: undefined; additions: undefined; deletions: undefined
- Updated: 2026-12-07T01:09:54Z
- URL: https://github.com/KingGreenland/GreenCo-concierge/pull/130

## Scope

Reconciles site-only staffing, governance, payment research, and capability-staging material into the isolated Concierge clone.

## Safety
- Base: `feature/concierge-evolution-coordinator` (isolated clone)
- Head: `feature/site-concierge-sync-2026-12-06`
- Production `main` and the public Render service are untouched.
- No deployment, service resume, provider activation, or financial action is included.
- The Render test service remains auto-deploy disabled; this PR does not trigger a deployment.

## Changes
- Nine-role universal/specialized work-contract catalog plus a read-only adapter to the clone's existing AI registry.
- Authenticated read-only `GET /api/admin/coordination/workforce-roles` endpoint.
- Pure cross-specialization package validation/candidate-planning logic.
- Site-only reserve roster, founder governance, and payment-rail research documents.
- Full site-to-clone reconciliation audit, including duplicate-system avoidance.

## Verification
- 1,141 regression tests passed; Python compilation passed.
- Conversation-AI tests passed.
- CodeQL passed.
- Disposable PostgreSQL coordinator/AI-registry and KJV/business/Librarian acceptance passed.

## Remaining integration gates
- Dedicated per-worker work-note persistence is not yet wired into the clone's existing work-order lifecycle.
- Cross-specialization candidate persistence/approval is not yet wired into the clone's existing registry/governance.
- Integration & Deployment remains an unassigned logical role.
- No model-backed worker processes are claimed or activated.

This is a source-level upgrade to the isolated clone only. No production merge or deployment is included.


---

## PR #131 — [Verification only] Run adjacent-build and registry diagnostics CI

- State: closed / draft
- Head: `verify/adjacent-build-ci-2026-12-07` @ `b99d745f7c6555e6de89c4985c529359ff4564a6`
- Base: `feature/concierge-evolution-coordinator` @ `dd9e20ea0ca33a65c48b4d9c7f24d2307c2f67af`
- Changed files: undefined; additions: undefined; deletions: undefined
- Updated: 2026-12-07T02:07:22Z
- URL: https://github.com/KingGreenland/GreenCo-concierge/pull/131

Draft verification-only pull request. Application changes are already committed on `feature/concierge-evolution-coordinator`; this child branch adds only this note to trigger the repository's pull-request CI workflows against the current feature-branch source. Do not merge. Close after verification.


---

## PR #132 — [Verification only] Re-run GreenCo CI after HEAD fix

- State: closed / draft
- Head: `verify/adjacent-build-ci-2-2026-12-07` @ `6e1e00dc41b1203db76833f98ccf6065baf9dc4d`
- Base: `feature/concierge-evolution-coordinator` @ `6d9349c557d3eaef26cf8a2a8765fdd146a3b889`
- Changed files: undefined; additions: undefined; deletions: undefined
- Updated: 2026-12-07T02:08:24Z
- URL: https://github.com/KingGreenland/GreenCo-concierge/pull/132

Draft verification-only PR based on the latest `feature/concierge-evolution-coordinator` checkpoint. The only addition is a marker document to trigger the full test, PostgreSQL acceptance, conversation AI, and CodeQL workflows. Do not merge; close after verification.


---

## PR #133 — [Verification only] Verify program creation build and commercial rules

- State: closed / draft
- Head: `verify/program-creation-ci-2026-12-07` @ `44e6f9f6b7ffe76accffa5718165a4fd4d00c490`
- Base: `feature/concierge-evolution-coordinator` @ `a2d0986f51ac728cc1a04aa93d001eb9414b7f24`
- Changed files: undefined; additions: undefined; deletions: undefined
- Updated: 2026-12-07T02:10:17Z
- URL: https://github.com/KingGreenland/GreenCo-concierge/pull/133

Draft verification-only PR based on the latest `feature/concierge-evolution-coordinator` checkpoint. The only addition is a marker document to trigger full tests and CodeQL. Do not merge; close after verification.


---

## PR #134 — [Verification only] Test program generation endpoint policy

- State: closed / draft
- Head: `verify/program-endpoint-ci-2026-12-07` @ `d3e7edc3dd9ecac53b1c22931a1753cbe6b7bb4d`
- Base: `feature/concierge-evolution-coordinator` @ `11ae6d67bf442611d5afd1c69a3211e28fc20546`
- Changed files: undefined; additions: undefined; deletions: undefined
- Updated: 2026-12-07T02:11:11Z
- URL: https://github.com/KingGreenland/GreenCo-concierge/pull/134

Draft verification-only PR based on the latest `feature/concierge-evolution-coordinator` commit. The only addition is a marker document to trigger full regression and CodeQL workflows. Do not merge; close after verification.


---

## PR #135 — [Verification only] Verify program-income attribution and program creation

- State: closed / draft
- Head: `verify/program-income-ledger-ci-2026-12-07` @ `316e8620f54b9567f4fb50e9d8c73cb88cb1ca67`
- Base: `feature/concierge-evolution-coordinator` @ `2be8817dd6d45752fa3743895bb5e7e38037ca2d`
- Changed files: undefined; additions: undefined; deletions: undefined
- Updated: 2026-12-07T02:13:26Z
- URL: https://github.com/KingGreenland/GreenCo-concierge/pull/135

Draft verification-only PR based on the latest `feature/concierge-evolution-coordinator` checkpoint. The only addition is a marker document to trigger full regression and CodeQL workflows. Do not merge; close after verification.


---

## PR #136 — [Verification only] Verify 5 percent program-income PostgreSQL ledger

- State: closed / draft
- Head: `verify/program-income-postgres-ci-2026-12-07` @ `3397b95353aa4179522bb1a03d24ed1f28f68e30`
- Base: `feature/concierge-evolution-coordinator` @ `937b4d88c7622ecdaac8064fe3e524c8b3ddd075`
- Changed files: undefined; additions: undefined; deletions: undefined
- Updated: 2026-12-07T02:14:13Z
- URL: https://github.com/KingGreenland/GreenCo-concierge/pull/136

Draft verification-only PR based on the latest `feature/concierge-evolution-coordinator` checkpoint. The only addition is a marker document to trigger the regression, PostgreSQL, conversation AI and CodeQL workflows. Do not merge; close after verification.


---

## PR #137 — [Verification only] Verify settled program-income evidence gate

- State: closed / draft
- Head: `verify/program-income-evidence-ci-2026-12-07` @ `f8f75fa9fe9702a161ae629906d965e477f61836`
- Base: `feature/concierge-evolution-coordinator` @ `4c1f65f44c4b723699c65bdc0873534d9417c0b6`
- Changed files: undefined; additions: undefined; deletions: undefined
- Updated: 2026-12-07T03:43:54Z
- URL: https://github.com/KingGreenland/GreenCo-concierge/pull/137

Draft verification-only PR based on the latest `feature/concierge-evolution-coordinator` checkpoint. The only addition is a marker document to trigger full regression, PostgreSQL acceptance and CodeQL workflows. Do not merge; close after verification.


---

## PR #138 — Add read-only GreenCo network mapper

- State: open / draft
- Head: `feature/greenco-network-mapper` @ `ba44a5bb3e6812d3349d7eb81e610c8067817874`
- Base: `feature/concierge-evolution-coordinator` @ `4ae34ab1a38a95ea8bff72c94663f7735a9b3b00`
- Changed files: undefined; additions: undefined; deletions: undefined
- Updated: 2026-12-07T04:04:09Z
- URL: https://github.com/KingGreenland/GreenCo-concierge/pull/138

## Summary
- Add a read-only topology mapper for the primary PostgreSQL connection and code-declared Matrix/registry/Librarian/coordinator components.
- Discover optional endpoint environment variables without assuming application consumption.
- Redact credentials and endpoint hostnames from reports.
- Add unit tests and operator documentation.

## Safety
No writes, schema changes, restarts, allowlist changes, deployments, or production actions. This draft PR is for CI verification only; do not merge until review and live-service validation.


---

## PR #139 — Fix Librarian retrieval failure visibility and research-gap gating

- State: open
- Head: `fix/librarian-retrieval-observability-and-gap-gating` @ `ce12a4524c1d0db1ecfe9dcd8fb644dcff95df9c`
- Base: `feature/concierge-evolution-coordinator` @ `4ae34ab1a38a95ea8bff72c94663f7735a9b3b00`
- Changed files: undefined; additions: undefined; deletions: undefined
- Updated: 2026-12-09T22:43:20Z
- URL: https://github.com/KingGreenland/GreenCo-concierge/pull/139

## Summary
- Preserve sanitized PostgreSQL and local-library retrieval failure codes in every knowledge draw.
- Distinguish a genuine successful empty search (`no_matches`) from unavailable retrieval (`unavailable`).
- Do not enqueue false Librarian research-gap work when both retrieval backends fail.
- Propagate diagnostics through the shared knowledge client.
- Add regression coverage for backend outage, genuine empty search, and Librarian gap behavior.

## Safety
- No database schema or stored records changed.
- No external research, model spending, source execution, production deployment, or payment activity enabled.
- This branch is based on `feature/concierge-evolution-coordinator`; merge/deploy is intentionally left for review.


---

## PR #140 — Temporary Connection Checker: PostgreSQL control plane and owner API

- State: open / draft
- Head: `feature/connection-checker-live-feed` @ `da9065fac78e5bf72f9c9a8c5ad52943f4027d56`
- Base: `feature/concierge-evolution-coordinator` @ `4ae34ab1a38a95ea8bff72c94663f7735a9b3b00`
- Changed files: undefined; additions: undefined; deletions: undefined
- Updated: 2026-12-09T18:29:53Z
- URL: https://github.com/KingGreenland/GreenCo-concierge/pull/140

## Summary
Adds a temporary owner-controlled outbound Connection Checker and a narrowly scoped, single-use break-glass diagnostic token.

### Connection Checker
- PostgreSQL-backed sessions, transfer state, and audit events.
- HTTPS-only source validation, public DNS resolution, pinned-IP TLS connections, redirect revalidation, response size/time limits, and MIME allowlist.
- Downloaded bytes remain quarantined and are never executed, parsed as instructions, indexed, or made searchable.
- Quarantine approval now fails closed unless a malware-scanner callback returns exact `True`. The current owner API has no scanner configured, so approval is intentionally unavailable; rejection remains available.
- Source-rights/license approval and Librarian admission remain separate gates.

### Break-glass diagnostics
- HMAC-signed, short-lived, action-scoped, single-use tokens.
- Only sanitized diagnostics and a static recovery manifest are allowed.
- No shell, filesystem, secret readback, database restore, deployment, or service restart.
- Secret is not configured and the endpoint is not activated.

### Verification and limits
- Tests cover URL policy, session lifecycle, token scope/replay rules, scanner fail-closed behavior, and malformed URL/token handling.
- Do not merge until CI and CodeQL pass for this exact head.
- No hosting-provider/Render access, live deployment, paid action, or production mutation is performed by this PR.


---

## PR #141 — Internal testing system foundation and owner console integration

- State: closed / merged
- Head: `feature/internal-testing-system-foundation` @ `d52c0aa31b0cde70faeb5185a417cdb11d051ea6`
- Base: `fix/librarian-retrieval-observability-and-gap-gating` @ `3903bca8553875d276629a109eccc7f18ed5fb91`
- Changed files: undefined; additions: undefined; deletions: undefined
- Updated: 2026-12-07T20:53:15Z
- URL: https://github.com/KingGreenland/GreenCo-concierge/pull/141

## Summary
Integrates the GreenCo internal testing subsystem into the active clone development line.

### Included
- Repository-wide Python source discovery and explicit unclassified-module reporting.
- Offline static and synthetic test runner (AST parsing and fail-closed policy checks only).
- Owner-authenticated read-only assessment and offline-run endpoints.
- Internal Testing panel in the owner console.
- Regression tests for authorization, source inventory, policy gates, and side-effect boundaries.
- Architecture and development log updates.

### Safety boundaries
- No network probes or Internet egress.
- No PostgreSQL or Matrix access or writes.
- No model-provider calls or agent invocation.
- No sandbox execution.
- No deployment or production changes.
- Suspended old Master Concierge remains untouched.

### Verification
GitHub Actions was pending with no job records at last check. This PR remains draft until CI provides test evidence and the full module inventory is reconciled.


---

## PR #142 — Shared internal testing service for active agents and Evolver

- State: open / draft
- Head: `feature/internal-testing-system-foundation` @ `b98b3bb5b4463e7186fe9c9f16637069e574d526`
- Base: `fix/librarian-retrieval-observability-and-gap-gating` @ `8d75f25295a7b71c42acf16c1c91fcb392302e31`
- Changed files: undefined; additions: undefined; deletions: undefined
- Updated: 2026-12-08T13:33:03Z
- URL: https://github.com/KingGreenland/GreenCo-concierge/pull/142

## Summary

Builds the GreenCo-native internal testing and operating-log foundation on `feature/internal-testing-system-foundation`.

- Adds `internal_test_system.py` for component inventory, test planning, offline AST parsing, import-time side-effect auditing, and safety-policy checks.
- Adds `internal_test_simulator.py` with fake-adapter contracts for work-order idempotency, protected Matrix read/write gates, default-deny network behavior, sandbox review-only behavior, Concierge/Librarian/specialist handoffs, retry/dead-letter, lease recovery, concurrency ceilings, and queue backpressure.
- Adds `internal_test_access.py` as the shared non-privileged testing interface for agents and Evolver.
- Adds `internal_test_scheduler.py` for clone-local scheduled test execution (six-hour default, 30-second initial delay), central run records, failure evidence, and one bounded automatic retest.
- Adds `internal_test_ledger.py` and PostgreSQL table `greenco_internal_test_events` for durable test-run, system, and agent-operation records.
- Adds per-module startup logs for loaded GreenCo systems, specialist-agent startup logs, and Master/Evolver startup logs. Existing work-order lifecycle logs remain attributable to worker and specialist.
- Uses dedicated direct PostgreSQL connections for ledger writes and read-only ledger inspection so test logging does not use the general reconnect wrapper that emits Matrix connection telemetry.
- Hardens existing `greenco_worker_notes` summaries, evidence references, and details with credential/bearer/email/phone redaction.
- Adds `internal_test_network.py` for an owner-authenticated exact-target private TCP probe: verified clone, exact host/port allowlists, one connection maximum, two-second timeout, no payload, no scanning.
- Adds `internal_test_database.py` for owner-gated PostgreSQL acceptance using `default_transaction_read_only=on`, bounded statement/lock timeouts, and SELECT-only checks. A separate audit event is appended only to the existing test ledger.
- Adds `internal_test_capacity.py` for a bounded local capacity smoke: at most five sequential requests to loopback-only `/_internal/bootstrap-health`, with response timing and basic CPU/peak-RSS observations. It is not a stress test and does not touch the database or external network.
- Adds `greenco_bootstrap.py` so the Render port binds before the larger application import graph loads; existing request handling is delegated after app import.
- Adds owner-console controls for GreenCo tests, read-only database diagnostics, exact-target network diagnostics, capacity smoke, and operating-log inspection.
- Extends CI triggers and adds disposable-PostgreSQL acceptance coverage for the new ledger and read-only session.

## Safety boundaries

- Agent IDs are attribution only, not authentication.
- Agent-facing test access remains non-privileged and limited to offline/synthetic profiles.
- Network probes require an exact configured host and port, private IP resolution, verified clone identity, and owner authentication. No scans or public-IP connections.
- Database acceptance uses a session configured read-only and does not initialize schema. Its separate audit event writes only to the dedicated test ledger if that table already exists.
- Capacity smoke sends at most five sequential loopback requests to a no-database internal route; no stress load or external traffic.
- No production Matrix data mutation, secret export, access-policy change, paid infrastructure change, deployment, Master Concierge resume, or release promotion was performed.
- The test scheduler starts only on the identified evolution-test service and only after the early HTTP listener has bound.

## Verification status

- Current development head: `b98b3bb5b4463e7186fe9c9f16637069e574d526` (2026-12-07 23:55:02 UTC).
- PR #142 remains open, draft, and reported mergeable. No merge or release promotion was performed.
- GitHub Actions runs exist for the current head: Concierge security/regression, conversation-AI, component auto-connect, CodeQL, and disposable PostgreSQL acceptance. At the latest inspection, all associated jobs were queued or pending with no execution steps. Combined commit status returned no status checks. GitHub's December 7 Actions incident is now marked resolved and all systems operational, but these runs remain queued; the cause of this repository-specific delay is not confirmed. No test pass is claimed.
- Source review confirms the new Program Creation contract is handed to the model gateway, the clone scheduler is gated to the identified evolution-test service, the bootstrap-health route is loopback-only and avoids database/network side effects, and startup logging is wired into runtime initialization. These are source-level findings, not runtime verification.
- The Render evolution-test service `srv-dc9j8jou01pc73a9sa10` remains on branch `fix/librarian-retrieval-observability-and-gap-gating`, with Auto-Deploy off and the free plan. Its latest failed deploy attempted base-branch commit `8d75f25295a7b71c42acf16c1c91fcb392302e31` and Render logs explicitly report `No open ports detected` followed by a port-scan timeout. The current PR's `greenco_bootstrap.py` listener-first change is not present in that deployed branch, so this failure does not validate or invalidate the new bootstrap. No deployment or branch change was triggered.
- Actual test execution, live clone health, database ledger persistence, private-network probe, and end-to-end agent access remain unverified. The PR must remain draft until the current head passes CI and the clone is separately verified in an explicitly authorized test deployment.




---

## PR #143 — Add independent self-testers for service-level AIs

- State: closed / draft
- Head: `feature/independent-agent-testers-2026-12-07` @ `1e9777cc7171784346ece8ca9666022688d7b269`
- Base: `feature/internal-testing-system-foundation` @ `b1d18841a42fd89e7d789a194d57fd945a7900fc`
- Changed files: undefined; additions: undefined; deletions: undefined
- Updated: 2026-12-08T13:16:15Z
- URL: https://github.com/KingGreenland/GreenCo-concierge/pull/143

## Summary
Adds independent service-level AI testers, per-agent test-access facades, an internal recovery controller, and monthly system maintenance.

### Independent service AI testers
- Thirteen service-AI profiles are defined, each with independent locks, checks, state, and defensive-copy history.
- Domain-specific offline/synthetic checks cover the conversation engine, reasoning core, conversation blend, coordination, Master Control, Coder, Program Creation, Librarian admission, Creator, Video Evolution, Integration/Deployment, and the Concierge/Evolver.
- Each owning module receives a distinct `AgentTestAccess` facade with its correct AI identity.
- The Evolver receives its own facade and independent tester; it does not borrow the Concierge tester.
- Overlay synchronization failures are isolated: a broken tester cannot prevent healthy peers from upgrading or running. A tester with its own pending overlay is marked degraded.

### Internal recovery controller
- `internal_recovery_controller.py` inspects source inventory, registered tester health, missing agents, overlay mismatches, and source coverage gaps.
- It provides bounded recovery plans, a non-secret manifest, and an in-memory synthetic failure-isolation drill.
- The owner-authenticated Concierge API exposes GET diagnostics and POST actions limited to offline tests, synthetic drills, bounded recovery planning, and manifest retrieval.
- The owner console exposes recovery status and the synthetic drill.
- No Render or hosting-provider access is required. No database/network access, secret readback, production restore, deployment, or paid infrastructure action is performed.

### Monthly system-wide maintenance
- First-of-month workflow compiles Python modules, runs unit/regression tests, checks dependencies, audits known vulnerabilities, and publishes a report.
- The report fails if source classification is incomplete, registry errors remain, tester overlay parity fails, or required commands fail.
- Dependabot proposes monthly dependency and GitHub Actions updates.
- Source/dependency/workflow changes remain reviewed PRs; no automatic production deployment.

### Acceptance gates
- GitHub CI and CodeQL must complete successfully for this exact head.
- All 13 runtime tester instances must report independently with overlay parity.
- Shared facade wiring and Evolver isolation must pass tests.
- Internal recovery endpoint and synthetic failure-isolation drill must pass without DB/network access.
- Full source inventory must report unclassified modules for remediation; no readiness claim until coverage is complete.
- No deployment, production Matrix mutation, secret changes, or paid service activation is authorized by this PR.


---

## PR #144 — Bind the Render listener before GreenCo runtime initialization

- State: closed / draft
- Head: `fix/render-startup-port-binding-2026-12-07` @ `6c5fdc13afb01dc73d9536c96c674912d4562ec3`
- Base: `fix/librarian-retrieval-observability-and-gap-gating` @ `1316f0bcbccc2be9315670a43e003067cee02661`
- Changed files: undefined; additions: undefined; deletions: undefined
- Updated: 2026-12-07T22:02:54Z
- URL: https://github.com/KingGreenland/GreenCo-concierge/pull/144

Deferred per project direction: Render is currently locked out and is not the internal recovery authority. Recovery, testing, and development verification proceed through the repository's internal test/recovery system. This Render-specific startup change is not being pursued or deployed.


---

## PR #145 — Complete Librarian admission, ingestion safety, and bounded research workflow

- State: open / draft
- Head: `feature/librarian-system-completion-2026-12-07` @ `b75b0e4bc7e811982542b5d584a3a594849bf6bf`
- Base: `feature/independent-agent-testers-2026-12-07` @ `b111489ab86b7c41c93eba7611e364fd2e4f405e`
- Changed files: undefined; additions: undefined; deletions: undefined
- Updated: 2026-12-08T13:28:14Z
- URL: https://github.com/KingGreenland/GreenCo-concierge/pull/145

## Scope
- Harden Librarian artifact intake with bounded no-follow reads, exact-byte malware scanning, source provenance, rights checks, and traceable human approval/rejection.
- Require matching admission evidence and storage rights before external-source ingestion or retrieval.
- Harden first-party local indexing and catalog scans against symlinks and unbounded reads; version content by SHA-256.
- Make candidate source registration metadata-only until secure Connection Checker acquisition is integrated; disable legacy direct urllib fetching.
- Improve research queue resilience, bounded retries, queue observability, and database-readiness-gated worker startup.
- Ensure all 14 registered AI identities have knowledge draw points and test the shared Librarian client for every registered identity.
- Remove hosting-provider identity gates from Librarian bootstrap, maintenance, research worker, system monitor, Evolver activation, and Evolver diagnostics. These now use owner-controlled GreenCo feature flags and logical instance IDs.
- Expand regression workflow branch filters to all feature/fix/integration branches.

## Safety boundaries
- Render is not used as the recovery authority; no Render changes or deployments are part of this PR.
- External network acquisition remains disabled; candidates are metadata-only until pinned-IP fetch, redirect revalidation, quarantine, scanner integration, rights review, and human approval are connected.
- The admission layer accepts an injected scanner and fails closed when missing; tests use a synthetic callback, not a production antivirus engine.
- No automatic human approval, deletion, paid actions, or production deployment.

## Verification
- Full regression/security and CodeQL workflows were triggered on the current branch head and are still pending in GitHub Actions.
- Multiple earlier runs were cancelled because commits were pushed while they were queued. The current head has been held stable to allow a complete run.
- Do not merge until the exact PR head passes the full regression suite and any failures are corrected.


---

## PR #146 — Add durable operating logs for every GreenCo system

- State: closed / draft
- Head: `feature/system-wide-operational-logs-2026-12-07` @ `54e36c3bcdb077827433c5af2e74dcae6b61592a`
- Base: `feature/librarian-system-completion-2026-12-07` @ `6737d415a68136025e3808aa4ca6100fb5768dc3`
- Changed files: undefined; additions: undefined; deletions: undefined
- Updated: 2026-12-08T13:12:47Z
- URL: https://github.com/KingGreenland/GreenCo-concierge/pull/146

## Scope
- Add a shared PostgreSQL-backed append-only operational event store with an independent stream per system/agent and a central stream index.
- Add monotonic event sequencing, per-system hash chaining, database triggers rejecting UPDATE/DELETE/TRUNCATE, bounded metadata, recursive secret-key redaction, and bearer/credentialed-URL redaction.
- Bind scoped operating-log interfaces to every loaded module and every registered AI tester.
- Record agent test lifecycle, Concierge HTTP request outcomes, Master Control coordinator lifecycle, recovery requests, Librarian approvals/rejections/ingestion/retrieval, research-worker lifecycle, system-monitor samples, maintenance checks, and Evolver diagnostics/cycles.
- Give agents read/write access only to their own stream. Attach central stream listing, retrieval, and chain verification to the Master Concierge's internal facade; include the log index and recovery pointers in recovery snapshots/manifests.
- Document the operating-log standard and add regression tests.

## Safety and durability boundaries
- PostgreSQL is the durable source of truth; there is no misleading memory-only or ephemeral-disk fallback.
- Failed writes return `recorded=false` and `durable=false`.
- Logs redact secret-like metadata and do not store task prompts, raw source text, credentials, or payment data.
- No production merge, deployment, Render changes, purchases, or paid service activation.
- New matrix systems must use a unique stream identity and pass log write/read tests before being considered log-enabled.

## Verification
- Unit tests cover redaction, bounds, invalid identities, durable-write reporting, append-only trigger setup, scoped agent/module access, central Concierge index wiring, recovery visibility, and representative integrations.
- GitHub Actions regression run for the latest head is pending in the repository queue. No PostgreSQL-backed live acceptance or backup/restore drill has been performed yet.
- Keep this PR draft until CI and isolated PostgreSQL acceptance pass.


---

## PR #147 — Add authenticated Clone-only Concierge command interface

- State: closed / draft
- Head: `feature/clone-only-command-interface` @ `7049f6d73675cc49fe5b96ac223b4a19641ca68e`
- Base: `fix/librarian-retrieval-observability-and-gap-gating` @ `8d75f25295a7b71c42acf16c1c91fcb392302e31`
- Changed files: undefined; additions: undefined; deletions: undefined
- Updated: 2026-12-08T13:08:15Z
- URL: https://github.com/KingGreenland/GreenCo-concierge/pull/147

## Summary
- Add a fixed-identity command gateway bound only to the Render Clone service.
- Add authenticated HTTPS routes for Clone status and allowlisted commands.
- Support status, agent roster, coordinator runtime inspection, and durable work-order intake.
- Require approval for every submitted work order; no approval, deployment, spend, credential, production, or Master command is exposed.
- Isolate Clone startup from legacy Master registration, component auto-connect, knowledge bootstrap, and the legacy coordinator worker while the latter still routes through Master control.
- Add offline unit tests and operator documentation.

## Safety / deployment
This is a draft for review and CI. Do not deploy or configure `GREENCO_CLONE_INTERFACE_TOKEN` until CI passes and the Clone-only runtime is verified. Master service remains untouched and is not a target.


---

## PR #148 — Integrate allowlisted Clone command gateway without replacing existing interface

- State: closed
- Head: `feature/clone-command-allowlist-integration-2026-12-08` @ `d8983a372402dc745b3fa1eb5307d5f133278e26`
- Base: `fix/librarian-retrieval-observability-and-gap-gating` @ `4009065f004503c7d48378057c1e27c969363c2d`
- Changed files: undefined; additions: undefined; deletions: undefined
- Updated: 2026-12-08T13:15:44Z
- URL: https://github.com/KingGreenland/GreenCo-concierge/pull/148

## Summary
- Integrate a second, structured Clone-only command surface into the current active Clone development branch.
- Preserve the existing natural-language Clone widget/client, status route, operating-log route, and internal-testing route unchanged.
- Add authenticated `GET /api/clone-interface/command-status` and `POST /api/clone-interface/commands`.
- Bind the command gateway to Render service `srv-dc9j8jou01pc73a9sa10` only; reject other service identities and do not configure a Master or fallback target.
- Expose only six allowlisted operations: status, Clone roster, agent report, hash-chained operating logs, runtime diagnostics, and approval-gated work-order intake.
- Reuse the same Clone log-system allowlist as the existing app route. The Master Concierge identity is excluded.
- Add a standard-library client, offline tests, and operating documentation.

## Safety
- Every work-order response must require approval and explicitly deny execution/deployment authorization.
- No approval, arbitrary execution, credential changes, spending, deployment, or production command is exposed.
- No secrets are committed or read.
- No Render environment variables, database schema/data, service branch, or deployment were changed.

## Validation status
- Source files and tests are committed and read back from this branch.
- Exact-head regression/compile CI and live client round-trip are pending.
- The existing Clone-only interface remains intact; this PR is additive.
- Keep this PR draft until CI and isolated Clone runtime acceptance pass.


---

## PR #149 — Run GreenCo regression CI across active development branches

- State: open
- Head: `fix/ci-branch-coverage-2026-12-08` @ `7770cd1933f73a03c889240df547738eff0a4971`
- Base: `main` @ `5091d48eb729e50fc512df0fd8b2a97109815d3b`
- Changed files: undefined; additions: undefined; deletions: undefined
- Updated: 2026-12-08T13:08:47Z
- URL: https://github.com/KingGreenland/GreenCo-concierge/pull/149

## Summary
- Expand the default regression workflow to run on pushes to and pull requests targeting all `feature/**`, `fix/**`, and `integration/**` development branches, as well as `main`.
- Preserve the disposable PostgreSQL 16 service and isolated CI database.
- Compile all Python modules before running the complete root/package unittest suite.
- Add a 30-minute job timeout and non-cancelling concurrency group.

## Safety
- This changes CI triggers only; no application runtime, Render service, environment variable, database, or secret is modified.
- CI uses its own ephemeral GitHub Actions PostgreSQL service, never the Render database.

This workflow fix is required so active development PRs such as #143, #146, and #148 receive regression results before integration.


---

## PR #150 — Stage English Language Volume 1 in active Clone knowledge library

- State: open
- Head: `feature/english-language-volume-integration-2026-12-08` @ `3520a72aac3bcf78d4d09265d092b50c558a0cb2`
- Base: `fix/librarian-retrieval-observability-and-gap-gating` @ `4009065f004503c7d48378057c1e27c969363c2d`
- Changed files: undefined; additions: undefined; deletions: undefined
- Updated: 2026-12-08T13:23:04Z
- URL: https://github.com/KingGreenland/GreenCo-concierge/pull/150

## Summary
- Stage GreenCo-authored English Language Volume 1 on the active Clone/Librarian development line.
- Include reading comprehension, grammar, spelling, punctuation, core vocabulary, technical vocabulary, and standardized agent writing/status terminology.
- Add a provenance/rights manifest and volume-specific operations log.
- Use the current Knowledge Matrix's recursive `knowledge/` catalog path; it scans Markdown, text, RST, YAML, and JSON files, registers internal sources with SHA-256, and chunks them for shared retrieval.

## Shared-agent access
The existing Clone runtime reports 13/13 registered agent knowledge draw-point smoke checks passed against the current Matrix. Once this volume is cataloged, the same shared Matrix retrieval path is available to every authorized Clone agent.

## Not yet live
- The new volume has not been indexed or retrieved from the live Matrix.
- Render currently exposes one PostgreSQL instance, so Clone/Master database isolation is not proven.
- The hosted SQL connector is blocked by the database's empty IP allowlist.
- Webster 1913 is a separate external source candidate, not downloaded or ingested; external ingestion remains disabled.

No database writes, external-source imports, Render configuration changes, secret access, or deployment were performed. Keep this PR draft until the Clone database isolation gate and live source-scoped retrieval acceptance pass.


---

## PR #151 — Complete Clone source classification and monthly maintenance automation

- State: open
- Head: `fix/source-inventory-classification-2026-12-08` @ `eb3587e88a20cf4a15462c03b6bfa814ab760130`
- Base: `fix/librarian-retrieval-observability-and-gap-gating` @ `4009065f004503c7d48378057c1e27c969363c2d`
- Changed files: undefined; additions: undefined; deletions: undefined
- Updated: 2026-12-08T13:33:20Z
- URL: https://github.com/KingGreenland/GreenCo-concierge/pull/151

## Summary
- Port the source inventory classification repair onto the active Clone/Librarian development line.
- Add explicit responsibility-domain mappings for the 31 Python modules reported unclassified by the latest Clone internal audit.
- Include discovered source domains in the coverage summary.
- Add a regression test that validates all explicit paths exist, map to the expected domain, and leave no discovered Python source module unclassified.
- Add the monthly system-wide maintenance workflow and documentation. It runs on the first day of each month or manually, uses an ephemeral GitHub Actions PostgreSQL database, executes compilation/full regression/dependency and tester-overlay/source-inventory checks, and uploads a report artifact.

## Safety
- Inventory remains static-only: source modules are not imported or executed during classification.
- Maintenance automation does not deploy, spend money, alter Render settings, or update production dependencies. Dependency/source changes remain reviewed PRs.
- CI uses an ephemeral PostgreSQL service, never the Render database.

## Validation status
- Source and test changes are committed and read back.
- Exact-head CI and the post-integration Clone recovery audit remain pending.
- Keep draft until full regression tests pass and the runtime audit reports zero unclassified source modules.


---

## PR #154 — Harden the deployed Clone MCP bridge

- State: open
- Head: `fix/clone-mcp-bridge-hardening-2026-12-08` @ `a182b65d2e938db50a734142d0f36322fddd4e73`
- Base: `fix/librarian-retrieval-observability-and-gap-gating` @ `4009065f004503c7d48378057c1e27c969363c2d`
- Changed files: undefined; additions: undefined; deletions: undefined
- Updated: 2026-12-08T13:17:55Z
- URL: https://github.com/KingGreenland/GreenCo-concierge/pull/154

## Summary
- Confirm the existing deployed Clone MCP bridge at `POST /mcp` is the intended ChatGPT-facing interface; no second generic HTTP interface is needed.
- Reject redirects in the bridge's internal Clone API requests.
- Require a minimum 32-character secret for both the Clone API token and MCP bridge token.
- Add a per-client rate limit to the Clone-only `/mcp` route.
- Add regression tests for redirect and token safeguards.
- Update the MCP bridge setup/security documentation and development log.

## Existing interface
The bridge already exposes Clone status, operating-log inventory/read, internal test status, bounded tests/diagnostics, `concierge_message`, site inventory, and allowlisted architecture-document reads. It uses separate bearer secrets for the MCP endpoint and internal Clone API.

## Validation status
- Source and tests are committed and read back.
- Exact-head regression/CodeQL and authenticated MCP initialize/list/call plus Concierge-message round-trip remain pending.
- No Render secret values were read, no environment variables changed, and no deployment was triggered.


---

## PR #157 — Bound PostgreSQL acceptance workflow runtimes

- State: open
- Head: `fix/postgres-acceptance-timeouts-2026-12-08` @ `f3faf78d6b01c19941db0d18386934083c300509`
- Base: `feature/concierge-evolution-coordinator` @ `4ae34ab1a38a95ea8bff72c94663f7735a9b3b00`
- Changed files: undefined; additions: undefined; deletions: undefined
- Updated: 2026-12-08T13:30:17Z
- URL: https://github.com/KingGreenland/GreenCo-concierge/pull/157

## Problem
The disposable PostgreSQL acceptance workflow had no job/step timeouts. Five runs from 2026-12-07 remained in progress for more than 13 hours, including KJV ingestion and coordinator PostgreSQL tests.

## Changes
- Add 25-minute timeout to the PostgreSQL acceptance job and 35-minute timeout to the KJV/business knowledge job.
- Bound dependency installation, test steps, external-source ingestion, and local knowledge indexing with step-level timeouts.
- Add per-branch concurrency with cancellation of stale duplicate runs.
- Add a first job that checks exactly five previously verified stale run IDs, confirms each is still in progress and belongs to this workflow, and cancels only those five. It cannot cancel newer or unrelated runs.
- Restrict workflow permissions to `contents: read` plus the minimum `actions: write` required for the five bounded cancellations.

## Safety
- All PostgreSQL instances remain ephemeral GitHub Actions service containers.
- No Render service, production database, secrets, external allowlist, or paid resource is changed.
- Existing runs are cancelled only after the workflow's checks confirm the exact IDs, workflow path, and in-progress state.


---

## PR #159 — Add non-blocking completion control for Clone Concierge

- State: open
- Head: `docs/nonblocking-completion-control-2026-12-08` @ `bc8716b5d6980e6ee6e7f62a02cd82a718f95033`
- Base: `fix/librarian-retrieval-observability-and-gap-gating` @ `4009065f004503c7d48378057c1e27c969363c2d`
- Changed files: undefined; additions: undefined; deletions: undefined
- Updated: 2026-12-08T14:23:07Z
- URL: https://github.com/KingGreenland/GreenCo-concierge/pull/159

## Purpose
Preserve a durable Clone-only recovery point and document non-blocking task execution rules across ChatGPT conversation interruptions.

## Files
- `docs/CLONE_RECOVERY_CHECKPOINT.md`
- `docs/CLONE_RECOVERY_OPERATIONS_LOG.md`
- `docs/CLONE_MASTER_COMPLETION_LEDGER.md`
- `docs/CLONE_NONBLOCKING_COMPLETION_CONTROL.md`
- `docs/CLONE_NONBLOCKING_CONTROL_VALIDATION.md`

## Validation
Four design-level walkthroughs passed: blocked database prerequisite with independent work continuing; one failing agent isolated while healthy work continues; timed-out exact-SHA CI handling; and interruption/resume from durable records. This is documentation validation only, not runtime activation.

## Critical scope correction
Follow-up PR #160 (https://github.com/KingGreenland/GreenCo-concierge/pull/160) corrects a discovered Clone isolation defect: the previous Clone log audit enumerated global system metadata and could append events to Master-bound control streams. PR #160 removes those identities from Clone allowlists and replaces global enumeration with per-ID Clone-only reads.

Historical exposure remains unresolved because the Clone `DATABASE_URL` target has not been proven distinct from the Master database. Earlier Clone runtime audit code executed; if the services shared a DB, it may have read Master-related metadata or written Master-bound control events. Do not claim historical isolation is proven. Do not inspect the Master database to investigate.

## Render/runtime facts
Clone service `srv-dc9j8jou01pc73a9sa10` is on the free plan, auto-deploy disabled, branch `fix/librarian-retrieval-observability-and-gap-gating`, health path `/health`. Render exposes only environment-variable names to this audit; `DATABASE_URL` exists, but its target is unverified. No secret values were read.

## Release gates
- PR #160 exact-head regression run `48080300675` and CodeQL run `48080300780` were queued at last check; no pass claimed.
- PR #159 exact-head CI must pass before merge.
- Do not run DB writes, migrations, indexing, Matrix updates, work-order persistence, or deploy until the Clone DB target is independently proven without inspecting the Master DB.
- Do not reuse global `owner-console.html` for Clone operations; it contains Master workspace oversight. Build a separate Clone operator console and Clone-scoped write APIs after the DB boundary is proven.

Documentation-only PR #159; no runtime, DB, secrets, Render configuration, service routing, scheduler, or deployment changed.


---

## PR #160 — Enforce strict Clone-only agent and operating-log isolation

- State: open
- Head: `fix/clone-only-tester-isolation-2026-12-08` @ `bd127ab1d4f30509b3a20226c4922e1ffa325f14`
- Base: `fix/librarian-retrieval-observability-and-gap-gating` @ `4009065f004503c7d48378057c1e27c969363c2d`
- Changed files: undefined; additions: undefined; deletions: undefined
- Updated: 2026-12-08T16:15:45Z
- URL: https://github.com/KingGreenland/GreenCo-concierge/pull/160

## Summary
This follow-up tightens the isolated Clone runtime boundary before any database writes or deployment.

## Changes
- Removes the Master Control and Master-bound Coordination AI from Clone module, tester, and operating-log allowlists.
- Restricts Clone test initialization and acceptance to the exact 11 Clone-owned tester identities, not the global service profile catalog.
- Removes global operating-log enumeration from Clone API inventory and background audit paths.
- Replaces global enumeration with bounded per-ID reads against only the explicit Clone allowlist.
- Prevents the Clone audit from initializing or appending events to Master-bound control streams.
- Adds regression tests proving Master-bound IDs are excluded and global stream enumeration is never called from Clone inventory/presence helpers.
- Records the discovered scope defect and the unresolved historical DB-identity question in the Clone completion ledger.

## Safety and validation
- Source and test changes only; no runtime invocation, DB query, write, schema change, secret read, Render configuration change, or deployment.
- PR base is the Clone operational branch. This follow-up diff is limited to Clone source, tests, and the Clone completion ledger.
- Exact-head CI must pass before integration.
- Database identity between the Clone and Master remains unverified. Do not run DB writes, migrations, indexing, Matrix updates, or deploy this change until the Clone database target is proven independently.
- Master Concierge and its database remain out of scope.

## Supersession note — 2026-12-08
PR #162 now carries the Clone-only isolation correction from this PR together with the later writing/language/communications work. All six changed paths from this PR are represented in PR #162; the two isolation test files are byte-identical, and the remaining overlapping files contain the isolation changes plus later additions. Do not merge this PR independently while PR #162 is under validation. Keep this PR open as a reference until PR #162 validation is complete; it may then be closed as superseded.



---

## PR #161 — Add shared Clone writing, language library, and safe speech controls

- State: closed
- Head: `feature/clone-universal-language-writing-speech-2026-12-08` @ `ce83d4d57305cac19fa8470dd338e7668a39afa4`
- Base: `fix/librarian-retrieval-observability-and-gap-gating` @ `4009065f004503c7d48378057c1e27c969363c2d`
- Changed files: undefined; additions: undefined; deletions: undefined
- Updated: 2026-12-08T15:30:02Z
- URL: https://github.com/KingGreenland/GreenCo-concierge/pull/161

## Purpose
Integrate the Clone-only writing, language reference, agent communications, human-readable reporting, and optional speech work as one reviewable unit.

## Included
- Shared plain-language communication contract for all 11 Clone-owned agents, including readable operating notes, evidence summaries, decision summaries, and task handoffs.
- 36 draft language profiles: 29 human-language locales and 7 programming/markup/data profiles. All remain draft-only and require documented review gates.
- Human-readable writing/language workflow playbook, human-language foundations, programming-language foundations, technical-writing guide, and acceptance-test catalog.
- Complete language catalog copy staged under `knowledge/languages/` plus a concise Matrix index overview. The existing Matrix indexer recursively scans supported files under `knowledge/`.
- Paged read-only MCP access to the language catalog (10 profiles per request), plus approved reading access to Clone-only writing/language documents.
- Shared model-assisted writer for all 11 agents: draft, edit, rewrite, summarize, explain, translate, localize, technical documents, and business documents.
- Authenticated HTTPS-only Clone writing endpoint and MCP tool. External provider processing requires public-only content plus explicit per-request processing consent and cost approval. Output is not stored, executed, or deployed and requires human review.
- Browser-native speech recognition and opt-in speech synthesis, with typed messaging retained as fallback.
- Authenticated Clone MCP tools for status, collaboration, allowlisted operating logs, communication capabilities, writing generation, and approved documentation.
- MCP log and document allowlists exclude Master Control, Master-bound Coordination AI, and Master-specific documents. Library reads verify the exact Clone service identity before returning content.
- Matrix source citations now use the deployed Render branch and commit when available, not a hard-coded main-branch URL.
- Regression tests for language catalog, Matrix copy/provenance, communication formatting, writing consent, self-reporting, bridge isolation, and Clone scope. Browser-smoke workflow covers the target operational branch.

## Safety / scope
- Clone-only. Master Concierge and its database are not targets.
- No secret values were read; no database write, migration, Matrix indexing, package rollout, Render configuration change, deployment, external model request, or model charge was performed.
- Render still serves the older operational branch with auto-deploy disabled.
- The language assets are staged for Matrix ingestion, but durable Matrix writes and library indexing remain blocked until the Clone database target is independently proven. Available Render metadata exposes one Postgres resource but not the configured DATABASE_URL target.
- Provider readiness is unverified: direct Clone environment key names do not show OPENAI_API_KEY or OPENAI_MODEL; linked environment-group values are not visible. No provider call occurs unless configured and explicitly approved per request.
- Exact-head regression/security/browser checks and per-agent runtime acceptance are required before deployment.
- Speech is not yet verified on physical devices; typed messaging remains the fallback.

## Validation
- Current feature head: `ce83d4d57305cac19fa8470dd338e7668a39afa4`.
- Checks on earlier heads were cancelled as the feature branch advanced. The PR is being reopened once more to trigger regression, CodeQL, and browser checks against the final current source.
- PR #160 contains overlapping Clone-isolation work and must be reconciled before merging either change.
- See `docs/CLONE_WRITING_LANGUAGE_SPEECH_CHECKPOINT.md` for implementation history and remaining completion gates.



---

## PR #162 — Transfer Matrix ownership to Clone and integrate writing, language, communications

- State: open
- Head: `review/clone-writing-language-communications-2026-12-08` @ `b58e61a3cea5a6c2a0bcaa7ae11184ebca285dfe`
- Base: `fix/librarian-retrieval-observability-and-gap-gating` @ `4009065f004503c7d48378057c1e27c969363c2d`
- Changed files: undefined; additions: undefined; deletions: undefined
- Updated: 2026-12-08T21:44:14Z
- URL: https://github.com/KingGreenland/GreenCo-concierge/pull/162

## Purpose
Deliver one integrated Clone-only writing, language, communications, Matrix ownership, and speech source unit.

## Included
- Shared plain-language communication contract for all 11 Clone-owned agents, including readable operating notes, evidence summaries, decision summaries, and task handoffs.
- 36 draft language profiles: 29 human-language locales and 7 programming/markup/data profiles. All remain draft-only and require documented review gates.
- Human-readable writing/language workflow playbook, human-language foundations, programming-language foundations, technical-writing guide, and acceptance-test catalog.
- Complete language catalog copy staged under `knowledge/languages/` plus a concise Matrix index overview.
- Paged read-only MCP access to the language catalog (10 profiles per request), plus approved Clone-only document reads with exact live Clone identity verification.
- Shared model-assisted writer for all 11 agents: draft, edit, rewrite, summarize, explain, translate, localize, technical documents, and business documents. External provider processing requires explicit per-request consent and cost approval for public, non-sensitive text.
- Optional browser-native speech input/output with typed fallback.
- Strict Clone-only MCP log and document allowlists; Master Control and Master-bound Coordination AI excluded.
- Matrix source citations use the deployed Render branch and commit when available.
- **Matrix ownership transfer:** added a durable `knowledge_matrix_ownership` singleton and an audit entry that records prior and new owner. The exact Clone Render service ID plus `GREENCO_MATRIX_OWNER=clone` are required for Matrix writes. The Master setting is `read_only`; non-owner services may read existing Matrix tables but cannot initialize or mutate Matrix/catalog records.
- Applied the owner gate to knowledge schema initialization, source registration, document ingestion, local library indexing, research task creation, catalog taxonomy/classification/file scans, bootstrap registration, and the research queue worker.
- Clone draw-point smoke acceptance now covers exactly the 11 Clone-owned agent IDs, not the two Master-bound identities.
- Added regression tests for ownership transfer, read-only behavior, catalog and worker boundaries, 11-agent roster, writing consent, bridge isolation, and catalog provenance.

## Live Render ownership settings
- Saved `GREENCO_MATRIX_OWNER=clone` on Clone service `srv-dc9j8jou01pc73a9sa10`.
- Saved `GREENCO_MATRIX_OWNER=read_only` on suspended Master service `srv-dc83l9tg1s2s738k9cfg`.
- Both environment changes were saved with deployment disabled. They take effect on each service's next deployment.
- Clone startup logs confirm it already connected to the existing Matrix, completed its library-index stage, and passed PostgreSQL retrieval probes. The existing library is being preserved.
- The first successful Clone deployment of this source will create/update the ownership record and record the transfer. Render's external read-only SQL connector is blocked by the empty IP allowlist; no network allowlist weakening or secret exposure was performed.

## Safety / scope
- Clone-only for the deployment targeted by this PR. Master remains suspended.
- No database deletion, destructive migration, credential rotation, external allowlist change, external model request, model charge, or new paid resource was created.
- Render Clone service remains on its older branch with auto-deploy disabled; no deployment has been triggered.
- Provider readiness is unverified; no model provider call occurs without explicit approval.
- Speech is not yet verified on physical devices; typed messaging remains fallback.

## Validation
- Current head: `fab1b9c43795b26707004bc899a9197846f54c50`.
- Regression, CodeQL, and browser smoke workflows have been triggered on this exact PR head and are still queued/pending.
- Merge only after all required checks pass. PR #160 has overlapping earlier isolation work and must be reconciled before final merge.
- See `docs/CLONE_WRITING_LANGUAGE_SPEECH_CHECKPOINT.md` for the full progress and acceptance ledger.

## Latest verification update — 2026-12-08
- Current PR head: `931a9fb1889967db577f2a47347aa5d6515fda08`.
- Added a second identity gate around operational self-report writes: exact Clone Render service ID + Clone human-readable report + membership in the 11-agent Clone allowlist. Failed durable appends now emit a sanitized warning instead of being silently swallowed. Added tests for Clone write success, Master-bound ID rejection, and non-Clone service rejection.
- Historical live Render evidence from the previous deployed build: 11 active streams, 13/13 hash chains verified, no missing streams/chain failures, authenticated log inventory/read passed, unauthorized access 401, Master-ID access 403. That deployed build still counted two Master-bound identities as gated entries, so this is not acceptance of the corrected Clone-only source.
- Current exact-head GitHub checks are queued: CodeQL run 48101229630, browser smoke run 48101229511, regression run 48101229608. No pass is claimed.
- The only managed Render Postgres instance currently listed in the workspace is `greenco-concierge-db` (`dpg-dc8464h5efls73a8u210-a`). The suspended Master service also has a `DATABASE_URL` key. Secret values were not read, so Clone/Master database target separation remains unproven. No DB query, write, migration, or deployment is authorized until Clone database identity is proven without accessing Master data.
- Render Clone remains live on older deployed commit `3191a9f61a5015090359d7814e07685e148710ef`, branch `fix/librarian-retrieval-observability-and-gap-gating`, auto-deploy off. No deployment was triggered in this follow-up.


## PR #160 reconciliation — 2026-12-08
- Compared the complete changed-file sets and the overlapping source files on PR #160 and this PR. PR #162 contains the Clone-only isolation implementation and both identical isolation test files; its `app.py`, MCP bridge, bridge tests, and completion ledger also contain the same isolation changes alongside later writing/language/logging work.
- PR #160 therefore has no unique source file absent from PR #162. Its six changed paths are all represented in PR #162; no blind merge was performed to avoid duplicate/conflicting commits. Keep PR #160 open as a reference until PR #162 validation is complete, then close it as superseded if appropriate.
- This is source-level reconciliation only; CI, database identity, and live acceptance remain separate gates.


## Execution check-in — 2026-12-08 (sequential low-load review)
- PR #160 reconciliation is complete at source-review level: all six changed paths are represented in PR #162; the two isolation test files are identical, and the remaining shared files contain the same isolation corrections with later additions. PR #160 is marked superseded/reference-only and remains open pending final validation.
- Refreshed exact-head CI for `9db13f520610033a8cd182ef4fdd1d36fee9b867`: CodeQL, regression, and browser smoke remain pending/queued. No pass is claimed; no duplicate jobs were launched.
- Read-only Render metadata confirms the Clone and suspended Master each have a `DATABASE_URL` key, but only one managed PostgreSQL resource is listed. Secret values were not read; target separation remains unproven. No SQL, deploy, DB write, or service change was performed.
- Source review confirms the 36-profile language catalog is staged and exposed through a bounded read-only Clone MCP catalog tool; the registry implementation remains in-memory unless a durable repository adapter is injected. Human-readable reasoning summaries are generated but explicitly not persisted by the reasoning core. These are open persistence tasks, not completed live capabilities.
- Browser smoke coverage exists for optional microphone/speech controls and typed fallback. Physical-device acceptance and live runtime acceptance remain unverified.
- **Current disposition:** continue source/offline work and wait for the already-queued checks; do not deploy or run database operations until Clone database identity is proven. Live verification of all 11 durable streams, durable language-library storage/agent delivery, reasoning-summary persistence, and physical-device speech remains blocked or pending.



---

## PR #163 — Clone-only internal progress ledger and migration register

- State: open
- Head: `feature/clone-internal-progress-ledger-migration-2026-12-08` @ `6522f6b72ce1ecaf33664fefb010665526750fd8`
- Base: `fix/librarian-retrieval-observability-and-gap-gating` @ `c3f4a3c856c941ba7d2df3236f7d927cfe3e7bad`
- Changed files: undefined; additions: undefined; deletions: undefined
- Updated: 2026-12-08T23:03:06Z
- URL: https://github.com/KingGreenland/GreenCo-concierge/pull/163

## Clone-only scope

- Provider-independent local JSONL progress ledger with secret-field redaction, hash chaining, verification and portable export.
- Clone agent self-reporting writes to the local ledger before queued provider/database reporting.
- Owner-token + HTTPS protected in-program summary/events/verify/export endpoint.
- Provider-independent Clone runtime identity flags for migration; known Master Render identity overrides Clone flags. Render-specific proxy startup remains Render-only.
- In-program audit and migration register documenting branch divergence, preserved language workstreams, database-isolation blocker and Clone-only deployment rules.
- Unit tests for ledger integrity/redaction, migrated runtime identity and protected API behavior.

## Safety boundary
- PR base is the Clone service's configured branch only.
- No Master source or configuration changed.
- No database reads/writes/migrations, merge into the runtime branch, or deployment performed.
- The default ledger path is container-local and may be ephemeral. Migration-safe persistence is not claimed until the destination path is confirmed persistent and an owner-controlled export is verified.

## Acceptance gates
- Automated regression and CodeQL checks must pass on the final head.
- Verify the protected endpoint and file ledger on the running Clone before considering deployment.
- Prove Clone database isolation and complete the repo-wide provider-ID audit before migration.
- Keep this PR unmerged and do not deploy until these gates are met.


---

## PR #164 — Clone portable brain integration: language, communication and migration controls

- State: open / draft
- Head: `integration/clone-portable-brain-language-2026-12-08` @ `96161d2e3531855a64eb3c2d557b33ffa9aef1c4`
- Base: `fix/librarian-retrieval-observability-and-gap-gating` @ `2a97d0e07a3f0eb60c7e1e3f24b33c76a1f72674`
- Changed files: undefined; additions: undefined; deletions: undefined
- Updated: 2026-12-09T00:54:09Z
- URL: https://github.com/KingGreenland/GreenCo-concierge/pull/164

## Clone-only integration candidate — not a release

This is the consolidated working branch for the portable Concierge brain. The Concierge owns the program logic, agent contracts, knowledge, Matrix interfaces, progress and operating records. The website is a connected client, not a second brain. The Master remains excluded.

### Implemented in the candidate source
- Portable Clone runtime identity with explicit Master-service override, including the early startup proxy, interface client, and MCP bridge.
- Clone-owned internal progress ledger, protected read/export/verify endpoint, and per-system operating-log fallback.
- A central database connection guard that blocks both ordinary and read-only PostgreSQL connections on every Clone module until the Clone database-isolation flag is explicitly verified. The managed connector and direct complaint connector are also guarded.
- Matrix writes additionally require the Clone owner flag; work-order, registry, Evolver, Matrix, Librarian and database diagnostics fail closed before the isolation gate.
- Clone-only agent allowlists and Master-bound identity rejection across reporting, registry, progress and operating logs.
- English Language Volume 1 and a 36-profile language catalog (29 human-language locales and 7 technical/markup/data profiles). The catalog and English reference load locally in memory; Matrix indexing and durable agent delivery are not claimed.
- Dictionary and historical reference pointers are recorded with rights status; copyrighted dictionary content is not copied. KJV is a future reference pointer only, not a policy authority.
- Browser-native optional speech input/output with typed fallback; model-assisted writing requires per-request processing and cost approval.
- A standalone static website client shell in `website/` that embeds the Clone widget. The Clone allows framing only from explicitly configured HTTPS website origins. The website contains no service token or database secret.
- A dedicated Clone database and separate static website service in the candidate Render Blueprint. The isolation flag is deliberately false. The Blueprint has not been applied and no resources have been created.
- A secret-safe source export utility with checksums. It excludes secret values and explicitly does not claim to include the database or Matrix data.
- A portability manifest and internal migration/acceptance documentation.

### Verification and migration blockers
- Exact-head GitHub Actions are pending/queued; no passing result is established yet.
- No running Clone integration test has been performed against this candidate. No deployment has occurred.
- The existing database has not been independently proven Clone-only. All database connections remain blocked while the isolation flag is false; no Matrix DDL, writes, indexing, or migration has been performed.
- Persistent storage has not been configured or passed write/restart/read-back verification. The internal progress ledger remains container-local unless a persistent mount is independently verified.
- The language volume is readable from source and loaded in process memory, but Matrix indexing, retrieval quality, durable rollout, and individual agent acknowledgements remain unverified.
- Speech has not been accepted across iOS Safari, desktop Safari, and other target browsers.
- The new static website shell is source-complete as a first client, but the existing member, business, marketplace, and program pages still need full API/client separation before the entire website can move independently.
- A Clone-only database/Matrix export, clean-host restore, full per-agent acceptance, website reconnection, and rollback test remain outstanding.

### Branch and duplicate-work control
- PR #162 (language/writing source) and PR #163 (internal ledger source) overlap with this consolidated candidate. They remain open as source records and must not be merged separately. Reconcile/close them only after this integration passes its acceptance gates.
- This PR is intentionally draft until the exact-head test and security checks pass.

### Safety and deployment state
- No merge, deployment, database migration/write, provider migration, or Master-service change has been made.
- Master remains excluded and must remain suspended and untouched.
- No paid services or spending have been authorized.
- Do not treat this branch as production-ready until all gates pass and the full Clone export/restore test succeeds.



---

## PR #166 — [DRAFT] Clone-only coordinator operating cycle and program knowledge library

- State: open / draft
- Head: `fix/librarian-retrieval-observability-and-gap-gating` @ `ce12a4524c1d0db1ecfe9dcd8fb644dcff95df9c`
- Base: `main` @ `5091d48eb729e50fc512df0fd8b2a97109815d3b`
- Changed files: undefined; additions: undefined; deletions: undefined
- Updated: 2026-12-09T22:43:20Z
- URL: https://github.com/KingGreenland/GreenCo-concierge/pull/166

Draft-only verification PR for the isolated Clone feature branch. This PR is for review/CI only and MUST NOT be merged or deployed.

Implemented in source:
- Fixed, versioned allowlist operating-cycle seed and Clone-only worker readiness.
- Readiness requires exact Clone service identity, explicit Clone worker opt-in, Program Evolution opt-in, live PostgreSQL ping, a strictly read-only queue-scope audit, and the separate `GREENCO_CLONE_MATRIX_ENABLED=true` connection-checker gate. Closed Matrix gate fails before DB or queue access.
- Clone-only Concierge work-order status/evidence readback.
- Live-roster assignment path with specialist lead matching, non-preemptive cross-training, safe reference-only helper subtasks, dependency links, and owner approval for parent work.
- Explicit chat requests classified as direct program-build intent can create an approval-gated Program Creation plan order. How-to/explain questions do not enqueue. Program plans do not write source, execute code, access external services, spend or deploy.
- 20 authored/indexed program-engineering knowledge volumes spanning language foundations, programming languages, architecture, algorithms, web, databases, security, testing, APIs, distributed/cloud systems, compilers, mobile/desktop/embedded and AI/agent systems.
- Matrix indexing validates every volume listed in the library index, records empty/missing-volume/catalog failures as partial, and finalizes ingestion status only after catalog checks.
- Local documents are content-addressed; new content is ingested before old approved versions are superseded, preserving retrieval if an update fails. Source upserts refresh provenance, license and review metadata.
- Regression tests added for operating-cycle seeding, Matrix gate, read-only queue audit, all-agent knowledge identity routing, explicit chat dispatch, helper dependencies/approval and knowledge versioning.

Verification:
- Latest PR head observed: `4248907aa4e971a97635d0f91b692245dec069f7`.
- Exact-head security/regression is pending; component auto-connect, conversation and disposable PostgreSQL/CodeQL runs are queued or pending. No passing exact-head CI result is available.
- No live Clone database, worker heartbeat, queue execution, Matrix ingestion or per-agent read-after-write retrieval has been verified.
- Matrix flag and worker opt-in remain disabled. No Render settings changed, no deployment, Master change, paid purchase or spending occurred.

The PR spans 2,601 commits and 505 changed files and is not mergeable. It is not a safe release candidate. Keep it draft and unmerged. Completion requires exact-head CI pass, Clone-only runtime readiness, worker heartbeat, harmless library-index completion, Concierge evidence readback, and retrieval proof for all 20 volumes across all 12 active Clone agents.


---

## PR #167 — Clone capability integration: language service, program logic, and simulation contracts

- State: open / draft
- Head: `feature/clone-capability-integration` @ `030c5a494c954cc3d22728133fcdaefb70bb7d99`
- Base: `feature/concierge-evolution-coordinator` @ `d6aaed5ebbec720133e3cf44ac19b3d4e7673790`
- Changed files: undefined; additions: undefined; deletions: undefined
- Updated: 2026-12-09T15:39:08Z
- URL: https://github.com/KingGreenland/GreenCo-concierge/pull/167

## Scope
Isolated clone-only integration against `feature/concierge-evolution-coordinator`. This draft is not merged or deployed.

## Included
- Shared language reference and language-intelligence contract for the loaded specialist modules.
- Original English grammar, vocabulary, idiom, slang-interpretation, and technical glossary volumes.
- Unified internal testing foundation, agent source/test inventory, fake-adapter simulator, and redacted append-only test/agent ledger.
- Expanded Program Creation AI domain logic.
- **Program-creation proof:** existing Program Creation AI request analysis is used to define a local Work Order Manager demonstration. Added deterministic project manifests and semantic-version upgrade analysis; created v1.0.0 and v1.1.0 with a real SQLite schema migration that preserves existing records and event history. Separate tests cover v1 behavior, v1-to-v2 migration, and project version analysis.

## GreenCo-owned program principle
GreenCo's core business is creating and owning programs. Prefer original GreenCo implementation and reusable internal components over paid proprietary products. Before adopting any dependency, record its license, obligations, security status, purpose, version, replacement options, and recurring or usage-based cost. Respect third-party rights; distinguish software licensing from unavoidable hosting/provider costs; no paid commitment without explicit owner approval. A software bill of materials, license review, provenance, tests, and rollback are required release gates. Full implementation of these release gates remains open.

## Verification boundaries
GitHub Actions must pass on the latest head before acceptance. The demonstration uses synthetic data and local SQLite. It is deterministic template-based source, not provider-generated code; no model call or paid service was used. The test does not establish a general isolated untrusted-code execution sandbox. Provider-backed generation, arbitrary code execution, durable Matrix ingestion, speech runtime, and deployment remain disabled or incomplete. No production/master changes, live customer data, external actions, or deployments.


---

## PR #168 — Fail closed on incomplete Clone internal-test inventory

- State: open / draft
- Head: `fix/clone-internal-testing-coverage-2026-12-09` @ `bf724d0e8946825e8420fc3c7dd30f88da3bad3c`
- Base: `fix/librarian-retrieval-observability-and-gap-gating` @ `65c04ac38a58860f27889636bd5d6da90956a405`
- Changed files: undefined; additions: undefined; deletions: undefined
- Updated: 2026-12-09T19:47:48Z
- URL: https://github.com/KingGreenland/GreenCo-concierge/pull/168

## Scope
Clone-only Concierge-to-testing system work. Working branch: `fix/clone-internal-testing-coverage-2026-12-09`. Base: `fix/librarian-retrieval-observability-and-gap-gating`.

## Implemented in this draft
- Fail-closed internal source/dependency inventory, authenticated Clone-only site acceptance and runtime-surface inventory routes, bounded test-result evidence ledger, and per-agent/MCP access.
- All 13 service-level agent testers now include a deterministic domain-specific profile contract. Site acceptance synchronizes overlays and runs all 13 testers, failing if any profile is missing or fails.
- English-language acceptance checks all 13 agent facades for the English foundation, vocabulary glossary, slang/idiom guide, and programming foundation. Knowledge writing is proposal-only; publishing/direct Matrix writes remain owner/Librarian gated.
- Concierge work-order handoff now surfaces the durable work-order ID and distinguishes queued-for-owner-review from active worker dispatch.
- Program Studio generation, artifact retrieval, and sandbox routes are Clone-only. The sandbox runner blocks Master/unknown service identities.
- Program Studio sandbox execution evidence is hash-pinned and records approval reference, sandbox ID, exit code, execution state, and deployment=false. Blocked/cancelled runs are not recorded as successes.
- Fake-provider sandbox adapter tests cover deny-all network policy, explicit group selection, no guest API-key forwarding, cancellation, cleanup/termination, and disabled-by-default behavior.
- Evolver has a separate **100-case deterministic rubric-only** qualification: 97 missing-evidence combinations, logic failure, handoff failure, and known-good. It does not execute generated code.

## Verification
- Exact code head `e5b2807a110793d185c6def614e387601664409d`: GitHub Actions regression run `48389700146` passed **1,677 tests; 39 skipped; zero failures**. The 100-case Evolver rubric and all 13 agent profile checks passed.
- Later commits `e49fc6bfed86a47b0cd7d51b014661687f7ea69a` and `bf724d0e8946825e8420fc3c7dd30f88da3bad3c` update development/task logs only.
- CodeQL on the latest head is pending; earlier CodeQL runs were cancelled when newer commits superseded them. No latest-head CodeQL pass is claimed.

## Remaining runtime proof (not complete)
- No Clone deployment or live health check.
- No verified Clone DB identity/isolation or durable DB-backed operational-log write.
- No live Matrix read/write round-trip; external ingestion remains disabled.
- Knowledge research worker heartbeat/lease/restart recovery remains unverified and worker is not deployed.
- Render sandbox group ownership and live isolation controls remain unattested; no real sandbox execution has been run.
- Separate **100-case end-to-end program creation/repair/test campaign remains 0/100 executed**. The 100/100 rubric suite is not a substitute.

## Safety boundaries
Master/main and production remain untouched. No merge, deployment, DB migration/write, live Matrix mutation, network-gate activation, paid resource creation, or production action has been performed. PR remains draft.



