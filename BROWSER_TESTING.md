# GreenCo browser testing and beta readiness

## Automated browser checks

The browser-e2e GitHub Actions job runs Chromium against a fresh local instance of app.py. It does not use Render, production credentials, a production database, or paid AI/payment providers. Browser-originated requests to anything other than the local test server are blocked.

The suite verifies primary public and gated page routes, internal link health, responsive rendering at 390px/768px/1440px, control inventories, uncaught JavaScript runtime errors, and a disposable authenticated member flow (sign-up, project creation, preference persistence, sign-out/sign-in, and test-account deletion) against an ephemeral PostgreSQL service. A JSON report is uploaded as the greenco-browser-e2e-report workflow artifact.

Run locally after installing requirements.txt and requirements-browser.txt and installing Chromium with:

    python -m playwright install chromium
    python -m unittest browser_e2e.test_site_e2e -v

## Safety boundaries

Only the dedicated authenticated browser test submits forms: it creates a disposable member in an ephemeral PostgreSQL service, creates a test project, changes and verifies a preference, signs out and back in, then deletes the test account and its records. It does not use real customer data. Other checks do not submit forms. No email is delivered, no external jobs are created, no cards are charged, no trades are executed, no live AI providers are called, and no equipment is controlled. Outbound browser requests are blocked. The local server uses the ephemeral CI database and explicitly disabled public intake, AI, payment, trading, and plant-control flags.

## Required authenticated acceptance pass

After the browser smoke suite passes, complete this pass with disposable test accounts and a dedicated test database:

1. Account creation, sign-in/out, password reset, backup-code recovery.
2. Member preferences: change, save, reload, verify persistence and tenant isolation.
3. Project workspace: create, view, update, delete a disposable project.
4. Project files/artifacts: upload, list, download, reject unsafe types, verify quarantine and ownership.
5. AI consent/provider controls: default-off, missing-key, spend-limit and consent behavior using mocked providers only.
6. Research: query validation, citation display, source selection and deletion with safe public test queries.
7. Code testing: disabled-by-default gates, validation, queue, cancellation, output limits, sandbox-unavailable fail-closed behavior. Do not enable paid sandbox infrastructure.
8. Creator Studio, Program Studio, Game Creator, Bidding, Business Operations, IP clearance and product registration: previews, validation, generated files and review gates with test data.
9. Admin pages/endpoints: unauthenticated denial, owner authorization, same-origin checks, audit evidence and role separation.
10. Confirm payments, revenue share, payouts, live trading and plant control remain disabled.

## Beta exit criteria

A controlled beta test may begin only after the browser workflow suite and authenticated acceptance pass are green, the report is reviewed, no critical/high security defects remain open, and the operator confirms test-environment isolation. Payment processing, payouts, autonomous trading and live industrial control remain outside this beta.

## Known limitations

CI browser automation checks page rendering, route/link health, responsive breakpoints and uncaught runtime errors. It does not click every control because some controls are destructive, account-changing, externally connected or require authenticated fixtures. Email verification, MFA, production password-reset delivery, live AI providers, durable backup recovery, payment processing, 5% settlement and production external integrations require separate verification. No production deployment or infrastructure changes are included.


## Concierge character creator acceptance

The browser suite also verifies the Concierge Avatar Studio skin library and character creation/export path:

- Six selectable skin/style packs (Forest Guardian, Royal Classic, Cosmic Explorer, Cyber Future, Sunrise Spirit and Ocean Dream).
- Custom skin/base, hair/accent, eye/light and outfit/shell colors.
- Supported companion forms, accessories, preview environments, idle animation styles and animation speed.
- Downloadable portable `.greenco-character.json` settings file and re-import round-trip.
- Downloadable self-contained animated `.svg` character artwork.
- Local browser save remains available; cloud profile sync and production 3D/rigged character exports are not represented as active.

The downloadable SVG is a vector animation asset, not a full 3D model or a recorded voice. The settings file preserves the editable design configuration so it can be re-imported and modified.
