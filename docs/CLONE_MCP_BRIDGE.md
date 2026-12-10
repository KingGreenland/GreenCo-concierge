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


## Additional transport and authentication hardening

- Internal Clone API requests reject HTTP redirects, preserving the exact Clone host identity.
- The internal Clone interface token and external MCP bridge bearer token must each be at least 32 characters. They are separate credentials and must never be exchanged or exposed.
- The `POST /mcp` route applies a maximum of 30 requests per client IP in the configured rate-limit window.
- Offline regression tests cover redirect refusal, short-token refusal, JSON-RPC initialize, tools/list, tools/call and HTTPS enforcement.
- These tests do not replace a real authenticated MCP client handshake or owner-approved hosted smoke test.
