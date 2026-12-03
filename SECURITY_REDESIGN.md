# GreenCo security redesign

## Goal
Remove Google/Firebase as an authentication dependency. GreenCo owns its administrator identity checks and session handling. Hosting, DNS, and any explicitly approved external service remain infrastructure dependencies; this is not a claim that the entire internet-facing service is physically self-hosted.

## Administrator authentication target
- Two exact owner email identities, allowlisted in a private Render secret file.
- Local password verification using PBKDF2-HMAC-SHA256 with a unique random salt and 600,000 iterations per account.
- Random server-side session signing secret, short-lived signed session cookies, Secure + HttpOnly + SameSite=Strict.
- Login throttling, generic failure messages, logout invalidation, and CSRF/origin checks for state-changing requests.
- No Google OAuth, Firebase, third-party identity provider, or bearer-token fallback.
- Fail closed if the secret file is absent, malformed, or has no enabled owners.

## Sensitive configuration file
The generator `scripts/generate_owner_secret_file.py` creates `greenco_owner_secrets.json` locally with restrictive file permissions. It contains owner password hashes (never plaintext passwords), salts, the allowlist, and the session signing secret. Do not commit it, email it, paste its contents into chat, or place it in public storage.

For the Render deployment, upload that file under **Service → Environment → Secret Files** with the exact filename `greenco_owner_secrets.json`. Render makes secret files available at `/etc/secrets/greenco_owner_secrets.json`. The file is readable by the running service, so anyone with sufficient Render service access can potentially access its contents. Restrict Render workspace membership and use a separate owner account for each administrator.

Render documents secret files as plaintext files available to the service at runtime; this is platform-managed secret storage, not application-level encryption. Never put bank passwords, card numbers, seed phrases, private keys, or customer secrets into a general-purpose admin vault. Use purpose-built payment-provider tokenization and narrowly scoped API credentials instead.

## Other sensitive values
Store provider API keys and database credentials as separate Render environment secrets or narrowly scoped secret files, not in source code, GitHub issues, logs, or customer records. Preserve least privilege and rotate credentials if exposure is suspected.

## Rollout and safety gates
1. Generate the owner secret file offline and upload it to Render.
2. Deploy the local-auth code while keeping all admin APIs fail-closed.
3. Verify both owners can sign in; verify a non-allowlisted account is denied.
4. Verify session expiry, cookie flags, rate limits, CSRF/origin protections, logout, and secret-file failure behavior.
5. Remove Google OAuth code/dependency only after the local login passes those tests.
6. Re-run regression, CodeQL, and public health/admin-boundary monitoring.

Do not enable public customer accounts, confidential client submissions, payment collection, or payouts as part of this authentication migration. Those remain separate security and launch gates.

## Current state
This document defines the target architecture and secret-file format. The existing deployed application still uses Google OIDC until the local-auth implementation is merged, deployed, and verified. Do not treat this redesign as active authentication yet.


## Main website login experience (corrected requirement)
The main GreenCo website uses a conventional email/username + password sign-in as the default entry point for registered users. Passkeys, hardware security keys, authenticator-app TOTP, and recovery codes are additional opt-in account-security methods, not mandatory barriers for every ordinary user. Users who enroll an additional factor must complete it at sign-in. GreenCo may require step-up MFA for owner/admin accounts and sensitive actions (account recovery, credential changes, confidential-data export, role changes, key management, database administration, and financial approvals), regardless of ordinary-user preferences.

Use role-based authorization after sign-in: ordinary customer, project collaborator, staff/operator, and owner/admin. A normal login must never grant administrator privileges. Owner/admin identities remain restricted to the two explicitly approved owners. Customer registration and customer account access remain disabled until tenant isolation, privacy, recovery, and data protections are implemented and tested.
