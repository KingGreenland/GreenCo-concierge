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

## Agent program workbench

The Clone exposes a governed source workbench to connected AI agents and the authenticated Clone MCP bridge. Each of the 12 Clone service-level AI roles receives its own `internal_test_access` facade, and the Clone knowledge-research worker receives a separate non-privileged facade even though it is not counted as a service-level tester profile. Master identities are excluded. The facade now provides:

- `program_workbench_capabilities()` — declares available and unavailable operations.
- `program_source_inventory(repository_root)` — returns a bounded allowlisted source inventory with SHA-256 hashes and sizes.
- `read_program_source(relative_path, repository_root)` — reads one allowlisted UTF-8 source/document file.
- `review_program_project(files, title, project_context)` — performs deterministic static review of a supplied multi-file project.
- `propose_program_changes(changes, repository_root)` — creates a hash-pinned unified diff proposal.

The MCP bridge exposes corresponding tools: `verify_clone_bundle`, `program_source_inventory`, `read_program_source`, `review_program_project`, and `propose_program_changes`. The bundle manifest is `CLONE_RUNTIME_MANIFEST.json`; its offline verifier is `scripts/verify_clone_bundle.py`; the source-only ZIP packager is `scripts/build_clone_bundle.py`. The packager includes only manifest-listed files, verifies the source bundle first, rejects output paths inside the repository, and never packages credentials, user data, database contents, or Git history. Each bridge call first verifies the exact Clone identity, service ID and `master_concierge_connected=false`.

The workbench is deliberately read-and-propose only. It excludes secrets, hidden/private/generated directories, symlinks and unsupported file types; enforces file and aggregate size limits; rejects path traversal; and requires an exact SHA-256 match before proposing an update to an existing file. A proposal is currently returned in memory to the calling agent/client; durable proposal storage is not yet implemented. A proposal does not write files, commit, execute, deploy, or change infrastructure. Owner review, independent tests, and a separate approved repository-write path are required before any source change is accepted.

The Clone declares Python 3.12.10 in `.python-version` and pins `render==1.13.0` in `requirements.txt`. Current official Render documentation specifies Python SDK 1.10.0 or later and Python 3.11 or later for Sandboxes; this source-level compatibility check therefore passes. The workspace sandbox group and runtime environment have not yet been verified. The existing `sandbox_runner.py` remains a separate, fail-closed execution gate. Render Sandbox execution requires the SDK, configured credentials, an explicitly selected sandbox group, an owner-controlled enable switch and per-run approval. It is not enabled by the workbench and does not receive the Render API key inside the guest.

The authenticated `clone_status` response also reports the current program-workbench capability contract and the sandbox runtime readiness record (installed SDK version, Python compatibility, credential/group presence, deny-all policy and owner enablement state). These are readiness indicators only; the endpoint does not create a sandbox or enable execution.


### Agent operating-log isolation

Each agent facade has a separate local JSONL operating log under the runtime temporary directory. It remains local and non-durable until database identity and Clone service-scope isolation are proven. Database-backed reads/writes are enabled only when both the exact Clone Render service ID and `GREENCO_CLONE_DB_ISOLATED=true` are present. This is separate from the Matrix write gate. No Master service may satisfy the Clone service-ID check.


### Database access gate

All normal application database access and schema initialization are blocked until the exact Clone Render service ID and `GREENCO_CLONE_DB_ISOLATED=true` are both verified. A separate owner-approved read-only diagnostics path remains available only for bounded protected checks. Matrix writes still require their own Matrix isolation/approval gate. This prevents accidental reads or writes against an unverified shared database.

The Clone status response also exposes non-secret runtime gate state: sandbox SDK/Python readiness, normal database-access gate, owner-approved protected-diagnostics gate, Matrix flag state (configuration only, not an authorization claim), and operational-log sink. Agents must consult these fields before attempting an operation and must not retry blocked database or Matrix operations by switching to Master.
