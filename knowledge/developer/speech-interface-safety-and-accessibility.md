# Speech Interface Safety and Accessibility

Status: Browser speech enhancement design and staged UI implementation. Runtime behavior must be tested on each supported browser and device.

## Input

Use browser-native speech recognition only when the browser exposes a supported SpeechRecognition implementation. Request microphone access only after the user presses the microphone control. Use a single utterance by default, stop recognition after the result, and place recognized text into the normal message field for user review before submission.

If speech recognition is missing, permission is denied, the microphone is unavailable, or recognition fails, preserve the typed-text workflow and show a clear explanation. Never crash or disable the rest of the concierge.

## Output

Speech synthesis is optional and must be explicitly enabled by the user. Speak only the current assistant response, provide a stop control, and handle unavailable voices or synthesis errors without affecting text output. Respect browser autoplay restrictions and do not start speaking unexpectedly.

## Privacy and safety

- Do not upload raw microphone audio to GreenCo through the text-command endpoint.
- Do not retain audio recordings or voiceprints in the Clone.
- The browser speech service may have its own processing and privacy terms; tell users when browser-native recognition is used.
- Speech recognition is transcription, not identity verification or authorization.
- Never use voice alone to approve payments, purchases, deployments, permission changes, or other sensitive actions.
- Keep typed input available at all times.

## Accessibility

Use visible labels, keyboard-accessible controls, clear listening state, focus management, and text alternatives. Do not communicate errors by color alone. Support reduced-motion preferences and ensure the transcript remains readable.
