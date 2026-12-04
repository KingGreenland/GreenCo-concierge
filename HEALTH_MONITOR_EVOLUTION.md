# GreenCo Health Monitor — evolving program

**Status:** experimental wellness trend-analysis scaffold; not a medical device, diagnostic tool, validated triage system, or continuous monitoring service.

## Design

The monitor is intended to evolve across GreenCo's website and standalone mobile clients. Native clients may, only after explicit per-category user permission, request data from Apple Health on iOS or Health Connect on Android. This server module does not access either API. The client must accurately show the permissions granted, last successful sync, missing data, source device, units, and timestamp. Background delivery is best-effort and OS-controlled; never promise continuous surveillance.

## Current implementation

- Strictly validates a small allowlist of metric/unit pairs, finite numeric values, source labels, and timezone-aware timestamps.
- Produces per-metric summaries and a personal median only when at least three earlier samples exist.
- Marks latest readings stale after 24 hours.
- Labels differences as personal variation only; it does not apply clinical thresholds or issue medical alerts.
- Stateless: no health observations are written to a database by this module.
- No diagnosis, medication advice, emergency detection from sensor values, or claims that a person is safe.

## Research basis and limits

- Apple Health data access requires clear user permission and privacy disclosures: https://developer.apple.com/documentation/healthkit
- Health Connect permissions and background-read capability must be checked at runtime: https://developer.android.com/health-and-fitness/guides/health-connect
- A 2025 systematic review found symptom-checker/LLM self-triage accuracy variable and not sufficient to assume reliable individualized triage: https://www.nature.com/articles/s41746-025-01566-6
- A 2026 review highlights major evidence and evaluation-design gaps in symptom checkers: https://journals.sagepub.com/doi/10.1177/20552076261487359
- A 2026 umbrella review of consumer wearables found heterogeneous accuracy and limited clinical utility evidence across metrics and populations: https://pmc.ncbi.nlm.nih.gov/articles/PMC13245765/

## Required evolution gates

1. Native iOS HealthKit and Android Health Connect adapters with granular opt-in, revocation, background limitations, and data provenance.
2. Secure member-isolated storage, encryption, retention/deletion controls, export, audit, and access logs before persistence is enabled.
3. Clinician-reviewed metric definitions and protocols, device-specific accuracy notes, and current cited evidence registry.
4. Independent validation of alert sensitivity, false positives/negatives, subgroup performance, and prospective real-world utility before any clinical triage claim.
5. Regulatory/privacy/security review before features that diagnose, recommend treatment, or drive clinical decisions.
6. Human-reviewed general health education videos only; never use private health data for advertising or targeting. Emergency instructions always take priority over media.

## Emergency behavior

This trend module does not detect emergencies. The separate symptom safety scaffold can provide limited phrase-based emergency guidance, but its phrase list is incomplete. If a person reports a life-threatening concern, direct them to call 911 (US) immediately; do not wait for analysis, syncing, or video creation.

## Testing

Run: `python -m unittest tests.test_health_monitor`
