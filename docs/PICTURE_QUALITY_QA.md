# GreenCo Picture Quality QA (v1)

## Purpose

Picture quality is evaluated after scene motion and action have been judged natural. The QA layer checks whether the image itself holds up: tonal range, highlight and shadow texture, color balance, fine-detail signal, and frame-to-frame exposure/color stability.

## Implemented

`picture_quality.py` samples rendered MP4 footage through the existing FFmpeg sampler and reports:
- Luma percentiles (1st, 10th, 50th, 90th, 99th) and a robust tonal-range estimate.
- Highlight and shadow clipping fractions.
- Average RGB balance and saturation.
- Mean edge contrast plus 90th/99th percentile edge-strength proxies and a simple high-frequency detail residual. These help flag unusually soft or aggressively sharpened images, but they are not optical MTF or perceptual sharpness measurements.
- Frame-to-frame luma and RGB changes as flicker screening.
- Scene-aware advisory warnings for sunlight, dusk, night, rain, ocean, underwater, and slow-detail scenes.
- Matched-reference comparison with per-metric candidate-minus-reference deltas.

## Picture-quality review principles

- **Sunlight:** retain texture in bright skies, skin, clouds, and reflections; avoid washed-out whites.
- **Dusk:** keep warm orange light localized and believable; preserve gradual transitions and shadow color.
- **Night:** retain intentional deep blacks without crushing every dark surface; don't raise exposure to daylight.
- **Slow close detail:** preserve fine texture and focus; do not mistake noise or sharpening halos for detail.
- **Rain and ocean:** inspect droplets, foam, spray, reflections, and wave edges at full resolution. These scalar metrics cannot validate water physics.
- **All scenes:** compare matched shots, preserve natural color, avoid global sharpening/saturation fixes, and inspect transitions for flicker.

## Important limits

This is a screening report, not an enhancement engine, learned perceptual metric, or automated director. It does not detect faces/skin quality, infer depth of field, measure optical lens behavior, prove detail is authentic, or certify cinematic realism. Its analysis frames are reduced to 320x180, so final approval must use full-resolution playback and human review. The report deliberately does not auto-correct footage.

## Example

```python
from picture_quality import analyze_picture_quality, compare_picture_quality

report = analyze_picture_quality("export.mp4", scene_type="night")
comparison = compare_picture_quality(
    "licensed-reference.mp4", "export.mp4", scene_type="night"
)
```

Reference footage must be supplied by the user or obtained with documented rights. Internet research can inform evaluation methods, but it is not permission to download copyrighted movies or train on them. This module does not upload footage or update model weights.


## Ordered acceptance gate

The `evaluate_scene_quality(..., motion_naturalness_approved=True)` entry point enforces the intended order: a human reviewer must first approve the naturalness of the scene's motion/action. Only then does the picture-quality stage run. A clear automated screen still ends in `human_review_required`; it is not an automatic quality certification.
