# GreenCo Video Rendering and Quality System

## Implemented: local MP4 renderer (v1)

```python
from video_renderer import render_video

result = render_video(
    [
        {"image_path": "scene-01.jpg", "duration_seconds": 4,
         "usage_rights_confirmed": True},
        {"image_path": "scene-02.jpg", "duration_seconds": 5,
         "usage_rights_confirmed": True},
    ],
    asset_root="/private/project/assets",
    output_dir="/private/project/exports",
    profile="preview",
    output_name="film-cut-001.mp4",
)
```

The renderer:
- Assembles approved local still images into an actual H.264 MP4 file.
- Adds a subtle Ken Burns zoom to each scene and joins scenes in timeline order.
- Supports optional licensed background audio, trimmed to the finished runtime with a fade at the end.
- Supports preview (1280×720/24 fps), standard (1920×1080/24 fps), and cinema (3840×2160/24 fps) export profiles.
- Uses FFmpeg without a shell, accepts only files inside the designated project asset folder, rejects path traversal, and requires rights confirmation for every asset.
- Inspects the actual encoded MP4 with ffprobe and returns a technical quality report.
- Does not publish, call a paid service, fetch remote media, or silently overwrite an existing export.

## What this version is—and is not

This is a working still-image-to-video editor/exporter. It is not yet a full generative video system. It cannot create original moving performances, photorealistic actors, physics-based action, lip sync, or cinematic camera footage from a text prompt. Those require later generation/animation adapters and a secure asset pipeline. The current character catalog is still planning metadata and is not automatically converted into character footage.

## Technical picture-quality standard

| Profile | Output | Frame rate | Encoder target |
|---|---:|---:|---|
| Preview | 1280×720 | 24 fps | H.264, CRF 23 |
| Standard | 1920×1080 | 24 fps | H.264, CRF 19 |
| Cinema | 3840×2160 | 24 fps | H.264, CRF 17 |

All profiles use yuv420p for broad playback compatibility. These are export settings, not a guarantee of source-image detail. Upscaling a low-resolution image to 4K does not create 4K detail.

## Quality benchmark and comparison method

Use the Sony Pictures Entertainment official 4K trailer for *Klara and the Sun* as a public visual-reference example: https://www.youtube.com/watch?v=wixzainceAE. It is a reference for professional framing, exposure, color, motion, shot rhythm, and continuity—not an asset to copy or a source file to incorporate into GreenCo. No trailer footage is downloaded or redistributed by this renderer.

The automated report currently measures only encoded technical properties: dimensions, frame rate, H.264 codec, pixel format, duration, and nonempty output. It does not claim perceptual equivalence to a studio movie. A proper next benchmark needs an authorized local reference clip or a user-supplied licensed comparison file, then frame sampling and human review for sharpness, exposure, color, compression artifacts, motion cadence, scene transitions, and character continuity. Keep reference files outside production asset catalogs unless their license explicitly permits that use.

## Host requirement and deployment boundary

FFmpeg and ffprobe must be installed on the host. The current Render Python build command only installs Python requirements and does not install these system binaries. Therefore this module can be exercised in a test/worker environment with FFmpeg installed, but live Render export remains unavailable until a separately reviewed deployment change provisions FFmpeg or a dedicated render worker. No production deployment or paid provider has been enabled by this change.

## Next evolution stages

1. Add a proper timeline model with per-shot in/out points, transitions, title cards, captions, and audio tracks.
2. Add secure private asset storage, malware scanning, checksums, rights/license provenance, consent records, and deletion controls.
3. Add generated/animated character performances through an approved provider adapter, with per-job cost approval and provider-side safety checks.
4. Add visual QA: sampled-frame sharpness, exposure/clipping, color consistency, compression, scene similarity, and continuity review.
5. Add worker queue, progress, cancellation, retry, resource limits, render recovery, and tenant isolation.
6. Add a controlled browser preview/player and downloadable export flow.
7. Benchmark against a licensed studio reference clip. Do not claim “movie quality” until the reference review and repeatable tests demonstrate it.

## Safety and evolution controls

Feedback can propose project-local revisions only when the user opts in. Raw private footage, voice samples, and conversations are not shared training data. Code and model updates require separate tests and owner-approved release; customer projects never automatically rewrite the renderer.


## Sampled-frame visual diagnostics (v1)

The candidate also includes `video_quality.py`. It samples one frame per second at a fixed 160×90 analysis size and reports average luma, contrast spread, edge detail, clipped-pixel fraction, and near-identical adjacent samples (a coarse freeze indicator). Its reference comparison reports metric deltas and a clearly labeled metric-alignment percentage.

This is a screening aid, not a cinematic quality score. The comparison is meaningful only for comparable shots, similar framing, and similar scene selection. A high alignment score cannot establish matching realism, acting, composition, motion, continuity, or professional finishing. The next benchmark stage needs a licensed local studio reference clip with matched shot categories and human review.


## Scene-aware cinematography controls (v1)

Every storyboard shot can now carry a \`cinematic_style\` object. Defaults preserve the source image without forced day-for-night or orange tinting:

\`\`\`python
{
    "lighting": "night",
    "environment": "ocean",
    "action_pace": "fast",
    "camera_move": "tracking",
    "water_motion": "breaching_surf",
    "preserve_natural_color": True,
    "preserve_shadow_detail": True,
    "preserve_highlight_detail": True
}
\`\`\`

### Lighting and environment targets

- **Bright sunlight:** protect highlight detail, avoid washed-out skies and blown reflections, retain fine texture.
- **Night / dark scenes:** preserve intentional black levels while retaining useful shadow detail; never brighten every night scene to daylight.
- **Dusk / orange glow:** preserve warm practical light and sunset color without turning the entire frame orange or clipping the glow.
- **Rain / wet surfaces:** retain reflections and fine rain detail without excessive sharpening or artificial shimmer.
- **Ocean / water:** identify calm surface, rain ripples, rolling surf, breaking wave, breaching surf, or underwater current as distinct shot intents.

The exposure limits are shot-specific screening ranges, not rigid creative rules. A deliberately silhouetted night shot or bright sun flare can require a human-approved exception.

### Camera and movement intent

Each shot can specify locked, slow push-in, slow pull-out, pan left/right, tracking, subtle handheld, crane up/down, or orbit. Slow, natural, fast, and extreme action pace are recorded independently. The renderer currently applies a digital crop/zoom/pan to still images; it does **not** create actual actor movement, handheld parallax, a moving vehicle camera, or real tracking footage. True camera motion requires video footage or a future generative/3D scene adapter.

### Water realism requirement

Water is treated as its own motion problem, not a color filter. The pipeline must preserve wave direction, crest shape, foam breakup, spray, droplets, reflections, surface tension cues, and consistent motion between frames. A still-image Ken Burns effect cannot synthesize these physical properties. Water scenes therefore carry a mandatory full-resolution human review flag in the cinematic QA report. The future video-generation/3D adapter must be benchmarked on rain, rolling waves, breaking surf, and breaching water separately.

### Motion QA

Visual analysis now samples at 8 frames per second and reports exposure, highlight/shadow clipping, contrast, edge detail, saturation, duplicate-frame ratio, and cadence irregularity. This is a screening signal only: it cannot establish natural water physics or prove smooth 24/48/60 fps motion. Fast action needs full-rate playback and subject-framing review. Slow motion needs suitable high-frame-rate source footage or a real temporal generation process; duplicating frames is not acceptable slow motion.

### Example per-shot render request

\`\`\`python
scene = {
    "image_path": "assets/night-ocean-shot.jpg",
    "duration_seconds": 5,
    "usage_rights_confirmed": True,
    "cinematic_style": {
        "lighting": "night",
        "environment": "ocean",
        "action_pace": "fast",
        "camera_move": "tracking",
        "water_motion": "breaking_wave",
    },
}
\`\`\`

The current renderer can apply the digital tracking crop to the still. It cannot make the wave break or breach realistically. That requires actual moving source footage or the next animation/generative stage.
