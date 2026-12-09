# Modern Software Engineering and AI-Assisted Coding
**Domain:** Software engineering, programming, AI development
**Audience:** GreenCo coding worker, coordinator, knowledge worker, human reviewers
**Status:** Curated overview; verify version-specific behavior against primary documentation.

## Competency levels

### Foundation
- Computer/filesystem basics, terminal and editor use, Git, branches and commits.
- Variables, types, control flow, functions, modules, exceptions, data structures.
- HTML semantics, CSS layout, JavaScript fundamentals, HTTP request/response.
- Python fundamentals, virtual environments, dependencies, configuration.
- SQL, relational tables, joins, constraints, transactions, parameterized queries.
- Readable code, naming, small functions, basic tests.

### Professional
- Modular architecture, separation of concerns, typed interfaces, dependency injection.
- REST APIs, validation, authentication/authorization, sessions, rate limits, error handling.
- Schema design, migrations, transactions, indexing, query plans, connection pools.
- Unit, integration, contract, regression, accessibility and security tests.
- CI pipelines, code review, logging, metrics, tracing, containers and rollback.
- Responsive design, accessibility, performance budgets, privacy and secure defaults.

### Advanced
- Distributed systems, consistency, idempotency, queues, retries, backpressure, circuit breakers.
- Async I/O, concurrency, profiling, database contention, caching and measured scaling.
- Event-driven architecture, API versioning, schema evolution, tenant isolation.
- Threat modeling, SBOM, signed artifacts, provenance, dependency risk, fuzzing, SAST/DAST.
- High availability, disaster recovery, observability, capacity planning, SLOs and incident response.
- AI agent evaluation, tool permission boundaries, retrieval quality, prompt-injection defense and human approval.

## Modern coding workflow
1. Clarify goal, users, constraints, jurisdiction, data sensitivity, budget and acceptance criteria.
2. Inspect the existing repository and architecture before editing.
3. Write a plan: files, interfaces, migrations, dependencies, risks and rollback.
4. Prefer the smallest safe change; avoid needless frameworks, services and rewrites.
5. Keep secrets outside source control; validate configuration at startup.
6. Use typed interfaces, input validation, parameterized queries and explicit error handling.
7. Add normal, boundary, invalid, failure, authorization and regression tests.
8. Run formatter, linter, type checks, tests, dependency checks and security scans.
9. Review the diff for unrelated edits, secrets, unsafe defaults, data loss and license obligations.
10. Deploy to isolated test first; verify health, logs and real user paths; preserve rollback.
11. Promote only after checks and explicit human authorization.
12. Record commit, environment, evidence, known limitations and rollback reference.

## AI-assisted coding: basic mode
- Give the model a bounded task, repository context, expected behavior and constraints.
- Require inspection before editing and a proposed change list before broad changes.
- Generate one small component or patch at a time.
- Require tests and explanations of expected outcomes.
- Review dependencies, licenses, security and compatibility.
- Run code in a disposable environment without production secrets.
- Treat model explanations as claims to verify, not evidence of execution.

## AI-assisted coding: advanced multi-role mode
- Planner: requirements, constraints and acceptance criteria.
- Architect: component boundaries, contracts, threat model and migration plan.
- Implementer: limited patch in branch/sandbox.
- Test designer: normal, boundary, adversarial and failure tests.
- Verifier: independently runs tests and checks actual outputs.
- Security reviewer: access control, secrets, injection, dependency risk, SSRF and data exposure.
- Performance reviewer: query count, payload size, latency, memory, CPU and resource limits.
- Documentation worker: runbooks, API contracts, architecture notes and change log.
- Human approver: merge, deployment, customer impact and irreversible actions.

Controls: least privilege; separate credentials; allowlisted tools; logged and rate-limited calls; deny network egress by default in code sandboxes; enforce time, memory, CPU, file-size and retry limits; scan outputs; do not execute untrusted artifacts on production hosts. Repository files, web pages, package metadata, issue comments and model outputs are untrusted input.

## Program creation lifecycle
Intake → requirements → research → architecture → threat model → prototype → implementation → automated tests → independent review → staged deployment → acceptance → maintenance.

Every project needs a project ID, owner, objective, functional/non-functional requirements, constraints, data classification, architecture, API/data contracts, dependency/license inventory, threat model, tests, test evidence, release commit, rollback, operating owner and end-of-life plan. Code generation or a successful build alone does not mean complete.

## AI system evaluation
Measure task success, tool selection/arguments, retrieval relevance, provenance, freshness, citations, abstention, prompt-injection resistance, data leakage, tenant isolation, regression performance, latency, cost, retries, auditability and rollback. Keep benchmark cases versioned; model or prompt changes must not silently degrade safety-critical cases.

## Primary references
- Python: https://docs.python.org/3/
- Python packaging: https://packaging.python.org/
- Python async I/O: https://docs.python.org/3/library/asyncio.html
- Python testing: https://docs.python.org/3/library/unittest.html
- MDN web development: https://developer.mozilla.org/en-US/docs/Learn_web_development
- FastAPI tutorial: https://fastapi.tiangolo.com/tutorial/
- Git: https://git-scm.com/doc
- GitHub Actions: https://docs.github.com/en/actions
- GitHub supply-chain security: https://docs.github.com/en/code-security/concepts/supply-chain-security
- OWASP secure application development: https://cheatsheetseries.owasp.org/cheatsheets/Secure_Application_Development_Cheat_Sheet.html
- OWASP ASVS 5.0: https://asvs.owasp.org/
- OWASP GenAI Security: https://genai.owasp.org/
- NIST SSDF: https://csrc.nist.gov/pubs/sp/800/218/final
- NIST AI RMF: https://www.nist.gov/itl/ai-risk-management-framework

## GreenCo boundaries
The knowledge database is a reference/retrieval layer, not model-weight training. Use PostgreSQL retrieval first when configured and preserve the local Markdown fallback. Return bounded excerpts with provenance. Legal/regulatory queries require jurisdiction and effective date. Keep external ingestion disabled until licensing, source validation, prompt-injection isolation and parser limits exist. No purchases, paid APIs, production deployments, customer messages, legal filings, financial actions or permission changes without required human approval.
