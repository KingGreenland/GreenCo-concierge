# Programming Languages and Software Architecture
**Volume:** K-013 · **Version:** 1.0 · **Language:** English · **Provenance:** Original GreenCo-authored curriculum

## Purpose
Teach agents to select, understand, design, review and test software across language ecosystems. This is a conceptual and practical guide, not a substitute for version-specific official documentation.

## Requirements before code
Record the user goal, actors, inputs, outputs, workflows, constraints, scale, security needs, accessibility, deployment environment, budget limits and acceptance tests. Separate confirmed requirements from assumptions. Identify non-functional requirements: reliability, latency, maintainability, portability, observability and recoverability.

## Language selection map
- **Python:** automation, data processing, APIs, AI orchestration and scripting. Manage environments and dependencies; type and test boundaries.
- **JavaScript / TypeScript:** browser interfaces, Node services and full-stack applications. Prefer TypeScript for larger systems and explicit contracts.
- **HTML / CSS:** semantic document structure, responsive layout, accessibility and presentation. HTML is not a programming language.
- **SQL:** relational data definition, querying, transactions, constraints, indexes and migrations.
- **Java / Kotlin:** JVM services, Android and enterprise systems.
- **C#:** .NET services, desktop applications, enterprise systems and games.
- **Go:** network services, infrastructure tools and concurrent backends.
- **Rust:** systems software where memory safety and predictable performance are important.
- **C / C++:** embedded, systems, performance-critical and native applications; require careful memory and concurrency review.
- **Swift:** Apple-platform applications.
- **Dart:** Flutter cross-platform interfaces.
- **PHP / Ruby:** web application ecosystems and established server platforms.
- **R / Julia:** statistical analysis and scientific computing.
Choose based on ecosystem support, team skill, deployment fit, performance, security and long-term maintenance—not fashion.

## Architecture patterns
- Modular monolith: one deployable application with explicit internal boundaries; often the best starting point.
- Layered architecture: presentation, application/service, domain and persistence responsibilities.
- Hexagonal/ports-and-adapters: isolate business logic from databases, APIs and external systems.
- Event-driven systems: publish events with idempotent consumers, retries, dead-letter handling and schema evolution.
- Microservices: separate deployable services only when independent scaling, ownership or isolation justify distributed-systems cost.
- Client/server: define authenticated API contracts and keep secrets and privileged decisions server-side.
- Batch and streaming pipelines: define ordering, replay, checkpoints, backpressure and data lineage.

## Design artifacts
Create a context diagram, component diagram, sequence flows, data model, API contract, dependency map, threat model, deployment view and failure/rollback plan. Keep diagrams consistent with source code and update them after material changes.

## Code quality
Use small cohesive modules, explicit names, stable interfaces, input validation, structured errors, configuration outside source, secret references, deterministic tests and meaningful logs. Avoid hidden global state, circular dependencies, duplicated logic and arbitrary dynamic execution.

## Complexity management
Decompose large systems into independently testable components. Define interface contracts before parallel implementation. Track dependencies and integration order. Use vertical slices that prove one complete path before expanding breadth. Measure complexity through coupling, change impact, testability, operational burden and failure blast radius.

## Review checklist
1. Does the implementation satisfy an explicit acceptance test?
2. Are data ownership and trust boundaries clear?
3. Are errors, timeouts, retries and cancellation defined?
4. Are dependencies pinned and licenses reviewed?
5. Are secrets excluded from logs and repositories?
6. Are migrations reversible and backups verified?
7. Are accessibility and localization addressed?
8. Can another agent reproduce the build from documentation?

## Learning protocol
For any named language or framework, retrieve its current official documentation and version, build a minimal example in an isolated environment, run official examples/tests, record version-specific behavior and cite the source. Never invent an API because its name seems plausible.
