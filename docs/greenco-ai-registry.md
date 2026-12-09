# GreenCo AI creation register

The `greenco_ai_registry.py` module provides a PostgreSQL-backed register for AI
components and agents created for GreenCo Global.

## Initial GreenCo inventory

The idempotent seed catalog currently contains these seven entries. All are
seeded with availability `unknown`; this is a code/development inventory, not
a live health report.

| Registry ID | Name | Classification |
| --- | --- | --- |
| `greenco-master-concierge` | GreenCo Master Concierge | Primary user-facing Concierge |
| `greenco-concierge-evolution-test` | GreenCo Concierge Evolution Test | Isolated test deployment |
| `greenco-conversation-ai` | GreenCo Conversation AI | Conversation and intent engine |
| `greenco-reasoning-core` | GreenCo Reasoning Core | Planning and verification component |
| `greenco-conversation-blend` | GreenCo Conversation Blend | Additive reasoning/knowledge composition |
| `greenco-coordination-ai` | GreenCo Coordination AI | Advisory coordination component |
| `greenco-master-control` | GreenCo Master Control | Master coordination and authority layer |

The isolated test deployment is listed as a separate operational entry so its
availability can be tracked independently from the primary Concierge. It is
not represented as a separate model or independent intelligence.

Not counted as created AI agents: proposed trading roles (Market, Quant, Mining,
Risk, Challenger), proposed industrial specialists (Engineering, Production,
Materials, Robotics, Logistics), and the AI Programs prototypes (Business
Workflow Planner, Research Question Builder, Scientific Pattern Explorer).
These remain proposals or program tools unless and until an agent implementation
is explicitly created and registered. The investments/market-funding Render job
is likewise not counted as an AI agent without evidence of an agent implementation.

## Record a creation

Call `register_core_components()` to seed the current repository's known GreenCo AI components (all start at `unknown` availability), then call
`register_ai({...})` whenever another AI component or agent is actually created. The seed operation is idempotent and logs each initial creation only once. Use a
stable `ai_id`; registering an existing ID updates its descriptive details
without creating a second creation record.

Required fields:
- `ai_id`: stable identifier
- `name`: display name
- `role`: responsibility / purpose

Optional fields include `domain`, `version`, `module_ref`, `capabilities`,
`availability`, and `availability_note`.

## Availability

Availability is recorded separately from creation. Supported states:

| State | Meaning |
| --- | --- |
| `unknown` | No verified runtime check has been recorded |
| `available` | A current check confirms the AI can accept work |
| `busy` | A current check confirms the AI is occupied |
| `offline` | A current check confirms the AI is not reachable |
| `degraded` | Reachable, but operating with a known limitation |
| `restricted` | Present, but not permitted to accept the requested work |

Use `update_availability(ai_id, state, note)` to record a status change.
Use `record_heartbeat(ai_id, note)` only after an actual health/availability
check. A heartbeat records an observation; it does not start or activate an AI.

## Self-reporting current status

Each of the seven catalogued entries now has a component-owned self_report() hook or an application-level deployment reporter. At test-app startup, the app seeds the register and asks the five code components to report their own state. The app reports its deployment state after a successful /health request. Reports are written to current_status and an append-only self_report event.

Each report includes operational_state (active, idle, busy, offline, degraded, restricted, or unknown), evolution_state (new, evolving, stable, paused, retired, or unknown), implementation_state (functional, partially_functional, non_functional, planned, fictional, or unknown), current_location, current_activity, evolution_notes, reported_by, and evidence.

The report is a component self-description. active for the web deployment means it answered /health; it does not prove the chat widget works, that a module is an independent process, or that a minion AI was dispatched. Components in the same web process report idle while awaiting invocation. Proposed agents are marked planned/fictional only if entered as such; they are not silently added as created AIs.

The owner-authenticated read-only endpoint is GET /api/admin/ai-status. It returns the current register and latest audit events. It requires the existing administrator session and same-origin request checks. It does not expose the registry publicly or start agents.

## Views and audit history

- `list_ais()`: creation register with current availability
- `list_ais(availability="available")`: filter by availability
- `list_events()`: append-only creation and availability history
- `list_events(ai_id="...")`: one AI's history

The registry does not infer availability from code presence, deployment
configuration, or a successful build. New records default to `unknown`.
The registry and owner-authenticated API are wired in the feature branch. Runtime status remains unavailable if the database is not configured or reachable. The system does not activate agents or grant permissions.
