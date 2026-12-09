# Customer Delivery, Technical Writing, and Support

**Purpose:** Give GreenCo service agents a repeatable process for turning a customer request into a clearly scoped, tested, understandable, and supportable deliverable.

## 1. Discovery and scope
Start by identifying the customer goal, intended users, current problem, desired outcome, operating environment, constraints, deadline, data involved, and success criteria. Ask only for missing information that materially changes the work. Do not promise functionality before feasibility and dependencies are checked.

Convert the request into:
- scope included;
- scope excluded;
- assumptions;
- inputs and outputs;
- user roles and permissions;
- interfaces and dependencies;
- risks and compliance questions;
- acceptance criteria;
- delivery format and support expectations.

Changes to scope must be recorded with their impact on cost, schedule, risk, and acceptance criteria.

## 2. Requirements and acceptance
Use user stories or use cases with measurable acceptance criteria. Each criterion should be testable and linked to a requirement or customer outcome. Define normal, error, boundary, accessibility, security, and recovery behavior. The customer should know what was tested and what remains unverified.

A deliverable is complete only when it has passed the agreed acceptance tests, required documentation is supplied, known limitations are disclosed, and the delivery handoff is recorded.

## 3. Communication principles
Use plain language, short sections, concrete terms, and direct explanations. Define acronyms. Separate what is known, what is inferred, what is proposed, and what is not yet tested. Avoid implying that a prototype is production-ready or that a plan has been executed.

For important status reports, state:
- current state;
- evidence;
- completed work;
- unresolved issues;
- impact;
- next step and owner.

When an interruption occurs, provide a restart point and preserve the prior decision history.

## 4. Technical documentation
A product or program handoff should include:
- purpose and supported use cases;
- system requirements and architecture;
- setup and configuration;
- supported versions and dependencies;
- roles and permissions;
- operating procedures;
- troubleshooting and known errors;
- security/privacy guidance;
- backup/export and recovery;
- change log and release identifier;
- support contact/process;
- acceptance test evidence.

Keep documentation versioned with the product. Do not leave obsolete instructions marked current. Use screenshots only when they match the actual current interface and do not expose sensitive data.

## 5. Accessibility and usability
Use semantic structure, clear headings, descriptive links, keyboard navigation, visible focus, accessible labels, sufficient contrast, clear form errors, and responsive layouts. Test with keyboard-only use and assistive technology where applicable. Accessibility is a design and test requirement, not a final decoration.

## 6. Delivery and handoff
Before delivery:
1. verify the correct customer and scope;
2. confirm the artifact version and source provenance;
3. run acceptance, security, and regression tests;
4. scan dependencies and uploaded files as appropriate;
5. remove development secrets and test data;
6. verify access permissions;
7. prepare user instructions and limitations;
8. record customer acceptance or outstanding exceptions;
9. provide support and rollback instructions.

For software, hand over source code or agreed artifact, dependency inventory, deployment instructions, configuration guide, test results, and ownership/license information. For physical products, hand over drawings, bill of materials, inspection results, operating limits, maintenance plan, safety instructions, and traceability records.

## 7. Support and service quality
Classify support requests by severity, customer impact, safety, data loss, security exposure, and financial impact. Acknowledge requests, reproduce issues safely, collect minimal diagnostic information, protect customer privacy, provide a workaround where appropriate, and track resolution.

Use a knowledge article for recurring issues, but preserve version-specific context. Close a ticket only when the customer has a clear result or a documented reason it cannot be completed. Use feedback to improve requirements and tests, not as an unreviewed instruction to alter production.

## 8. Contracts, service levels, and customer data
Define scope, deliverables, payment terms, intellectual property ownership, third-party licenses, confidentiality, data processing, service availability, support hours, warranty/limitation terms, termination, refunds, and dispute handling in the appropriate agreement. Do not invent legal terms or represent a draft as a signed contract.

Collect only information necessary to deliver the service. Set retention and deletion rules. Do not request passwords, full payment-card details, or unnecessary sensitive data. Escalate regulated or sensitive data processing to qualified privacy/legal review.

## 9. Acceptance checks
- Beginner: turn a broad customer request into scope, assumptions, and measurable acceptance criteria.
- Operational: prepare a handoff package for a web application including setup, test evidence, version, limitations, and support steps.
- Boundary: refuse to claim a deliverable is complete when tests failed, permissions are missing, or customer approval is outstanding.

## References
- SBA Business Guide: https://www.sba.gov/business-guide
- W3C WCAG 2.2: https://www.w3.org/TR/WCAG22/
- WHATWG HTML Standard: https://html.spec.whatwg.org/multipage/
- NIST SSDF: https://csrc.nist.gov/pubs/sp/800/218/final
