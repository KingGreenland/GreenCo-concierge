# GreenCo Clone Concierge Interface

## Scope

- Service: \`greenco-concierge-evolution-test\`
- Concierge identity: \`greenco-concierge-evolution-test\`
- Interface ID: \`greenco-clone-interface.v1\`
- Public page: \`/concierge-widget\`
- Status: \`GET /api/clone-interface/status\`
- Command: \`POST /api/clone-interface/command\`

This interface is pinned to the evolution-test clone. It does not fall back to the Master Concierge.

## Isolation controls

- Clone chat responses skip \`greenco_master_control.coordinate_chat\`.
- Conversation knowledge retrieval is attributed to the clone AI ID.
- Master-only coordinator modules do not self-register in clone mode.
- Master coordinator API routes are blocked on the clone service.
- The master-directed coordinator worker and shared component auto-connect remain disabled.
- Clone activity reporting uses the clone's own registry identity.

The coordinator worker remains intentionally disabled until clone-scoped work-order assignment and execution are independently validated.

## Authentication

The browser widget is accepted only for a same-origin request. Non-browser clients must send:

\`Authorization: Bearer $GREENCO_CLONE_INTERFACE_TOKEN\`

The token is stored in Render environment variables and is not committed to GitHub or written to application logs. Calling runtimes should store the same credential in their own secret environment.

## Python client

\`\`\`python
from greenco_clone_interface_client import create_client

client = create_client()
status = client.status()
reply = client.command("Give me your current operating status")
print(reply["message"])
\`\`\`

Set \`GREENCO_CLONE_INTERFACE_TOKEN\` in the calling runtime before using the client. The client rejects any host other than the clone service and verifies the clone identity on every response.

## Runtime limits

The current conversation engine is GreenCo's local intent-classification and symbolic-reasoning prototype, not a general-purpose language model. The interface supports bounded conversation and the existing clone command router. Model-backed autonomous reasoning, unattended external actions, spending, production deployment, and master-directed coordination are not enabled.
