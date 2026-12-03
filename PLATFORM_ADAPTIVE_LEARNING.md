# GreenCo Platform-Wide Adaptive Learning

## Purpose
Adaptive learning is a shared architectural capability across Tier 1 Social Network, Tier 2 Business Development, and the conversational concierge. It improves understanding and recommendations over time without turning private member activity into unrestricted training data.

## Tier 1 — Social Network
- Member-controlled interests, skills, accessibility preferences, communication preferences, content preferences, collaboration goals, and community preferences.
- Context-aware intent routing for people discovery, groups, collaboration, jobs/projects, member listings, and sharing.
- Member-controlled discovery and separate opt-ins for matching.
- Recommendations explain their basis (shared interests, complementary skills, or shared goals); no psychological compatibility score or sensitive-trait inference.
- Mutual consent is required before introductions or direct contact.
- Declines, blocks, and privacy changes immediately suppress recommendations or matching as applicable.
- Feed and group recommendations use declared preferences and visible interactions only within the member's configured privacy choices. Private messages and overheard speech are excluded.

## Tier 2 — Business Development
- Retain approved project context, technical preferences, requirements, workflow decisions, and explicit operating preferences in a separate protected workspace.
- Keep Tier 2 identity, authorization, storage, and audit boundary separate from Tier 1.
- Do not infer business authority from social membership, profile activity, or recommendation scores.

## Concierge and device interaction
- Distinguish commands addressed to the concierge from conversation directed to another person, quoted speech, background audio, and hypothetical requests.
- Learn only from member-authorized preferences and explicit corrections; never learn device commands from overheard speech.
- Apply stored device preferences only after verifying the selected device, capability, current state, user authority, and safety policy.
- Execute ordinary clear commands when a real authorized integration exists; verify the device/service receipt and report failure honestly.
- Ambiguous or safety-critical device commands must not actuate.

## Learning scopes and consent
1. **Personal memory:** member-specific preferences only, with personal-memory consent and an explicit preference signal.
2. **Shared improvement:** minimized, non-content operational patterns only, with separate opt-in. No raw conversation, private messages, precise location, or sensitive categories.
3. **System evolution:** code/model/policy changes are proposals, not automatic memory updates. Require tests, security review, privacy review, verified rollback, and owner approval. Changes to permissions, security controls, or financial boundaries cannot be self-authorized.

## Data minimization and member controls
- Never persist raw voice recordings or private message content as learning examples in this feature.
- Do not infer health, religion, politics, race, ethnicity, sexuality, or other sensitive traits for personalization or matching.
- Keep personal and shared learning stores logically and cryptographically separated.
- Provide view, correction, export, pause, and deletion controls in the product design; enforce retention and deletion across derived indexes where feasible.
- Store provenance, consent version, timestamp, confidence, and correction history for each accepted preference.
- Treat uncertain interpretations as temporary context, not durable memory.

## Current implementation status
The accompanying Python module provides deterministic, testable primitives for consent-gated learning decisions, basic social-intent routing, opt-in match-constraint construction, and a governed evolution gate. It is not connected to a member database, speech recognition, a recommendation engine, a model provider, a device adapter, or a production learning store. It does not execute commands, train models, or make real member recommendations. Those integrations require separate authentication, privacy, persistence, audit, security, and deployment work.
