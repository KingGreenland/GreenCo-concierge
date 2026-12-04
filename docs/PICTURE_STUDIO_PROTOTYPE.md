# GreenCo Original Picture and Short-Clip Observation Prototype

## What this adds

`picture_studio.py` creates an original, repeatable 1280×720 PPM landscape study using local procedural drawing. It then can hand that image to the existing FFmpeg renderer to create a short H.264 MP4 for observation. The scene uses layered sky, cloud bands, a sun glow, distant ridges, lake reflections, subtle ripples and a foreground shore.

No network imagery, third-party footage, paid API, or model-training data is used. The generated picture is an owned procedural test asset.

## Still-image inspection before rendering

`picture_quality.analyze_still_picture()` now screens the generated still directly before it enters the video renderer. It reports the same 320×180 tone, color, edge and fine-detail proxies used by the video QA layer. This catches obvious decode, exposure, clipping and texture-signal issues earlier, but it cannot certify realism or distinguish real texture from procedural detail.

## Honest quality boundary

This is a **pipeline prototype**, not a photorealistic image generator. Its purpose is to prove that GreenCo can create its own picture asset, carry it through the render path, inspect the encoded clip, and compare measurable properties. The landscape is visibly procedural and should not be accepted as a natural photograph. Genuine photorealistic generation, natural moving subjects, physically convincing water and depth-aware camera motion still require a suitable image/video generation or 3D engine.

## Run locally

```python
from pathlib import Path
from picture_studio import create_observation_picture, create_observation_clip

assets = Path("observation-assets")
picture = create_observation_picture(assets / "sunrise-lake.ppm")
clip = create_observation_clip(
    assets / "sunrise-lake.ppm",
    assets / "renders",
    output_name="sunrise-lake-observation.mp4",
    duration_seconds=4,
)
print(picture)
print(clip)
```

FFmpeg and ffprobe must be installed for the MP4 step. The clip is a slow digital push-in on a still image; it is not real scene motion. Output remains local and is not published.

## Acceptance sequence

1. Verify the PPM header, dimensions, deterministic seed behavior and file hash.
2. Render a short MP4 and inspect its real codec, dimensions, frame rate and duration.
3. Run the picture-quality screen and retain warnings.
4. Watch the full-resolution clip. Record that procedural edges, water and lighting are not photorealistic.
5. Only after this pipeline works should the project integrate a true generative image/video provider and run matched-shot human review. No provider, paid API, or production switch is enabled by this prototype.
