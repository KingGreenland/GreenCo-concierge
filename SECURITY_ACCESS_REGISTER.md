# GreenCo Development Recovery Access Register

**Record created:** 2026-12-07 (UTC date)
**Scope:** Development branch only
**Related implementation:** Break-Glass Recovery
**Repository:** KingGreenland/GreenCo-concierge
**Branch:** feature/connection-checker-live-feed
**Pull request:** #140 — https://github.com/KingGreenland/GreenCo-concierge/pull/140
**Implementation reference commit:** ac31c3555db61faba33b8e7542b1e96713dd620d

## Credential inventory

| Item | Safe reference | Current state |
|---|---|---|
| Environment variable name | BREAK_GLASS_RECOVERY_SECRET | Defined in code; not configured |
| Credential value | Never store in Git, job logs, issues, or chat | Not generated; not present in repository |
| Minimum secret length | 48 characters of high-entropy random data | Policy |
| Token lifetime | Maximum 900 seconds; use 300 seconds or less operationally | Enforced by module |
| Token signing | HMAC-SHA256 | Implemented |
| Allowed scopes | diagnostics; recovery_manifest | Enforced allowlist |
| Token replay protection | PostgreSQL unique token_jti audit record | Implemented; live DB behavior not yet tested |
| Revocation | Remove/rotate BREAK_GLASS_RECOVERY_SECRET in development service secret settings | Procedure documented |
| Normal admin authentication | Existing Google OIDC owner session | Unchanged |

## Where access information is kept

- Source code and non-secret recovery instructions: this repository, in BREAK_GLASS_RECOVERY.md and break_glass_recovery.py.
- Secret value: only in the development hosting provider's encrypted secret/environment-variable store, once an owner creates and configures it.
- GitHub access: owner's authenticated GitHub account and approved repository permissions.
- Hosting access: owner's authenticated hosting-provider account and control-plane permissions.
- Database access: the hosting provider's private service-to-database connection; do not copy database URLs or passwords into this register.

## Lost-access recovery references

1. Repository: https://github.com/KingGreenland/GreenCo-concierge
2. Development branch: feature/connection-checker-live-feed
3. PR: https://github.com/KingGreenland/GreenCo-concierge/pull/140
4. Recovery runbook: BREAK_GLASS_RECOVERY.md
5. Recovery module: break_glass_recovery.py
6. Recovery tests: tests/test_break_glass_recovery.py

If the web application is offline, use the owner's authenticated GitHub and hosting-provider control-plane accounts. The application recovery endpoint cannot run while its process is down and does not grant GitHub or hosting-provider access.

## Prohibited logging and storage

Never put passwords, API keys, bearer tokens, signing secrets, OAuth refresh tokens, database URLs, private keys, recovery codes, or full Authorization headers in Git commits, GitHub Actions logs, issue comments, pull requests, chat transcripts, or diagnostic output. Logs may record credential *metadata* only: secret name, configured/not-configured state, rotation date, responsible owner, and last successful test timestamp. Do not log secret values or hashes.

## Activation record

- Secret generated: NO
- Secret configured in development host: NO
- Recovery endpoint activated: NO
- Live endpoint test: NOT RUN
- PostgreSQL audit table verified on live database: NO
- Production changes: NONE

Update this record only when a real configuration or test occurs. Record dates and outcomes, never secret values.
