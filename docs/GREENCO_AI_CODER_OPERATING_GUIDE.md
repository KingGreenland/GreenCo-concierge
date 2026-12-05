# GreenCo AI Coder — Operating Guide

## Integration status
The GreenCo-owned Coder modules are cloned into the unified Concierge acceptance branch. Program Studio's existing owner-approved Python sandbox test now routes through the Coder verification stage. The existing Creator planning layer is included in the Program Studio generation response so the creation brief, plan, generated artifact and later verification remain connected.

The integration deliberately reuses the Concierge's existing Render Sandbox runner. It does not create a second sandbox service or bypass the existing owner authentication, same-origin checks, rate limits, artifact ownership, explicit per-run approval, cancellation, or deployment-disabled controls.

## What the Coder does
- Validates the generated Python artifact as a bounded proposal.
- Runs a conservative static Python AST security scan before execution.
- Rejects dependency changes until a separate version, license and lockfile review exists.
- Executes only the fixed `main.py` smoke-test entrypoint through the existing disposable Render microVM runner.
- Requires deny-all network policy, a sandbox ID, no provider API key in the guest, and deployment disabled before reporting isolated execution.
- Returns test/security/dependency evidence. Passing checks do not approve the artifact for production; independent human review remains required.

## Activation requirements
The existing Program Studio generation route still uses `model_gateway.py`, which requires:
- explicit `provider_processing_approved=true`;
- explicit `model_usage_cost_approved=true`;
- public, non-sensitive project context;
- protected provider credentials and `MODEL_USAGE_ENABLED=true`.

The existing Render sandbox runner requires the Render SDK, `RENDER_API_KEY`, `RENDER_WORKSPACE_ID`, an explicitly selected `RENDER_SANDBOX_GROUP_ID`, and `PROGRAM_SANDBOX_ENABLED=true`. These settings are not enabled or provisioned by this code change. The API key stays in the host environment and is never forwarded to the guest.

## Test boundaries
The integration tests use a deterministic mock provider and a mocked Render sandbox result. They verify the handoff, source validation, static scanning, callbacks, fail-closed behavior, and reporting. They do **not** prove that a live Render microVM has been provisioned or that a live model provider has generated code. A live end-to-end test requires the separate runtime configuration and explicit approvals above.

## Output and authority
The Coder does not write generated code into the repository, commit, push, merge, deploy, approve its own work, purchase services, move money, trade, or control equipment. A passing sandbox test means only that the artifact passed the configured test and static gates in the disposable environment. Human review and separate production release authorization remain mandatory.

## Standalone Coder provider
The independent Coder service also supports an injected OpenAI-compatible model adapter for structured multi-file proposals. That path is dormant until its provider endpoint and credentials are configured. Paid endpoints remain disabled by default and require an explicit positive cost ceiling. Repository context is sanitized for common secret patterns, but callers must still exclude secrets and customer-confidential data.
