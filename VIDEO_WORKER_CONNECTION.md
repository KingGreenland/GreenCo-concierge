# GreenCo Video Worker Connection

## Separation
The Video Evolution Engine remains a separate program and runs as its own worker service. The Master Concierge only places a durable work order on its PostgreSQL queue and invokes the registered `video` adapter. The adapter calls the worker over HTTPS using a shared secret held only in server environment variables.

## Protocol
- Concierge -> worker: `POST /v1/render`, signed HMAC-SHA256 over timestamp + newline + exact request bytes.
- Worker -> Concierge: JSON response signed with a fresh timestamp and HMAC-SHA256.
- Both sides reject missing/short secrets; the client requires HTTPS and validates the response signature.
- The worker accepts only a bounded render manifest and a project identifier; it never accepts arbitrary shell commands, executable paths, or caller-selected asset/output roots.
- The worker's asset root and output root are fixed by server configuration. Every source image still passes the renderer's path-containment and rights-confirmation checks.
- The queue retains idempotency, leases, retry/backoff and dead-letter behavior. Output filenames are derived from the UUID work-order ID.

## Required environment
Concierge test service:
- `GREENCO_VIDEO_WORKER_URL=https://<isolated-video-worker-host>`
- `GREENCO_VIDEO_WORKER_SECRET=<same random secret, at least 32 characters>`

Video worker service:
- `GREENCO_VIDEO_WORKER_SECRET=<same random secret>`
- `GREENCO_VIDEO_ASSET_ROOT=/var/data/video-assets`
- `GREENCO_VIDEO_OUTPUT_ROOT=/var/data/video-output`

Use a persistent disk for the worker asset/output roots before treating artifact references as durable. Do not reuse production credentials or production services.

## Current limitations
- Assets must be staged in the worker's project folder before a render can run. This bridge does not scrape YouTube, download source media, or transfer arbitrary files.
- The current renderer creates MP4 from approved still images with digital camera movement; it does not synthesize natural motion.
- The response contains technical metadata, quality checks and a checksum. A separate authenticated artifact-download/storage step is required before the Concierge can persist or serve the MP4 itself.
- No service deployment, secret creation, or live render is implied by committing this protocol.
