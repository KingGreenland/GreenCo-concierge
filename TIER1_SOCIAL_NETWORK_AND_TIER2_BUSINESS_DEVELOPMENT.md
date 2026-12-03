# GreenCo Tier 1 Social Network and Tier 2 Business Development

Status: product direction approved; Tier 1 interface prototype committed; Tier 2 route fails closed. Persistent member identity, social graph, live feed ingestion, recommendation service, moderation operations and dedicated Tier 2 authentication are not yet active.

## Product structure

GreenCo is a two-tier platform with a shared brand and intentionally separate permission boundaries.

### Tier 1 — Social discovery and collaboration network

The public experience combines useful, familiar interaction patterns from professional networks, social communities and short-form public conversation, but uses GreenCo's own design and rules. It is not a copy of another service.

Core surfaces:
- Personalized home feed with For You, Following/People, Science, News/World and Business/Ideas streams.
- Member profiles with user-controlled identity, biography, skills/interests, projects, public updates and visibility.
- Connection/follow graph, mutual-interest discovery, connection requests and user-controlled notifications.
- Posting, comments, reactions, bookmarks, sharing, reporting, blocking and appeals.
- Discovery collections for science, research, technology, engineering, health research, space, environment, world news, useful software, products and opportunities.
- Source links, original publication dates, attribution, evidence-quality labels, correction notices and clear separation of news, opinion, analysis and unverified claims.
- Creator and specialist discovery with consent-based portfolios and collaboration requests.
- Personalized topic controls and transparent explanations for why an item appears.

The first interface uses preview/example cards. It does not fabricate live stories or people and labels unconnected source and identity features clearly.

### Tier 1 recommendation principles

Personalization should optimize usefulness and user-defined relevance, not outrage, compulsion or maximum time-on-site. Candidate signals may include:
- Topics explicitly selected by the member.
- Sources and people the member follows.
- Explicit feedback such as useful, not interested, mute, hide and report.
- Recency, source quality, diversity and relevance to declared interests.
- Member-selected feed modes and chronological/following alternatives.

Controls:
- Explain key reasons for recommendations.
- Allow topic reset, feed pause, mute, unfollow and chronological/following view.
- Do not infer sensitive traits or sell private member data.
- Do not use private messages, confidential projects or Tier 2 records as recommendation signals without a distinct lawful purpose and explicit consent.
- Apply data minimization, retention/deletion, export and privacy controls.
- Detect coordinated manipulation, spam, scams, impersonation and engagement abuse.

### News and research collection

A future ingestion service may collect from approved public RSS feeds, publisher APIs, institutional repositories, scientific journals, government/public datasets and licensed providers. Respect publisher terms, robots/access rules, copyright and rate limits. Prefer headline, short factual summary, source/date and outbound link over republishing full articles. Preserve source identity and original publication metadata.

Scientific content should identify peer-reviewed work versus preprint, press release, commentary or unreviewed claim. Summaries must distinguish evidence, uncertainty, limitations and independent replication status. Political/current-affairs content should distinguish reporting, opinion and developing claims.

### Community morality and governance

The platform should enforce a clear, consistently applied conduct standard:
- No harassment, threats, hate-based abuse, doxxing, exploitation, scams, impersonation, spam or non-consensual exposure of private information.
- No malware, credential theft, unauthorized intrusion, destructive code or instructions to facilitate harm.
- No deceptive manipulation of feeds, fake engagement, undisclosed impersonation or fabricated sourcing.
- Respect lawful debate, good-faith disagreement, scientific criticism and evidence-based correction.
- Provide reporting, blocking, appeal, human review and documented enforcement.
- AI moderation may prioritize and explain cases but must not be the sole unreviewable authority for serious account penalties.

### Tier 2 — Business Development workspace

A persistent left-rail Business Development entry is visible from Tier 1, marked as a protected Tier 2 destination. It is not a normal public navigation route.

Purpose: a build-anything/do-anything workspace for legitimate business and project development, subject to strict safety, legal and authorization rules.

Potential workspace modules:
- Program Creation AI and software engineering.
- Project planning, workflow and scheduling.
- Accounting, inventory, procurement and operational systems.
- Research, product design, prototyping and commercialization.
- Vendor/creator coordination, product sales/licensing and IP review.
- Business planning, customer service, documentation and reporting.
- Authorized connectors to customer systems, repositories and data sources.

Tier 2 access requires a dedicated privileged identity, phishing-resistant MFA, step-up authentication, server-side role/scope checks, audit trails, secret isolation and explicit human authorization for consequential actions. Tier 1 login never grants Tier 2 access. The existing owner Google OIDC session is not treated as Tier 2 authentication. Until the new boundary is implemented and independently tested, the /business-development route must fail closed.

### Build-anything policy

Support broad creation and automation for lawful, constructive purposes. Refuse malware, ransomware, destructive payloads, credential theft, unauthorized access, stealth/evasion for compromise, scams, exploitation, privacy invasion and other harmful conduct. Defensive security work requires clear authorization and scoped systems.

The workspace must not bypass legal obligations or professional review for regulated domains. Finance, investments, payment custody, payroll, contracts, health, safety-critical engineering and personal data have separate controls. AI may research, draft, design, simulate and stage work, but may not self-grant authority, raise limits, bypass approvals or execute irreversible value-bearing actions without required authorization.

### Self-evolution / adaptive platform

GreenCo should improve through a governed loop:
1. Gather explicit member feedback, quality metrics, support issues and opted-in product analytics.
2. Identify recurring needs and defects.
3. Propose product, recommendation, moderation or software changes with evidence and impact analysis.
4. Build and test in an isolated development environment.
5. Run privacy, security, accessibility, safety and regression checks.
6. Present material changes to an authorized human for approval.
7. Release gradually with monitoring, rollback and change logs.
8. Evaluate outcomes and retain only improvements that meet defined quality and user-value measures.

The system must not rewrite its own access controls, moderation rules, financial limits, secrets handling or privileged permissions. No self-modification or deployment to production without review and explicit authorization.

## Current implementation status

- Tier 1 homepage has been rebuilt as a responsive social discovery interface with feed categories, a sample science/news/community/business feed, topic controls, local draft-post preview and clear inactive-state labels.
- The left navigation includes a Business Development Tier 2 entry.
- Direct /business-development requests return HTTP 503 until a dedicated Tier 2 authentication and authorization system exists. The existing owner login is not reused as Tier 2.
- Current feed items are illustrative product-preview cards, not live news stories or actual member accounts.
- Search/filter, topic selection, reaction/save/share/hide interactions and draft preview are browser-session demonstrations only; they do not publish, persist or synchronize.
- No member registration, profile database, social graph, messaging, live ingestion, recommendation backend, notifications, moderation queue or analytics pipeline is active.

## Implementation gates

1. Complete independent Tier 1 customer identity, consent, profile, privacy, account recovery and tenant-isolation design.
2. Build database-backed posts, comments, reactions, connections, follows, blocks, reports and moderation/audit records.
3. Implement licensed/approved feed ingestion with provenance, deduplication, freshness, source quality and copyright controls.
4. Build transparent recommendation service with opt-in signals, user controls, privacy protections and evaluation for harmful amplification.
5. Implement human moderation, appeals, abuse response and safety operations before opening public posting.
6. Implement dedicated Tier 2 identity, MFA, step-up, role separation, secret isolation and audit.
7. Integrate Program Creation AI, sandboxes, connectors and self-evolution workflow under Tier 2 controls.
8. Verify security, privacy, accessibility, load, backup/restore and abuse-resistance tests before public launch.

No paid providers, subscriptions, external commitments or production deployment are activated by this design.
