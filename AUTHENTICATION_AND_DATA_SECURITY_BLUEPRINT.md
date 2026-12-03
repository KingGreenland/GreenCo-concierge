# GreenCo authentication, MFA, and secure data-storage blueprint

Status: researched target design. This document is not proof that these controls are already deployed. Current application authentication remains Google OIDC until the replacement is implemented and verified. Do not enable public customer accounts, confidential intake, or payments as part of this work.

## 1. Design principles

- GreenCo controls its own application authorization and owner allowlist; no Google OAuth or Firebase dependency.
- Use standards-based cryptographic authentication, not a home-grown OTP or encryption protocol.
- Require two independent factors for owner access. Prefer phishing-resistant public-key authentication.
- Store the minimum sensitive data possible. Never store card numbers, bank login credentials, private-key seed phrases, or payment-provider secrets in customer records.
- Separate identity/authentication data, business records, encrypted confidential payloads, and cryptographic keys.
- Fail closed when security configuration, MFA verification, or key material is unavailable.
- Keep human approval for account recovery, privileged changes, and financial actions.


## 1A. Two-tier security and access model

### Tier 1 — Common-use
The ordinary customer tier uses the researched common-use security baseline and a conventional email/username + password login. Passkeys/security keys and authenticator-app MFA are optional additional protections for ordinary users; once enrolled, the factor is required at subsequent sign-ins. Tier 1 access is limited to public/common-use concierge functions and the user's own authorized workspace.

### Tier 2 — Protected business and secrets
The privileged tier protects business operations, owner/admin functions, confidential business information, intellectual property, financial controls, infrastructure controls, API credentials, database credentials, encryption keys, and other secrets. Tier 2 requires an explicitly approved privileged identity and role, mandatory phishing-resistant MFA where feasible, controlled recovery, and step-up authentication for sensitive operations. TOTP may be a restricted fallback but must not create a password-only downgrade.

### Mandatory separation
- Authentication establishes identity; authorization separately determines which tier and resources that identity may access.
- Tier 1 login never grants Tier 2 access. A person needing both must explicitly elevate through a distinct privileged session or fresh MFA challenge.
- Enforce tier boundaries server-side on every request, API, database query, file retrieval, and background job. UI hiding is not a security control.
- Keep Tier 2 secrets out of Tier 1 responses, APIs, customer records, and logs. Use separate permissions, least-privilege database roles, application-level encryption for restricted payloads, protected key handling, and audit trails.
- Test direct URL/API access, altered role claims, cross-tenant reads, export attempts, and session confusion to prove Tier 1 cannot reach Tier 2.
- Do not open Tier 2 capabilities or customer access to restricted records until authorization, encryption/key management, audit, backup/restore, and negative tests pass.

## 1B. Financial and payment security

The approved payment security requirements are specified in `PAYMENT_SECURITY_AND_FUNDS_FLOW.md`. Apply the Tier 1/Tier 2 boundary to customer payment views and privileged financial operations. Keep card entry with a validated payment provider, do not store raw card or bank credentials, validate signed webhooks, enforce idempotency, reconcile an append-only ledger, and require strong privileged authentication and explicit approval for payouts and sensitive financial changes. The 5% commission basis must be contractually and legally defined before activation. Live payment collection, commission deductions, transfers, and payouts remain disabled until all launch gates are tested and explicitly authorized.

## 2. Owner login and two-step verification

### Primary method: WebAuthn/FIDO2 passkeys or hardware security keys
- Register a separate credential for each of the two approved owners.
- Verify relying-party ID and exact GreenCo origin; validate challenge, origin, RP ID hash, signature, credential status, and user presence/verification.
- Prefer hardware security keys or platform passkeys protected by device PIN/biometric. The biometric stays on the user's device; GreenCo receives a cryptographic assertion, not a fingerprint/face scan.
- Require user verification for privileged admin actions.
- Register at least two independent authenticators per owner where feasible (e.g. primary device passkey plus separate hardware key) to reduce lockout risk.
- Never accept a passkey assertion from an untrusted origin or reuse a challenge.

### Fallback: TOTP authenticator application
- Offer TOTP (RFC 6238) as a separately enrolled fallback, not a code sent by email.
- Encrypt each TOTP shared secret at rest using the application data-encryption key; never log or return it after enrollment.
- Show the QR/enrollment secret once, require a valid first code to activate, and rate-limit verification.
- Use a narrow time window, one-time-step replay prevention, and constant-time comparison.
- TOTP is not phishing-resistant; passkeys remain preferred.

### Recovery
- Generate high-entropy, single-use recovery codes once during enrollment.
- Store only a one-way hash of each recovery code; atomically mark a code used when redeemed.
- Require a second independent verification and owner review for authenticator replacement or account recovery. Notify both owners of recovery and credential changes.
- Do not use SMS, voice calls, or email links as a substitute for MFA. Email may be a notification channel only.
- Recovery must not silently downgrade an account to password-only access.

### Password policy
If a password is retained as an additional factor, use a maintained password-hashing implementation with Argon2id (OWASP baseline: 19 MiB memory, 2 iterations, parallelism 1, tuned upward after performance testing). Use unique random salts and allow long passwords/passphrases. Do not use plain SHA-256 for password storage. Keep password verification separate from passkey/TOTP verification.

## 3. Sessions and privileged actions

- Use server-generated random opaque session IDs (at least 128 bits of entropy), stored server-side as a one-way verifier, not a self-contained long-lived authorization token.
- Cookie: `__Host-greenco_session`; Secure, HttpOnly, SameSite=Strict, Path=/, no Domain.
- Rotate the session ID after authentication and privilege elevation. Enforce server-side idle and absolute expiry, logout revocation, and global owner session revocation.
- Require re-authentication with MFA for credential changes, recovery, export/download of sensitive records, user/role changes, key rotation, database administration, and financial approvals.
- Use CSRF tokens and Origin/Referer validation on state-changing browser requests; SameSite is defense-in-depth, not a CSRF replacement.
- Apply account- and network-level throttling, progressive delay, anomaly alerts, and generic failure messages. Avoid permanent lockouts that enable denial-of-service.
- Audit security events without recording passwords, OTPs, recovery codes, session tokens, or secret values.

## 4. Secure database architecture

### Data classification and minimization
Classify fields as public, internal, confidential, or restricted. Collect only data required for a stated workflow. Define retention and deletion for each class. Keep authentication factors and session records in separate tables from customer/project data.

### Encryption at rest
- Require TLS for all database connections and verify certificates.
- Use provider-managed disk/database encryption where available, but do not treat it as a substitute for application-level protection of highly confidential fields.
- Encrypt selected confidential payload fields in the application using authenticated encryption (AES-256-GCM via a maintained cryptographic library; unique nonce per encryption; store algorithm/version, key ID, nonce, ciphertext and authentication tag).
- Use envelope encryption: a random data-encryption key (DEK) encrypts payloads; a separately held key-encryption key (KEK) wraps DEKs. Keep KEK outside the database and separate from database backups.
- Do not store the KEK in the same database as ciphertext. Render Secret Files are plaintext files available to the running service, not an HSM or encrypted vault. Their exposure is limited by service/workspace access, so document this as a deployment limitation.
- Plan key rotation, versioning, backup/recovery, and re-encryption before enabling field-level encryption. Loss of the only KEK can make data unrecoverable.

### Database access controls
- Create separate production, staging, and migration roles. Runtime app role must not own the database or have superuser/DDL privileges.
- Grant only the exact table/column operations needed. Use a separate migration role for schema changes.
- Apply row-level security or tenant scoping before customer workspaces are enabled; test cross-tenant access denial.
- Restrict network access to the application service only. Keep database external IP allowlists closed unless there is a narrowly justified need.
- Use parameterized queries, input validation, output encoding, and bounded query timeouts.
- Never return database errors, SQL, connection strings, or secrets to clients.

### Backups and audit
- Automate encrypted backups with restricted access and defined retention.
- Keep backup decryption keys separate from backup data. Test restoration on a schedule and document RPO/RTO.
- Use append-only security/audit events with actor, action, target, timestamp, outcome, and correlation ID. Protect logs from tampering and exclude secret material.
- Alert on repeated failed logins, MFA resets, unusual exports, privilege changes, secret access failures, database permission changes, and backup failures.

## 5. Operational controls

- Keep dependencies patched; run automated dependency and static-analysis checks.
- Add security headers, HTTPS/HSTS, CSRF protection, content-security policy, and strict cache controls on private responses.
- Use a shared/distributed rate limiter before scaling beyond one instance.
- Separate admin and public surfaces; do not expose database or secret-file paths through HTTP.
- Use least-privilege Render workspace membership and GitHub access. Protect main branch and require review for security-sensitive changes.
- Run periodic access reviews and remove stale credentials promptly.
- Document incident response: revoke sessions, disable affected authenticator, rotate keys/secrets, preserve audit evidence, restore clean backup if needed.

## 6. Recommended implementation order

1. Build owner account model and WebAuthn/passkey enrollment/verification using a maintained library.
2. Add TOTP fallback, hashed one-time recovery codes, recovery notifications, and secure owner-reviewed recovery.
3. Add opaque server-side sessions, CSRF/origin checks, reauthentication for sensitive actions, throttling, and security audit events.
4. Remove Google OIDC only after all replacement tests pass; keep admin APIs closed during migration.
5. Create separate least-privilege database roles and validate network/TLS settings.
6. Implement field-level envelope encryption for explicitly classified confidential fields, with key backup and rotation procedures.
7. Configure encrypted backups and prove restore works.
8. Run negative tests: unapproved owner, wrong origin, replayed challenge/TOTP, reused recovery code, expired/revoked session, CSRF, rate-limit exhaustion, cross-tenant query, missing key, corrupted ciphertext, backup restore.
9. Re-run regression, CodeQL, dependency review, and public monitoring before any launch.

## 7. Current known gaps to close

- Current live login still depends on Google OIDC; no independent owner MFA is live yet.
- The owner-secret generator is retained as a preparation utility. Its current output uses PBKDF2 and must not be uploaded or activated until the deployed verifier explicitly supports and tests that schema. Before production owner credential creation, either update the generator to Argon2id or establish a tested migration path. The generator alone is not an authentication system.
- Current PostgreSQL application layer uses one DATABASE_URL and does not yet demonstrate a least-privilege runtime role.
- Field-level encryption, separate KEK management, backup encryption/restore testing, and data-classification enforcement are not yet implemented.
- Current Render Secret Files are plaintext at runtime. They reduce accidental source-control exposure but are not an independent HSM/KMS.
- Customer intake, account registration, and payments must remain disabled until relevant security gates are verified.


## Main website sign-in and optional security layers
The default website sign-in is conventional email/username + password. MFA options are offered as additional account protections that users can enroll in after creating an account; they are not mandatory for every ordinary user. Once enrolled, the chosen factor is required at subsequent sign-ins. Offer passkeys/security keys and TOTP authenticator apps, with single-use recovery codes. Do not use email or SMS codes as a substitute for MFA.

Apply role-based access independently of authentication: customer, collaborator, staff/operator, and owner/admin. A successful ordinary login never grants admin rights. Keep the two owner accounts on mandatory phishing-resistant MFA where feasible, and require step-up MFA for sensitive operations even when MFA is optional for ordinary users. Customer accounts must not be opened until tenant isolation, secure recovery, privacy/retention, database permissions, encryption and backup restoration have passed tests.
