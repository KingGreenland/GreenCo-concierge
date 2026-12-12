# GreenCo founder access (Clone)

The isolated Clone supports a first-party owner sign-in that does not depend on Google, Google Cloud, or a third-party identity provider.

## Required hosting secrets

On the isolated Clone service only, configure:

- `OWNER_EMAILS`: the exact authorized founder email address(es), comma-separated. Keep this list limited to people who should hold owner authority.
- A Render Secret File named exactly `OWNER_PASSWORD`, containing an Argon2id encoded password verifier (the `$argon2id$...` string), not the raw password. The application reads it from `/etc/secrets/OWNER_PASSWORD`. Never put the raw password in source control, issue comments, chat, environment variables, or logs.
- `OWNER_SESSION_SECRET`: a separate, high-entropy server-side signing secret of at least 32 characters. It is required for password login and must remain in the hosting provider's protected secret configuration.

Generate the Argon2id verifier locally with `python scripts/generate_owner_password_verifier.py` and enter only the resulting `$argon2id$...` verifier into the protected Secret File. The script prompts without echoing the password, performs no network calls, writes no files, and prints only the verifier. Do not paste the raw password into ChatGPT, GitHub, application logs, or a normal environment variable. Generate the independent `OWNER_SESSION_SECRET` separately with a password manager or secure secret generator; do not reuse the owner password. The application fails closed when the verifier file is missing, unreadable, oversized, malformed, or not an Argon2id verifier. It does not fall back to a plaintext `OWNER_PASSWORD` environment variable. The file path can be overridden for isolated tests with `OWNER_PASSWORD_FILE`; production should use the default mounted path.

Password verification uses Argon2id. The owner-session signing key is derived from the independent `OWNER_SESSION_SECRET` and the Argon2id verifier, so changing the verifier invalidates existing password sessions. Sessions last eight hours and use Secure, HttpOnly, SameSite=Strict cookies. Login requires HTTPS, same-origin requests, and rate limiting. The raw password is never stored by the application.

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
