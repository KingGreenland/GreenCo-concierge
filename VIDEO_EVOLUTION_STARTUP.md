# Video Evolution Isolated Development — Startup Record

## Ownership and separation
- Product: GreenCo Video Evolution Engine.
- Development branch: `feature/video-evolution-isolated-development`.
- Base: `feature/video-production-package-v2`.
- Oversight: Master Concierge test clone on the separate Render evolution-test service.
- The video engine remains a separate program. Do not merge it into the Concierge application or alter the production Concierge.

## Development starting point
This branch carries forward the provider-neutral video project planner and production-package builder, and adds the first local FFmpeg renderer, cinematic shot controls, and sampled-frame quality diagnostics from the prior review candidate.

## Honest capability boundary
- The current renderer assembles approved local still images into H.264 MP4 with digital pan/zoom motion.
- It is not text-to-photorealistic-video generation and does not synthesize natural animal, human, weather, or water motion.
- FFmpeg and ffprobe are external runtime dependencies; the Render Concierge test service is not the video renderer and does not currently host this engine.
- No render, playback comparison, or automated test is claimed completed by this startup commit.

## First real-world reference
- Title: Kodak 16mm film — Nature of Australia
- Creator: ssimple
- YouTube: https://www.youtube.com/watch?v=Ct0oUtkSU9A
- Published: 2023-11-25
- Captured on Arriflex 16S with Kodak Vision3 200T/500T; filmed in Lamington National Park.
- Independent archive records CC BY 3.0 attribution licensing. Preserve attribution and license notice if any source material is reused.
- Initial use: visual observation and benchmark reference only. No source frames or audio are copied into the renderer. No download, training, redistribution, or incorporation unless the license terms and provenance are verified for the exact use.

## Concierge oversight work package
1. Inventory exact engine commit, dependencies, available FFmpeg/ffprobe, sample assets and prior experiment records.
2. Record neutral scene observations from the real reference: natural light, film grain, texture, depth, camera movement, subject motion and ambient sound.
3. Establish a reproducible baseline and report separately: frame detail, color/exposure, natural appearance, temporal continuity, render time, frame rate, memory and output metadata.
4. Identify the largest evidence-backed quality gap and prepare a bounded coding task with expected benefit, effort, dependencies and regression risk.
5. Make changes only on this isolated video branch or a disposable sandbox; preserve a rollback point.
6. Produce two independent recreations from neutral written observations, not copied frames or creator-style imitation.
7. Compare full sequences and retain metrics, failures and revision identifiers.
8. Do not claim real-world motion generation until an actual motion-capable engine is integrated and its outputs are reviewed.
9. Do not merge, deploy, spend money, access production credentials, or publish without separate approval.

## Immediate engineering blockers
- Connect this standalone video branch to a disposable execution environment with FFmpeg/ffprobe.
- Run the video-specific unit tests and renderer integration tests on the exact branch head.
- Build secure, project-scoped asset storage and rights/provenance metadata before accepting user uploads.
- Add a motion-capable generation or animation engine; the current renderer only moves still images.
- Add persistent experiment records and a verified concierge-to-video work interface.

## Release boundary
No production merge or deployment. The Concierge may review and propose work, but this record does not represent an autonomous running agent or a completed render.

## Disposable worker clone deployment — 2026-12-08

- Separate Render web service: greenco-video-evolution-test.
- Service ID: srv-dcbnas6tlv9c738087kg.
- URL: https://greenco-video-evolution-test.onrender.com.
- Branch: feature/video-evolution-isolated-development; Dockerfile: Dockerfile.video-worker.
- Plan/region: free / Ohio. Automatic deploy is disabled.
- Live deploy: dep-dcbnaui2unsc73engb9g.
- Original synthetic PPM test assets are bundled under video-assets/clone-smoke.
- Worker environment stores its HMAC secret only in Render. Asset root is /app/video-assets; output root is /tmp/video-output.
- Runtime smoke test passed at 2026-12-08T03:12:56Z: signed HMAC request/response, FFmpeg MP4 render, technical quality gate, and unpublished result.
- Storage limitation: output is ephemeral; no persistent disk or artifact download/persistence has been provisioned. Do not publish or represent this worker as production-ready until durable artifact retrieval is implemented and separately accepted.
- Concierge-to-worker signed smoke test is the next integration gate. Coordinator dispatch remains disabled.
