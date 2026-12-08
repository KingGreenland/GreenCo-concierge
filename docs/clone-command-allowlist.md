# Clone-only allowlisted command interface

The existing Clone widget and natural-language route remain unchanged:

- `GET /api/clone-interface/status`
- `POST /api/clone-interface/command`
- `GET /api/clone-interface/operating-logs`
- `GET /api/clone-interface/internal-testing`

The additional structured command gateway is separate and uses:

- `GET /api/clone-interface/command-status`
- `POST /api/clone-interface/commands`

Both new endpoints require HTTPS, the exact Clone Render service identity, and `Authorization: Bearer <GREENCO_CLONE_INTERFACE_TOKEN>`. The client pins the exact host `greenco-concierge-evolution-test.onrender.com`; redirects and alternate hosts are rejected.

## Allowlisted commands

- `get_status`: Clone identity and read-only database connectivity.
- `get_roster`: Clone-visible agent roster; Master Concierge is excluded.
- `get_agent_report`: one allowlisted Clone agent's registry status.
- `get_operating_logs`: the agent's hash-chained operational events plus chain verification. Only IDs in the Clone log allowlist are accepted; `greenco-master-concierge` is not in that allowlist.
- `get_runtime`: read-only coordinator worker/runtime status and bounded recent events.
- `submit_work_order`: creates a queued work item with approval required.

Every work-order response must preserve `approval_required=true`, `execution_authorized=false`, and `deployment_authorized=false`. The interface cannot approve work, deploy, spend, change credentials, execute arbitrary code, or route to the Master Concierge.

## Client

Use `greenco_clone_command_client.create_client()` from a trusted GreenCo runtime with `GREENCO_CLONE_INTERFACE_TOKEN` set in its secret environment. Never place the token in source control, command arguments, task payloads, or logs.

## Separation from the existing interface

The older Clone-only natural-language route remains available for the existing widget/client. The structured gateway is an additional narrow operator surface; it does not replace existing routes, operating-log endpoints, internal-testing endpoints, or other Clone application features.

This is source-level integration only until exact-head CI, isolated Clone runtime acceptance, and a client round-trip pass. No Render environment variable, deployment, or production service was changed by this branch.
