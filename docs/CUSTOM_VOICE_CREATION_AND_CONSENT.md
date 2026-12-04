# Custom Voice Creation and Recording

## Member choices
The Concierge voice settings will offer:
1. Select a standard provider voice.
2. Record and create a voice profile from the signed-in member's own speech.
3. Invite a loved one to participate in a custom voice recording session, with their explicit, informed consent.
4. Remove or replace a custom voice.

A loved-one voice is optional and private to the member's Concierge. The member may use it for comforting conversation and selected spoken messages when physically apart. The feature must never imply that the loved one is live, has authored a generated statement, or has sent a new message.

## Consent and anti-impersonation safeguards
- The person whose voice is being recreated must be present for the recording and complete a clear consent step themselves. A member cannot authorize cloning another person's voice merely by uploading a recording.
- Consent names the speaker, intended member, purpose, provider, retention period, and revocation path.
- Consent expires no later than one year and can be revoked by either the speaker or the member using the voice.
- Do not support non-consensual cloning, public-figure impersonation, fraud, deception, or bypassing provider safeguards.
- Do not use the custom voice as identity proof or for owner authentication.
- Generated speech is visibly or audibly disclosed as AI-generated. Do not generate claims that the speaker is live or personally said the generated content.
- Sensitive uses (financial approvals, account access, permission grants, external messages, purchases) must never be authorized by generated speech.

## Recording and storage
- Capture only the short samples needed by the selected provider.
- Upload recordings directly to private encrypted storage; never commit recordings to Git, application logs, analytics, or public URLs.
- Store only a provider-managed voice reference and consent metadata in the application database.
- Restrict access to the member and authorized voice speaker for consent/revocation workflows.
- Provide deletion of raw samples and provider voice template on revocation or account deletion, subject to a documented legal retention exception.
- Avoid collecting unrelated conversation audio.

## Comfort-oriented experience
A member may select a saved voice for a private conversation mode, choose approved phrases or generated conversational responses, and disable it at any time. The Concierge should remain clear that it is an AI assistant speaking with a custom voice. Do not simulate incoming calls, fabricate messages, or create the impression that a deceased or absent person is communicating independently.

## Implementation status
This change adds consent policy primitives, recording-manifest validation, revocation rules, disclosure text, and tests. It does not record audio, provide a voice cloning engine, connect a speech provider, create a consent UI, or store voice assets. A provider and secure encrypted storage integration are still required. No voice samples are being collected by this code.

## Current UI implementation note

The `/concierge-avatar` page now includes a consent-gated microphone recording and audio-file preview. Samples remain in browser memory for playback only and are not uploaded, stored, cloned, or sent to a provider. The voice provider, encrypted storage, authenticated upload, consent-record persistence, and actual custom voice creation remain unimplemented.
