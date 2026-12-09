# Web Application and Interface Engineering
**Volume:** K-013 / K-025 · **Version:** 1.0 · **Language:** English · **Provenance:** Original GreenCo-authored curriculum

## User experience foundation
Map user journeys before designing screens. Each screen needs a purpose, clear hierarchy, meaningful feedback, keyboard support, accessible labels, responsive behavior and understandable error recovery. Avoid controls that look active but do nothing.

## Front end
Use semantic HTML, progressive enhancement, responsive CSS, reusable components and explicit state. Keep presentation separate from domain rules. Validate forms on both client and server; client validation improves usability but never replaces server validation. Handle loading, empty, success, partial, offline and failure states.

## Back end
Expose narrow application services. Validate and normalize inputs at boundaries. Apply authentication, authorization, rate limits, request size limits, timeouts and structured errors. Never trust client-supplied role, price, ownership or approval claims.

## API contracts
Document method, path, request schema, response schema, authentication, authorization, idempotency, pagination, rate limits, error codes and versioning. Use OpenAPI or an equivalent machine-readable contract where appropriate. Preserve compatibility or publish a migration path.

## Accessibility
Target WCAG 2.2 AA where applicable. Use semantic structure, sufficient contrast, visible focus, logical focus order, keyboard operation, captions/transcripts, text alternatives and accessible validation. Do not communicate status by color alone.

## Security and privacy
Use secure session handling, CSRF protections where applicable, output encoding, safe file uploads, content security controls, dependency review and least privilege. Minimize personal data, define retention, and do not expose internal prompts, credentials or private logs.

## Performance and resilience
Measure real user performance. Optimize images, bundles, database queries and caching based on evidence. Use timeouts, bounded retries with jitter, circuit breakers and graceful degradation. Avoid retries for non-idempotent actions unless protected by an idempotency key.

## Testing
Test component behavior, accessibility, API contracts, authentication and authorization, browser flows, responsive layouts and failure paths. Keep synthetic tests separate from real customer data. Use seeded test fixtures and clean up test resources.

## Delivery checklist
- User stories and acceptance criteria approved
- Architecture and threat model recorded
- API and data contracts versioned
- Responsive and accessible UI tested
- Server-side authorization verified
- Observability and privacy-safe logs present
- Rollback and migration plan documented
- Release remains behind the owner's approval gate
