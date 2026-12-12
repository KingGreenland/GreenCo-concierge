# Clone full-audit acceptance candidate

This verification branch is based on feature/clone-gate-audit-register-2026-12-11 after the gate-authority, chat-routing, Librarian HTML extraction and CI-trigger corrections.

Request exact-head acceptance:
- Python compile and full unittest discovery
- CodeQL
- Browser smoke tests
- Disposable PostgreSQL acceptance
- Disposable member acceptance

All database activity in these workflows uses ephemeral GitHub Actions PostgreSQL services and synthetic test data. No hosted database or Matrix is accessed.

No deployment, Render change, Master/main/production change, migration to hosted infrastructure, secret retrieval/change, paid provider call, physical gate actuation, or public launch is authorized.

Source/CI results do not establish live OAuth, real owner-program handler registration, durable hosted state, Matrix readiness, trusted ingress, physical mapping, hardware feedback, or commissioning.
