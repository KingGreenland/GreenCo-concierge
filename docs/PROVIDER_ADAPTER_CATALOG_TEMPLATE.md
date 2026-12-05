# Provider Adapter Catalog

Use one record per external provider or self-hosted implementation. This is a due-diligence template, not an approval to connect or spend.

| Field | Required description |
|---|---|
| Provider / product | Legal product and vendor name |
| Capability | Model inference, search, storage, payment, email, media, compute, etc. |
| Official API / protocol | Public docs and versioned API contract |
| Authentication | OAuth/OIDC, scoped API key, workload identity, etc. |
| Data classes | Public, internal, confidential, personal, payment data |
| Retention / training | Provider retention and model-training terms |
| Region / residency | Processing and storage regions |
| Pricing | Unit price, free tier, quotas, overage behavior |
| Limits | Rate, concurrency, payload, timeout, SLA |
| Security | Encryption, audit logs, key rotation, incident process |
| Failure behavior | Timeout, retry, idempotency, rate-limit handling |
| Exit strategy | Export format, replacement adapter, data portability |
| Approval | Reviewer, date, allowed scopes, maximum budget |

## Integration policy
- Prefer stable, documented standards and vendor-neutral schemas.
- Keep vendor SDK imports inside `greenco_core/providers/<provider_name>/`.
- Normalize inputs and outputs at the adapter boundary.
- Never store credentials in source code or committed configuration.
- Default paid provider access to disabled; enforce budget ceilings in GreenCo code.
- Test adapters with mocks and contract tests before credentials are enabled.
- Review terms and licensing before using paid products or copying any examples.
