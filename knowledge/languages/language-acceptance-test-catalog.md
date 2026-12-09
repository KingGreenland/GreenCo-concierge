# Language and Writing Acceptance Test Catalog

Status: Test design reference. Tests must be executed in CI and on the Clone runtime before capability readiness is claimed.

## Human-language tests

- Identify an explicit language request and respond in that language when the engine supports it.
- Preserve names, identifiers, numbers, units, dates, negation, and citations during translation.
- Detect ambiguous short input and ask for clarification.
- Distinguish translation from summarization and localization.
- Preserve warnings and approval boundaries.
- Mark machine translation and uncertainty.

## Writing tests

- Turn an unstructured request into a clear, complete professional document.
- Summarize a technical change for a non-technical reader.
- Produce a handoff with completed work, evidence, blockers, and next action.
- Produce a research summary that distinguishes evidence, assumptions, and unresolved questions.
- Keep code in a separate code artifact and provide a human-readable explanation.
- Reject secrets and unnecessary personal data from memory/log templates.

## Programming-language tests

- Positive and negative syntax examples.
- Type, schema, and serialization checks.
- Round-trip tests where the format supports them.
- Runtime/compiler compatibility checks.
- Dependency and license review.
- Static security checks and isolated execution tests.
- Error-path, timeout, and resource-limit tests.

## Agent rollout tests

For every registered Clone agent:
- discover the current released package;
- record the installed version;
- run role-appropriate conformance tests;
- acknowledge pass or failure with evidence;
- do not mark ready when tests are missing or failed;
- verify rollback to a known-good version.

The target roster is the eleven Clone-owned agents defined in `greenco_agent_communication.py`. Master-bound identities are excluded from this Clone roster.

## Current gaps

The source-level communication helper and browser speech controls are staged. The language package coordinator still uses an in-memory repository in its current prototype. The database boundary, durable package storage, live delivery, speech behavior on real devices, and per-agent runtime acceptance are not yet verified.
