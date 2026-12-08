# isolated clone Concierge ↔ Video Evolution Worker

The Concierge development branch registers the separate Video Evolution Engine under the `video` work-order domain.

## Dispatch path
1. isolated clone Concierge enqueues a durable `video` work order with a staged `project_id`, bounded scene manifest, and render profile.
2. PostgreSQL queue claims the job using the existing lease, priority, retry, and idempotency controls.
3. `video_worker_client.dispatch_video_job` sends the manifest to the separate worker over HTTPS.
4. HMAC-SHA256 request and response signatures authenticate both directions.
5. The worker renders only from its fixed project asset root and returns measured MP4 metadata, a checksum, a technical quality report, and an artifact reference.
6. The Concierge accepts completion only when the work-order ID matches, the response signature is valid, the render status is `rendered`, and the technical quality report passes.

## Test-service configuration
- `GREENCO_VIDEO_WORKER_URL`: HTTPS base URL of the isolated video worker.
- `GREENCO_VIDEO_WORKER_SECRET`: same random secret on both isolated services; at least 32 characters.
- Keep the existing `GREENCO_COORDINATOR_WORKER_ENABLED=true` only on the isolated Concierge test service.

## Work-order payload
The payload must contain:
- `project_id`: worker-side staged project folder identifier.
- `scenes`: 1–24 renderer scene records, each with a relative `image_path`, `duration_seconds`, and `usage_rights_confirmed: true`.
- `profile`: `preview`, `standard`, or `cinema`.

## Current blockers before a live round trip
- Worker deployment is live separately from the Concierge at the isolated Video Evolution service; FFmpeg/ffprobe are installed and its startup signed-render smoke test passed.
- Configure the same shared secret on both isolated test services and verify a Concierge-originated signed render round trip.
- Stage an original, rights-cleared sample image bundle under the worker asset root.
- Add authenticated artifact download and durable storage; the current free worker writes to ephemeral /tmp and the adapter stores metadata/checksum/reference in the queue result, not the MP4 bytes. No paid disk or external storage account is authorized.
- Then enqueue one disposable video work order and verify the complete signed request → render → signed response → queue completion path.

No production service, production credential, public publishing, or paid provider is involved in this design.
