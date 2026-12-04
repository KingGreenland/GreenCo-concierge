# GreenCo Concierge AI Handoff and Runtime

## Member endpoints

- `POST /api/member/concierge/chat` — requires a signed-in member, same-origin request, explicit per-message external-processing consent, explicit per-message usage-cost consent, and public/non-sensitive content. Conversation history is bounded and not stored by the model gateway.
- `POST /api/member/concierge/handoff` — requires a signed-in member, same-origin request, and rate limit. It dispatches to local specialist modules without sending content to an external model provider:
  - `program_plan` → Program Creation AI creates a staged plan.
  - `code_review` → Fix Coding AI returns deterministic source-review findings.
  - `repair_plan` → Fix Coding AI reviews source, then Program Creation AI prepares a repair plan from the findings.

The member page is `/concierge-chat`. It includes the personal task list, external-chat consent controls, and a specialist handoff form. The chat consent checkboxes reset after every submission so approval is not silently carried forward to another message.

## Safety boundaries

- The specialist handoff creates plans and findings only. It does not write source files, execute code, change permissions, access other accounts, spend money, merge, or deploy.
- External model calls require both consent flags on every request and require `data_sensitivity=public`.
- The model gateway uses HTTPS, bounded requests/responses, a bounded timeout, and `store=false`.
- Generated source is not trusted until tested. Sandbox execution is separately disabled by default and requires explicit owner configuration.
- Production services and payment rails are not enabled by this change.

## Runtime configuration

The testing Render service uses the existing free PostgreSQL resource through `DATABASE_URL` (Render Blueprint reference), with the health check path `/health`. Durable learning signals and improvement proposals are stored in PostgreSQL when the connection is available; the service fails closed rather than claiming a durable write when configured storage is unavailable.

The following secrets/configuration are intentionally not fabricated or enabled:

| Variable | Purpose | Current policy |
| --- | --- | --- |
| `OPENAI_API_KEY` | External model provider credential | Owner must add it through Render Environment |
| `OPENAI_MODEL` | Approved model identifier | Owner must choose it |
| `MODEL_USAGE_ENABLED` | Enables provider usage | Set to `false` until owner approves costs |
| `RENDER_API_KEY` | Render sandbox API credential | Owner must add it through Render Environment |
| `RENDER_WORKSPACE_ID` | Render workspace for sandbox creation | Configured on the test service |
| `PROGRAM_SANDBOX_ENABLED` | Enables disposable code execution | Set to `false` until sandbox credentials and policy are verified |

Do not paste provider secrets into source files, pull requests, or chat. Add them only through the Render service's Environment page. Do not enable usage or sandbox execution until the owner has reviewed the relevant costs and access permissions.

## Verification

Regression coverage is in:
- `tests/test_concierge_ai_bridge.py`
- `tests/test_model_gateway_and_sandbox.py`
- `tests/test_self_improvement.py`
- `browser_tests/test_browser_smoke.py`

CI must pass on the current clone branch before the latest revision is deployed to the test service. Production deployment remains separate and disabled.
