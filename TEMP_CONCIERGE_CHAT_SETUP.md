# Temporary development concierge chat setup

This app is for the isolated `greenco-concierge-evolution-test` service only.

## App address after deployment

`https://greenco-concierge-evolution-test.onrender.com/temporary-concierge`

## Required private Render environment variables

On the existing development clone service, add:

- `TEMP_CONCIERGE_CHAT_ENABLED=true`
- `TEMP_CONCIERGE_CHAT_TOKEN=<a randomly generated secret of at least 32 characters>`

Generate the token in a password manager or another trusted local random-secret generator. Do not paste it into GitHub, source code, a support ticket, or a ChatGPT message. Keep it private. Anyone who obtains it can use the temporary chat endpoint while it is enabled.

To turn the temporary app off, set `TEMP_CONCIERGE_CHAT_ENABLED=false` or remove the token. The page and API then fail closed.

## Deployment

The development Render service has automatic deployment disabled. After the code checks pass and the two environment variables are configured privately, deploy the latest commit of `feature/concierge-evolution-coordinator` to the existing development clone service only. Do not deploy to the commercial service.

## Model-provider gate

The chat calls the clone's existing `model_gateway.generate_concierge_reply` function. It does not add or configure a provider credential and does not turn on `MODEL_USAGE_ENABLED`. Each message requires explicit in-app approval for external processing, any provider usage cost, and confirmation that the message/context is public and non-sensitive. If the provider is not configured and enabled, the app will report that it cannot produce a live model reply.

## Boundaries

- Temporary chat access is not a member login or administrator login.
- It exposes only the conversational endpoint; it does not grant admin API, customer records, project files, payment, deployment, code execution, or system-control access.
- Messages are not persisted by this app. The browser holds only the current tab's short rolling context.
- Requests require same-origin HTTPS, a constant-time checked bearer token, and an IP rate limit.
- The master coordinator assignment is attempted with no member identity; if no eligible coordinator is available, the master reply path may still run if the model gateway is configured.
- The temporary token is a bridge for development testing, not production authentication. Rotate or disable it after testing.
