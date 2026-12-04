# GreenCo Health & Wellness Safety Module

Status: initial deterministic safety scaffold; not a deployed health-monitoring product.

## Intended products
The same governed health-guidance core may be used by Website Concierge and Standalone Concierge. Native device access belongs in separate iOS and Android clients, not in the website server.

## Device data sources
- iOS: Apple HealthKit. Each data type needs explicit user authorization and the HealthKit capability. Background observer delivery requires the appropriate entitlement and configuration. The app must handle denied, limited, unavailable, stale, and revoked access without inferring missing data means normal health.
- Android: Health Connect. Background reads require the relevant permission and feature availability; schedule bounded work through platform-supported mechanisms.
- A phone alone does not measure all vital signs. Wearable or medical-device readings must retain source, timestamp, units, device identity, and quality/provenance metadata.
- Do not claim continuous surveillance. The OS may suspend work, devices may be offline, sensors may be absent, and readings may be delayed.

## Consent and privacy
- Separate opt-ins for foreground health data, background reads, each category of health data, and any sharing with a caregiver.
- Explain purpose, data types, cadence, retention, emergency limitations, and how to revoke access.
- Minimize collection; encrypt in transit and at rest; isolate each member's records; maintain access/audit logs; support export and deletion.
- No silent activation, covert tracking, sale of health data, or health-data-based advertising.
- No raw audio or camera monitoring to infer health state.

## Clinical safety boundary
The current Python module performs only phrase-based red-flag routing for a small subset of emergency symptoms. A match routes to emergency instructions; no match is not a safety clearance. It does not diagnose, calculate disease probabilities, prescribe, recommend medication changes, or interpret sensor values. This intentionally avoids claiming that a basic keyword engine can pinpoint disease.

Before any broader symptom assessment or sensor-based alerting:
1. Define the intended use and population with licensed clinical leadership.
2. Use a maintained, versioned evidence library from government health agencies, professional medical societies, peer-reviewed journals, and validated clinical guidelines.
3. Record source title, publisher, publication/review date, population, evidence grade, contraindications, and last verification.
4. Build a clinician-reviewed differential/triage protocol; do not let a general LLM invent diagnoses or treatment.
5. Validate with representative prospective cases and independent clinical review; measure missed emergencies, false alarms, subgroup performance, and escalation outcomes.
6. Obtain regulatory/privacy/legal review for the intended function. FDA classification depends on intended use and functionality; patient-facing diagnostic/treatment recommendations can raise medical-device obligations.
7. Provide a clear emergency route and never delay emergency services for more questions, research, or media generation.


## Emergency response workflow
- Any matched emergency warning sign immediately returns an emergency action object with the US emergency number (911), a direct instruction to call now, and location-sharing instructions. It does not wait for research, product suggestions, video, or more intake.
- The website now serves `/emergency-call`: a direct `tel:911` device-dialer link plus an optional, one-time browser geolocation request initiated only after the user presses the location button. Coordinates remain in the browser page, are not posted to GreenCo, and are not stored by this feature. The user must read them to the dispatcher; they are not automatically transmitted to 911.
- The `/api/health/check` result now includes `emergency_action.handoff_url` when the current phrase-based check matches a red flag. The action is explicitly a user-initiated device-dialer handoff, not an automated call.
- The API can accept optional device-supplied latitude/longitude, accuracy in meters, and capture timestamp. This is labelled unverified; it is not a validated civic address and is not automatically transmitted to a dispatcher.
- The current server cannot originate a telephone call, contact a Public Safety Answering Point (PSAP), or confirm ambulance dispatch. The response explicitly reports `call_status=not_placed_by_server` and `dispatch_status=not_contacted`; never represent a returned alert as a completed call.
- Native mobile work must implement an immediate OS-supported emergency-call handoff, location permission and freshness checks, prominent exact-address/floor/entrance display, accessible fallback if location is unavailable, and explicit call/dispatch status. Background/locked-device operation must be tested on supported hardware and OS versions.
- The current web handoff is a limited fallback only. It cannot speak to the dispatcher on the person’s behalf, cannot make an unattended call, cannot transmit coordinates to the PSAP, and cannot verify that the call connected. A browser `tel:` link opens the device dialer and requires the person to complete the call. Do not describe this as AI-to-dispatcher communication.
- Autonomous dispatch on behalf of an unconscious person is a separate safety-critical service requiring a legally authorized, contracted, continuously staffed emergency monitoring/dispatch partner and formal PSAP integration, reliability testing, privacy/security review, and regulatory/legal approval. Do not call 911 automatically from a server or send test calls.
- Do not infer death. Unconsciousness, unresponsiveness, or not breathing are emergency warning signs requiring immediate 911 and dispatcher-guided CPR/AED instructions; the software cannot certify death or independently diagnose cardiac arrest.
- Wireless 911 location may be approximate or unavailable. The caller should state the exact address and remain on the line; 911.gov recommends providing location and details to the call-taker. https://www.911.gov/calling-911/frequently-asked-questions/

## Video Creator use
Health-related video is general education only, not a targeted commercial ad. A video brief may be prepared for non-emergency education, but publication requires clinical review and cited sources. Emergency cases must receive immediate emergency guidance; media generation is suppressed.

## Initial references
- Apple HealthKit authorization: https://developer.apple.com/documentation/healthkit/authorizing-access-to-health-data
- Apple HealthKit background delivery: https://developer.apple.com/documentation/xcode/configuring-healthkit-access
- Android Health Connect background reads: https://developer.android.com/health-and-fitness/health-connect/read-data
- MedlinePlus emergency-room guidance: https://medlineplus.gov/ency/patientinstructions/000593.htm
- CDC stroke signs: https://www.cdc.gov/stroke/signs-symptoms/
- American Heart Association heart attack/stroke symptoms: https://www.heart.org/en/about-us/heart-attack-and-stroke-symptoms
- FDA clinical decision support guidance: https://www.fda.gov/medical-devices/digital-health-center-excellence/step-6-software-function-intended-provide-clinical-decision-support
- Systematic review of online symptom checker accuracy: https://pubmed.ncbi.nlm.nih.gov/37266983/

## Not implemented
Native HealthKit/Health Connect SDK clients, background workers, sensor ingestion, clinician-reviewed symptom protocols, validated triage, emergency contact workflow, clinical records integration, clinical governance, regulatory review, and production privacy controls.
