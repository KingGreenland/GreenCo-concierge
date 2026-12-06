# Temporary development concierge chat setup

This is for the isolated `greenco-concierge-evolution-test` service only.

## App address after deployment

`https://greenco-concierge-evolution-test.onrender.com/temporary-concierge`

## Development access switch

Set this private Render environment variable on the development clone only:

- `TEMP_CONCIERGE_CHAT_ENABLED=true`

The temporary chat then opens without a member account, owner login, or bearer token. Set it to `false` (or remove it) to disable the page and its API.

**Exposure warning:** the Render URL is internet-reachable. Token-free mode means anyone who knows or discovers the URL can reach the chat endpoint while enabled. Use only for a short, supervised development window. Never enable this flag on production. Same-origin HTTPS checks and per-IP rate limiting remain active; this is not a private network boundary.

## Model-provider and cost controls

The chat calls the clone's existing `model_gateway.generate_concierge_reply`. It does not add provider credentials or enable model usage. The UI still requires explicit approval for external provider processing, any usage charges, and confirmation that the submitted content is public and non-sensitive. If the model provider is not configured and enabled, the UI can open but cannot generate a live model reply.

## Boundaries

- This is a temporary development chat, not owner authentication.
- It exposes only the conversation endpoint, not admin APIs, customer records, project files, payments, deployments, code execution, or system-control endpoints.
- Messages are not persisted by this app; short context stays in the browser tab.
- Disable the flag after testing. Do not use this mode for customer or confidential data.
