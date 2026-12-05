# Secure Website Creation and Modern Web Design
**Domain:** Web design, frontend engineering, accessibility and application security
**Status:** Curated engineering guide; verify current standards and browser support at implementation.

## Planning and modern presentation
Start with user tasks and content structure, not decoration. Define audience, information architecture, page hierarchy, navigation, content model, responsive breakpoints, design tokens and reusable components. Design explicit loading, empty, error, success, offline and permission-denied states.

- Use semantic HTML and logical heading order.
- Use a restrained type scale, readable line length, consistent spacing and sufficient contrast.
- Use CSS Grid/Flexbox for responsive layouts.
- Use responsive images with explicit dimensions to reduce layout shift.
- Use system fonts or licensed web fonts; record font license and embedding rights.
- Provide visible focus indicators and keyboard-accessible controls.
- Respect reduced-motion preferences.
- Keep essential content usable on narrow mobile screens and zoomed text.
- Do not rely on color alone to communicate status.
- Minimize JavaScript bundles and third-party scripts.

## Accessibility
Target WCAG 2.2 AA as the default engineering goal, while checking applicable legal requirements. Test keyboard-only navigation, focus order, accessible names/labels, headings/landmarks, form errors, contrast, zoom/reflow, touch target usability, captions/transcripts, image alternatives, screen readers and absence of keyboard traps. Automated checks do not replace manual assistive-technology testing.

## Secure website baseline
Use OWASP ASVS as a verification checklist appropriate to risk. Minimum baseline:
- HTTPS and secure TLS.
- Server-side authentication and authorization on every protected operation.
- Least-privilege roles and per-object/per-tenant access checks.
- Secure session cookies (Secure, HttpOnly, appropriate SameSite), rotation, expiry and logout invalidation.
- Established identity provider or strong password handling; passkeys where feasible.
- CSRF protection for cookie-authenticated state changes.
- Context-aware output encoding and strict input validation.
- Parameterized SQL; never concatenate untrusted input into SQL.
- Content Security Policy and appropriate security headers.
- Rate limits, abuse controls, request-size limits and safe uploads.
- Secrets in platform secret storage, never browser code or source control.
- Dependency review, vulnerability scanning and timely updates.
- Redacted logs; never log passwords, tokens or payment credentials.
- Backups, restore tests and documented incident response.
- Safe error messages without stack traces, database details or secrets.

## API and backend security
Validate schema, type, length, content type and allowed values at each boundary. Authenticate, authorize each object/action, then validate business invariants. Apply rate limits and pagination. Bound response sizes and timeouts. Use idempotency keys for payment/retryable writes. Use explicit transactions. Restrict outbound destinations to prevent SSRF; validate resolved addresses and redirects. Avoid unsafe deserialization, shell execution with user input, path traversal and arbitrary file writes. CORS is not authentication. Separate public, member, admin and internal routes.

## Secrets and configuration
Classify browser-public configuration, server non-secret configuration and sensitive credentials. Store secrets only in approved platform storage; grant least privilege; rotate after suspected exposure; use separate development/test/production credentials; never copy production secrets into sandboxes; never print environment values in logs; document revocation and recovery.

## Performance and mobile connection protection
- Paginate and cap list/search results; return excerpts, not full source documents.
- Compress responses/assets and minimize JavaScript.
- Cache only safe, correctly scoped data.
- Avoid N+1 queries; measure query plans.
- Set request, database and downstream timeouts.
- Use bounded retries with jitter and idempotency; never retry indefinitely.
- Instrument latency, payload bytes, error rate, memory, CPU and database pool saturation.
- Test under mobile network throttling and interrupted requests; make large transfers resumable.

## Release checklist
Requirements and page map approved; responsive/zoom tests; accessibility and manual keyboard/screen-reader review; authentication/authorization/tenant isolation; HTTPS/security headers/CSRF/CORS/input/output/rate limits; secrets separation; dependency/license/vulnerability review; performance budgets; backup/rollback test; privacy/terms/cookie/legal disclosures reviewed; human release approval recorded.

## Primary references
- MDN Learn Web Development: https://developer.mozilla.org/en-US/docs/Learn_web_development
- MDN Web Performance: https://developer.mozilla.org/en-US/docs/Learn_web_development/Extensions/Performance
- MDN Accessibility: https://developer.mozilla.org/en-US/docs/Learn_web_development/Core/Accessibility
- W3C WCAG: https://www.w3.org/WAI/standards-guidelines/wcag/
- OWASP ASVS: https://asvs.owasp.org/
- OWASP Web Security Testing Guide: https://owasp.org/www-project-web-security-testing-guide/
- OWASP Secure Application Development: https://cheatsheetseries.owasp.org/cheatsheets/Secure_Application_Development_Cheat_Sheet.html
- OWASP Secrets Management: https://cheatsheetseries.owasp.org/cheatsheets/Secrets_Management_Cheat_Sheet.html
- NIST SSDF: https://csrc.nist.gov/pubs/sp/800/218/final
- W3C Secure Web Application Guidelines (2026 report): https://www.w3.org/community/reports/swag/CG-FINAL-secure-webapp-guidelines-20261005/
- GitHub supply-chain security: https://docs.github.com/en/code-security/concepts/supply-chain-security
