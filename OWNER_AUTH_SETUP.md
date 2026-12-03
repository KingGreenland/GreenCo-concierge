# GreenCo owner authentication setup

## Implemented in the application

The administrator workspace and IP clearance console now require a verified Google OpenID Connect sign-in. Administrator API requests use a signed, HttpOnly session cookie with an eight-hour lifetime. The cookie is Secure and SameSite=Strict. The application checks the Google ID token signature, audience, nonce, verified-email claim and exact owner allowlist. The old shared ADMIN_TOKEN bearer credential is no longer accepted by administrator routes.

The owner allowlist is held only in the private Render environment, not in this public repository. The app fails closed when the Google OAuth configuration or session-signing secret is missing.

## Required one-time Google configuration

1. In Google Cloud Console, create/select a project and configure the OAuth consent screen.
2. Choose External if both owner Google accounts are personal Gmail accounts. While the app is in Testing, add both owner accounts as test users.
3. Create an OAuth client ID with application type Web application.
4. Add this exact Authorized redirect URI:
   https://greenco-concierge.onrender.com/auth/callback
5. In Render, open the greenco-concierge service → Environment and add these three remaining values:
   - GOOGLE_CLIENT_ID = the OAuth client ID from Google
   - GOOGLE_CLIENT_SECRET = the OAuth client secret from Google
   - GOOGLE_REDIRECT_URI = https://greenco-concierge.onrender.com/auth/callback
6. The OWNER_EMAILS allowlist and OWNER_SESSION_SECRET have already been set privately in Render. Do not replace the session secret.
7. Save the environment changes and wait for the service to redeploy.
8. Visit https://greenco-concierge.onrender.com/admin and sign in with each approved Google account to verify both work. An unlisted account must receive an authorization denial.

Do not put the OAuth client secret in GitHub, source files, chat messages, or the browser. Enter it directly in Render.

## Current activation status

Code is committed and deployed. The private owner allowlist and session-signing secret are configured. Google OAuth credentials have not been supplied/configured; until GOOGLE_CLIENT_ID, GOOGLE_CLIENT_SECRET and GOOGLE_REDIRECT_URI are added and a live sign-in test passes, the admin login is intentionally unavailable. The public site remains available; private admin APIs and the IP clearance console remain inaccessible without an owner session. Client signup and public participation intake remain disabled.

The previous ADMIN_TOKEN environment variable is obsolete after this change. Remove it from Render only after both owner accounts have successfully signed in and the new access path has been verified.
