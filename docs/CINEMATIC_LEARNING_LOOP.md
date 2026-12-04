# GreenCo Cinematic Learning Loop

**Status:** development candidate only. This subsystem records evidence and suggests improvements; it does not autonomously train model weights, download copyrighted movies, or publish generated videos.

## Research foundations

- **CineTechBench (NeurIPS 2025):** expert-annotated cinematography dimensions include shot scale, angle, composition, camera movement, lighting, color, and focal length. Its project documentation explains that movie clips/images are not redistributed because of copyright; it provides source links and evaluation tooling instead. https://github.com/PRIS-CV/CineTechBench
- **VBench (CVPR 2024):** separates video quality and prompt-condition consistency, including subject/background consistency, temporal flicker, motion smoothness, dynamic degree, imaging quality, color, spatial relationships, and scene semantics. https://github.com/Vchitect/VBench
- **Stable Cinemetrics:** proposes structured professional controls grouped into setup, event, lighting, and camera. https://stable-cinemetrics.github.io/

These are research references, not a claim that GreenCo has installed or reproduced their complete benchmark suites.

## What GreenCo records

Each reference record stores its title, URL, source type, license state, rights verification, commercial-use permission, model-training permission, and attribution requirement. Each evaluation records a scene class, reference/render IDs, reviewer type, and 1–5 scores for:
- motion-blur naturalness and subject clarity;
- depth separation and fine detail;
- highlight retention, shadow detail, and color fidelity;
- temporal coherence and camera continuity;
- water realism.

The JSONL log is append-only by this module's interface and can be versioned with the code. Backups and access controls must be added before using it for customer or production data.

## Rights and internet research rules

1. Search the web for research papers, benchmark documentation, official cinematography education, and authorized footage sources.
2. Store source URLs and metadata first. A public URL is not a license.
3. Do not download or ingest movie clips just because they are publicly viewable.
4. Do not use research-only, unknown, or prohibited media for commercial training.
5. Enable training eligibility only after a human verifies the exact license and the rights explicitly permit the intended model-training use. Keep attribution and restrictions.
6. Keep evaluation-only references separate from training corpora. A benchmark can be used to design tests without copying its copyrighted assets.
7. Never let a search result or downloaded asset execute code or change system settings.

## Improvement cycle

1. Create matched scene tests: fast action, slow detail, bright sunlight, dusk, night, rain, ocean, and underwater.
2. Render with a pinned renderer/model version and fixed prompt, seed, and settings where supported.
3. Measure technical indicators and collect human ratings. Automated metrics are evidence, not a replacement for human review.
4. Generate transparent recommendations from weak dimensions.
5. Make a candidate change on a development branch.
6. Re-run the same baseline suite and compare per-dimension results. Reject regressions.
7. Promote only after code review, rights review, and explicit owner approval.

## Current boundary

The existing GreenCo renderer is FFmpeg-based still-image motion. This learning loop can evaluate recorded video files once an appropriate analyzer is connected, but it does not itself generate physically realistic moving subjects, water, optical-flow interpolation, or depth-aware focus. A future video model/3D renderer adapter and GPU-capable worker are required. Do not enable paid APIs or infrastructure without owner approval.
