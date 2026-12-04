# Owner voice recognition and guest permission flow

## Product behavior

The owner completes one guided enrollment: account identity, trusted devices, recovery methods, consent, communication preferences, and a provider-managed voice enrollment. The Concierge then uses live speaker recognition to reduce repeated identity questions for ordinary, reversible interactions.

## Security boundaries

- Voice recognition is a convenience and risk signal, not an authentication factor sufficient by itself.
- The biometric provider must perform speaker matching and presentation-attack/liveness detection. The application stores only an encrypted provider template reference; raw audio and unencrypted embeddings must not be logged or persisted.
- Sensitive actions (payments, purchases, transfers, deletion, publishing, sending messages, permission changes, account connections, and external execution) require a fresh step-up challenge on a trusted device.
- If another speaker is detected, the Concierge pauses owner-only actions and asks the owner for approval through the registered owner device. The owner must speak a fresh unpredictable challenge and confirm on that trusted device.
- Guest consent is bound to one guest session, one purpose, explicit actions, and a maximum 15-minute lifetime. It cannot authorize financial, destructive, account-connection, or permission-changing actions.
- Every connector must check consent on every operation. Revocation and expiry take effect immediately.
- No speaker recognition system is perfect. Provide fallback passkey/account recovery, accessible alternatives, and an easy owner lock/revoke control.

## Integration status

This branch adds a pure policy module and unit tests. It does not yet connect a production speaker-recognition provider, encrypted biometric vault, trusted-device challenge delivery, audio capture UX, or connector-wide guest-grant enforcement. Those integrations must be completed and tested before describing voice enrollment or guest access as operational.
