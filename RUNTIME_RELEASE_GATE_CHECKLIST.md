# Runtime release gate checklist

This checklist applies to the supervised program-generation, artifact delivery, sandbox, malware scanning, and operations work.

## Code and automated checks

- [ ] Regression suite passes on the exact release commit.
- [ ] Browser smoke suite passes on the exact release commit.
- [ ] CodeQL passes on the exact release commit.
- [ ] Generated source is never executed in the web process.
- [ ] Artifact ownership, expiry, filename validation and SHA-256 integrity checks pass.
- [ ] Model usage is disabled unless the owner configures credentials and sets `MODEL_USAGE_ENABLED=true`.
- [ ] Sandbox execution is disabled unless the owner configures the Render SDK credentials and sets `PROGRAM_SANDBOX_ENABLED=true`.
- [ ] Sandbox uses deny-all egress, sends no Render API key to the guest, bounds execution/output, and confirms termination.
- [ ] Program Studio asynchronous run creation, owner-scoped status polling, cancellation during execution, persisted cancelled state and sandbox termination cleanup pass on the exact candidate SHA.
- [ ] Evidence uploads remain fail-closed when ClamAV is not configured or reachable.

## External configuration and live verification

- [ ] Render service health-check path is set to `/health`.
- [ ] Production `/health`, `/api/status`, homepage and authenticated workflows are verified after an approved deploy.
- [ ] Render Postgres automatic snapshot availability and retention are verified in Dashboard.
- [ ] A manual encrypted backup is exported to durable storage and its integrity verified.
- [ ] A restore is tested against a separate non-production database.
- [ ] ClamAV daemon is provisioned on private networking and clean/infected/unavailable cases are tested live.
- [ ] OpenAI provider connectivity is tested after owner-approved API credentials and usage budget are configured.
- [ ] Render Sandbox is run only after cost approval; actual cleanup is confirmed.
- [ ] Stripe Connect, signed webhooks, application-fee collection, refunds, reconciliation and payouts are tested in Stripe test mode.
- [ ] Legal terms, privacy notices, tax handling, customer agreements and creator rights are approved before live payment activation.

## Safety and deployment

- [ ] No secrets are committed to Git.
- [ ] No customer confidential or regulated data is sent to an external model without approved data handling.
- [ ] No generated code is automatically deployed.
- [ ] No live payment, trading, purchase, production deployment or machine-control action occurs without separate authorization.
- [ ] Integration branch is reviewed before merging into the main development branch.
- [ ] Production deployment is separately approved and verified.

**Current checkpoint:** Code changes are staged in the runtime integration branch. External credentials, billable service approval, Render Dashboard changes, ClamAV provisioning, Stripe activation, production backup/restore and production deployment are not complete. A checked box must be backed by a test or verified operational result; source code alone is not evidence.
