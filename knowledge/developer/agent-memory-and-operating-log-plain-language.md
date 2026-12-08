# Agent Memory and Operating Log: Plain-Language Contract

Status: Required design contract for all Clone-owned agent notes and handoffs. Source integration in `greenco_ai_self_reporting.py` adds readable status/evolution summaries and shared writing capabilities to Clone agent registry metadata.

## What belongs in a memory record

A future agent needs a compact record of durable facts and task state, not a raw dump of source code or private reasoning. Use:

1. Task and objective.
2. Decision or conclusion.
3. Evidence and exact source references.
4. Assumptions and confidence.
5. Completed work and verification performed.
6. Remaining work, blockers, and dependencies.
7. Next action, owner, and approval requirement.
8. Timestamp and version/work-order identifier.

## What does not belong

Do not put passwords, API keys, connection strings, payment credentials, private user data, or raw audio in memory records. Avoid full code dumps, full hidden reasoning transcripts, and unreviewed external source material. Store code in version control and reference the path and commit.

## Readability requirement

The first sentence must tell a human what happened. Use normal sentences and descriptive labels. Machine-readable JSON may accompany the note for automation, but a human-readable summary is mandatory. Do not report a check as passed unless the test actually ran and its result was observed.

## Durability boundary

The Clone's operational log and Matrix database are the intended durable record. Clone self-reporting now prepares a readable summary for registry and operating-log metadata, replacing code-fenced report fields with a human-readable fallback. This behavior is source-only until a safe Clone deployment and database acceptance test. A local helper, browser conversation history, or in-memory Python object is not durable memory. Do not claim persistence until a Clone-only database identity, append-only write path, and read-after-write test have been verified.
