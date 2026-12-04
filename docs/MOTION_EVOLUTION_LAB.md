# General-Purpose Video Evolution Lab

## Goal
The creator must understand and recreate arbitrary video scenes, not just animate animals. The moose-in-a-stream sequence is one demanding benchmark, not the product boundary.

## Scene domains
- People: walking, running, sports, gestures, conversation, crowds and interactions.
- Animals: species-specific anatomy, gait, contact and behavior.
- Vehicles: cars, trucks, aircraft, boats, bicycles, handling and collisions.
- Machinery: articulated mechanisms, tools, industrial processes and robotics.
- Nature: landscapes, water, fire, plants and geological scenes.
- Weather: rain, snow, wind, fog, storms and changing light.
- Architecture: buildings, interiors, construction and camera movement.
- Science: demonstrations, experiments and technical visualizations.
- Abstract/stylized: motion graphics, cartoons and synthetic worlds.
- Mixed scenes: any combination of the above.

## Matching loop for every encountered clip
1. Classify domains, subjects, actions, environment, camera and target detail.
2. Record source provenance and usage permissions; use user-provided or properly licensed footage for frame-level extraction.
3. Analyze representative frames and temporal segments, not just a still image.
4. Select suitable specialist evaluators and subject-specific landmark schemas.
5. Extract or annotate geometry, pose, camera motion, materials, lighting, timing, interactions and environmental effects.
6. Encode reusable scene/motion data and generate candidate renders.
7. Compare candidates with reference footage using objective metrics and human review.
8. Store validated reusable parameters; preserve failed attempts as experiment records.

## Shared quality dimensions
All scores are normalized from 0 to 1: reference match; subject identity consistency; geometry and proportion; motion plausibility; contact and interaction; environment response; temporal consistency; lighting and materials; detail naturalness; composition and camera.

Domain-specific evaluators add relevant measurements. People require body, face and hand continuity; animals require species anatomy and gait; vehicles require rigid-body dynamics, steering, wheel contact and suspension; water requires fluid motion and contact response.

## Accelerated 24-hour evolution
The harness runs 1,440 simulated observation ticks across five stages: scene understanding; geometry and motion analysis; contact and environment response; rendering and temporal continuity; independent review and baseline regression checks. This runs rapidly and is not 24 hours of wall-clock time. Scores must come from actual measurements or reviewed annotations, never invented placeholders.

## Specialist responsibilities
- ReferenceScout: provenance, rights, scene taxonomy and camera coverage.
- SceneUnderstandingAnalyst: entities, geometry, layout, depth and actions.
- MotionAnalyst: subject-specific keypoints, trajectories and event timing.
- PhysicsEngineer: rigid bodies, articulated bodies, fluids, soft materials and contacts.
- RenderingEngineer: lighting, materials, camera, detail and temporal rendering.
- IndependentQualitySupervisor: benchmark integrity, regression gates and audit.

These are bounded responsibilities in the current harness, not six autonomous AI models. Integrations must be explicitly added, tested and permissioned.

## Diverse benchmark library
- People: walk, run, turn, pick up an object, interact with another person.
- Animals: quadruped walk, turn, slip and recover.
- Vehicles: driving, braking, cornering and suspension response.
- Machinery: robotic-arm pick-and-place and linked mechanisms.
- Environment: flowing stream, rainfall, wind-driven foliage and fog.
- Random everyday clips: classify first, then select the appropriate reconstruction path.
- High-detail clips: close-ups, fine materials, complex lighting and camera movement.
- Mixed scenes: multiple subjects and simultaneous interactions.

## Promotion and safety
Use the same references, evaluator version and conditions for baseline/candidate. Every core metric must meet its floor; no metric may regress more than 0.01 against baseline. Failed candidates are revised or rejected. Passing candidates are eligible only for human review.

No automatic merge, deployment, publication, external data acquisition, spending or production self-modification. Preserve experiment reports and candidate versions for reproducibility and rollback.

## Current limitations
The harness is an experiment scheduler and scoring gate. It does not yet ingest arbitrary video, track all subject types, reconstruct 3D scenes, simulate physics or render photorealistic results. The wildlife renderer remains a stylized 2D preview prototype. Next: general clip ingestion, scene classification, annotation/tracking and evaluator interfaces.