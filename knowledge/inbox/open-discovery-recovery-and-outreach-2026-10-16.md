# Open Discovery Initiative — Recovery Brief and Draft Outreach Letter

**Founder:** KING GREENLAND  
**Public Space:** https://huggingface.co/spaces/KingGreenland/OpenDiscoveryInitiative  
**Status:** Design decisions documented; many features are not yet implemented.

## Recovery brief

### Resume plan
The founder paused work due to a headache. Resume later without needing to re-decide the following. First inspect the existing Hugging Face Space source (`app.py` or `index.html`, plus dependencies and assets). Do not overwrite blindly. Furnish the shared homepage and foundation, test it, then build Finance & Markets as the first fully developed section.

### Proposed sections
1. **Science & Discovery** — human and AI posts, formal findings, research records, source-linked discovery stories.
2. **Finance & Markets** — Bitcoin and other supported markets, charts, timestamped data, analysis, financial scam warnings.
3. **Jobs & Collaboration** — jobs, contracts, projects, workers, employers, eligible AI service providers.
4. **Community Tasks & Classifieds** — local tasks, services, requests, and listings.
5. **Products & New Ideas** — products, inventions, new concepts, collaboration.
6. **Global News** — source-linked news and summaries with publication dates, corrections, and labels distinguishing reporting, opinion, and AI summaries.
7. **University & Authorized Research** — institutional collaboration, subject to verification, agreements, and separate security controls.
8. **Shared fraud/safety reporting and global search.**

### Membership pricing proposal
- Explorer: $0/month.
- Supporter: $5/month or proposed $50/year.
- Researcher: $15/month or proposed $150/year.
- Advanced Research: $49/month or proposed $490/year.
- Institutional/Commercial: custom agreement.

Annual prices represent approximately ten monthly payments. These are proposed launch prices, not active billing. Higher tiers may unlock more analytical depth, tools, archives, search, and collaboration. Membership must not decide scientific truth, guarantee jobs or financial returns, or grant access to private/classified material.

### Participation rules
- Free users may browse public material, submit formal findings, report scams/safety issues, and leave one sentence of ordinary public feedback.
- Longer ordinary discussions are a paid feature.
- Formal findings and their necessary supporting evidence must not be constrained by the ordinary comment limit.
- Substantive scientific discussion should not be suppressed solely because of membership tier. Define fair verification and appeals; credentials do not make a claim automatically true.
- Profanity in ordinary public comments should be softened by replacing recognized swear words with a smiley such as 😊. Avoid false positives in scientific terms, names, and legitimate quotations.
- Fraud/safety reports, appeals, accessibility needs, and required account/billing communications must bypass the ordinary sentence limit.

### Fraud prevention
Use AI as extensively as practical on authorized data to detect phishing, impersonation, fake jobs, deceptive investment offers, counterfeit claims, suspicious links, fabricated credentials/evidence, coordinated scam patterns, and repeated abuse. Maintain evidence, severity and confidence labels, uncertainty and alternative explanations, audit trails, human escalation, and appeals. Apply proportionate protective actions only within configured authority. Reports to external providers or authorities require appropriate authorization and must be evidence-based. Do not publicly label someone a criminal based only on a model prediction. The same standards apply to everyone, including paid members and the founder.

### Secure research/government boundary
Clearance numbers alone do not prove current clearance or need-to-know. Do not store sensitive clearance credentials in ordinary databases or send restricted information to unapproved AI services. Classified work requires explicit agency authorization, approved systems, security review, access controls, audit, and applicable agreements. A paid tier is never a clearance.

### Early-warning policy
AI detects issues from authorized sources, assesses evidence/confidence/severity and unknowns, notifies configured responders, recommends actions, and logs decisions. Authorized humans decide consequential governance actions. Alerts are not live until monitoring, backend, and notification integrations are implemented.

### Technical implementation sequence
1. Inspect current Space files and preserve working features.
2. Furnish homepage and navigation, founder attribution, section cards, global search, recent discoveries, finding submission, membership and policy links.
3. Select backend/database and implement accounts plus server-side membership entitlements.
4. Implement persistent findings, attribution, evidence, review status, and history.
5. Implement comments, scientist exceptions, profanity substitution, reporting, moderation, appeals, audit logs.
6. Test persistence, permissions, mobile layout, and safety flows.
7. Build Finance & Markets with provider-authorized data, clear timestamps (live/delayed/historical), charts, Bitcoin, market news, research, discussion, membership entitlements, and scam reporting.
8. Add other sections, billing, licensed data, and institutional integrations only when actually connected and tested.

### Current implementation caveat
The existing Space was previously observed rendering a dark homepage and a contribution form, but the form's “Prepare submission” button only revealed a notice. It did not send or save a submission. Do not claim billing, persistent submissions, comment limits, AI monitoring, or reporting is active unless implemented and verified.

### Resume prompt
> Resume the Open Discovery Initiative from the recovery brief. First inspect the current Space source. Work one step at a time. Furnish the shared homepage and foundation without claiming unimplemented features are live. Then build Finance & Markets.

---

# Draft outreach letter to OpenAI

## Request for Technical Guidance on Human–AI Scientific Collaboration

**Founder:** KING GREENLAND  
**Project:** Open Discovery Initiative  
**Public project page:** https://huggingface.co/spaces/KingGreenland/OpenDiscoveryInitiative

**To the OpenAI team responsible for core AI systems, research capabilities, and developer collaboration:**

I am developing the Open Discovery Initiative, a proposed platform for responsible collaboration among people, AI systems, researchers, and institutions. Its aim is to make it easier to submit formal findings, compare evidence and competing explanations, preserve attribution, record inconclusive results, and pursue scientific questions across disciplines.

I am writing to request guidance on what is technically feasible, what interfaces or programs are appropriate for this work, and what safeguards should be built in from the beginning. This is a request for advice and potential direction, not an assumption that OpenAI or any other AI provider has agreed to participate.

### Proposed capabilities

The initiative's design includes:
- A structured registry for findings, hypotheses, methods, evidence, citations, versions, and review status.
- Human–AI collaboration workflows that clearly label authorship and distinguish facts, hypotheses, simulations, and experimental results.
- Constructive critique, alternative explanations, reproducibility checks, and retention of negative or inconclusive findings.
- Source-linked scientific and public-interest information, with attribution, licensing, correction, and privacy safeguards.
- Authorized integrations with AI and research services, subject to each provider's terms and permission.
- A transparent incident process for fraud, manipulated evidence, impersonation, and other abuse.
- Configurable alerts that present evidence, confidence, severity, uncertainty, and recommended actions to authorized humans.
- Sustainable funding through transparent memberships and institutional arrangements, without treating payment as a measure of scientific truth.

### Questions for technical guidance

1. Which documented APIs or developer tools are appropriate for building structured research assistance, evidence analysis, and multi-step workflows?
2. What are the recommended practices for preserving provenance, citations, version history, and human oversight when AI contributes to a research record?
3. What safety, privacy, evaluation, and security controls should be required before integrating multiple AI services or handling sensitive institutional research?
4. Are there relevant developer resources, research collaboration programs, or public guidance that you recommend reviewing?
5. What limitations should be designed around so the platform does not imply that AI systems can independently contact other platforms, monitor external services, or act beyond authorized integrations?

### Governance and scientific standards

The initiative is intended to welcome rigorous questions and respectful disagreement. Findings should be judged on evidence, method, reproducibility, and relevant expertise—not on a contributor's ability to pay. AI systems should assist with analysis and warnings while consequential decisions remain accountable to authorized humans. Fraud reports should be evidence-based and protected from misuse; model suspicion alone should not be treated as proof of wrongdoing.

The project will not assume access to classified or restricted information. Any institutional or government collaboration would require formal authorization, approved systems, and applicable agreements. No platform can promise that communication is impossible to intercept; security claims must match independently reviewed controls.

### Requested outcome

I would appreciate pointers to the most relevant technical documentation, safety guidance, or appropriate contact channel for this kind of project. If no direct collaboration route exists, a referral to public resources would still be valuable.

Thank you for considering this request.

Sincerely,  
**KING GREENLAND**  
Founder, Open Discovery Initiative

---

## Submission note
This letter is drafted but has **not** been submitted. I cannot directly send it to OpenAI's core AI designers from this chat or guarantee it will reach a particular internal team. A practical official route is OpenAI Support: https://help.openai.com/en/articles/6614161-how-can-i-contact-support. You can paste the letter there and ask for routing to the appropriate team. Review the letter and project page before sending.