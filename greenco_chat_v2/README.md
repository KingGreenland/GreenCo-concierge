# GreenCo Chat — original standalone implementation

This service is newly written for GreenCo Global and uses only the Python standard library. No third-party chat framework or copied chat application is required. GreenCo can choose its own terms for this original source. AI-model, hosting, and any separately added components retain their own provider terms.

## Run locally
```sh
CHAT_COOKIE_SECURE=false python server.py
```
Open http://localhost:10000/chat.

## Render
Build command: `python -m compileall -q .`
Start command: `python server.py`

Set privately in Render:
- `CHAT_COOKIE_SECURE=true`
- `CHAT_ENABLED=false` until provider limits and owner approval are set
- `CHAT_PROVIDER_KEY` — secret credential
- `CHAT_PROVIDER_URL` — HTTPS Chat Completions-compatible endpoint
- `CHAT_MODEL` — provider-supported model
- `CHAT_DB_PATH` — persistent disk path, e.g. `/var/data/greenco-chat.sqlite3`

Do not put credentials in Git or in chat. SQLite requires a persistent disk for durable history. Multi-instance deployment requires shared PostgreSQL storage and shared rate limiting.

## Routes
- GET /chat — chat UI and opaque browser session
- GET /health — liveness
- GET /api/chat/status — readiness flags
- GET /api/chat/history — current session history
- POST /api/chat — submit message
- POST /api/chat/clear — delete current session history

## Boundaries
Anonymous browser sessions are not owner identity. The service has no tools, web search, code execution, project access, billing, payment processing, agent orchestration, streaming, or real-time voice. The per-process rate limiter is not an edge security system. A healthy server does not mean the AI provider is connected. Provider usage may cost money; configure provider-side spending limits before enabling.
