# GreenCo Owner Console — iPhone PWA

The Owner Console is an installable, mobile-first web app for the **development clone**. It is served at:

`https://greenco-concierge-evolution-test.onrender.com/owner-app`

## Install on iPhone

1. Open the URL above in Safari after the development clone has deployed this branch.
2. Tap the iOS Share button.
3. Choose **Add to Home Screen**.
4. Name it GreenCo Owner and tap **Add**.

It opens in a standalone app-like window. This is a Progressive Web App, not a signed iOS App Store package or an `.ipa` file.

## Security and current scope

- The console reuses the clone's existing Google owner sign-in at `/auth/login` and `/auth/logout`.
- It does not create a new authentication bypass, expose an admin token to JavaScript, or change server-side authorization.
- The dashboard links to existing chat, admin, coordinator governance, network, assignment, performance, work-order, package and status endpoints.
- Linked administration endpoints continue to enforce owner authorization server-side.
- The app deliberately does not register a service worker or cache private pages/API responses.
- It does not add new administrative powers or create controls for functions that do not yet have a backend API.

## Required owner authentication configuration

The development clone must have these private Render environment variables configured before owner administration can work:

- `GOOGLE_CLIENT_ID`
- `GOOGLE_CLIENT_SECRET`
- `GOOGLE_REDIRECT_URI=https://greenco-concierge-evolution-test.onrender.com/auth/callback`
- `OWNER_SESSION_SECRET` (at least 32 characters, generated privately)
- `OWNER_EMAILS` (exact authorized owner email allowlist)

The Google OAuth client must allow the exact redirect URI above. Never commit these secrets to GitHub or paste them into chat. Existing owner authentication code verifies Google ID tokens, nonce, verified email and the owner allowlist.

The temporary chat also remains governed by its own setup documented in `TEMP_CONCIERGE_CHAT_SETUP.md`. Owner-console access and temporary chat access are separate mechanisms.

## Deployment boundary

Deploy this branch only to the existing `greenco-concierge-evolution-test` Render service after CI passes. Do not deploy to the commercial concierge as part of this change.
