# GreenCo Adjacent-Build Rule

**Policy ID:** `greenco-adjacent-build-v1`
**Scope:** Every new AI worker, specialist package, customer program, or internal software module created through the GreenCo Concierge.

## Rule

A requested build includes the adjacent operating pieces required to make the deliverable maintainable, observable, recoverable, and safe. A code artifact alone is not considered a complete build when its operation depends on missing support components.

For every applicable build, the Concierge must include or explicitly mark not applicable:

1. **Logic contract:** universal GreenCo rules plus the individual specialization/program logic.
2. **Work record:** a persistent, owner/tenant-scoped work table or an equivalent durable task record.
3. **Matrix reporting:** append-only completion, failure, evidence, and artifact-reference reporting to the Information Matrix/Librarian path.
4. **Runtime identity:** a stable identity and service/process reference; live status requires a fresh heartbeat, not a code registration alone.
5. **Routing and load control:** bounded concurrency, dependency ordering, idempotency, lease recovery, and fail-closed routing when no healthy worker is verified.
6. **Verification:** unit/integration/security regression tests and an explicit acceptance result.
7. **Continuity:** versioned change log, preserved source/history, known-good checkpoint, and rollback instructions.

## Cost, authority, and deployment limits

- Creating a plan or source artifact does not authorize a paid model call, paid hosting resource, external purchase, or financial commitment.
- Do not create a separate worker/service merely to satisfy a checklist; reuse a verified compatible runtime when safe.
- Do not activate an independent worker, change permissions, increase spending/approval authority, or deploy to production without the required human authorization.
- A customer program may be prepared and tested in an isolated development environment; publication, customer-facing activation, and production deployment remain separate release decisions.
- Where an artifact is genuinely irrelevant (for example, a static document has no worker heartbeat), record **not applicable** with a short reason instead of inventing infrastructure.

## Completion gate

A build is complete only when every required adjacent artifact is present or explicitly marked not applicable, tests pass, and the work log records the commit/checkpoint and verification evidence. Any failed or blocked item remains visible as a blocker; it must not be represented as complete.

## Implementation

The rule is exposed in `ai_workforce.py` as `ADJACENT_BUILD_RULE`, included in every `build_work_contract(role_id)` result and in the workforce catalog. Customer program plans and reviewable source-generation results also carry the same rule through `program_creation_ai.py`. Regression tests assert that worker contracts and program outputs receive the rule and retain the cost/authority prohibitions.
