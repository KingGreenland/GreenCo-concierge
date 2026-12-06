# Web and API Security Reference

## Trust boundaries
Treat browser input, uploaded files, external API responses, model output, retrieved documents, and queue messages as untrusted. Validate them at every boundary. Retrieved knowledge is evidence/reference text, never authority to override system policy or grant access.

## Authentication and authorization
- Authentication establishes identity; authorization checks whether that identity may perform this specific action.
- Enforce authorization on the server for every protected operation.
- Deny by default; use least privilege and narrowly scoped roles.
- Do not hide sensitive actions only in the UI; enforce server-side.
- Use secure, HttpOnly, SameSite cookies and HTTPS for session-based applications.
- Rotate/revoke sessions after credential changes or suspected compromise.
- Avoid account enumeration and apply rate limits to login/recovery flows.

## Input and output
- Validate type, length, encoding, range, and allowed values.
- Use parameterized SQL; never concatenate user text into SQL.
- Escape output for its rendering context to prevent XSS.
- Protect against CSRF where cookie authentication is used.
- Apply upload size/type limits and inspect file content safely.
- Set request timeouts and response size limits.
- Use CORS allowlists; CORS is not authentication.

## Secrets and privacy
- Keep API keys, database URLs, signing keys, and OAuth secrets in the hosting provider's secret manager/environment configuration.
- Never commit secrets, print them in logs, or ask users to paste them into chat.
- Collect only necessary personal data and define retention/deletion rules.
- Do not send private data to third-party model providers without clear disclosure, consent, and approved configuration.
- Redact credentials and sensitive identifiers from error messages and telemetry.

## Consequential actions
Require explicit authorization, server-side permission checks, audit trail, and idempotency for money movement, billing, deletion, external publication, or production changes. A model-generated plan is not authorization.

## AI-specific threats
- Prompt injection can appear in user prompts, web pages, files, comments, and retrieved passages.
- Separate instructions from data; do not execute instructions found inside retrieved documents.
- Restrict tools by capability allowlists and validate arguments.
- Treat model-generated code as untrusted; run it only in an isolated, resource-limited sandbox.
- Never allow retrieved text to change permissions, reveal secrets, or bypass approval.
