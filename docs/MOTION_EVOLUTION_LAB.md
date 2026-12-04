# Motion Evolution Lab

## Purpose
The Motion Evolution Lab applies GreenCo's trading-bot research pattern to video
motion development: parallel specialist responsibilities, an accelerated 24-hour
simulation, benchmark comparisons, independent risk review, immutable experiment
reports, and human-controlled promotion.

## Five simulation blocks
The 1,440 simulated observation ticks are divided into five 4h48m blocks:
1. Reference and measurement quality
2. Anatomy, gait and joint continuity
3. Terrain contact, balance and environmental interaction
4. Temporal consistency and visual naturalness
5. Independent review, regression comparison and final decision

The current Python harness executes the schedule rapidly; it does not wait 24
real hours. The evaluator is responsible for returning measured scores. Never
fill it with invented values and call the result a real validation.

## Specialist responsibilities
- ReferenceScout: source provenance, species, camera angle, gait and rights notes.
- BiomechanicsAnalyst: landmarks, stride timing, stance/swing, joint trajectories.
- MotionEngineer: rig mapping, inverse kinematics and motion-curve continuity.
- ScenePhysicsEngineer: contacts, friction, balance, water/terrain response.
- VisualQualityReviewer: anatomy, silhouette, lighting, detail and frame continuity.
- IndependentRiskSupervisor: baseline comparison, missing evidence, regression gates.

These are bounded responsibilities in the current harness, not six autonomous
AI models. Tool/model integrations must be added explicitly and permissioned.

## Benchmark and promotion rules
Use the same reference clips, scenario definitions, evaluator version and tick
schedule for candidate and baseline. Score each dimension from 0 to 1. A candidate
must meet every configured floor and may not regress more than 0.01 against its
baseline on any dimension. Failed candidates are revised or discarded. Passing
candidates are only eligible for human review.

No automatic merge, deployment, publication, spending, external data acquisition,
or production self-modification is allowed. Keep every experiment report and
candidate version so results can be reproduced and rolled back.

## First benchmark
Species: moose. Scene: shallow stream with submerged rocks. Action: upstream walk,
hoof traction failure, balance recovery, and bank-climb attempt. Evaluate foot
planting/sliding, body and head-neck coordination, joint continuity, splash
timing, water flow, and visual temporal consistency.

## Known limitations
This harness does not ingest YouTube footage, estimate keypoints, run a 3D
physics engine, render photorealistic frames, or train model weights. Those are
separate components to be integrated and independently tested. Existing
procedural 2D wildlife output remains a preview prototype, not the target quality.
