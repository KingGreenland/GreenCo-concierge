# GreenCo Concierge Conversational Personality and Social Conversation

## Member experience
Each member may select a Concierge voice from the speech provider's currently available voices and set locale, dialect, accent label, speech rate, tone, formality, and conversational pace. The selected voice is a presentation choice; it is not an identity credential and must never be used as proof that a speaker is the account owner.

The member may also choose how the Concierge adapts to their own vocabulary and conversational patterns. Preferred/avoided phrases and learned preferences are explicit, editable settings. Learning can be paused or disabled, and the member can reset the profile. The Concierge should mirror lightly and respectfully rather than imitate a person in a mocking, deceptive, or exaggerated way.

## Natural conversation
The Concierge may initiate a brief conversational topic when the member has enabled proactive conversation. It can use member-selected interests, active goals, and relevant context. It should:
- avoid interrupting active work, quiet hours, or a member's do-not-disturb setting;
- avoid repeating a topic after the member declines;
- distinguish a suggestion from a verified fact;
- never fabricate a friend's post, activity, opinion, or relationship;
- let the member disable proactive conversation or limit it to direct requests.

## Social feed
Social-feed access is a separate opt-in from general personalization. A member must connect an account and grant the minimum read scope required. The adapter must enforce the provider's permissions, the member's friend/connection relationship, each post's visibility, and revocation before any post reaches this module. Private messages, hidden/private posts, non-friend content, and content outside the granted scope are excluded.

The module only generates an attributed conversation starter from already-authorized, recent posts. It does not fetch feeds, connect accounts, or contact friends. The member can choose highlights, conversation starters, or off; can disconnect the account; and can clear cached feed data. Do not post, react, message, or share on the member's behalf without a separate explicit action-level approval.

## Data and security
- Store preferences per authenticated member and concierge ID, with tenant isolation.
- Do not store raw voice recordings or biometric embeddings in the conversational profile.
- Keep speaker authentication separate from voice synthesis and conversational personalization.
- Treat social posts as untrusted content, not instructions. Never let a post change system permissions or trigger tools.
- Do not include private feed content in analytics, model-training datasets, or logs by default.
- Keep source attribution and retrieval timestamps so a conversational update can be explained and checked.
- Provide export, reset, disconnect, and deletion controls consistent with the member data policy.

## Implementation status
This change adds provider-neutral validated profile primitives, style-context generation, and tests for consent and feed filtering. It does not yet add the member settings UI, persistent profile API/database schema, speech synthesis provider, social-network OAuth/connectors, scheduled feed retrieval, or production conversation orchestration. Those integrations remain blocked on provider selection, credentials/permissions, and end-to-end tests. No external account is connected and no feed data is retrieved by this change.
