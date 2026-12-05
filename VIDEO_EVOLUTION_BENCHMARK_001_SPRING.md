# Video Evolution Benchmark 001 — Real-World Live-Action Reference

**Status:** First stage of the isolated video-development clone  
**Reference:** [Nature of Australia — Kodak 16mm film (YouTube)](https://www.youtube.com/watch?v=Ct0oUtkSU9A)  
**Creator:** ssimple (ssimp.le)  
**Published:** 2023-11-25  
**Runtime:** approximately 3:29  
**Format:** Real-world live-action nature footage, shot on 16mm film  
**License:** Creative Commons Attribution 3.0 (CC BY 3.0), as recorded on the source file page. Preserve attribution and verify source-page terms before any reuse.

## User direction and objective

Start with **real live-action footage** and work backward through progressively more constructed visual media. The goal is to develop GreenCo's separate Video Evolution Engine toward convincing real-world motion, appearance, and continuity, then identify which techniques preserve or reduce realism.

**No AI-generated videos, AI feeds, AI reels, or synthetic AI examples may be used as comparison references.**

## Comparison progression

Use this order, completing and recording each stage before moving to the next:

1. **Real live-action:** actual people, animals, objects, environments, natural light, and camera-captured motion. This is the baseline.
2. **Live-action with practical effects/editing:** real footage shaped by camera techniques, cuts, compositing, and physical effects.
3. **Live-action plus human-created CGI:** distinguish photographed elements from artist-created additions.
4. **Fully computer-generated 3D animation by human artists:** e.g. the previously selected [Spring — Blender Open Movie](https://www.youtube.com/watch?v=2JyGBG9dUmw), as a later-stage reference, not the starting point.
5. **Traditional 2D/hand-drawn animation:** evaluate stylization and motion principles while keeping it separate from realism scoring.

Do not jump ahead or substitute AI-generated content. Each reference must have its human creator and provenance checked. Prefer creator-published or clearly rights-verified sources. Retain title, creator, URL, license, and any modification notes.

## First reference

The Nature of Australia short is described as a live-action nature documentary shot on Kodak 16mm film, with real rainforest, wildlife, and natural sound. The source record identifies CC BY 3.0. This makes it a useful first baseline for natural motion, texture, depth, exposure, focus, camera movement, and authentic environmental sound.

Reference metadata source: [Wikimedia Commons file record](https://commons.wikimedia.org/wiki/File:Kodak_16mm_film_(nature_documentary)_-_Nature_of_Australia.webm). The record identifies the original YouTube source as https://www.youtube.com/watch?v=Ct0oUtkSU9A and attributes it to ssimple under CC BY 3.0. Check the source page and license before extracting or reusing any media.

## Evaluation protocol

For each reviewed shot, record only what was actually observed:

- Subject and environment; whether the movement is natural and physically coherent.
- Motion timing, acceleration, weight, contact, balance, and follow-through.
- Camera movement, framing, focus, exposure, and depth of field.
- Natural light, shadows, reflections, surface texture, and color.
- Spatial continuity, edits, transitions, and temporal stability.
- Environmental sound and synchronization, where present.
- Technical quality: resolution, frame stability, flicker, compression, and artifacts.

For each dimension, save: reference observation, GreenCo output observation, score (1–5), evidence/timecode, defect, proposed correction, and retest result. Do not invent observations or scores for footage/frames not actually reviewed.

## First development cycle

1. Register reference metadata and attribution.
2. Review the live-action source and record shot-level observations/timecodes.
3. Build an original GreenCo scene with distinct subjects, setting, and action.
4. Compare the output to the live-action baseline.
5. Identify one measurable gap and implement one improvement on the disposable video clone.
6. Re-run the same test and retain before/after evidence.
7. Only after the real-footage baseline is documented, proceed to the next comparison stage.

## Rights and isolation safeguards

- Internal testing or non-resale does not automatically remove copyright, license, trademark, or platform obligations.
- Do not scrape YouTube, bypass access controls, or redistribute source media. Use authorized watch pages and creator-authorized source files under their stated terms.
- Do not copy protected creative expression, logos, or branding, or imply creator endorsement.
- Keep reference media out of shared model-training and production datasets unless separate rights and approval are established.
- Keep all code and test outputs on the isolated development clone; production remains untouched.

## Current capability boundary

The existing `video_evolution.py` module creates production plans and feedback proposals. It does not currently render video, fetch YouTube media, extract frames, or train a model. Do not claim visual review, learning, rendering, or completion until those capabilities actually run and produce inspectable evidence.

## Acceptance criteria

- Real live-action reference and provenance recorded first.
- No AI-generated comparison material used.
- Shot-level observations are backed by actual review and timecodes.
- GreenCo creates an original test scene.
- At least one measurable defect is corrected and retested.
- Before/after evidence and regression tests are retained.
- Later stages follow the stated progression without altering production.
