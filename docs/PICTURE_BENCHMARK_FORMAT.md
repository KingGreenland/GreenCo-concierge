# Repeatable Picture Benchmark Format (v1)

## Purpose

Use a matched shot pair to measure progress across renderer revisions. The reference is a rights-cleared clip or user-provided footage; the candidate is a GreenCo export. Compare one shot class at a time rather than mixing sunlight, night, water and fast action into a single average.

## Required match conditions

Every record requires:
- Explicit rights confirmation for both assets.
- Same scene class.
- Lighting, framing and action match confirmations.
- Stable benchmark ID and shot ID.
- Renderer version, iteration number, and optional previous-candidate SHA-256 to track progress across revisions.
- SHA-256 fingerprints for both files.
- Objective measurements shown side by side.
- Optional human rubric scores with reviewer ID and notes.

If the lighting, framing or action does not match, the pair is rejected as an invalid comparison rather than generating a misleading score.

## Human review rubric

Score each dimension from 1 to 5:
1. Natural appearance
2. Texture authenticity
3. Focus quality
4. Depth separation
5. Highlight handling
6. Shadow handling
7. Color naturalness
8. Temporal consistency
9. Water naturalness (where applicable)
10. Overall picture acceptability

Scale: 1 unacceptable; 2 weak; 3 usable with issues; 4 good; 5 excellent. Record notes describing visible defects and exact shot/time location. A reviewer score is not treated as an automatic certification.

## Objective metrics

Keep raw per-metric values and candidate-minus-reference deltas. Never collapse them into a single "movie quality" score: exposure similarity, edge detail, or saturation similarity alone cannot establish realism. Use separate comparisons for sunlight, dusk, night, slow detail, fast action, rain, ocean and underwater scenes.

## Progress tracking

For every iteration:
1. Render the same shot specification with a versioned renderer configuration.
2. Analyze reference and candidate with the same tool version and sampling settings.
3. Validate match conditions.
4. Store hashes, per-metric deltas, renderer version, iteration, reviewer scores and notes. Compare each new render with the same reference and the previous candidate.
5. Compare against the prior candidate for the same benchmark ID.
6. Accept a change only when it improves the intended defect without materially degrading other scene dimensions.

## Rights, privacy and safety

Do not scrape or download copyrighted movie footage for benchmarking. Use user-supplied footage or references with documented comparison rights. Store only local hashes and records by default; this module does not upload media or train model weights. Production storage needs tenant isolation, access control, encryption, retention/deletion rules and audit logging.


## Visual comparison report

The benchmark module can write a self-contained HTML report (`write_comparison_html`) with synchronized controls for side-by-side reference/candidate playback, a per-metric table, iteration/status metadata, and any recorded human scores. Keep the report beside the two source clips or preserve their relative paths when moving the report. It is a local review artifact; it does not upload footage or publish the videos.