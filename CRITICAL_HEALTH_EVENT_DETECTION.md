# Critical Health Event Detection — initial implementation

Status: deterministic warning-sign screen added for engineering evaluation only. Not clinically validated, not a medical device clearance, not autonomous monitoring, and not connected to sensors or emergency dispatch.

## What this version does
- Accepts structured yes/no observations with source and timestamp.
- Recognizes selected American Heart Association heart-attack warning signs.
- Recognizes sudden BE-FAST stroke warning signs.
- Recognizes the AHA lay-rescuer cardiac-arrest pattern: unresponsive plus absent or abnormal breathing.
- Returns matched warning signs, possible event category, immediate 911 instruction, source provenance, and explicit limitations.
- Does not require multiple symptoms when AHA guidance says a warning sign warrants emergency action.
- Does not use inactivity, sleep, a single vital-sign reading, or wearable data as a diagnosis.
- A negative screen never means safe or clear.

## What it does not do
- No native HealthKit or Health Connect integration.
- No continuous or background monitoring.
- No validated sensor fusion, diagnostic model, clinical threshold, or medical-record integration.
- No automated 911 call, dispatcher conversation, PSAP connection, or dispatch verification.
- No autonomous activation. That is deliberately disabled.

## Why the emergency trigger is not “confirmed fact”
A software system cannot confirm myocardial infarction or stroke from consumer wearable readings and reported symptoms alone. For time-critical events, waiting for hospital confirmation would be unsafe. The AHA recommends emergency action for recognized warning signs. This implementation therefore labels the output as a possible event / emergency warning-sign screen, not a diagnosis.

## Required work before real-world clinical use
1. Appoint licensed clinical leadership and define intended population and intended use.
2. Have clinicians map and approve every rule against current AHA/ASA/ACC/CDC/EMS protocols, including age-specific and atypical presentations.
3. Validate prospectively and independently; measure sensitivity, missed events, false alarms, subgroup performance, and sensor/device failure modes.
4. Complete FDA intended-use classification and regulatory pathway assessment. FDA guidance says time-critical software functions that provide patient-specific alarms or diagnostic outputs generally do not qualify as non-device CDS.
5. Integrate only compatible, validated devices with timestamp, provenance, signal-quality, stale-data, disconnect, and tamper checks.
6. Contract with an authorized emergency monitoring/dispatch provider and PSAP integration partner before any unattended calling capability.
7. Conduct security, privacy, consent, location, accessibility, reliability, and failure-mode testing.
8. Keep automated dispatch disabled until all approvals, validation, operational agreements, and owner authorization are documented.

## References
- AHA — Heart Attack, Stroke and Cardiac Arrest Symptoms: https://www.heart.org/en/about-us/heart-attack-and-stroke-symptoms
- AHA — Adult Basic Life Support: https://cpr.heart.org/en/resuscitation-science/cpr-and-ecc-guidelines/adult-basic-life-support
- FDA — Clinical Decision Support Software (January 2026): https://www.fda.gov/regulatory-information/search-fda-guidance-documents/clinical-decision-support-software
- FDA — Clinical Decision Support Software FAQs: https://www.fda.gov/medical-devices/software-medical-device-samd/clinical-decision-support-software-frequently-asked-questions-faqs
