# GreenCo Clone MCP Bridge

**Endpoint:** https://greenco-concierge-evolution-test.onrender.com/mcp  
**Service:** `srv-dc9j8jou01pc73a9sa10`  
**Repository branch:** `fix/librarian-retrieval-observability-and-gap-gating`

This is a remote MCP Streamable HTTP endpoint for the isolated development clone only.

## Tools

- `clone_status` — verify clone identity, capability flags, and Master isolation.
- `site_inventory` — list the cloned repository's top-level structure and key architecture documents.
- `read_site_document` — read an allowlisted architecture or website document (`README`, product index, program reconciliation, agent plan, clone interface, acceptance report, homepage, master capability blueprint, or tonight's controlled workload).
- `concierge_message` — send a bounded development request to the clone and return its response.

## Security boundaries

- HTTPS only.
- Separate bearer secret: `GREENCO_MCP_BRIDGE_TOKEN`, stored as a Render environment variable.
- The bridge never accepts caller-supplied destination URLs.
- Internal Clone API calls reject redirects, so an HTTP redirect cannot move a request to a different host.
- The MCP endpoint applies a per-client request limit and requires a bridge bearer token of at least 32 characters.
- The bridge hard-pins the clone host and verifies the clone service identity before message handoff.
- The Master Concierge is never used as a fallback.
- Spending, production deployment, and unattended external actions are not granted by this bridge.
- Calls emit structured audit records to Render application logs. Prompt bodies and bearer secrets are not logged.

## Render configuration

The Render service must retain the existing `GREENCO_CLONE_INTERFACE_TOKEN` and have `GREENCO_MCP_BRIDGE_TOKEN` configured. The latter is generated separately and must never be committed to Git or pasted into source files. Rotate it in Render if it is exposed.

## Connecting an MCP client

Use the endpoint above with Streamable HTTP and bearer-token authentication where the client supports it. For a ChatGPT custom app, check the current plan and workspace requirements and use the authentication methods offered by ChatGPT's custom MCP connection flow. Do not disable authentication to work around a client limitation.

## Acceptance status

The bridge code and route are committed. Render reported the build successful and the service live for the bridge deployment. The MCP initialize/list/call exchange and an actual Concierge message still require an authenticated MCP client test; a successful Render deployment alone does not prove those end-to-end operations.

## Master development design

The controlling staged product and system architecture is [MASTER_CAPABILITY_BUILD_BLUEPRINT.md](MASTER_CAPABILITY_BUILD_BLUEPRINT.md). The clone's `read_site_document` tool exposes it as `master_build_blueprint`.

The immediate queue is [TONIGHT_CONTROLLED_WORKLOAD.md](TONIGHT_CONTROLLED_WORKLOAD.md), exposed as `tonight_workload` through `read_site_document`.

## Clone operating-log tools

The authenticated bridge also exposes two read-only tools:

- `operating_log_inventory` lists only the fixed allowlist of clone agent/system streams. It filters out all Master Concierge records.
- `read_operating_log` reads at most 5 sanitized events from one allowlisted clone stream, supports cursor pagination by event ID, and returns recent hash-chain verification.

The clone web route is `GET /api/clone-interface/operating-logs`. It requires the clone interface bearer token, rejects requests outside clone mode, validates the stream against a fixed allowlist, and never accepts an arbitrary system ID. The underlying operational event store is append-only and redacts credential-like metadata. This read API does not grant log-write, work-order, deployment, or permission authority.

## Clone internal testing and recovery tools

The bridge exposes three clone-only tools for oversight:

- `clone_internal_test_status` returns the 13-role tester roster, source classification summary, and synthetic recovery snapshot.
- `run_clone_agent_tests` runs the 13 independent agent identity/component-plan checks.
- `run_clone_offline_tests` runs the static/synthetic source suite and synthetic recovery drill.

The two run tools are bounded, offline-only operations. They do not perform network scans, database probes, project-code execution, deployment, publication, or production mutation. They write test results to the relevant clone operating-log streams. All three endpoints require HTTPS plus the clone bearer token, verify clone mode, and explicitly exclude the Master Concierge.

The additional `run_clone_protected_diagnostics` tool is separately owner-gated. It performs only two read-only PostgreSQL SELECT statements against the clone database, one TCP connection to the exact private host/port parsed from the clone's DATABASE_URL (no payload), and five loopback GET requests to the clone's `/health` endpoint. It refuses to run unless the clone-specific owner-approval environment flag is enabled. It performs no DDL/DML, network scanning, public-IP connection, project-code execution, or production access.


## ChatGPT connection requirements (checked 2026-12-08)

OpenAI's current Help Center states that custom MCP server connections with full tool support are available on ChatGPT Business and Enterprise/Edu. Pro can connect custom MCP servers with read/fetch permissions only; Free does not currently support custom MCP server connections. Custom MCP setup is web-only, not mobile.

For an eligible account/workspace:

1. Open ChatGPT on the web.
2. Open Plugins and choose the plus button, then **Add custom MCP server** (the legacy workspace flow may instead be under Settings/Workspace settings → Apps → Create).
3. Name the app and enter `https://greenco-concierge-evolution-test.onrender.com/mcp` as the public HTTPS endpoint.
4. Configure authentication so the request sends `Authorization: Bearer <GREENCO_MCP_BRIDGE_TOKEN>`. The bridge expects this dedicated MCP token; do not use or expose the internal `GREENCO_CLONE_INTERFACE_TOKEN`, which remains server-side in Render.
5. Review the discovered tool list and risk warning. Enable only the tools you intend to use.
6. Test in a new web conversation by selecting or @-mentioning the app. First call `clone_status`; confirm the clone ID and `master_concierge_connected=false` before calling `concierge_message`.

If the available ChatGPT connection flow cannot send the required Bearer header, do not disable authentication. Update the bridge to a supported auth flow first. Never paste either token into a conversation, issue, source file, or log.

Official guidance: https://help.openai.com/en/articles/12584461-connecting-custom-mcp-servers-in-chatgpt
