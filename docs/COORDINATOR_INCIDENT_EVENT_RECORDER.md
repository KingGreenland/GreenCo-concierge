# Coordinator as Critical-Incident Event Recorder

Status: proposed development-branch operating contract. This document does not activate a runtime agent, grant permissions, or prove that an event-log sink is connected.

## Decision

During a site-downing critical incident, the GreenCo Coordinator is the designated Incident Event Recorder. The six specialist agents remain focused on diagnosis, repair, knowledge protection, operations, independent QA, and advisory analysis. The Coordinator records the response as it unfolds.

The Coordinator performs this recorder duty alongside incident coordination. It must not wait for the repair to finish before recording, and it must not become a prerequisite or bottleneck for specialist execution.

## Event-log duties

Create one incident record with a stable incident ID and append timestamped events throughout the incident:

- Detection: first observed symptom, affected service/path, reporter, severity, and evidence reference.
- Activation: Concierge declaration, direct-channel activation, recipient roles, delivery/acknowledgement state, and correlation IDs.
- Commands and clearances: issuer, scoped action ID, target, preconditions, time, proceed/hold decision, and evidence.
- Diagnosis: each specialist's observations, confirmed facts, hypotheses clearly labelled as hypotheses, and source references.
- Repair attempts: exact bounded action, responsible role, start/end times, target scope, outcome, errors, and whether it changed state.
- Verification: tests run, expected/actual results, persistence and provenance checks, tenant-isolation checks, health observations, and independent QA result.
- Recovery and follow-up: restored/degraded status, remaining risks, unresolved actions, handoff owner/acknowledgement, and final incident disposition.

Record failed attempts and partial outcomes as carefully as successful actions. Never rewrite an earlier event to make the timeline appear cleaner; append corrections with links to the superseded entry.

## Separation from repair execution

- The Coordinator is an observer/recorder for the repair work and must not take over specialist diagnosis or code/database repair.
- Its event logging is asynchronous or non-blocking. If the recorder or event-log sink is unavailable, specialist response continues; the Coordinator preserves a bounded local checkpoint/queued record where supported and reconciles it later.
- The event log is not a routine work-order queue, approval gate, assignment gate, or handoff prerequisite.
- The Coordinator must not delay direct emergency activation, scoped Concierge clearances, or safe parallel specialist work to complete a log entry.
- The Coordinator records Concierge commands; it does not independently grant itself or other agents authority.

## Access and integrity

- Read only authorized incident metadata, operational logs, command envelopes, acknowledgements, test outcomes, and bounded evidence references.
- Do not collect secrets, credentials, unrestricted customer payloads, or data outside the incident's authorized tenant and scope.
- Preserve source-agent identity, provenance, timestamps, correlation IDs, and integrity metadata.
- Make event writes append-only/idempotent where the backing store supports it; deduplicate by stable event ID, not by deleting historical entries.
- If a record's delivery or persistence is uncertain, mark it pending/unknown and reconcile; never claim it was durably filed without a receipt.
- Keep the incident timeline distinct from each specialist's individual work table. The timeline summarizes cross-role events; it does not replace role-local records.

## Closure requirements

The Concierge may report technical recovery only when the applicable service and data-integrity checks pass. The incident is not administratively closed until the Coordinator has filed the event log and final report with a confirmed receipt, or recorded a filing exception with its reason, last safe checkpoint, owner, and follow-up. A filing exception must not falsely imply that repair failed or that the service remains down.

## Minimum final report

Include incident ID; start/end times; impact and scope; confirmed cause and unresolved hypotheses; role activations and acknowledgements; chronological repair actions and failed attempts; clearances; test and independent verification evidence; data/provenance/tenant-integrity findings; recovery status; remaining risks; filing receipt or exception; and assigned follow-ups.

## Adoption gate

This is a design contract only. Runtime implementation must separately provide authenticated event ingestion, append-only storage, stable IDs, timestamps, idempotency, retry/reconciliation, retention policy, access controls, and tests for recorder failure without repair interruption. Do not claim the recorder is operational until those integrations are implemented and verified.

## Historical handoff to the Concierge

After repair completion and verified working state, the Coordinator closes the event timeline as a historical incident record and files it through the Librarian/Knowledge Matrix. It then makes the record available to the Concierge for inspection, learning, and comparison during future diagnosis.

A closed historical record is **not an active incident**. Its prior severity, existence, or stored alert must never by itself trigger emergency mode. A new emergency requires fresh current telemetry or newly observed evidence that independently meets the current trigger conditions.

When current symptoms resemble a closed incident, the Concierge compares current evidence with the historical record: affected components, scope, timing, failure signature, root cause, repair steps, and verification evidence. It classifies the situation as a possible recurrence and checks whether the prior repair regressed or the failure genuinely returned. A real recurrence must not be suppressed: if fresh evidence meets the critical trigger, activate the response. If evidence is stale, incomplete, or contradictory, mark the state unknown/investigating and gather safe evidence rather than reacting to the historical record alone.

The original event timeline remains immutable. Recurrence observations and later annotations are appended as linked records. Historical material is diagnostic reference only; it grants no permissions and authorizes no action.

