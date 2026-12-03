# GreenCo Video Evolution Engine

The first implementation adds a provider-neutral video production planning and feedback-adaptation layer to the concierge request path.

## What it does now
- Recognizes common film, commercial, animation, documentary, explainer, and social-video requests.
- Converts a description into a versioned production plan with bounded duration, aspect ratio, resolution, stages, and scene outline.
- Creates explicit, minimized feedback records for story, pacing, visual style, audio, continuity, and accessibility.
- Produces project-local revision proposals only when the user opts in to adaptation.
- Preserves successful characteristics or proposes a targeted revision based on ratings.
- Keeps rendering, external provider calls, publishing, shared training, and automatic code/model changes disabled.

## Evolution design
The engine is designed to evolve as customers use it, without treating raw media or private conversations as training data. Adaptation is project-scoped and based on explicit feedback. Shared improvement is not enabled by this implementation. Any future aggregate learning requires separate consent, minimization, privacy/security review, retention controls, and an owner-approved governed release.

## Provider adapter contract (future)
A rendering provider adapter should accept a validated project manifest and return:
- provider job ID and state,
- generated asset references and checksums,
- per-asset provenance and license metadata,
- actual duration, aspect ratio, resolution, codec, and audio properties,
- moderation/rights-review flags,
- errors and retryability.

Provider adapters must not receive account credentials from the client. Secrets remain server-side. Every external generation call must be cost-estimated and subject to owner-approved provider and budget limits. Never fabricate a completed render from a plan or queued job.

## Required next engineering steps
1. Add tenant-isolated project and asset persistence with consent and deletion controls.
2. Implement signed provider adapters and asynchronous render workers.
3. Add secure asset storage, malware scanning, checksums, provenance, rights metadata, and retention.
4. Add timeline editing, captions, voice/audio mixing, export profiles, and render recovery.
5. Add automated continuity/accessibility/quality checks and human approval before publishing.
6. Build native/browser clients for the standalone edition and verify cross-device project continuity.
7. Run cost, load, security, privacy, and end-to-end rendering tests before enabling production rendering.
