# GreenCo Health Center Program

Status: integrated stateless coordinator; non-diagnostic; not clinically validated or production clinical software.

## Purpose
The Health Center coordinates existing GreenCo health modules through one safety-first request:
- Structured critical-event warning-sign screen
- Self-reported symptom safety routing
- Structured review-of-systems intake
- Personal-history trend summaries
- Skin observation and sleep/wake context summaries

## Safety sequence
1. Validate the request and identify supplied sections.
2. Run structured critical-event screening first when supplied.
3. Run free-text emergency red-flag routing before routine analysis.
4. If either emergency screen detects a warning sign, return immediate emergency instructions and skip routine processing.
5. Otherwise run only the explicitly supplied modules.
6. Return unknown/limitations explicitly; never issue clinical clearance.

## API
POST /api/health/program

The request accepts only these optional top-level keys:
- critical_event: structured observations accepted by critical_event_detection.py
- symptoms: non-empty self-reported symptom text
- evaluation: object accepted by health_evaluation.py
- observations: list accepted by health_monitor.py
- skin_observations and/or sleep_events: lists accepted by health_context.py

At least one section is required. Unsupported fields are rejected.

## Privacy and limits
The coordinator is stateless and does not store data, access device sensors, request location, run in the background, or use health data for advertising. Inputs are supplied directly in the request. It does not call 911, contact a dispatcher, diagnose, prescribe, or rule out emergencies. The browser emergency handoff remains user initiated. Missing data is not interpreted as normal.

This coordinator does not activate HealthKit/Health Connect, continuous monitoring, autonomous emergency response, or product purchasing. Clinical protocols require licensed clinician review, representative independent validation, and regulatory/privacy/legal assessment before clinical deployment.


## Emergency dispatcher communication handoff
The emergency-call page now prepares a read-aloud statement for an authorized human caller. It collects only information the caller enters for that emergency: person’s name, reported warning signs, location/access details, caller callback number, and optional coordinates. The page does not send this information to GreenCo or call 911 itself.

The statement describes warning signs as possible, does not claim a diagnosis, identifies the speaker as the authorized human caller, requests dispatch without waiting for the person to answer, and asks for an incident/reference number only if available. A reference number is not a prerequisite for dispatch.

An autonomous concierge-to-911 voice call is not implemented. It would require an authorized, staffed emergency-monitoring/telephony partner, legally reviewed consent and identity disclosures, reliable callback routing, PSAP acceptance, location validation, escalation and failover procedures, and extensive safety testing. Never claim a call was placed or help dispatched without authoritative confirmation.


### Automatic emergency detail population
The emergency page automatically inserts the one-time device coordinates, reported accuracy, and capture timestamp into the prepared dispatcher statement after the user explicitly requests location. Coordinates are not transmitted to GreenCo and may be approximate. They do not establish a street address, apartment, floor, entrance, or access instructions.

The current application does not yet expose a verified member display-name/profile field to the emergency page. Therefore the name remains an editable caller-entered field rather than hard-coding the site owner’s name into a page used by all members. A future profile integration must retrieve the authenticated member’s verified display name server-side, protect it from spoofing, and allow correction if the profile is stale.
