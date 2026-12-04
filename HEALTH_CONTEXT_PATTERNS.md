# Multimodal Health Context — skin, sleep and wake patterns

**Status:** experimental, stateless observation model. Not a diagnostic system or medical device.

## New observation families
- Structured skin observations: changes relative to the person's own baseline; color change (paler, darker, blue/gray, yellow, red, purple), surface (rash, dryness, scaling, blister, ulcer, bruising, swelling, lesion), sensation, temperature feel, and body location.
- Sleep/wake events: timestamped sleep-start and wake events; completed sessions are paired only when chronological and within 24 hours.
- Every record requires provenance and timezone-aware timestamps. Skin observations identify whether they came from self-report, caregiver report, clinician note, or image review pending.

## Research cautions
Clinical skin assessment compares changes with the individual's expected skin tone and considers pallor, cyanosis, jaundice, erythema, bruising, lesions and breakdown: https://www.ncbi.nlm.nih.gov/books/NBK593218/
Smartphone skin-image analysis is sensitive to lighting, focus, exposure, white balance and device processing: https://pmc.ncbi.nlm.nih.gov/articles/PMC12027704/
A 2025 systematic review/meta-analysis found dermatology AI performance lower in darker versus lighter skin-tone groups and lower in smartphone environments than specialist settings; external validation and subgroup performance testing are necessary: https://pmc.ncbi.nlm.nih.gov/articles/PMC12735087/
Apple HealthKit exposes sleep-analysis samples and user-entered skin-type characteristics, subject to granular authorization: https://developer.apple.com/documentation/healthkit/about-the-healthkit-framework

## Guardrails
- No inference of race, ethnicity, identity, or disease from skin color.
- Skin color is contextualized against the user's own baseline, never a single universal color target.
- No image diagnosis is implemented. Any future photo pathway requires explicit per-image consent, secure handling, quality checks, standardized lighting/color reference where feasible, and validation across skin tones and devices.
- Do not infer sleep disorder or health causality from sleep timing alone.
- Align timestamps across modalities to explore co-occurrence, but label it as correlation/pattern candidate, never cause.
- No health data for advertising or unrelated profiling. Explicit opt-in, revocation, deletion and access control required before persistence.
- Emergency guidance takes priority over pattern analysis or media.

## Next gates
Native HealthKit/Health Connect adapters; secure member-isolated storage; image quality pipeline; clinician-reviewed reference library; prospective validation; regulatory review before diagnostic or treatment features.
