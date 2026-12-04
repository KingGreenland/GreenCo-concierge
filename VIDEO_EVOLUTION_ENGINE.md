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
## Movie casting and portrait selection patch

The Media Creator now has a dedicated `/media-creator` workspace in the candidate branch. It supports cast entries using:
- a personal photo upload,
- a GreenCo starter stock portrait,
- a downloaded picture selected from the device, or
- an original generated-character placeholder.

Each entry includes an actor/character name and assigned role. Rights confirmation is required for every image. If the entry represents a real person, likeness permission is required; voice use has a separate consent gate. The workspace sends only the cast metadata to the video planner; image bytes remain in the browser and are not uploaded. The planner emits a `greenco.video-cast.v1` manifest and a casting/likeness-review production stage.

**Current boundary:** this is a cast-planning and local-preview patch. It does not yet upload or privately store cast images, generate or animate likenesses, clone voices, synthesize performances, or render a movie. Those capabilities require a secure member-scoped asset service, verified consent records, approved media-generation provider adapters, and end-to-end tests. Stock portrait previews are externally hosted sample imagery; production stock licensing and local caching remain to be implemented.
## Expanded fictional character catalog and stock-photo sourcing

The Media Creator includes catalog groupings for featured leads, supporting cast, everyday roles, fantasy/mythical, science-fiction/robots, historical, action/adventure, professional roles, animation, and background extras. Two original fictional starter profiles are included: a petite adult blonde lead with a glamorous customizable look, and a large muscular adult male action lead. Each profile can be edited through presentation, body build, hair, hair color, wardrobe, and visual-style fields. These are text-based character design presets; they are not finished generated portraits or video performances.

### Third-party photo sourcing rules

Do not scrape random people's profiles, social networks, or arbitrary websites to compile a face catalog. Use only provider-approved search/API access or assets with documented rights suitable for the intended use. Pexels' API permits access to its photo/video library subject to its terms and attribution guidance, but its current API page states that new API key issuance is paused; Pexels also prohibits bulk/systematic extraction for unauthorized dataset or competing-library purposes. Unsplash API use requires hotlinked API image URLs and photographer/Unsplash attribution, and the API terms prohibit unapproved aggregation that prevents attribution. GreenCo should therefore use an approved provider integration with attribution and license metadata, not bulk-download or mirror either provider's catalog. A provider key and approval are not yet configured.

### Current implementation boundary

The new appearance/build fields are validated and included in cast manifests. The two featured presets are fictional character specifications only. They do not yet contain generated portrait images. The four existing remote starter photos remain preview samples only and must not be treated as a complete or GreenCo-owned image library. Actual catalog search requires an approved provider connection; private image storage, generation, animation, voice, and rendering remain separate future integrations.


## Expanded character dynamics and starter archetypes

The Media Creator is being expanded with editable, adult fictional archetypes across featured leads, supporting cast, everyday roles, fantasy, science fiction and robots, historical fiction, action and adventure, professional roles, animation, and background extras. Character profiles can carry adult age range, stature, presentation, body build, hair, hair color, complexion, eye color, facial details, personality, movement style, voice style, wardrobe, accessories, and visual style. Voice style is descriptive only; it does not create or clone a voice.

The category browser is a starter archetype catalog, not an external stock-photo search or a library of finished portraits. Existing image rights and real-person consent requirements remain in force. Actual image generation, animation, voice performance, and rendering remain disabled pending approved integrations and testing.
