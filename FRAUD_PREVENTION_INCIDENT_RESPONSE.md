# GreenCo Fraud Prevention and Incident Response

Status: approved product requirement and design specification. Not yet implemented or connected to law-enforcement systems.

## Objective

Protect members and marketplace participants from scams, impersonation, payment fraud, account takeover, phishing, fake listings, non-delivery, investment fraud, and other abuse. Treat reports involving actual or attempted financial loss as high-priority incidents while preserving due process and avoiding public exposure of private information.

## Reporting and triage

Every relevant surface should offer "Report scam or fraud." Capture:
- reporter account and safe contact method;
- accused account, listing, message, URL, order, invoice, or transaction identifiers;
- incident type, timeline, description, claimed amount lost, currency, payment rail, recipient/payment destination details supplied by the reporter;
- supporting screenshots, original messages, email headers, receipts, shipping records, transaction IDs, and other files;
- whether the reporter still has contact with the suspected party, whether funds may still be recoverable, and whether there is an immediate threat.

Use a structured severity queue:
- Critical: credible imminent harm, active account takeover, ongoing unauthorized access, or active fraud with a time-sensitive risk of additional loss.
- High: reported monetary loss, suspected payment diversion, extortion, or multiple victims/patterns.
- Elevated: credible attempted fraud, impersonation, malicious links, fake listings, or repeated suspicious behavior.
- Standard: other policy reports requiring review.

Severity is a triage priority, not a finding of guilt. Do not automatically treat a report as proof. Apply proportionate temporary safeguards where justified, document reasons, and provide an appeal/review path.

## Evidence preservation and account protection

- Preserve relevant first-party records promptly under a documented retention and legal-hold policy, with strict access controls.
- Capture event timestamps in UTC, time source, account/session identifiers, relevant IP address and user-agent logs where lawfully collected, listing/order/payment IDs, message evidence, and integrity hashes for uploaded evidence.
- Keep original evidence immutable; maintain chain-of-custody metadata recording who accessed, exported, or changed case materials.
- Use secure, encrypted evidence storage separate from ordinary product analytics.
- Never expose IP addresses, private contact information, inferred location, identity documents, or investigative notes to other members or the public.
- Avoid collecting more data than necessary. Publish clear privacy notices and retention limits; restrict staff access by role and case assignment.
- Do not attempt intrusive tracing, device exploitation, account compromise, doxxing, or geolocation beyond lawful and proportionate service-security logging.

## IP and location handling

GreenCo may preserve IP addresses and associated timestamps from its own service logs when collection is disclosed, necessary, proportionate, and legally reviewed. IP geolocation may be used only as a coarse investigative lead with explicit uncertainty labels; it is not a verified street address or proof of a person's identity or physical location. VPNs, proxies, shared networks, mobile carrier routing, and compromised devices can make attribution unreliable.

GreenCo must not independently identify or publish a suspected person's home address. Subscriber identity and more precise location records generally require lawful process directed to the relevant internet, hosting, telecom, or other provider. A law-enforcement request workflow should verify the requesting agency and legal authority, preserve the request, disclose only responsive data, and record the disclosure.

## Financial-loss escalation

For credible reports of monetary loss:
1. Immediately route the case to the high-priority fraud queue and alert trained human reviewers.
2. If the transaction is within GreenCo's payment ecosystem, apply only provider-supported, legally reviewed protective holds or review flags; do not seize, reverse, freeze, or redirect funds outside authorized provider controls.
3. Promptly tell the victim to contact their bank, card issuer, payment provider, or crypto exchange using official channels; time can matter for recalls, disputes, chargebacks, and account security.
4. Offer a guided evidence checklist and an exportable incident report for the victim.
5. Direct U.S. victims to the FBI Internet Crime Complaint Center (IC3) at https://www.ic3.gov/ and, where appropriate, local law enforcement, the relevant financial institution, and other official agencies.
6. Where GreenCo has a lawful reporting obligation, or a verified law-enforcement contact and appropriate legal basis, use a human-reviewed official reporting process. Do not automatically transmit every allegation or private user record to the FBI or another agency.
7. Respond promptly to valid preservation requests, subpoenas, warrants, court orders, and other legally sufficient demands through designated legal/privacy personnel. Authenticate requests and preserve audit records.

IC3 is a reporting intake channel; it reviews complaints and may disseminate them to law enforcement or partner agencies. It does not itself investigate every complaint, and victims should retain original evidence. GreenCo must not claim that filing guarantees an investigation or recovery of funds.

## Member guidance and anti-recovery scams

Display official reporting routes and warn users that unsolicited people claiming they can recover lost money, work for IC3, or need an advance fee are common follow-on scams. Never recommend a private "recovery agent" or request additional payment to report a scam.

## Moderation and due process

- Use risk signals and human review; automated classifiers may prioritize, not conclusively adjudicate.
- Temporary restrictions must be proportionate, documented, reviewable, and reversible where appropriate.
- Distinguish allegation, under-review, substantiated policy violation, and law-enforcement referral.
- Notify affected users when legally and operationally appropriate; delay notice only with a documented legal/safety reason.
- Provide appeal and correction mechanisms while protecting complainants and evidence.
- Detect coordinated abuse of the reporting system and retaliatory false reports.

## Operational security

- Role-based case access, least privilege, strong MFA, encryption in transit and at rest, access logging, tamper-evident audit trails, incident response, secure backups, and tested deletion/retention controls.
- Separate fraud evidence from general social feeds, AI training corpora, and analytics.
- Never put raw evidence, credentials, full payment data, or sensitive personal information in model prompts unless strictly necessary and specifically authorized.
- AI may classify, summarize, detect patterns, assemble evidence inventories, and draft reports. A trained human must validate factual allegations, approve disclosures, and submit referrals unless a specific lawful automated reporting arrangement has been reviewed and authorized.
- Do not let the AI infer guilt from IP geolocation, device fingerprints, or an unverified report.

## Acceptance criteria

- A scam report can be submitted from profiles, posts, messages, jobs, product listings, orders, and payment support.
- Financial-loss reports trigger a high-priority case with an auditable timestamp and human alert.
- The reporter receives immediate safety guidance and an evidence checklist.
- Relevant records are preserved under a legal/privacy-approved policy and are access-controlled.
- No public IP/location lookup or public accusation is possible.
- Law-enforcement disclosures require verified authority, a recorded legal basis, minimization, human approval, and audit.
- Case status, appeal, false-report handling, retention, and deletion are tested.
- No direct FBI/agency API or automatic data transfer is assumed to exist.

## Official U.S. reference

- FBI IC3 FAQ and evidence guidance: https://www.ic3.gov/home/faq
- FBI IC3 complaint portal: https://complaint.ic3.gov/
- 18 U.S.C. § 2703, disclosure of subscriber records: https://uscode.house.gov/uscode/text/18/2703

This document is a product/security design requirement, not legal advice or a claim that GreenCo has operational law-enforcement reporting capabilities.
