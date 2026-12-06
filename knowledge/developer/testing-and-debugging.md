# Testing and Debugging Playbook

## Test layers
1. Unit tests: deterministic functions, validation, parsing, scoring.
2. Integration tests: real module boundaries with controlled dependencies.
3. Contract tests: request/response shapes and compatibility.
4. Security tests: authentication, authorization, input abuse, data isolation.
5. Browser smoke tests: essential user journeys and visible errors.
6. Acceptance tests: user outcomes and operational requirements.

## Test design
- Test success, failure, boundary, and permission-denied paths.
- Include malformed and oversized inputs.
- Use disposable databases and isolated test accounts for destructive tests.
- Mock external services in unit tests; reserve controlled integration tests for real adapters.
- Assert behavior and invariants, not fragile implementation details.
- Keep regression tests for every repaired defect.
- Test that failed operations do not partially persist data.

## Debugging sequence
1. Capture exact symptom, timestamp, request ID, environment, and expected behavior.
2. Reproduce in the same environment without exposing user secrets.
3. Inspect the narrowest relevant logs and recent diff.
4. Form one falsifiable hypothesis at a time.
5. Add a focused regression test.
6. Fix the root cause, not just the visible symptom.
7. Run focused and full regression tests.
8. Confirm the original user journey works and report remaining uncertainty.

## Evidence reporting
A green build proves only that the configured checks passed. It does not prove every runtime integration or user journey works. Distinguish:
- source change committed
- automated tests passed
- deployment completed
- health endpoint responded
- browser/user journey independently verified

## Common failure classes
- Import/syntax/configuration errors: validate startup and environment variable names.
- 4xx: inspect route, authentication, authorization, validation.
- 5xx: correlate request logs with exception traces; avoid returning stack traces to users.
- Flaky tests: isolate time, randomness, network, shared state, and concurrency.
- Works locally only: compare runtime version, environment, database schema, filesystem assumptions, and service networking.
