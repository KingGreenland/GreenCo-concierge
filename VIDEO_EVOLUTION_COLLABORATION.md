# Collaborative Video Evolution: Research + Renderer + Coding AI

## Objective
Evolve GreenCo's video creator through a measurable collaboration between the Concierge, media research, the video specialist, the coding AI and media QA. The target dimensions are still-image/frame quality, natural appearance, believable motion, temporal consistency, render speed, encoding quality and reliable streaming creation/delivery.

## Collaboration cycle
1. **Observe:** inventory the exact renderer version, dependencies, sample inputs, output clips, frame timings, known defects and prior experiment records.
2. **Research:** collect relevant visual/motion references and technical methods. Record source, license/usage status, hypothesis and the quality dimension being addressed.
3. **Measure baseline:** preserve a fixed benchmark scene/seed/input set. Measure image detail and artifacts, temporal flicker, motion smoothness/continuity, physical plausibility, render throughput, memory, encode time, dropped frames, buffering and end-to-end latency as applicable.
4. **Diagnose:** compare reviewer observations with objective metrics. Separate visual quality from speed; a faster render is not automatically a better render.
5. **Bid / rank work:** create a work package with the defect, evidence, expected benefit, estimated effort, dependencies and regression risks. Specialist proposals compete on evidence, expected improvement, cost/effort and risk. This is a technical prioritization score, not a monetary bid or automatic award.
6. **Code:** coding AI proposes and writes a narrowly scoped renderer, motion, encoding or streaming change in an isolated branch/sandbox. No production credentials or unrestricted network access.
7. **Render and compare:** run the same benchmark inputs before and after. Keep outputs versioned and compare matched frames and complete motion sequences, not just one attractive still.
8. **Review:** media QA checks visual realism, motion believability, artifacts and streaming quality; automated tests check reproducibility and regressions.
9. **Learn:** record the result, exact code revision, benchmark inputs, metrics, reviewer assessment and failure modes. Propose the next experiment only from verified evidence.
10. **Integrate:** accepted changes return through the normal branch/PR, security, regression and human approval gates.

## Quality scorecard
- Frame quality: detail, texture, edges, lighting, composition, aliasing and compression artifacts.
- Natural appearance: coherent materials, proportions, environmental interaction and absence of obvious synthetic defects.
- Motion believability: acceleration, deceleration, weight, contact, gait/gesture timing, trajectories, collision/occlusion and continuity.
- Temporal stability: flicker, identity/shape drift, frame-to-frame consistency and scene continuity.
- Performance: render time per frame, frames per second, memory, CPU/GPU utilization where available.
- Streaming: encode/decode correctness, bitrate/quality trade-off, frame pacing, dropped frames, startup delay, buffering and end-to-end latency.

Keep separate measures and show trade-offs; do not hide quality regressions inside a single aggregate score. Use repeated runs and fixed inputs. Where subjective review is used, retain blinded before/after ratings and the review rubric.

## Boundaries and current status
The Concierge now recognizes video quality, motion realism, render performance, streaming pipeline and feedback-loop discrepancy classes and can propose a joint media-research/coding/QA work sequence. This is routing/planning only. The current candidate does not yet have a verified live connector to the actual video renderer or a persistent experiment store. The prior renderer/feedback-loop artifacts are not present at the inspected candidate branch paths, so the first integration task is to locate the canonical renderer and its tests on the accepted source branch, then connect it through a narrow adapter. Do not claim photorealism, self-training or autonomous quality improvement until controlled experiments demonstrate those results.

## Release gates
No automatic production edits, deployments, spending, external account access or customer-data use. Require explicit owner approval for isolated code generation where it consumes paid resources, merge, and production release. Preserve a rollback point for every accepted renderer version.
