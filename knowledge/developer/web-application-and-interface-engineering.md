# Web Application and Interface Engineering

**Volume:** K-013 / K-025  
**Type:** Original GreenCo-authored engineering curriculum  
**Version:** 1.0  
**Audience:** Program Creation, Conversation, Coding, Integration, and all agents

## System structure
A web application commonly includes a browser interface, an application/API layer, domain services, persistent storage, and optional external providers. Keep presentation separate from authorization and business rules. The browser is an untrusted client: never rely on hidden controls or client-side validation to protect server data.

## Interface design
Design around user goals and clear feedback. Use semantic HTML, keyboard-operable controls, visible focus, labels, meaningful error messages, responsive layouts, sufficient contrast, and accessible names. Do not communicate status by color alone. Preserve user input after recoverable errors and prevent accidental duplicate submissions.

## Frontend engineering
Use reusable components with explicit properties and predictable state. Keep network calls in well-defined data-access modules. Model loading, empty, success, and error states. Validate input for usability in the browser and repeat authoritative validation on the server. Avoid embedding credentials or privileged logic in frontend bundles.

## Backend and APIs
Define each endpoint's method, path, authentication, authorization, request schema, response schema, status codes, rate limits, and audit behavior. Use allowlists for operations and fields. Return only data the caller is permitted to see. Handle malformed JSON, oversized payloads, missing records, timeouts, and dependency failures consistently.

## Security essentials
Use TLS, secure session handling, CSRF protection where applicable, output encoding, parameterized database queries, content security policy, safe file upload handling, and least-privilege service credentials. Store secrets in managed configuration, never source code. Avoid open redirects, server-side request forgery, insecure deserialization, and verbose production error pages. Log security events without logging passwords, tokens, or private user content.

## Reliability and performance
Set request and payload bounds, connection timeouts, and rate limits. Paginate large results. Cache only when invalidation and privacy implications are understood. Make retries safe through idempotency keys. Monitor latency, error rates, saturation, and dependency health. A health endpoint should be fast and side-effect free.

## Delivery workflow
1. Capture requirements and accessibility needs.
2. Create wireframes and interaction states.
3. Define API and data contracts.
4. Implement server-side authorization first.
5. Add responsive interface and accessibility tests.
6. Test security boundaries and failure states.
7. Verify on supported browsers and device sizes.
8. Release behind controlled configuration with rollback.

## Required exercises
- Specify an accessible login and account recovery flow.
- Design an API contract for a knowledge search page.
- Identify authorization flaws in a client-only permission check.
- Write tests for empty, loading, error, and success states.
- Explain how to protect a file upload endpoint.

## Integrity
A page rendering locally does not prove the deployed application works. Record the tested commit, environment, browser, test evidence, and known limitations. Respect privacy, copyright, and user consent.
