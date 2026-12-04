# Provider-Neutral Model Gateway and Specialist Roles

## Purpose

The model gateway is the controlled boundary between GreenCo project workflows and an approved AI model provider. Business logic calls the GreenCo contract; provider-specific shims can be added without making project modules depend on one vendor.

The gateway currently includes four adapters: OpenAI Responses API, Anthropic Messages API, Google Gemini generateContent, and a generic GreenCo JSON contract for a vetted provider proxy. No provider is configured by default. The vendor adapters are based on current official API references: [OpenAI Responses API](https://developers.openai.com/api/reference/resources/responses/methods/create), [Anthropic Messages API](https://platform.claude.com/docs/en/api/messages/create), and [Gemini generateContent](https://ai.google.dev/api/generate-content).

## Owner-only environment configuration

All values are server environment variables/secrets, never browser inputs:

- \`MODEL_GATEWAY_ENABLED=true\`
- \`MODEL_PROVIDER_APPROVED=true\`
- \`MODEL_SPEND_APPROVED=true\`
- \`MODEL_PROVIDER\` — owner-selected provider identifier
- \`MODEL_ID\` — owner-selected model identifier
- \`MODEL_API_URL\` — HTTPS endpoint implementing the GreenCo JSON contract
- \`MODEL_API_KEY\` — secret bearer credential
- \`MODEL_ALLOWED_HOSTS\` — comma-separated exact host allowlist
- \`MODEL_DAILY_BUDGET_USD\` — owner-approved daily cap; hard maximum $300
- \`MODEL_MAX_REQUEST_USD\` — owner-approved per-request cap
- \`MODEL_INPUT_USD_PER_1M\` and \`MODEL_OUTPUT_USD_PER_1M\` — verified provider pricing in USD per one million tokens
- \`MODEL_MAX_INPUT_TOKENS\`, \`MODEL_MAX_OUTPUT_TOKENS\` and \`MODEL_TIMEOUT_SECONDS\` — bounded request limits

The gateway remains disabled unless all three approval flags are true, the provider/model/URL/key are configured, the URL is HTTPS, its exact host is allowlisted, pricing is supplied and positive budget caps are configured. IP-literal API endpoints and redirects are rejected. The $300 ceiling is a technical maximum, not spending authorization. GreenCo's standing rule remains no purchases or paid API use without explicit owner approval.

## Provider JSON contract

The gateway sends:

\`\`\`json
{
  "provider": "owner-configured-provider-id",
  "model": "owner-configured-model-id",
  "messages": [
    {"role": "system", "content": "GreenCo specialist instructions"},
    {"role": "user", "content": "Customer task and bounded project brief"}
  ],
  "max_output_tokens": 2000
}
\`\`\`

For the OpenAI adapter, set MODEL_API_URL to `https://api.openai.com/v1/responses` and allowlist `api.openai.com`. The adapter sets `store=false`, requests no tools and reads the assistant output text and token usage from the Responses API result. For Anthropic, set MODEL_API_URL to `https://api.anthropic.com/v1/messages` and allowlist `api.anthropic.com`; the adapter uses `x-api-key`, the owner-configurable `ANTHROPIC_VERSION` header (default `2026-10-21`), and the Messages API system/messages/usage fields. For Gemini, set MODEL_API_URL to `https://generativelanguage.googleapis.com/v1beta/models`, allowlist `generativelanguage.googleapis.com`, and set MODEL_ID to the model name; the adapter uses `x-goog-api-key`, maps system/user/assistant roles to systemInstruction/contents, requests no tools, and meters promptTokenCount plus candidatesTokenCount and thoughtsTokenCount. The custom_json adapter uses the GreenCo request/response contract below.

The custom_json endpoint must return:

\`\`\`json
{
  "output_text": "Model response",
  "usage": {
    "input_tokens": 120,
    "output_tokens": 240
  }
}
\`\`\`

Missing, malformed or out-of-range usage is rejected. Provider adapters for specific commercial APIs should be implemented as separate shims and verified against the selected provider's current official API documentation before activation.

## Cost and usage controls

- Before a provider call, the gateway reserves the worst-case configured input/output token cost against UTC-day global and per-member budget rows locked in PostgreSQL.
- The worst-case cost must fit within the per-request cap; both global and per-member daily caps must cover the reservation.
- Provider-reported usage is priced using the owner-configured rate card and settled into an append-only-per-request usage record.
- Reservation is released on failure; actual reported cost is recorded even if it exceeds the reservation, and the response is withheld in that case.
- The usage ledger stores member/project IDs, provider/model IDs, token counts, cost, latency and status. It does not store prompts or model outputs.
- This is a technical metering control, not a guarantee against provider-side billing errors. Verify provider invoices and configure alerts/limits at the provider account too.

## Member consent and specialist agents

A member must be signed in, own the project and grant versioned consent for the currently configured provider/model before a specialist request is sent. Consent is provider/model-specific; changing the provider or model requires fresh consent. Members can revoke consent.

The first specialist catalog contains requirements, research, architecture, software engineering, QA/security, media design, CAD/engineering planning, delivery and support roles. Their tool list is empty. They receive only the bounded project title/description/category/tags and the member's task. Attachments are not included.

Specialist output is a draft requiring customer review. It does not browse, execute code, read attachments, send messages, spend money, publish, deploy, operate CAD/plant systems or control machinery. Those capabilities require later tool-specific permissions and isolated environments.

## Current completion boundary

Implemented in draft Stage 3 branch:

- Provider-neutral configuration and generic HTTP contract adapter
- OpenAI Responses, Anthropic Messages and Gemini generateContent adapters with no tool requests
- Default-disabled owner/provider/spend approval gates
- Exact HTTPS host allowlist and redirect rejection
- Per-request and UTC-day budget reservation/settlement with PostgreSQL usage ledger
- No prompt/output retention in the usage ledger
- Provider/model-specific member consent and revocation
- Nine typed specialist roles with empty tool permissions
- Authenticated project-scoped status, consent and assist routes
- Customer-facing AI assistant panel on each project card

Not yet active:

- No provider credentials, provider approval or spend approval configured
- No live provider API adapter certification or external model calls
- No OCR, vision, CAD, web-search, code-execution or file-reading tools
- No sandbox, build pipeline, deployment, email sending or machine-control permission
- No paid usage, customer billing or production activation

The gateway is a secure integration foundation. It is not yet a fully functioning live AI agent until an owner-approved provider adapter, credentials, pricing, budget and privacy/legal review are configured.


## Consent revocation

Members can revoke any active project-assistance consent even while the owner has disabled the model gateway or changed provider configuration. The authenticated status endpoint reports whether a saved consent remains revocable, and the member UI exposes a separate revoke action. Revocation does not require provider availability and prevents future requests under the revoked consent.
