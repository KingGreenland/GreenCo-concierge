# GreenCo founder access (Clone)

The isolated Clone supports a first-party owner sign-in that does not depend on Google, Google Cloud, or a third-party identity provider.

## Required hosting secrets

On the isolated Clone service only, configure:

- `OWNER_EMAILS`: the exact authorized founder email address(es), comma-separated. Keep this list limited to people who should hold owner authority.
- A Render Secret File named exactly `OWNER_PASSWORD`, containing a unique, high-entropy password of at least 16 characters. The application reads it from `/etc/secrets/OWNER_PASSWORD`. Do not put the password in source control, issue comments, chat, environment variables, or logs.
- Optional `OWNER_SESSION_SECRET`: a separate high-entropy server-side secret. Keep it in the hosting provider's protected secret configuration.

The application fails closed when the password file is missing, unreadable, oversized, or too short. It does not fall back to an `OWNER_PASSWORD` environment variable. A final newline in the secret file is ignored; other password characters are preserved. The file path can be overridden for isolated tests with `OWNER_PASSWORD_FILE`; production should use the default mounted path.

The Clone derives its owner-session signing key from the password file, optionally combined with `OWNER_SESSION_SECRET` as a second server-side key factor. Changing the password invalidates all existing owner sessions. Sessions are eight hours and use Secure, HttpOnly, SameSite=Strict cookies. Login requires HTTPS, same-origin requests, and is rate-limited.

Google OAuth remains an optional legacy fallback only; local owner password authentication takes precedence when configured. No Google Cloud project or phone setting is required.

## Access

- Sign-in page: `/auth/login`
- Owner console: `/owner-app`
- Admin workspace: `/admin`

Both owner pages redirect to sign-in unless a valid owner session is present. The protected APIs continue to enforce server-side owner authentication.

## Safety

Configure these secrets on the isolated Clone service, not the Master or production service. Do not enable public release or merge this branch until the separate database, ingress, Matrix, and runtime release gates have passed.

## Private Phone Concierge

- Phone Concierge: `/phone-concierge` (requires a valid GreenCo owner session and redirects to `/auth/login` otherwise).
- The Clone messaging endpoint requires that owner session and a same-origin request, or the separate high-entropy `GREENCO_CLONE_INTERFACE_TOKEN` for a trusted service caller. Same-origin by itself is not authentication.
- The phone page supports optional browser speech recognition and speech synthesis. Typed input remains available when speech APIs are unavailable. Real iPhone installation, microphone permission, and spoken-reply acceptance still require device testing after an approved isolated Clone release.
