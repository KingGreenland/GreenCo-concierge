# Clone Command Client

## Purpose

`greenco_clone_command_client.py` is a strict, standard-library client for the Clone-only REST command interface. It is not a Master client and does not support a fallback URL.

## Identity and authentication

- The only permitted base URL is `https://greenco-concierge-evolution-test.onrender.com`.
- The only permitted Render service identity is `srv-dc9j8jou01pc73a9sa10` / `greenco-concierge-evolution-test`.
- The client requires `GREENCO_CLONE_INTERFACE_TOKEN` from the caller's secret environment.
- Redirects are rejected. HTTPS, exact host, interface version, Clone identity, and disabled Master/fallback targets are checked before each command.
- Never place the token in source control, task payloads, logs, or chat.

## Supported commands

- `status()`: verifies Clone identity and reports database connectivity.
- `roster()`: reads the Clone-visible agent roster.
- `agent_report(agent_id)`: reads one agent's registry status.
- `agent_registry_events(agent_id, limit)`: reads registry events. These are not the separate hash-chained per-system operational logs.
- `runtime()`: reads coordinator worker/runtime diagnostics.
- `submit_work_order(...)`: submits a work order to the existing queue. The client requires the response to state `approval_required=true`, `execution_authorized=false`, and `deployment_authorized=false`.

There is deliberately no command to approve work, execute arbitrary code, deploy, spend, change credentials, or contact the Master Concierge.

## Example

```python
from greenco_clone_command_client import create_client

client = create_client()
print(client.status())
print(client.roster())
```

Set the Clone token in the trusted caller's environment before starting the process. Do not pass the token as a command-line argument.

## Integration boundary

This is a reusable client library for a trusted GreenCo process. It does not by itself create a ChatGPT connector or give this conversation a network tool. A separately authenticated MCP/connector host must be implemented, reviewed, deployed, and explicitly connected before ChatGPT can call these methods directly. That host must expose only the methods above and preserve the same Clone identity checks and approval gates.
