# Video Evolution Benchmark 001 — Human-Made YouTube Reference

**Status:** Assigned for the isolated video-development clone  
**Reference:** [Spring — Blender Open Movie (YouTube)](https://www.youtube.com/watch?v=2JyGBG9dUmw)  
**Creator/source:** Blender Animation Studio / Blender Foundation; directed by Andy Goralczyk  
**Published:** 2019-07-27  
**Runtime:** 7:44  
**Format:** 3D animated short; wordless visual storytelling  
**License stated by the source description:** Creative Commons Attribution 4.0 (CC BY 4.0)

## Objective

Use this human-made, openly licensed reference as the first visual benchmark for GreenCo's separate Video Evolution Engine. The objective is to improve the program's ability to plan, create, and evaluate coherent moving images—not to reproduce the film, its characters, designs, shots, or story.

## Source restrictions

- Use human-created, non-AI-generated video references only. Do not use AI-generated video feeds, AI-generated reels, or synthetic AI examples as comparison benchmarks.
- This first source is selected because its source description identifies it as a Blender Open Movie and states CC BY 4.0.
- Retain creator, title, source URL, and license attribution in the benchmark record.
- Do not assume that "internal testing" or "not for resale" automatically removes copyright or trademark obligations. A trademark/logo may be irrelevant to a visual-motion test, but it must not be used to imply endorsement or copied into GreenCo branding.
- Do not scrape YouTube, bypass access controls, or redistribute/download full source media without checking applicable platform terms and license conditions. Use the public watch page for reference review. If local clips or frames are needed, use the creator's official open-movie download/source files and preserve attribution.
- Keep this benchmark isolated to development. Do not add raw reference media to shared model training or production datasets. Do not publish derivative media.
- If a later reference's rights or provenance are unclear, keep it to high-level observation and find a properly licensed alternative before extracting or training on clips.

## Evaluation protocol

Review the reference as a human-made visual benchmark. Record observations by scene/shot and compare GreenCo outputs on:

1. Character identity and shape consistency across frames and cuts.
2. Natural motion, weight, contact, balance, acceleration, and follow-through.
3. Camera movement, framing, focus, and shot continuity.
4. Lighting, shadows, materials, color continuity, and environmental depth.
5. Scene transitions and spatial continuity.
6. Story readability through visuals, timing, and composition.
7. Audio/music synchronization and environmental sound, where relevant.
8. Technical quality: frame stability, flicker, artifacts, resolution, and pacing.

For each dimension, store: reference observation, GreenCo output observation, score (1–5), concrete defect, proposed correction, and retest result. Scores must be evidence-based; do not invent observations for frames that have not been reviewed.

## First development cycle

1. Register this reference and its attribution metadata.
2. Create a shot/scene observation sheet without copying its creative expression.
3. Select one narrow technical target (e.g., consistent character motion or camera continuity).
4. Build an original GreenCo test scene with distinct characters, setting, and action.
5. Compare the original output to the benchmark on the same evaluation dimensions.
6. Record defects and proposed changes; revise the isolated video clone only.
7. Re-run the same test and retain before/after evidence.
8. Do not call the video engine complete until actual rendered output can be reviewed end-to-end.

## Current capability boundary

The existing `video_evolution.py` module is a versioned production planner and feedback-proposal system. It does not currently render video, fetch YouTube media, extract frames, train a model, or publish content. This benchmark starts a defined development task; it is not evidence that the Master Concierge independently executed the analysis or that a rendered video exists.

## Acceptance criteria

- Benchmark metadata and attribution are retained.
- No AI-generated comparison feeds are used.
- A GreenCo-authored original test scene is used for comparison rather than recreating the reference film.
- At least one concrete visual defect is identified from actual reviewed output.
- A code or production-plan improvement is supported by before/after evidence.
- Regression tests pass and the isolated test deployment remains separate from production.
