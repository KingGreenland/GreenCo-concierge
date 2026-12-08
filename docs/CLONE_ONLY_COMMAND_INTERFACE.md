# Clone-only Command Interface

## Purpose
Provide ChatGPT and other explicitly authorized operators with a narrow, authenticated command surface to the **Clone Concierge only**.

## Deployment binding
- Required Render service ID: `srv-dc9j8jou01pc73a9sa10`
- Required service name when service ID is unavailable: `greenco-concierge-evolution-test`
- Required secret: `GREENCO_CLONE_INTERFACE_TOKEN` (at least 32 characters; store only in Render secret environment configuration)
- Require HTTPS at the Render edge.
- No Master URL, Master ID, fallback endpoint, or Master command exists in this interface.

## Commands
- `get_status`: process identity and database ping.
- `get_roster`: AI registry inventory; self-reports are explicitly not execution proof.
- `get_agent_report`: one agent's registry record.
- `get_operating_logs`: agent-keyed registry events for the requested agent.
- `get_runtime`: work-order runtime and bounded recent events.
- `submit_work_order`: queues a durable item with `requires_approval=true`; it cannot approve or execute it.

## Approval and safety
The gateway cannot approve work orders, change credentials, read secrets, deploy, change infrastructure, spend money, publish, send external messages, trade, or control physical equipment. All submitted work orders remain blocked for approval until separately authorized through the owner-controlled workflow.

## Request format
POST JSON to `/api/clone-interface/commands`:
```json
{"command":"get_status","payload":{}}
```
Header: `Authorization: Bearer <GREENCO_CLONE_INTERFACE_TOKEN>`

## Important current limitation
The gateway is integrated into the Clone HTTP handler on the development branch. Runtime integration and two-way authenticated request verification must pass Clone-only tests before the interface is enabled in Render. No CI workflow is currently reporting a run for this branch, so local and hosted verification remain outstanding. Do not set the secret or deploy until the integrated branch passes those checks and the Clone listener is confirmed healthy.
