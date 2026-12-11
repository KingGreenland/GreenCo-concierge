# GreenCo founder access (Clone)

The isolated Clone supports a first-party owner sign-in that does not depend on Google, Google Cloud, or a third-party identity provider.

## Required hosting secrets

On the isolated Clone service only, configure:

- `OWNER_EMAILS`: the exact authorized founder email address(es), comma-separated. Keep this list limited to people who should hold owner authority.
- `OWNER_PASSWORD`: a unique, high-entropy password of at least 16 characters. Store it only as a secret environment variable in the hosting provider. Do not put it in source control, issue comments, chat, or logs.

The Clone derives its owner-session signing key from the password, optionally combined with `OWNER_SESSION_SECRET` as a second server-side key factor. Changing the password invalidates all existing owner sessions. Sessions are eight hours and use Secure, HttpOnly, SameSite=Strict cookies. Login requires HTTPS, same-origin requests, and is rate-limited.

Google OAuth remains an optional legacy fallback only; local owner password authentication takes precedence when configured. No Google Cloud project or phone setting is required.

## Access

- Sign-in page: `/auth/login`
- Owner console: `/owner-app`
- Admin workspace: `/admin`

Both owner pages redirect to sign-in unless a valid owner session is present. The protected APIs continue to enforce server-side owner authentication.

## Safety

Configure these secrets on the isolated Clone service, not the Master or production service. Do not enable public release or merge this branch until the separate database, ingress, Matrix, and runtime release gates have passed.
