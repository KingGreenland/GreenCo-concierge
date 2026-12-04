# GreenCo Human Connection Intelligence

## Purpose
The concierge should help a member move from wanting conversation or companionship toward real, mutually chosen human connections. The AI is a facilitator, not a substitute for people and not a mental-health diagnostic tool.

## Conversation behavior
1. Recognize direct, ordinary-language requests for friendship, conversation, shared interests, or collaboration.
2. Offer help without labeling the member as lonely or making assumptions about their emotional state.
3. Ask one short preference question: friendly conversation, shared interests, or collaboration.
4. Ask whether suggestions should be online, local to a region the member chooses, either, or skipped.
5. Let the member guide interests, boundaries, and whether to proceed. Do not require location.
6. Until verified member profiles and discovery controls exist, explain that matching is not active and do not invent matches.

## Matching design when member discovery is available
- Use only profile details and interests a member explicitly chooses to make discoverable.
- Match on volunteered interests, shared goals, activity preferences, and complementary skills where relevant.
- Treat location as an optional filter chosen by the member: online, member-entered region, or either. Do not require GPS or an exact address.
- Explain why a suggestion appears. Similarity scores are aids, not psychological certainty.
- Never inspect private messages or infer mental-health status, personality traits, sensitive identity, or vulnerability for matching.
- Do not scrape or create synthetic member profiles.
- A member can pause discovery, hide interests, decline suggestions, block, or report.
- A contact request is sent only after the requesting member confirms. A conversation or introduction opens only after the other member accepts (mutual consent).
- Do not repeat or pressure after a decline.

## Privacy and safety
- Separate public discoverability preferences from private account data.
- Keep matching inputs minimal, purpose-limited, access-controlled, and auditable.
- Do not expose exact location, contact details, or private profile fields.
- Add abuse reporting, blocking, rate limits, and safeguards against scraping and harassment before enabling member-to-member discovery.
- Do not imply that the concierge is a human or that it can replace human support.

## Current implementation boundary
The current code adds a bounded, consent-first conversation flow and tests for intent recognition, preference steps, optional location, and honest non-availability. It does not query a member database, rank actual people, persist preferences, send introductions, or create social accounts. Those capabilities require verified member accounts, profile visibility controls, an opt-in directory, consent workflows, and privacy/security review.
