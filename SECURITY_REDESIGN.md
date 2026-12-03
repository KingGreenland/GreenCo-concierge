# GreenCo security redesign

## Goal
Remove Google/Firebase as an authentication dependency. GreenCo owns its administrator identity checks and session handling. Hosting, DNS, and any explicitly approved external service remain infrastructure dependencies; this is not a claim that the entire internet-facing service is physically self-hosted.

## Administrator authentication target
- Two exact owner email identities, allowlisted in a private Render secret file.
- Local password verification using a maintained Argon2id implementation, unique random salts, and parameters benchmarked against the production runtime. Do not deploy a custom password-hashing implementation.
- Random server-side session signing secret, short-lived signed session cookies, Secure + HttpOnly + SameSite=Strict.
- Login throttling, generic failure messages, logout invalidation, and CSRF/origin checks for state-changing requests.
- No Google OAuth, Firebase, third-party identity provider, or bearer-token fallback.
- Fail closed if the secret file is absent, malformed, or has no enabled owners.


## Two-tier access model (approved product requirement)

### Tier 1 — Common-use accounts
- This is the default customer experience for ordinary use of the website and concierge.
- Use conventional email/username + password sign-in, with a maintained password-hashing implementation and secure session controls.
- Apply the researched common-use security baseline: HTTPS, secure cookies, login throttling, generic authentication errors, CSRF/origin protections, account recovery safeguards, and least-privilege access.
- Offer passkeys/security keys and authenticator-app MFA as optional additional protections. If a user enrolls a factor, require it at subsequent sign-ins.
- Tier 1 identities can access only their own permitted customer workspace and explicitly public/common-use concierge functions.
- A Tier 1 login never grants access to business operations, owner controls, restricted records, secrets, or administrative APIs.

### Tier 2 — Protected business and secrets
- This is a separate authorization and data-protection boundary for GreenCo business operations, owner/admin functions, confidential business records, intellectual property materials, financial controls, infrastructure controls, credentials, API keys, encryption keys, and other secrets.
- Tier 2 access is not automatically included with a Tier 1 account. It requires a separately approved privileged identity/role and explicit authorization for each protected function.
- Require phishing-resistant MFA (WebAuthn/passkey or hardware security key) for privileged users; use a second independent authenticator and controlled recovery where feasible. TOTP may be a restricted fallback, not an ordinary password-only downgrade.
- Require step-up authentication for secret retrieval, credential/key changes, confidential exports, role changes, financial approvals, database administration, and infrastructure changes.
- Keep secret material out of ordinary customer records and Tier 1 APIs. Use separate secret stores/keys, encryption at the application layer for restricted payloads, least-privilege database roles, and auditable access.
- Enforce server-side authorization on every request. Hiding a page or button is not access control.
- Record privileged access and denied attempts without logging the secret values themselves. Alert on unusual access and require human approval for sensitive business/financial actions.

### Boundary rules
- Tier 1 and Tier 2 must have separate permissions and separately classified data. Tier 2 secrets must never be returned to Tier 1 sessions, even if a user knows a URL or modifies a request.
- A person may have both tiers only through an explicitly approved privileged account/role; the ordinary Tier 1 session must not silently inherit Tier 2 privileges. Use a distinct privileged session or explicit elevation with fresh MFA.
- Do not expose Tier 2 capabilities to public customers until authorization, tenant isolation, encryption/key handling, audit, backup/restore, and negative access tests pass.
- This is an application security boundary, not a claim that Render or other hosting infrastructure is physically independent of its provider.

## Sensitive configuration file
Keep `scripts/generate_owner_secret_file.py` as a preparation utility. It currently creates PBKDF2-HMAC-SHA256 hashes and a session signing secret. The utility does not implement authentication, MFA, sessions, or recovery. Do not upload its output until the deployed authentication backend explicitly supports and validates its exact schema and PBKDF2 parameters. The longer-term password-storage design remains a maintained Argon2id implementation; before production use, either update the generator and schema to Argon2id or implement a carefully tested migration path. Never create owner credentials against an unsupported schema.

Render Secret Files are readable by the running service and are not an HSM or application-level encrypted vault. Restrict Render workspace membership and use separate owner identities. Never put bank passwords, card numbers, seed phrases, private keys, or customer secrets into a general-purpose admin vault. Use purpose-built payment-provider tokenization and narrowly scoped API credentials instead.

## Other sensitive values
Store provider API keys and database credentials as separate Render environment secrets or narrowly scoped secret files, not in source code, GitHub issues, logs, or customer records. Preserve least privilege and rotate credentials if exposure is suspected.

## Rollout and safety gates
1. Implement the complete account and owner-authentication data model using maintained Argon2id, secure server-side sessions, and schema validation.
2. Implement standard email/password login for registered users; keep public registration disabled until tenant and privacy protections are complete.
3. Implement optional user MFA enrollment (passkeys/WebAuthn and TOTP), recovery codes, and mandatory owner MFA/step-up checks.
4. Deploy the replacement behind fail-closed admin routes without enabling public registration.
5. Verify both owners can authenticate and an unapproved identity is denied; test session expiry/revocation, cookie flags, CSRF/origin protections, throttling, MFA replay, recovery-code reuse, and missing/corrupt configuration.
6. Remove Google OIDC and its dependency only after all replacement tests pass.
7. Re-run regression, CodeQL, dependency review, and public health/admin-boundary monitoring.

Do not enable public customer accounts, confidential client submissions, payment collection, or payouts as part of this authentication migration. Those remain separate security and launch gates.

## Current state
This document defines the target architecture and secret-file format. The existing deployed application still uses Google OIDC until the local-auth implementation is merged, deployed, and verified. Do not treat this redesign as active authentication yet.


## Main website login experience (corrected requirement)
The main GreenCo website uses a conventional email/username + password sign-in as the default entry point for registered users. Passkeys, hardware security keys, authenticator-app TOTP, and recovery codes are additional opt-in account-security methods, not mandatory barriers for every ordinary user. Users who enroll an additional factor must complete it at sign-in. GreenCo may require step-up MFA for owner/admin accounts and sensitive actions (account recovery, credential changes, confidential-data export, role changes, key management, database administration, and financial approvals), regardless of ordinary-user preferences.

Use role-based authorization after sign-in: ordinary customer, project collaborator, staff/operator, and owner/admin. A normal login must never grant administrator privileges. Owner/admin identities remain restricted to the two explicitly approved owners. Customer registration and customer account access remain disabled until tenant isolation, privacy, recovery, and data protections are implemented and tested.


## Financial data and payment boundary
All payments and funds movement are governed by the approved requirements in `PAYMENT_SECURITY_AND_FUNDS_FLOW.md`. Tier 1 customers may access only their own orders and receipts. Tier 2 privileged users control merchant settings, refunds, disputes, commission configuration, payout release, reconciliation, and payment secrets under mandatory MFA/step-up controls. Prefer provider-hosted checkout; do not store raw card data or bank credentials. Verify signed webhooks, enforce idempotency, reconcile an append-only ledger, and gate every live transfer/payout behind testing and explicit owner activation. Payment collection and payouts remain disabled until all documented launch gates pass.
