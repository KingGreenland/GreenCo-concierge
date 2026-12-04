# GreenCo Comprehensive Health Evaluation and Product Safety Gate

**Status:** new experimental intake scaffold; not a diagnostic or treatment system.

## Coverage
The structured review spans general/constitutional, skin/hair/nails, neurologic/head, eyes, ears/nose/throat, cardiovascular, respiratory, gastrointestinal, urinary/reproductive, musculoskeletal, endocrine/metabolic, hematologic/lymphatic, allergy/immune, mental health, sleep/energy, and daily function. Context fields include onset, duration, frequency, self-reported severity, progression, triggers, relief factors, illness/travel/exposure, diet/activity/stress changes, medical/family history, medication and OTC/supplement lists, allergies, tests, and care-team notes. Observations retain source, time, units and quality notes when supplied.

## Product suggestion policy
No product is recommended as a diagnosis or treatment. Emergency clues suppress product suggestions. Missing age band, allergy review, medication review, relevant-condition review, pregnancy-status review, intended use, or professional review blocks personalization. Ingredient matches against reported allergies block the item. Even a fully screened item is only eligible for human clinician/pharmacist review; purchase remains disabled. A real catalog integration must independently verify product identity, full ingredients, evidence, interactions, contraindications, quality/regulatory status, price, alternatives, and conflicts of interest.

## Safety and limitations
- User-reported checklist coverage is not a physical exam; absent entries mean unknown, not normal.
- The emergency list is incomplete. A negative match never rules out an emergency.
- No diagnoses, disease probabilities, clinical thresholds, medication changes, supplement regimens, or treatment instructions are generated.
- No health data is stored by these functions; no native device/image integration is implemented.
- Product suggestions must not be driven by advertising commissions or use private health data for targeting.
- Any patient-facing diagnostic, treatment, risk-scoring, or time-critical decision function requires clinical, privacy, security and regulatory assessment. FDA's January 2026 CDS guidance is relevant: https://www.fda.gov/regulatory-information/search-fda-guidance-documents/clinical-decision-support-software
- A comprehensive clinical history and exam includes symptoms, function, history, vitals, general appearance and focused physical findings; this software only organizes supplied information. Reference: https://escholarship.org/content/qt6811g8x8/qt6811g8x8_noSplash_b303ce22c880aae5541ead43b616963f.pdf

## API
POST /api/health/evaluation with JSON fields `systems`, `context`, and optional `observations`.
