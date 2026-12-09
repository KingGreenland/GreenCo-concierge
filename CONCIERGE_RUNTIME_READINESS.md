# GreenCo Concierge runtime readiness

This document describes the isolated testing clone. It does not authorize production changes, paid upgrades, payments, or automatic deployment.

## Implemented in the candidate branch

- Member-authenticated AI Concierge chat at `/concierge-chat` and `POST /api/member/concierge/chat`.
- Per-request external-processing and model-cost consent; only public, non-sensitive messages are accepted.
- Recent chat context is sent only with the current request and is not stored by the chat page.
- Member-scoped task creation, listing, and status updates at `/api/member/tasks`.
- Durable, minimized coding-agent learning signals and evolution proposals in PostgreSQL.
- Owner-authenticated learning writes and proposal review; protected areas remain blocked.
- Program Creation and Fix Coding modules remain distinct; the repair review handoff can be sent to Program Creation AI for a replacement artifact and then machine validation.
- Render Sandbox runner defaults to deny-all network egress and can use Render's default sandbox group when no explicit group is selected.
- Health/status capability flags are computed from connected dependencies rather than claiming unavailable features are active.

## Required Render connections

The candidate `render.yaml` references the existing `greenco-concierge-db` PostgreSQL resource through Render's private `connectionString` and sets it as `DATABASE_URL`. The service and database are in Ohio. The database's public IP allowlist remains closed; the app uses Render's private network.

The Render Blueprint sync is intentionally configured with automatic sync disabled. Review and approve the planned service configuration before it is applied.

## AI provider activation

The AI chat and source-generation routes require these protected service environment variables:

- `OPENAI_API_KEY`: provider secret, never store in source control.
- `OPENAI_MODEL`: the model identifier selected by the owner.
- `MODEL_USAGE_ENABLED=true`: only after the owner has explicitly accepted usage costs.

No provider key is included in this repository. No usage is enabled by this code change. Every chat request must separately carry explicit external-processing and cost consent.

## Isolated execution activation

The Render Sandbox runner requires:

- `RENDER_API_KEY`: protected Render API credential.
- `RENDER_WORKSPACE_ID`: the authorized workspace ID.
- `PROGRAM_SANDBOX_ENABLED=true`: explicit owner enablement.
- `RENDER_SANDBOX_GROUP_ID`: optional; when omitted, Render's default sandbox group is used.

The guest receives no Render API key. Each sandbox is created with deny-all network egress, a bounded runtime and command timeout, and a termination attempt. A test run still requires separate member approval. Sandbox usage may incur charges; do not enable it until the owner approves the cost.

## Release boundaries

- No automatic merge, pull request creation, production deployment, payment collection, payout, purchasing, or permission changes.
- Code generation is not code execution. Generated source must pass isolated tests and human review.
- The video application remains a separate program and is not merged into the Concierge.
- These changes target only `feature/concierge-evolution-coordinator` and the Render testing clone.
