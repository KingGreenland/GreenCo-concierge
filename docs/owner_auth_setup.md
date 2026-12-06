# GreenCo Owner Sign-In Configuration

GreenCo administrator sign-in uses Google OpenID Connect and a signed owner session. Database connectivity does not authenticate an owner. The application returns HTTP 503 from /auth/login until the Google client settings are complete.

## Required Render environment variables

Set these on each Render web service that should support owner sign-in:

- GOOGLE_CLIENT_ID — OAuth 2.0 client ID from the GreenCo Google Cloud project.
- GOOGLE_CLIENT_SECRET — matching OAuth client secret. Keep it in Render; never put it in source control, a ticket, or chat.
- GOOGLE_REDIRECT_URI — exact HTTPS callback URL: https://YOUR-SERVICE-HOST/auth/callback
- OWNER_EMAILS — comma-separated exact Google email addresses permitted to administer GreenCo.
- OWNER_SESSION_SECRET — a unique, random secret of at least 32 characters. Generate it in a password manager or secure secret generator. Do not reuse the same value across services.

The production service already has OWNER_EMAILS and OWNER_SESSION_SECRET configured, but the current environment-name audit did not find GOOGLE_CLIENT_ID, GOOGLE_CLIENT_SECRET, or GOOGLE_REDIRECT_URI. The evolution-test service did not have any of the five required names. This explains why owner sign-in is currently unconfigured on those services; no secret values were inspected.

## Google Cloud Console

1. Open the OAuth 2.0 client for the GreenCo web application.
2. Add the exact service origin to Authorized JavaScript origins if required by the client configuration.
3. Add the exact callback URL above to Authorized redirect URIs. The path must be /auth/callback. For the current Render services, the exact callback URLs are:\n- Production: https://greenco-concierge.onrender.com/auth/callback\n- Evolution test: https://greenco-concierge-evolution-test.onrender.com/auth/callback\nAdd both URLs to the Google OAuth client's Authorized redirect URIs if the same client is used for both services.
4. Copy the client ID and secret directly into the corresponding Render environment variables.
5. Set GOOGLE_REDIRECT_URI to the exact same callback URL, including scheme, host, and path.
6. Confirm OWNER_EMAILS contains the verified Google account email that should administer the service.
7. Generate a distinct OWNER_SESSION_SECRET of at least 32 characters for each service.
8. Save the environment variables in Render and restart/redeploy the service through the normal controlled process.
9. Test /auth/login, complete Google consent, and verify redirect to /admin. Confirm an unapproved Google account is denied.

## Safety

Do not send client secrets or session secrets to ChatGPT. Do not weaken database IP allowlists to solve an authentication problem. The owner session is signed, short-lived, and only issued to verified emails in OWNER_EMAILS.
