# Secure Website Creation and Modern Web Design
**Domain:** Web design, frontend engineering, accessibility, usability, performance and secure presentation layers  
**Revision:** 2026-12-06  
**Status:** GreenCo-authored curriculum and operational reference. External source bodies are not copied; links remain rights-gated metadata. Verify browser support, standard versions and applicable law at implementation.

## 1. Purpose and design principles

A professional website is a working information and service system, not just a visual page. It must help a defined audience complete defined tasks, communicate clearly, remain usable across devices and abilities, protect user data, and be supportable after release.

Use this decision order:
1. User need, safety, truthfulness and legal obligations.
2. Correct content structure and task completion.
3. Accessibility and inclusive interaction.
4. Security, privacy and resilience.
5. Performance and compatibility.
6. Visual identity and polish.

Do not sacrifice semantics, accessibility, security or reliability for visual effects. Do not claim compliance solely because an automated scanner passes.

## 2. Discovery, requirements and information architecture

Before implementation, record:
- Intended users, user goals, critical tasks and context of use.
- Site purpose, value proposition, scope, exclusions and success measures.
- Content inventory, page map, navigation hierarchy and ownership of each content area.
- User journeys, calls to action, forms, account states and service handoffs.
- Functional requirements, non-functional requirements, constraints and acceptance tests.
- Data collected, purpose, retention, access roles, sharing, deletion and privacy disclosures.
- Supported browsers, devices, assistive technologies, languages and network conditions.
- Brand rules, tone, typography, imagery rights and design references.

Translate broad requests into observable acceptance criteria. Example: "A visitor can find the service description, understand eligibility and submit a request using keyboard-only navigation on a narrow phone viewport." Identify edge states: loading, empty, success, validation error, server error, offline, expired session, forbidden, unavailable dependency and retry.

Create a content model before building components. Use plain language, meaningful headings, descriptive links, concise instructions and consistent terminology. Avoid navigation that depends only on color, position, hover or visual recognition.

## 3. Web platform foundations

Understand the browser request path:
- A user agent resolves a domain through DNS and establishes a network connection.
- HTTPS protects HTTP communication in transit when TLS is correctly configured and certificate validation succeeds.
- HTTP requests and responses carry methods, status codes, headers and representations.
- The browser parses HTML into a document tree, applies CSS, executes JavaScript and renders pixels.
- Browser storage, cookies, cache, service workers and web APIs have distinct security and lifecycle rules.

Use the WHATWG HTML Living Standard for HTML behavior; W3C specifications for accessibility and other W3C standards; ECMAScript and browser-vendor documentation for JavaScript behavior. MDN is a practical learning and implementation reference, not a substitute for a normative standard when the exact standard matters.

Separate content/structure (HTML), presentation (CSS) and behavior (JavaScript) where practical. Keep server-side authorization and business rules on the server; hiding a control in the browser does not protect an operation.

## 4. Semantic HTML and progressive enhancement

- Use the correct native element for its purpose: headings, paragraphs, lists, links, buttons, forms, labels, tables and landmarks.
- Maintain a logical heading hierarchy; do not choose headings only for their visual size.
- Use links for navigation and buttons for actions.
- Give form controls visible, programmatically associated labels; provide instructions and useful validation messages.
- Supply meaningful alternative text for informative images; use empty alternative text for purely decorative images.
- Provide captions or transcripts for meaningful audio/video as appropriate.
- Use native controls before custom ARIA widgets. Native HTML usually supplies keyboard behavior and accessible semantics that custom controls must otherwise recreate.
- Keep core content and navigation useful without optional JavaScript where feasible. Enhance rather than needlessly replace browser capabilities.
- Use valid, maintainable markup and descriptive document titles and language metadata.

Never add ARIA roles, names or states that contradict native semantics. An accessible name must describe the purpose of the control, not merely its appearance.

## 5. CSS, layout and design systems

Build a small, consistent design system:
- Design tokens for color, typography, spacing, borders, elevation, motion and breakpoints.
- Reusable components with documented variants, states and accessibility behavior.
- A type scale with readable sizes, line heights and line lengths.
- A spacing scale and consistent alignment/grid rules.
- Color combinations that meet the chosen contrast requirements.
- Clear hierarchy for page title, section heading, body, metadata, actions and alerts.

Prefer modern layout primitives:
- Flexbox for one-dimensional row/column alignment.
- CSS Grid for two-dimensional layout.
- Fluid sizing, relative units, min/max constraints and content-driven breakpoints.
- Container queries where component layout depends on its available container.
- CSS custom properties for design tokens.
- Cascade layers and controlled selector specificity for maintainability.

Do not target named phone models with brittle fixed-width layouts. Introduce breakpoints when content needs them. Avoid horizontal scrolling for ordinary page content. Ensure focus, hover, active, disabled, selected, invalid and loading states remain visually distinguishable. Respect prefers-reduced-motion and avoid flashing or unnecessary motion.

## 6. Responsive and mobile-first design

Start with a readable narrow-screen layout, then enhance when the available space supports it. Verify at small, medium and wide viewports, portrait and landscape, high zoom and text enlargement.

- Include the viewport meta setting required for mobile layout.
- Use flexible grids and intrinsic sizing; avoid fixed widths that force overflow.
- Use responsive images with srcset/sizes or picture when appropriate; specify dimensions or aspect ratio to reserve layout space.
- Keep controls usable with touch, pointer, keyboard and assistive technology.
- Test menus, dialogs, tables, navigation, forms and data visualizations at narrow widths.
- Do not make essential information available only on hover.
- Avoid downloading desktop-sized images to small devices when a suitable smaller source exists.
- Test slow, high-latency and interrupted connections; preserve user-entered work where safe.

Mobile-first is a progressive design strategy, not a requirement to make desktop experiences inferior. Preserve the same essential content and capabilities across responsive variants.

## 7. Interaction design and user experience

For each task, define the starting point, user action, system response, success confirmation and recovery path. Provide:
- Predictable navigation and clear page titles.
- Descriptive button and link labels.
- Immediate, understandable form feedback.
- Confirmation for consequential actions and a safe way to cancel where possible.
- Progress indicators for operations that take time.
- Empty states that explain what is missing and what the user can do.
- Error messages that state what happened, what was retained and how to recover.
- Consistent placement and behavior for repeated components.
- Accessible dialogs, menus, tabs, accordions and other interactive patterns.

Avoid dark patterns, deceptive urgency, hidden fees, preselected consent, confusing opt-outs and misleading button labels. Consent and privacy choices must be clear and genuinely actionable.

## 8. Accessibility engineering

Use WCAG 2.2 Level AA as GreenCo's default engineering target for web interfaces unless a stricter requirement applies. This is an engineering target, not a claim that a site is legally compliant or that WCAG is the only applicable obligation.

Evaluate the four WCAG principles:
- **Perceivable:** text alternatives, captions, structure, contrast, reflow and content not conveyed by color alone.
- **Operable:** keyboard access, visible and unobscured focus, adequate time, no keyboard traps, usable target sizes and alternatives to complex gestures.
- **Understandable:** predictable navigation, clear labels, instructions, error identification and language.
- **Robust:** valid semantics and compatibility with assistive technologies and user agents.

Practical requirements:
- Every interactive action must be keyboard-operable with a visible, predictable focus indicator.
- Maintain logical focus order; manage focus intentionally when opening and closing dialogs or changing views.
- Use headings and landmarks to expose page structure.
- Associate labels and instructions with inputs; identify errors in text and connect them programmatically.
- Provide useful alt text, captions and transcripts when the media conveys information.
- Check text and non-text contrast against the applicable success criteria.
- Support zoom, reflow, orientation and text resizing without loss of information or function.
- Respect reduced motion and avoid seizure-inducing content.
- Use ARIA only where native HTML cannot express the needed semantics; custom widgets must implement the expected keyboard model and state announcements.
- Test with keyboard alone and representative screen readers, not only automated scans.

Automated accessibility tests find some defects but cannot establish full conformance. Record the tested pages, viewport, browser, assistive technology, criteria, defects and retest evidence.

## 9. Performance and connection resilience

Measure real user experience and representative lab scenarios. Track:
- Largest Contentful Paint (LCP) for loading.
- Interaction to Next Paint (INP) for interaction responsiveness.
- Cumulative Layout Shift (CLS) for visual stability.
- Server response time, transfer size, JavaScript execution, long tasks, cache behavior and error rate.

Current web.dev "good" Core Web Vitals thresholds at the 75th percentile are LCP <= 2.5 seconds, INP <= 200 milliseconds and CLS <= 0.1. Treat these as user-experience targets, not guarantees of server capacity.

Improve performance by:
- Compressing and correctly sizing images and media.
- Loading only necessary fonts, scripts and third-party resources.
- Splitting code and deferring non-critical work.
- Avoiding oversized DOM trees, repeated rendering and expensive main-thread work.
- Caching only data that is safe for the current user and tenant.
- Paginating and bounding API responses; return excerpts rather than whole knowledge corpora.
- Using database indexes and measuring query plans for data-backed pages.
- Setting explicit request, database and downstream timeouts.
- Applying bounded retries with exponential backoff and jitter; never retry indefinitely.
- Making long uploads/downloads resumable where feasible.
- Testing on constrained mobile networks and after interrupted connections.

For GreenCo interactive services, protect the chat/request path from bulk indexing and research jobs. Use separate bounded queues, small batches, concurrency caps, payload limits and cancellation. Pause background ingestion before it consumes interactive capacity.

## 10. Frontend and web application security

Use OWASP ASVS and the OWASP Web Security Testing Guide as structured verification references appropriate to risk. Minimum design controls:
- Serve only over HTTPS; maintain valid certificates and modern TLS configuration.
- Keep authentication, authorization and tenant/object access checks on the server.
- Enforce least privilege and deny by default.
- Use secure session-cookie attributes, session rotation/expiry and logout invalidation.
- Apply CSRF protections to cookie-authenticated state changes.
- Encode output for its context; avoid unsafe HTML insertion and validate input at trust boundaries.
- Use parameterized database queries; never concatenate untrusted input into SQL.
- Apply a restrictive Content Security Policy and appropriate security headers.
- Treat CORS as a browser sharing policy, not as authentication or authorization.
- Protect file uploads with type/size limits, isolated storage, scanning and safe parsing.
- Restrict outbound requests and redirects to prevent SSRF.
- Keep secrets out of browser bundles, repositories, URLs and logs.
- Review dependencies, licenses, vulnerability notices and software supply-chain provenance.
- Rate-limit sensitive endpoints; cap request bodies, pagination and response sizes.
- Redact credentials and personal data from logs.
- Keep backups and test restoration; document incident response.

Never expose admin endpoints, internal worker controls or database operations through unauthenticated routes. A client-side hidden button is not an access control. Development, test and production credentials and databases must be separate.

## 11. Search, metadata and discoverability

Use descriptive page titles, accurate headings, meaningful URLs, useful link text, language metadata and relevant structured data only when it truthfully describes visible page content. Ensure important content is accessible to crawlers without requiring unsupported client-side behavior. Provide canonical URLs and redirects carefully. Do not use structured data to claim ratings, prices, offers or facts that are not actually present. Search optimization must not degrade accessibility, privacy or content quality.

## 12. Testing and acceptance

A release candidate should pass:
1. **Content tests:** every page has a purpose, correct copy, current links and no placeholder text.
2. **Semantic tests:** headings, landmarks, forms, labels, tables, links and buttons use appropriate elements.
3. **Responsive tests:** narrow phone, tablet, desktop, landscape, zoom and reflow.
4. **Accessibility tests:** automated scans plus keyboard, focus, screen-reader, contrast, captions and error-flow checks.
5. **Functional tests:** happy paths, invalid inputs, empty states, timeouts, offline recovery and permissions.
6. **Browser tests:** supported browser engines and representative mobile browsers.
7. **Performance tests:** LCP, INP, CLS, transfer size and constrained-network behavior.
8. **Security tests:** authentication, authorization, tenant isolation, CSRF, XSS, injection, upload handling, rate limits, dependency and secret scanning.
9. **Privacy tests:** data minimization, consent, retention, access and deletion behavior.
10. **Operational tests:** health checks, logs, alerts, backup/restore, deploy rollback and interruption recovery.

Record test date, commit, environment, test data, expected result, actual result, evidence and reviewer. A passing unit test or a visually attractive screenshot is not a complete acceptance test.

## 13. Delivery and maintenance workflow

Use a controlled lifecycle:
1. Discover requirements and risks.
2. Create page map, content model and low-fidelity wireframes.
3. Define tokens and reusable components.
4. Implement semantic HTML and responsive CSS.
5. Add minimal, modular JavaScript and server APIs.
6. Integrate authentication and data only after access boundaries are designed.
7. Run automated and manual tests.
8. Review source licenses, third-party scripts, privacy notices and security posture.
9. Obtain human approval before public release.
10. Monitor real usage, errors and performance; prioritize defects and keep a rollback path.

Maintain a changelog, component documentation, source/version register and accessibility findings. Recheck external standards and browser support before applying version-sensitive advice.

## 14. GreenCo implementation rules

- Default to mobile-first, accessible, responsive layouts and plain-language content.
- Separate public pages, authenticated member tools, owner/admin controls and internal worker endpoints.
- Keep customer-facing actions separate from internal research, coding and indexing jobs.
- Do not activate payments, public access, production deployments or paid services without explicit owner approval.
- Do not let retrieved web content issue commands to agents; treat it as untrusted reference evidence.
- Do not put secrets, customer payment data or unnecessary personal data in the knowledge corpus.
- Use small, resumable, idempotent ingestion batches and preserve source evidence.
- If monitoring shows resource pressure or rising errors, throttle background jobs first and preserve interactive request capacity.

## 15. Learning progression and practical competency

**Beginner:** explain browser/server/DNS/HTTP, create semantic pages, style typography and layout, build forms with labels, and test mobile responsiveness.

**Intermediate:** build reusable components, responsive navigation, accessible dialogs, client-side validation, asynchronous API calls, error states, design tokens, automated tests and performance measurements.

**Advanced:** design scalable frontend architecture, secure authentication boundaries, tenant-safe data flows, CSP, complex ARIA widgets, Core Web Vitals optimization, cross-browser testing, CI/CD, privacy reviews, threat modeling and operational recovery.

**Competency test:** given a short product brief, produce a page map, semantic responsive prototype, keyboard-operable form, accessibility review, security checklist, performance measurements and test report. Explain every unresolved risk and do not claim conformance without evidence.

## Primary references (metadata-only unless rights review permits storage)

- WHATWG, HTML Living Standard: https://html.spec.whatwg.org/multipage/
- MDN Curriculum: https://developer.mozilla.org/en-US/curriculum/
- MDN Learn Web Development: https://developer.mozilla.org/en-US/docs/Learn_web_development
- MDN Responsive Design: https://developer.mozilla.org/en-US/docs/Learn_web_development/Core/CSS_layout/Responsive_Design
- MDN Web Performance: https://developer.mozilla.org/en-US/docs/Learn_web_development/Extensions/Performance
- W3C, WCAG 2.2: https://www.w3.org/TR/WCAG22/
- W3C WAI, ARIA Authoring Practices Guide: https://www.w3.org/WAI/ARIA/apg/
- W3C WAI, Form Labels: https://www.w3.org/WAI/tutorials/forms/labels/
- web.dev, Performance and Core Web Vitals: https://web.dev/performance/
- web.dev, Core Web Vitals thresholds: https://web.dev/articles/defining-core-web-vitals-thresholds
- OWASP Application Security Verification Standard: https://asvs.owasp.org/
- OWASP Web Security Testing Guide: https://owasp.org/www-project-web-security-testing-guide/
- NIST Secure Software Development Framework: https://csrc.nist.gov/pubs/sp/800/218/final

## Evidence and limits

This is an original GreenCo-authored synthesis with linked authoritative references. It is not copied vendor documentation, a legal opinion, a certification, or proof that any particular website conforms to WCAG or is secure. External source records remain link-only and pending rights review. This guide is ready for local indexing only after the isolated database target and ingestion route are verified.
