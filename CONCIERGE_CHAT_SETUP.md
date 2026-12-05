# GreenCo Concierge Chat — setup and activation

## What this build provides

- A direct browser chat at `/chat`.
- Natural-language messages sent to an OpenAI-compatible Chat Completions endpoint.
- A separate random, HttpOnly, Secure browser-session cookie for each anonymous browser session.
- Conversation messages stored in PostgreSQL by a SHA-256 hash of the session token; raw session tokens are not stored.
- Up to 12 recent messages supplied as conversational context and up to 40 restored in the browser view.
- Automatic deletion of chat rows older than 30 days when the chat store is initialized.
- Per-IP throttling of 12 messages per minute.
- Optional browser speech-to-text where the browser exposes Web Speech recognition, plus optional spoken replies using browser speech synthesis.
- A fail-closed feature flag: model calls remain disabled unless `CHAT_ENABLED=true`.

This is the first conversational layer. It is not yet a multi-agent coordinator, tool-using autonomous agent, customer-account system, or a replacement for the owner/admin authentication system. Anonymous browser sessions are not proof of a person's identity. Do not use this chat for secrets, payment data, or confidential intellectual property.

## Required Render environment configuration

Configure these values privately on the isolated test service first:

| Variable | Value |
|---|---|
| `DATABASE_URL` | Existing Render PostgreSQL **internal** connection URL |
| `OPENAI_API_KEY` | Secret API key from the selected model provider |
| `OPENAI_MODEL` | Optional; defaults to `gpt-4.1-mini` |
| `OPENAI_BASE_URL` | Optional; defaults to `https://api.openai.com/v1/chat/completions` |
| `CHAT_ENABLED` | `true` only after the provider credential, database, privacy review and usage limits are approved |

Never commit provider credentials to GitHub or paste them into the chat interface. Do not enable this on the production service until the isolated deployment has been tested and the owner approves promotion. Provider API usage can incur charges; confirm provider pricing and configure provider-side usage limits before activation. No new purchase or paid service is authorized by this code change.

## Routes

- `GET /chat` — creates a browser session and serves the chat UI.
- `GET /api/chat/status` — reports readiness booleans only.
- `GET /api/chat/history` — returns messages for the current browser session.
- `POST /api/chat` — sends a message to the configured model and persists the exchange.
- `/api/status` — reports separate chat interface, enablement and provider-configuration flags.

## Voice support

The microphone button uses the browser's Web Speech API only when available. Support varies by browser and operating system; some iPhone Safari versions do not expose speech recognition. The speaker button uses browser speech synthesis. Text chat remains available if either voice feature is unsupported. This does not yet provide a native real-time audio conversation or low-latency streaming voice.

## Test checklist

1. Verify `/chat` serves successfully over HTTPS and sets an HttpOnly, Secure, SameSite=Lax cookie.
2. Verify no model call occurs while `CHAT_ENABLED` is false or the provider key is absent.
3. Verify a valid message returns an assistant response.
4. Verify the same browser session restores its own history after refresh.
5. Verify a second browser session cannot read the first session's history.
6. Verify malformed input, cross-origin requests, provider errors and rate limits fail safely.
7. Verify old chat rows are removed after 30 days.
8. Confirm provider usage limits before public activation.

## Remaining work before production

- Owner identity and account-based access; current anonymous session cookies are browser-local pseudonymous sessions.
- Explicit privacy notice and user controls for deleting/exporting chat history.
- Provider-side budget alerts/hard limits and durable usage metering.
- Streaming responses, robust retry/idempotency and broader automated HTTP integration tests.
- Real-time voice transport, if required, with explicit microphone permission and a supported speech service.
- Tool permissions and auditable module routing. No tools or GreenCo production systems are connected to this first chat build.
