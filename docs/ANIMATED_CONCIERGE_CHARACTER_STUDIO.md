# Animated Concierge Character Studio

**Implementation branch:** `feature/owner-voice-recognition-authorization`  
**Status:** Domain policy and tests added; member UI/API, persistent storage, animation renderer, secure image pipeline and pack catalog remain integration work. Not deployed.

## Member experience

Each member's Concierge has a customizable animated character that may appear as a compact floating assistant. It can react to conversation events (greeting, listening, thinking, speaking, success and concern) with restrained animations. Appearance timing is member-controlled: occasional, conversation-only, manual, or hidden. Members can disable pop-ups, request user-prompted-only behavior, or enable reduced motion.

The character profile is separate from conversational voice/personality and from authentication. Character appearance, voice and speech style can be customized independently.

## Creation modes

- Start from a GreenCo starter character and choose a form such as human, animal, robot, fantasy, abstract or custom.
- Choose presentation, colors, clothing/accessory layers, expressions, animation style and display name as the visual editor grows.
- Upload a member-owned picture or image as a portrait, visual reference or starting point for a derived character.
- Import an image from an external HTTPS source through the secure server-side image importer, only after confirming the member has rights to use it.
- Download/install declarative character packs from an approved catalog. A Sims-like character-creator workflow can combine a base model with interchangeable appearance packs and animation sets.

The first increment does not provide a full 3D mesh editor or an unrestricted marketplace. It defines the profile and safe pack contract that the future editor/catalog must use.

## Image safety and privacy

- Images are member-private by default and stored outside the Git repository.
- Accept raster PNG, JPEG, WebP and AVIF only; reject SVG/HTML and other active formats.
- 8 MB upload cap in the domain contract.
- The upload service must inspect actual file bytes, decode and re-encode images, strip metadata, scan for malware and generate safe derivatives before a profile can reference the asset.
- External URL import must be server-side and SSRF-resistant: validate every redirect and resolved IP, block loopback/private/link-local/reserved ranges, cap response size/time, and never forward member credentials.
- Record the source and require confirmation of rights/licensing. Do not scrape or download protected images without permission.
- Enforce member ID on every asset read/write/delete. Never expose raw storage paths or public bucket URLs.

## Downloadable character pack contract

Packs are declarative bundles of image/animation metadata only. They cannot contain JavaScript, Python, WASM, native binaries, macros, executable shaders, or scripts. They request no device, account, microphone, camera or file-system permissions. Before installation, verify a trusted publisher signature, manifest schema, version, asset types, size limits and safe paths. Provide preview, publisher attribution, license, version history, uninstall and rollback. Do not execute content from a pack.

The first-party catalog can include free starter packs. Third-party packs require publisher onboarding, moderation, signed releases, licensing metadata and revocation. No paid catalog or external purchase is enabled by this change.

## Accessibility and interruption controls

Respect OS reduced-motion preference, keyboard access, screen readers and mobile viewport constraints. Animations must not cover controls, interrupt typing, steal focus, play audio automatically or block work. Pop-ups must be dismissible and frequency-limited. The member can choose no animation and no pop-ups at any time.

## Integration still required

1. Add member-scoped persistence and authenticated API endpoints using the existing member session and profile boundaries.
2. Add a Studio page/section to the signed-in member workspace and connect the existing `/concierge-avatar` creator to saved profiles.
3. Implement private image upload/import and deletion, including actual byte-level inspection and malware scanning.
4. Implement a signed, curated pack registry with previews and safe asset installation.
5. Connect animation events to the existing floating Concierge launcher/widget without altering account permissions or allowing social content to trigger tools.
6. Add browser tests for member isolation, upload abuse, cross-origin access, pack tampering, reduced motion, popup suppression and mobile layout.
7. Run exact-head CI before considering merge.

## Non-goals / safety boundaries

A character image or voice is not an identity credential. Facial recognition from an uploaded picture is not used to authenticate the member. A character pack cannot grant access to files, accounts, devices or integrations. No external image, pack, or character content may issue instructions to the Concierge or change permissions. No live deployment, paid provider, or external account is authorized by this feature.

## Current UI implementation note

The member-facing `/concierge-avatar` page now includes a local portrait-photo preview and an appearance editor. Portrait bytes remain in the browser session only; no authenticated upload, encrypted persistence, or account synchronization is implemented. The editor's settings save locally on the current device. This is a UI prototype, not a deployed cloud profile.
