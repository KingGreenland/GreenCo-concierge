# Isolated Code Testing and Render Sandbox Worker

## Purpose

Project code is never executed inside the GreenCo web process. Members can submit bounded Python or JavaScript source bundles for syntax checks or unit tests. A separate background worker sends the source to a short-lived Render Sandbox, runs one fixed validation command, captures bounded output, and terminates the sandbox.

The sandbox is not a general shell or a remote terminal. Members cannot supply shell commands, environment variables, package-install commands, or network destinations.

## Current implementation

- Durable PostgreSQL job queue with member/project ownership, status history, attempt count and expiring worker leases.
- Four fixed job types: Python syntax, Python unittest, JavaScript syntax and JavaScript tests.
- Maximum 30 text files, 256 KB per file and 1 MB total source bundle.
- Safe relative file paths only; hidden files, traversal, symlinks and unsupported extensions are rejected.
- Output is bounded (default 256 KB); command timeout defaults to 120 seconds; sandbox runtime timeout defaults to 300 seconds.
- Sandbox network policy is always \`deny-all\`.
- No GreenCo API key, model key, database URL, customer secret or other application credential is passed into the sandbox.
- No public preview, artifact download, deployment or machine-control action is available from this feature.
- Every sandbox is terminated after the job. Cleanup failure marks the job failed rather than silently claiming success.

## Render SDK and image requirements

The current Render Python SDK documentation identifies version 1.13.0 and requires Python 3.11 or later. The application pins \`render==1.13.0\`. Render Sandboxes are currently public beta; APIs, limits and prices may change.

A sandbox must use a pre-imported custom image and an existing sandbox group. GreenCo intentionally does not auto-create either. The supplied \`sandbox-runtime/Dockerfile\` provides Python 3.12, Node.js, Bash, core utilities and util-linux. It must be built and pushed to a registry, then imported into the explicitly approved Render sandbox group. The image ID or name and group ID are owner-supplied environment variables.

Render currently lists these plans:

| Plan | Resources | Memory charge |
|---|---:|---:|
| \`1c-2g\` | 1 CPU, 2 GB | $0.038/hour |
| \`2c-4g\` | 2 CPU, 4 GB | $0.076/hour |
| \`4c-8g\` | 4 CPU, 8 GB | $0.152/hour |
| \`8c-16g\` | 8 CPU, 16 GB | $0.304/hour |

CPU is billed at $0.12 per CPU-hour based on actual CPU usage. Provisioned memory is billed while the sandbox is running; suspended sandboxes are not billed for CPU or memory. Render documents that the sandbox service is in public beta and these prices may change. See [Render Sandboxes SDK](https://render.com/docs/sandboxes-sdk-python) and [Sandbox limits and pricing](https://render.com/docs/sandboxes-limits).

## Owner-only environment configuration

The feature is disabled unless all gates and resource identifiers are present.

On both the web service and the private worker service, configure:

- \`CODE_SANDBOX_ENABLED=true\`
- \`CODE_SANDBOX_PROVIDER_APPROVED=true\`
- \`CODE_SANDBOX_SPEND_APPROVED=true\`
- \`CODE_SANDBOX_WORKER_ENABLED=true\`
- \`RENDER_WORKSPACE_ID\`
- \`RENDER_SANDBOX_GROUP_ID\` — existing group; never auto-created
- \`RENDER_SANDBOX_IMAGE_ID\` — image already imported into that same group
- \`RENDER_SANDBOX_PLAN\` — explicit plan selection; no default is used

Configure \`RENDER_API_KEY\` on the private worker only. The public web service does not need the Render API key. Use a scoped key with sandbox lifecycle Write and sandbox execution/file-transfer Execute permissions; do not grant service, deployment, database or environment-variable write access.

The worker publishes a PostgreSQL heartbeat every 30 seconds. The web API reports sandbox testing as available only when a heartbeat is fresh (90 seconds or less), and refuses to queue jobs while the worker is offline. A plan selection is not itself spending approval. GreenCo's standing rule remains no purchase or paid service activation without explicit owner approval.

Optional bounded settings:

- \`CODE_SANDBOX_RUNTIME_TIMEOUT_SECONDS\` — 60 to 600, default 300
- \`CODE_SANDBOX_COMMAND_TIMEOUT_SECONDS\` — 1 to 300, default 120
- \`CODE_SANDBOX_MAX_OUTPUT_BYTES\` — 1 KB to 1 MB, default 256 KB

## Worker deployment

The worker is not currently deployed or configured in Render. After owner approval, create a separate Render Background Worker using the repository and the command:

\`\`\`bash
python sandbox_worker.py
\`\`\`

Configure the approval flags and non-secret resource settings on the worker, and keep the Render API key on the worker only. Do not put the Render API key in the web service, browser, project source, sandbox image, or sandbox environment. Do not expose the worker as a public web service. The worker polls the PostgreSQL queue, claims jobs using \`FOR UPDATE SKIP LOCKED\`, and reclaims expired leases at most once.

## Current limitations

- Sandbox jobs test source pasted into the member workspace. Quarantined project attachments are not sent to the sandbox.
- No generated artifact bundle is downloaded or stored yet.
- No arbitrary shell, package manager, browser, internet access, database, external API or cloud credential is available inside the sandbox.
- The runtime image currently includes Python and Node.js only; other languages and CAD/engineering tools require separately reviewed images.
- No automatic code generation is connected to the sandbox. The model gateway remains separately disabled until provider and spend approval.
- No production worker, sandbox group, image import or sandbox has been created. No Render spend has occurred from this implementation.

The next build step is artifact generation and controlled artifact storage, followed by reviewed build/test pipelines. Any later network-enabled build step must use a separate explicit egress allowlist and human approval.
