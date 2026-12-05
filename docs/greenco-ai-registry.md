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

## Views and audit history

- `list_ais()`: creation register with current availability
- `list_ais(availability="available")`: filter by availability
- `list_events()`: append-only creation and availability history
- `list_events(ai_id="...")`: one AI's history

The registry does not infer availability from code presence, deployment
configuration, or a successful build. New records default to `unknown`.
This module is a persistence layer; a protected owner/admin page and API wiring
are a separate integration step. It does not activate agents or grant permissions.
